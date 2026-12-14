#!/usr/bin/env python3
"""Generate stripboard.fzz (Fritzing 0.9.6 sketch): the Black Pill diff drive on stripboard.

Signals come from PINS in wiring_common.py. The Black Pill part is weact-studio-black-pill.fzpz.
Run the commands below. Export from a scratch folder so the breadboard files stay as they are.

  python3 gen_stripboard.py
  tmp=$(mktemp -d) && cp stripboard.fzz "$tmp"
  QT_QPA_PLATFORM=offscreen ~/.local/lib/fritzing/app/Fritzing -svg "$tmp"
  cp "$tmp/stripboard_breadboard.svg" stripboard.svg
  inkscape stripboard.svg --export-type=png --export-dpi=300 --export-background=white

Board grid: strips run top to bottom. Strip s is column s (1 = left). Holes along a strip
are lettered A (top) to Z (bottom). A cut isolates one hole: drill it with a spot face cutter.
"""
import os
import re
import string
import zipfile
from xml.sax.saxutils import escape

from wiring_common import COLORS, PINS, Custom, connects_xml

HERE = os.path.dirname(os.path.abspath(__file__))
DPI = 90.0
COLS, ROWS = 31, 26
STRIPBOARD_ID = "%d.%dStripboard2ModuleID" % (COLS, ROWS)
SB_IDX = 1
BP_IDX = 2
BP_FZPZ = os.path.join(HERE, "weact-studio-black-pill.fzpz")
BP_MODULE = "weact-studio-black-pill_1"

TOP_ROW = ["3V3", "GND", "5V", "B9", "B8", "B7", "B6", "B5", "B4", "B3",
           "A15", "A12", "A11", "A10", "A9", "A8", "B15", "B14", "B13", "B12"]
BOT_ROW = ["VB", "C13", "C14", "C15", "R", "A0", "A1", "A2", "A3", "A4",
           "A5", "A6", "A7", "B0", "B1", "B2", "B10", "3V3", "GND", "5V"]
BP_BUSES = ("GND", "3V3", "5V")


def X(i):
    """Board column of layout column i. Black Pill pins are i = 0..19."""
    return i + 5


T, B = 10, 16


def U(n):
    return T - n


def D(n):
    return B + n


def strip_name(x, y):
    return "%d%s" % (x + 1, string.ascii_uppercase[y])


SIG = {v: k for k, v in PINS.items()}

# Off-board connectors: (key, device title, fill, row, first column, [(pin label, net, wire colour)], tier).
# Upper headers sit in one row. Their wires go straight up to devices above the board.
# tier sets the device height so neighbouring device boxes do not touch. Tier 0 is below the board.
HEADERS = [
    ("hdr_tof", "VL53L0X", "#d9c6f2", U(8), -4,
     [("SDA", "SDA", "grey"), ("SCL", "SCL", "brown"), ("VIN", "3V3", "red"), ("GND", "GND", "black")], 2),
    ("hdr_imu", "IMU \u2013 TBD", "#ffffff", U(8), 0,
     [("VCC", "3V3", "red"), ("GND", "GND", "black"), ("INT", "IMU_INT", "pink"),
      ("SDA", "SDA", "grey"), ("SCL", "SCL", "brown")], 1),
    ("hdr_enc_l", "Left\nencoder", "#ffe9a8", U(8), 5,
     [("B", "L_ENC_B", "white"), ("A", "L_ENC_A", "yellow"), ("GND", "GND", "green"), ("VCC", "5V", "blue")], 2),
    ("hdr_enc_r", "Right\nencoder", "#ffe9a8", U(8), 9,
     [("B", "R_ENC_B", "white"), ("A", "R_ENC_A", "yellow"), ("GND", "GND", "green"), ("VCC", "5V", "blue")], 1),
    ("hdr_md_r", "Right\nMD10C", "#f4a6a6", U(8), 19,
     [("DIR", "R_DIR", "purple"), ("PWM", "R_PWM", "orange"), ("GND", "GND", "black")], 1),
    ("hdr_md_l", "Left\nMD10C", "#f4a6a6", U(8), 22,
     [("DIR", "L_DIR", "purple"), ("PWM", "L_PWM", "orange"), ("GND", "GND", "black")], 2),
    ("hdr_psu", "12 V supply\nGND", "#f2d16b", D(8), 24,
     [("GND", "GND", "black")], 0),
]

# 10k pull-downs: (key, title, row, column a, column b, net a)
RESISTORS = [
    ("r_pd_l", "10k pull-down, left PWM", U(3), 15, 21, "L_PWM"),
    ("r_pd_r", "10k pull-down, right PWM", D(2), 14, 18, "R_PWM"),
]

# Wire links on the component side: (net, colour, row, column a, column b). All run along a hole row.
LINKS = [
    ("3V3", "red", U(2), -2, 0),
    ("5V", "blue", U(2), 2, 8),
    ("L_PWM", "orange", U(2), 15, 23),
    ("GND", "black", U(3), -1, 1),
    ("5V", "blue", U(3), 8, 12),
    ("GND", "black", U(4), 1, 7),
    ("IMU_INT", "pink", U(5), 2, 18),
    ("GND", "black", U(6), 7, 11),
    ("SDA", "grey", U(6), -4, 3),
    ("SCL", "brown", U(7), -3, 4),
    ("GND", "black", D(2), 21, 24),
    ("GND", "black", D(3), 18, 21),
    ("R_PWM", "orange", D(4), 14, 20),
    ("L_DIR", "purple", D(5), 13, 22),
]

# Isolated holes: every Black Pill strip under the board; B5, B4, A12, A11 above the header;
# the 5V strip between the 5V link and the INT link.
CUTS = ([(X(i), T + 3) for i in range(20)] + [(X(i), U(1)) for i in (7, 8, 11, 12)] + [(X(2), U(3))])


def bp_net(name):
    if name in BP_BUSES:
        return name
    return SIG.get(name, "NC_" + name)


class GridPart(Custom):
    """Box with pins on the 0.1 in hole grid. Pin offsets are in inches."""

    def __init__(self, key, title, fill, w, h, pins, texts, pin=36, box=True):
        Custom.__init__(self, key, title, "", fill, w, h, [])
        self.pins = [(name, "top", xy) for name, xy in pins]
        self.texts, self.pin_size, self.box = texts, pin, box

    def svg(self, layer):
        if layer == "pcb":
            return Custom.svg(self, "pcb")
        m = 1000.0
        out = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<svg xmlns="http://www.w3.org/2000/svg" version="1.2" width="%.3fin" height="%.3fin" viewBox="0 0 %d %d">'
               % (self.w, self.h, self.w * m, self.h * m), '<g id="%s">' % layer]
        if self.box:
            out.append('<rect x="5" y="5" width="%d" height="%d" rx="15" fill="%s" fill-opacity="0.85" stroke="#222" stroke-width="8"/>'
               % (self.w * m - 10, self.h * m - 10, self.fill))
        for x, y, size, text in self.texts:
            out.append('<text x="%d" y="%d" font-family="Droid Sans" font-size="%d" text-anchor="middle" fill="#000">%s</text>'
                       % (x, y, size, escape(text)))
        for i, (_, _, (x, y)) in enumerate(self.pins):
            h = self.pin_size
            out.append('<rect id="connector%dpin" x="%d" y="%d" width="%d" height="%d" fill="#333" stroke="#000" stroke-width="4"/>'
                       % (i, x * m - h / 2, y * m - h / 2, h, h))
        out.append('</g></svg>')
        return "\n".join(out)


def make_header(key, row, col, pins):
    n = len(pins)
    offs = [(0.05 + 0.1 * k, 0.062) for k in range(n)]
    texts = [(50 + 100 * k, 32, 24, p) for k, (p, _, _) in enumerate(pins)]
    part = GridPart(key + "_hdr", "header", "#bbbbbb", 0.1 * n, 0.1, [(p, o) for (p, _, _), o in zip(pins, offs)],
                    texts, pin=24)
    return part, (X(col), row), [(X(col + k), row) for k in range(n)]


def make_device(key, title, fill, pins, below=False):
    n = len(pins)
    pin_y, lab_y, top = (50, 110, 230) if below else (550, 520, 140)
    w = max(0.1 * n, 0.8 if below else 0)
    size = 60 if n > 3 or below else 45
    texts = [(w * 500, top + 80 * j, size, line) for j, line in enumerate(title.split("\n"))]
    texts += [(50 + 100 * k, lab_y, 30, p) for k, (p, _, _) in enumerate(pins)]
    offs = [(0.05 + 0.1 * k, pin_y / 1000.0) for k in range(n)]
    return GridPart(key + "_dev", title.replace("\n", " "), fill, w, 0.6,
                    [(p, o) for (p, _, _), o in zip(pins, offs)], texts)


def make_resistor(key, title, row, ca, cb):
    span = cb - ca
    w = 0.1 * (span + 1)
    texts = [(w * 500, 62, 34, "10k")]
    part = GridPart(key, title, "#e6c690", w, 0.1, [("1", (0.05, 0.05)), ("2", (w - 0.05, 0.05))], texts)
    return part, (X(ca), row), [(X(ca), row), (X(cb), row)]


def make_ruler(key, horizontal):
    if horizontal:
        texts = [(100 * (x + 1), 66, 40, str(x + 1)) for x in range(COLS)]
        return GridPart(key, "strip numbers", "#ffffff", 0.1 * (COLS + 1), 0.1, [], texts, box=False)
    texts = [(50, 100 * (y + 1) + 16, 45, string.ascii_uppercase[y]) for y in range(ROWS)]
    return GridPart(key, "hole letters", "#ffffff", 0.1, 0.1 * (ROWS + 1), [], texts, box=False)


def layout():
    """Return parts [(key, part, origin hole, [(hole, net)])] and Black Pill pins [(hole, cid, name, net)]."""
    parts = []
    for key, _, _, row, col, pins, _ in HEADERS:
        part, origin, holes = make_header(key, row, col, pins)
        parts.append((key, part, origin, list(zip(holes, [n for _, n, _ in pins]))))
    for key, title, row, ca, cb, net in RESISTORS:
        part, origin, holes = make_resistor(key, title, row, ca, cb)
        parts.append((key, part, origin, list(zip(holes, [net, "GND"]))))
    bp = []
    for k, name in enumerate(TOP_ROW):
        bp.append(((X(k), T), "connector%d" % (43 - k), name, bp_net(name)))
    for k, name in enumerate(BOT_ROW):
        bp.append(((X(k), B), "connector%d" % (4 + k), name, bp_net(name)))
    return parts, bp


def check_bp_part(fzp, svg):
    """The bundled part must have the WeAct pin order at 0.1 in pitch, rows 0.6 in apart."""
    desc = dict(re.findall(r'<connector[^>]*id="(connector\d+)"[^>]*>\s*<description>([^<]*)</description>', fzp))
    pos = {c: (float(x), float(y)) for c, x, y in
           re.findall(r'id="(connector\d+)pin"\s+cx="([\d.]+)"\s+cy="([\d.]+)"', svg)}
    for k, name in enumerate(TOP_ROW):
        cid = "connector%d" % (43 - k)
        assert desc[cid] == name, (cid, desc[cid], name)
        assert abs(pos[cid][0] - (120 + 100 * k)) < 1 and abs(pos[cid][1] - 108) < 1, cid
    for k, name in enumerate(BOT_ROW):
        cid = "connector%d" % (4 + k)
        assert desc[cid] == name, (cid, desc[cid], name)
        assert abs(pos[cid][0] - (120 + 100 * k)) < 1 and abs(pos[cid][1] - 708) < 1, cid


def check(parts, bp):
    """Walk strips, cuts and links. Each net must join exactly its own pins."""
    cut = set(CUTS)
    legs = {}

    def leg(hole, who, net):
        x, y = hole
        assert 1 <= x < COLS - 1 and 1 <= y < ROWS - 1, ("off board or in the margin", who, hole)
        assert hole not in cut, ("leg on a cut hole", who, hole)
        assert hole not in legs, ("two legs in one hole", who, legs.get(hole))
        legs[hole] = (who, net)

    for hole, cid, name, net in bp:
        leg(hole, "BP " + name, net)
    for key, _, _, pins in parts:
        for hole, net in pins:
            leg(hole, key, net)
    for n, (net, _, row, ca, cb) in enumerate(LINKS):
        leg((X(ca), row), "link%d" % n, net)
        leg((X(cb), row), "link%d" % n, net)

    spans = [(row, X(ca), X(cb), "link%d" % n) for n, (_, _, row, ca, cb) in enumerate(LINKS)]
    spans += [(row, X(ca), X(cb), key) for key, _, row, ca, cb, _ in RESISTORS]
    for row, a, b, who in spans:
        for x in range(min(a, b) + 1, max(a, b)):
            assert (x, row) not in legs, ("leg under a link or resistor", who, legs[(x, row)])
    for row in (U(1), D(1)) + tuple(range(T + 1, B)):
        for x in range(COLS):
            assert (x, row) not in legs, ("part in the keep-out under the Black Pill", (x, row))

    def segment(hole):
        x, y = hole
        top = y
        while top > 0 and (x, top - 1) not in cut:
            top -= 1
        return ("strip", x, top)

    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            a = parent[a]
        return a

    def union(a, b):
        parent[find(a)] = find(b)

    for hole in legs:
        union(hole, segment(hole))
    for _, _, row, ca, cb in LINKS:
        union((X(ca), row), (X(cb), row))
    for bus in BP_BUSES:
        holes = [h for h, _, name, _ in bp if name == bus]
        for h in holes[1:]:
            union(holes[0], h)

    nets_in = {}
    for hole, (who, net) in legs.items():
        nets_in.setdefault(find(hole), set()).add(net)
    for root, nets in nets_in.items():
        assert len(nets) == 1, ("nets shorted", sorted(nets))
    roots = {}
    for hole, (who, net) in legs.items():
        roots.setdefault(net, set()).add(find(hole))
    for net, r in roots.items():
        assert len(r) == 1, ("net split", net, [legs[h] for h in legs if legs[h][1] == net])

    seg_nets = {}
    for hole, (who, net) in legs.items():
        seg_nets.setdefault(segment(hole), set()).add(net)
    assert all(len(v) == 1 for v in seg_nets.values()), "two nets on one strip"

    want = {"GND", "5V", "3V3", "SCL", "SDA", "IMU_INT"} | {k for k in PINS}
    for net in want:
        assert net in roots, ("net missing", net)
    for net in PINS:
        members = sorted(w for w, n in legs.values() if n == net)
        assert len(members) >= 2, ("net goes nowhere", net, members)
    return roots, legs


def crossings(segs):
    """Count pairs of straight segments that cross or overlap. Shared end points do not count."""
    def orient(a, b, c):
        v = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        return (v > 1e-9) - (v < -1e-9)

    def on(a, b, c):
        return min(a[0], b[0]) - 1e-9 <= c[0] <= max(a[0], b[0]) + 1e-9 and min(a[1], b[1]) - 1e-9 <= c[1] <= max(a[1], b[1]) + 1e-9

    found = []
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            (a, b, n1), (c, d, n2) = segs[i], segs[j]
            if {a, b} & {c, d}:
                continue
            o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
            if (o1 != o2 and o3 != o4) or (o1 == 0 and on(a, b, c)) or (o2 == 0 and on(a, b, d)) \
                    or (o3 == 0 and on(c, d, a)) or (o4 == 0 and on(c, d, b)):
                found.append((n1, n2))
    return found


def buses_prop():
    removed = ["%d.%dh" % (x, y) for y in range(ROWS) for x in range(COLS - 1)]
    for x, y in CUTS:
        removed += ["%d.%dv" % (x, y - 1), "%d.%dv" % (x, y)]
    return " ".join(removed) + " "


def hole_px(hole):
    x, y = hole
    return ((x + 1) * 0.1 * DPI, (y + 1) * 0.1 * DPI)


def hole_cid(hole):
    x, y = hole
    return "connector%d" % (y * 1000 + x)


def load_bp_files():
    """Black Pill part files for the .fzz, checked against the WeAct pin order."""
    with zipfile.ZipFile(BP_FZPZ) as z:
        bp_files = {n: z.read(n) for n in z.namelist()}
    # The part's icon view reuses its breadboard svg. Fritzing 0.9.6 then loses the breadboard one, so give the icon its own copy.
    fzp_name = "part.%s.fzp" % BP_MODULE
    bp_files[fzp_name] = re.sub(r'(<iconView>\s*<layers image=")breadboard/%s_breadboard.svg' % BP_MODULE,
                                r'\1icon/%s_icon.svg' % BP_MODULE, bp_files[fzp_name].decode(), count=1).encode()
    assert ("icon/%s_icon.svg" % BP_MODULE).encode() in bp_files[fzp_name]
    bp_files["svg.icon.%s_icon.svg" % BP_MODULE] = bp_files["svg.breadboard.%s_breadboard.svg" % BP_MODULE]
    check_bp_part(bp_files["part.%s.fzp" % BP_MODULE].decode(),
                  bp_files["svg.breadboard.%s_breadboard.svg" % BP_MODULE].decode())
    return bp_files


def build():
    bp_files = load_bp_files()
    parts, bp = layout()
    roots, legs = check(parts, bp)

    sb_conns = {}
    insts = []
    files = dict(bp_files)

    def part_inst(idx, module, path, title, origin_px, conns, z=2.5):
        bb = connects_xml(conns, "breadboard")
        g = '<geometry z="%.2f" x="%.3f" y="%.3f"/>' % (z, origin_px[0], origin_px[1])
        return ('<instance moduleIdRef="%s" modelIndex="%d" path="%s"><title>%s</title><views>'
                '<breadboardView layer="breadboard">%s<connectors>%s</connectors></breadboardView>'
                '<schematicView layer="schematic">%s</schematicView><pcbView layer="copper0">%s</pcbView>'
                '</views></instance>' % (module, idx, escape(path), escape(title), g, bb, g, g))

    bp_conns = {}
    for hole, cid, _, _ in bp:
        bp_conns[cid] = [(hole_cid(hole), SB_IDX, "breadboardbreadboard")]
        sb_conns.setdefault(hole_cid(hole), []).append((cid, BP_IDX, "breadboard"))
    x0, y0 = hole_px((X(0), T))
    insts.append(part_inst(BP_IDX, BP_MODULE, BP_MODULE + ".fzp", "WeAct Black Pill F411CE",
                           (x0 - 0.120 * DPI, y0 - 0.108 * DPI), bp_conns))

    hdr_wire = {}
    for n, (key, title, fill, row, col, pins, tier) in enumerate(HEADERS):
        for i in range(len(pins)):
            hdr_wire[(key, i)] = ("connector0", 2000 + 10 * n + i, "breadboardWire")
    for n, (key, part, origin, pins) in enumerate(parts):
        idx = 10 + n
        conns = {"connector%d" % i: [hdr_wire[(key, i)]] for i in range(len(pins)) if (key, i) in hdr_wire}
        for i, (hole, _) in enumerate(pins):
            conns.setdefault("connector%d" % i, []).append((hole_cid(hole), SB_IDX, "breadboardbreadboard"))
            sb_conns.setdefault(hole_cid(hole), []).append(("connector%d" % i, idx, "breadboard"))
        ox, oy = hole_px(origin)
        insts.append(part_inst(idx, part.module_id, part.module_id + ".fzp", part.title,
                               (ox - 0.05 * DPI, oy - 0.05 * DPI), conns))
        files.update(part.files())

    # Devices sit straight above (or below) their header. Off-board wires run straight from pin to pin.
    hdr_idx = {key: 10 + n for n, (key, _, _, _) in enumerate(parts)}
    segs = [((X(ca), row), (X(cb), row), "link %s %s" % (net, strip_name(X(ca), row)))
            for net, _, row, ca, cb in LINKS]
    offboard = []
    for n, (key, title, fill, row, col, pins, tier) in enumerate(HEADERS):
        idx = 100 + n
        dev = make_device(key, title, fill, pins, below=(tier == 0))
        dev_top = ROWS + 2.5 if tier == 0 else -2.5 - 8.0 * (tier - 1) - 6.0
        hx, hy = hole_px((X(col), row))
        dpx = (hx - 0.05 * DPI, (dev_top + 1) * 0.1 * DPI)
        conns = {}
        for i, (pin, net, color) in enumerate(pins):
            sx, sy = hole_px((X(col + i), row))
            ex, ey = dpx[0] + (0.05 + 0.1 * i) * DPI, dpx[1] + dev.pins[i][2][1] * DPI
            widx = 2000 + 10 * n + i
            offboard.append((widx, sx, sy, ex, ey, color, (key, i), (idx, i), "%s %s" % (title.replace("\n", " "), pin)))
            conns["connector%d" % i] = [("connector1", widx, "breadboardWire")]
            segs.append(((X(col + i), row), (X(col + i), ey / (0.1 * DPI) - 1), "wire %s %s" % (title.replace("\n", " "), pin)))
        insts.append(part_inst(idx, dev.module_id, dev.module_id + ".fzp", dev.title, dpx, conns))
        files.update(dev.files())
    bad = crossings(segs)
    assert not bad, ("crossing wires", bad)

    for n, (key, horizontal, pos) in enumerate([("ruler_strips", True, (0.0, (ROWS + 1) * 0.1 + 0.02)),
                                                ("ruler_holes", False, (-0.14, 0.0))]):
        part = make_ruler(key, horizontal)
        insts.append(part_inst(50 + n, part.module_id, part.module_id + ".fzp", part.title,
                               (pos[0] * DPI, pos[1] * DPI), {}))
        files.update(part.files())

    wires = []
    for n, (net, color, row, ca, cb) in enumerate(LINKS):
        widx = 1000 + n
        a, b = (X(ca), row), (X(cb), row)
        (xa, ya), (xb, yb) = hole_px(a), hole_px(b)
        sb_conns.setdefault(hole_cid(a), []).append(("connector0", widx, "breadboardWire"))
        sb_conns.setdefault(hole_cid(b), []).append(("connector1", widx, "breadboardWire"))
        wc = {"connector0": [(hole_cid(a), SB_IDX, "breadboardbreadboard")],
              "connector1": [(hole_cid(b), SB_IDX, "breadboardbreadboard")]}
        wires.append(
            '<instance moduleIdRef="WireModuleID" modelIndex="%d" path=":/resources/parts/core/wire.fzp">'
            '<title>Link %s</title><views><breadboardView layer="breadboardWire">'
            '<geometry z="3.5" x="%.3f" y="%.3f" x1="0" y1="0" x2="%.3f" y2="%.3f" wireFlags="64"/>'
            '<wireExtras mils="22.2222" color="%s" opacity="1" banded="0"/>'
            '<connectors>%s</connectors></breadboardView></views></instance>'
            % (widx, escape(net), xa, ya, xb - xa, yb - ya, COLORS[color], connects_xml(wc, "breadboardWire")))

    for widx, sx, sy, ex, ey, color, (key, i), (didx, di), label in offboard:
        wc = {"connector0": [("connector%d" % i, hdr_idx[key], "breadboard")],
              "connector1": [("connector%d" % di, didx, "breadboard")]}
        wires.append(
            '<instance moduleIdRef="WireModuleID" modelIndex="%d" path=":/resources/parts/core/wire.fzp">'
            '<title>%s</title><views><breadboardView layer="breadboardWire">'
            '<geometry z="3.6" x="%.3f" y="%.3f" x1="0" y1="0" x2="%.3f" y2="%.3f" wireFlags="64"/>'
            '<wireExtras mils="22.2222" color="%s" opacity="1" banded="0"/>'
            '<connectors>%s</connectors></breadboardView></views></instance>'
            % (widx, escape(label), sx, sy, ex - sx, ey - sy, COLORS[color], connects_xml(wc, "breadboardWire")))

    sb = ('<instance moduleIdRef="%s" modelIndex="%d" path="%s.fzp">'
          '<property name="size" value="%d.%d"/><property name="buses" value="%s"/>'
          '<property name="layout" value="vertical strips"/><title>Stripboard1</title><views>'
          '<breadboardView layer="breadboardbreadboard"><geometry z="1.5" x="0" y="0"/>'
          '<connectors>%s</connectors></breadboardView></views></instance>'
          % (STRIPBOARD_ID, SB_IDX, STRIPBOARD_ID, COLS, ROWS, buses_prop(),
             connects_xml(sb_conns, "breadboardbreadboard")))

    fz = ('<?xml version="1.0" encoding="UTF-8"?>\n<module fritzingVersion="0.9.6">'
          '<views><view name="breadboardView" backgroundColor="#ffffff" gridSize="0.1in" showGrid="0" alignToGrid="1" viewFromBelow="0"/>'
          '<view name="schematicView" backgroundColor="#ffffff" gridSize="0.1in" showGrid="1" alignToGrid="1" viewFromBelow="0"/>'
          '<view name="pcbView" backgroundColor="#333333" gridSize="0.05in" showGrid="1" alignToGrid="1" viewFromBelow="0"/></views>'
          '<instances>%s%s%s</instances></module>\n' % (sb, "".join(insts), "".join(wires)))
    files["stripboard.fz"] = fz
    with zipfile.ZipFile(os.path.join(HERE, "stripboard.fzz"), "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)
    return roots, legs, len(segs)


def report(legs):
    nets = {}
    for hole, (who, net) in sorted(legs.items()):
        nets.setdefault(net, []).append("%s@%s" % (who, strip_name(*hole)))
    for net in sorted(nets):
        if not net.startswith("NC_"):
            print("%-8s %s" % (net, ", ".join(nets[net])))
    print("cuts: %d, links: %d, board: %d strips x %d holes" % (len(CUTS), len(LINKS), COLS, ROWS))


if __name__ == "__main__":
    _, legs, nseg = build()
    print("net check passed, 0 crossings among %d wire and link segments" % nseg)
    report(legs)
