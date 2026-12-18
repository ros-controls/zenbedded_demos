#!/usr/bin/env python3
"""Generate breadboard.fzz (Fritzing 0.9.6 sketch): the Black Pill diff drive on a full-size breadboard.

Signals come from PINS in wiring_common.py. The Black Pill part is weact-studio-black-pill.fzpz.
Run the commands below. Export from a scratch folder so other sketches are not exported too.

  python3 gen_breadboard.py
  tmp=$(mktemp -d) && cp breadboard.fzz "$tmp"
  QT_QPA_PLATFORM=offscreen ~/.local/lib/fritzing/app/Fritzing -svg "$tmp"
  cp "$tmp/breadboard_breadboard.svg" breadboard.svg
  inkscape breadboard.svg --export-type=png --export-dpi=250 --export-background=white

Board: core RSR 03MB102, 830 points. Columns 1-63, rows A-E and F-J, rails W, X (bottom) and Y, Z (top).
All coordinates below are in 0.1 in units. y = 0 is the top edge of the breadboard.
"""
import os
import zipfile
from xml.sax.saxutils import escape

from gen_stripboard import (BOT_ROW, BP_BUSES, BP_MODULE, DPI, TOP_ROW, GridPart, bp_net, crossings,
                            load_bp_files)
from wiring_common import COLORS, PINS, connects_xml

HERE = os.path.dirname(os.path.abspath(__file__))
BB_ID = "Breadboard-RSR03MB102-ModuleID"
BB_IDX, BP_IDX = 1, 2
COLS = 63
ROW_Y = {"Z": 1, "Y": 2, "J": 5, "I": 6, "H": 7, "G": 8, "F": 9,
         "E": 12, "D": 13, "C": 14, "B": 15, "A": 16, "X": 19, "W": 20}
UPPER, LOWER, RAILS = "FGHIJ", "ABCDE", "WXYZ"
C0 = 10
TOP, BOT = "G", "C"
# Black Pill outline from its svg: 2.162 x 0.820 in, first pin 0.120 in from the left and 0.108 in from the top.
BP_BOX = (-1.2, ROW_Y[TOP] - 1.08, -1.2 + 21.62, ROW_Y[TOP] - 1.08 + 8.2)


def col(k):
    """Breadboard column of Black Pill pin column k (k = 0 is 3V3/VB, k = 19 is B12/5V)."""
    return C0 + k


def hx(k):
    return col(k) + 0.51667


def rail_ok(c):
    return 3 <= c <= 61 and c % 6 != 2


def hole(row, k):
    return ("bb", row, col(k))


def dev(key, pin):
    return ("dev", key, pin)


# Off-board devices: (key, title, fill, top edge y, height, side, [(pin, x)]). Pins sit on the edge facing the board.
# ToF and encoders sit in the lower tier, the IMU above them, so its INT wire passes over the encoders.
DEVICES = [
    ("tof", "VL53L0X", "#d9c6f2", -11, 6, "above", [("VIN", hx(0)), ("GND", hx(2)), ("SDA", hx(3)), ("SCL", hx(4))]),
    ("enc_l", "Left\nencoder", "#ffe9a8", -11, 6, "above",
     [("B", hx(5)), ("A", hx(6)), ("GND", hx(7)), ("VCC", hx(8))]),
    ("enc_r", "Right\nencoder", "#ffe9a8", -11, 6, "above",
     [("B", hx(9)), ("A", hx(10)), ("GND", hx(11)), ("VCC", hx(12))]),
    ("imu", "GY-87 IMU", "#ffffff", -21, 6, "above",
     [("GND", hx(-4)), ("VCC", hx(-2.5)), ("SDA", hx(-1)), ("SCL", hx(4.5)), ("INT", hx(6))]),
    ("psu", "12 V supply\nGND", "#f2d16b", 26, 6, "below", [("GND", hx(11))]),
    ("md_r", "Right MD10C", "#f4a6a6", 26, 6, "below", [("PWM", hx(22)), ("GND", hx(24)), ("DIR", hx(28))]),
    ("md_l", "Left MD10C", "#f4a6a6", 35, 6, "below", [("DIR", hx(13)), ("GND", hx(17)), ("PWM", hx(30))]),
]
DEV_LEFT = {"psu": hx(6)}

# Wires: (title, net, colour, [start, bend points..., end]). Ends are holes or device pins, bends are (x, y).
# P (k28) and Q (k30) are free columns. R_DIR enters P at J and leaves at F, under the L_PWM wire on row I.
# R1 (k22) and G1 (k26) are free columns for the right PWM pull-down.
WIRES = [
    ("GND to top rail", "GND", "black", [hole("J", 1), hole("Z", 1)]),
    ("5V to top rail", "5V", "blue", [hole("J", 2), hole("Y", 2)]),
    ("GND top to bottom rail", "GND", "black", [hole("Z", 32), hole("X", 32)]),
    ("VL53L0X VIN", "3V3", "red", [hole("J", 0), dev("tof", "VIN")]),
    ("VL53L0X GND", "GND", "black", [hole("Z", 2), dev("tof", "GND")]),
    ("VL53L0X SDA", "SDA", "grey", [hole("J", 3), dev("tof", "SDA")]),
    ("VL53L0X SCL", "SCL", "brown", [hole("J", 4), dev("tof", "SCL")]),
    ("IMU GND", "GND", "black", [hole("Z", -4), dev("imu", "GND")]),
    ("IMU VCC", "3V3", "red", [hole("I", 0), (hx(-2.5), ROW_Y["I"]), dev("imu", "VCC")]),
    ("IMU SDA", "SDA", "grey", [hole("I", 3), (hx(1.5), ROW_Y["I"]), (hx(1.5), -2), (hx(-1), -2), dev("imu", "SDA")]),
    ("IMU SCL", "SCL", "brown", [hole("I", 4), (hx(4.5), ROW_Y["I"]), dev("imu", "SCL")]),
    ("IMU INT", "IMU_INT", "pink", [hole("J", 18), (hx(18), -13), (hx(6), -13), dev("imu", "INT")]),
    ("Left encoder B", "L_ENC_B", "white", [hole("J", 5), dev("enc_l", "B")]),
    ("Left encoder A", "L_ENC_A", "yellow", [hole("J", 6), dev("enc_l", "A")]),
    ("Left encoder GND", "GND", "green", [hole("Z", 7), dev("enc_l", "GND")]),
    ("Left encoder VCC", "5V", "blue", [hole("Y", 8), dev("enc_l", "VCC")]),
    ("Right encoder B", "R_ENC_B", "white", [hole("J", 9), dev("enc_r", "B")]),
    ("Right encoder A", "R_ENC_A", "yellow", [hole("J", 10), dev("enc_r", "A")]),
    ("Right encoder GND", "GND", "green", [hole("Z", 11), dev("enc_r", "GND")]),
    ("Right encoder VCC", "5V", "blue", [hole("Y", 12), dev("enc_r", "VCC")]),
    ("L_PWM to Q", "L_PWM", "orange", [hole("I", 15), hole("I", 30)]),
    ("L_PWM across the gap", "L_PWM", "orange", [hole("F", 30), hole("E", 30)]),
    ("R_DIR to P", "R_DIR", "purple", [hole("J", 19), hole("J", 28)]),
    ("R_DIR across the gap", "R_DIR", "purple", [hole("F", 28), hole("E", 28)]),
    ("R_PWM to R1", "R_PWM", "orange", [hole("A", 14), (hx(21.5), ROW_Y["A"]), (hx(21.5), ROW_Y["C"]), hole("C", 22)]),
    ("GND to G1", "GND", "black", [hole("A", 26), hole("X", 26)]),
    ("Left MD10C DIR", "L_DIR", "purple", [hole("A", 13), dev("md_l", "DIR")]),
    ("Left MD10C GND", "GND", "black", [hole("X", 17), dev("md_l", "GND")]),
    ("Left MD10C PWM", "L_PWM", "orange", [hole("A", 30), dev("md_l", "PWM")]),
    ("Right MD10C PWM", "R_PWM", "orange", [hole("A", 22), dev("md_r", "PWM")]),
    ("Right MD10C GND", "GND", "black", [hole("X", 24), dev("md_r", "GND")]),
    ("Right MD10C DIR", "R_DIR", "purple", [hole("A", 28), dev("md_r", "DIR")]),
    ("12 V supply GND", "GND", "black", [hole("X", 11), dev("psu", "GND")]),
]

# 10k pull-downs: (key, title, leg 1, leg 2, net 1)
RESISTORS = [
    ("r_pd_l", "10k pull-down, left PWM", hole("J", 15), hole("Z", 15), "L_PWM"),
    ("r_pd_r", "10k pull-down, right PWM", hole("E", 22), hole("E", 26), "R_PWM"),
]

RAIL_USE = {"Z": "GND", "Y": "5V", "X": "GND", "W": "not used"}
# The one crossing that cannot be avoided, see check_crossings.
EXPECTED_CROSSING = {"IMU SDA", "VL53L0X VIN"}


def name(h):
    return "%s%d" % (h[1], h[2])


def device_pins():
    out = {}
    for key, _, _, top, height, side, pins in DEVICES:
        edge = top + height if side == "above" else top
        for pin, x in pins:
            out[(key, pin)] = (x, edge)
    return out


def device_boxes():
    out = {}
    for key, _, _, top, height, _, pins in DEVICES:
        xs = [x for _, x in pins]
        out[key] = (DEV_LEFT.get(key, min(xs) - 0.2), top, max(xs) + 0.2, top + height)
    return out


def point(p, pins):
    if p[0] == "bb":
        return (p[2] + 0.51667, ROW_Y[p[1]])
    if p[0] == "dev":
        return pins[(p[1], p[2])]
    return p


def segments(pins):
    segs = []
    for title, _, _, pts in WIRES:
        xy = [point(p, pins) for p in pts]
        for a, b in zip(xy, xy[1:]):
            assert a[0] == b[0] or a[1] == b[1], ("wire not along the grid", title, a, b)
            segs.append((a, b, title))
    for key, title, a, b, _ in RESISTORS:
        segs.append((point(a, pins), point(b, pins), title))
    return segs


def bp_legs():
    out = []
    for k, pname in enumerate(TOP_ROW):
        out.append((hole(TOP, k), "connector%d" % (43 - k), pname, bp_net(pname)))
    for k, pname in enumerate(BOT_ROW):
        out.append((hole(BOT, k), "connector%d" % (4 + k), pname, bp_net(pname)))
    return out


def under_bp(h):
    x, y = point(h, {})
    x0, y0, x1, y1 = BP_BOX
    return hx(0) + x0 < x < hx(0) + x1 and y0 < y < y1


def strip_of(h):
    _, row, c = h
    if row in RAILS:
        return ("rail", row)
    return ("upper" if row in UPPER else "lower", c)


def check():
    """Assert hole use, then walk strips and rails: each net must join exactly its own pins."""
    pins = device_pins()
    legs = {}

    def leg(h, who, net):
        _, row, c = h
        assert 1 <= c <= COLS and (row not in RAILS or rail_ok(c)), ("no such hole", who, name(h))
        assert h not in legs, ("two legs in one hole", who, legs.get(h), name(h))
        legs[h] = (who, net)

    bp = bp_legs()
    for h, _, pname, net in bp:
        leg(h, "BP " + pname, net)
    for title, net, _, pts in WIRES:
        for p in (pts[0], pts[-1]):
            if p[0] == "bb":
                leg(p, title, net)
                assert not under_bp(p), ("wire end under the Black Pill", title, name(p))
    for key, title, a, b, net in RESISTORS:
        leg(a, key, net)
        leg(b, key, "GND")
        assert not under_bp(a) and not under_bp(b), key

    segs = segments(pins)
    hole_xy = {point(h, {}): h for h in legs}
    for a, b, title in segs:
        for xy, h in hole_xy.items():
            if xy in (a, b):
                continue
            if min(a[0], b[0]) <= xy[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= xy[1] <= max(a[1], b[1]):
                raise AssertionError(("wire passes over a used hole", title, name(h), legs[h]))
        x0, y0, x1, y1 = BP_BOX
        bx0, bx1 = hx(0) + x0, hx(0) + x1
        assert max(a[0], b[0]) <= bx0 or min(a[0], b[0]) >= bx1 or max(a[1], b[1]) <= y0 or min(a[1], b[1]) >= y1, \
            ("wire over the Black Pill", title)
        for key, (l, t, r, btm) in device_boxes().items():
            assert max(a[0], b[0]) <= l or min(a[0], b[0]) >= r or max(a[1], b[1]) <= t or min(a[1], b[1]) >= btm, \
                ("wire over a device box", title, key)

    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            a = parent[a]
        return a

    def union(a, b):
        parent[find(a)] = find(b)

    for h in legs:
        union(h, strip_of(h))
    for bus in BP_BUSES:
        holes = [h for h, _, pname, _ in bp if pname == bus]
        for h in holes[1:]:
            union(holes[0], h)
    members = dict(legs)
    for title, net, _, pts in WIRES:
        ends = []
        for p in (pts[0], pts[-1]):
            if p[0] == "dev":
                assert p not in members, ("two wires on one device pin", p)
                members[p] = ("%s %s" % (p[1], p[2]), net)
            ends.append(p)
        union(ends[0], ends[1])
    for key, pin in pins:
        assert dev(key, pin) in members, ("device pin without a wire", key, pin)

    nets_in = {}
    for node, (who, net) in members.items():
        nets_in.setdefault(find(node), set()).add(net)
    for root, nets in nets_in.items():
        assert len(nets) == 1, ("nets shorted", sorted(nets))
    roots = {}
    for node, (who, net) in members.items():
        roots.setdefault(net, set()).add(find(node))
    for net, r in roots.items():
        assert len(r) == 1, ("net split", net, sorted(w for w, n in members.values() if n == net))
    for net in {"GND", "5V", "3V3"} | set(PINS):
        assert net in roots, ("net missing", net)
        assert len([1 for w, n in members.values() if n == net]) >= 2, ("net goes nowhere", net)
    for rail, use in RAIL_USE.items():
        on_rail = {members[h][1] for h in members if h[0] == "bb" and h[1] == rail}
        assert on_rail <= {use}, ("rail carries the wrong net", rail, on_rail)
    return members, segs


def check_crossings(segs):
    """IMU and VL53L0X both need 3V3, SDA and SCL. Each of those columns has two free holes, I and J.
    The I wires leave along row I, so the SDA one is boxed in between 3V3 and SCL. One wire must cross."""
    bad = crossings(segs)
    assert len(bad) == 1 and set(bad[0]) == EXPECTED_CROSSING, ("crossing wires", bad)
    return bad


def box_part(key, title, fill, top, height, side, pins):
    l, t, r, b = device_boxes()[key]
    w, h = (r - l) / 10.0, height / 10.0
    edge = h if side == "above" else 0.0
    lab = 1000 * (h - 0.08) if side == "above" else 110
    lines = title.split("\n")
    mid = 1000 * h / 2 - 40 * (len(lines) - 1) + (-40 if side == "above" else 60)
    texts = [(500 * w, mid + 80 * j, 55, line) for j, line in enumerate(lines)]
    texts += [(100 * (x - l), lab, 38, p) for p, x in pins]
    part = GridPart(key + "_dev", title.replace("\n", " "), fill, w, h,
                    [(p, ((x - l) / 10.0, edge)) for p, x in pins], texts, pin=24)
    return part, (l, t)


def resistor_part(key, title, a, b):
    (xa, ya), (xb, yb) = point(a, {}), point(b, {})
    if ya == yb:
        w, h = (xb - xa) / 10.0 + 0.1, 0.1
        legs = [("1", (0.05, 0.05)), ("2", (w - 0.05, 0.05))]
        texts = [(500 * w, 70, 40, "10k")]
    else:
        w, h = 0.1, abs(yb - ya) / 10.0 + 0.1
        legs = [("1", (0.05, h - 0.05)), ("2", (0.05, 0.05))]
        texts = [(50, 500 * h + 12, 28, "10k")]
    part = GridPart(key, title, "#e6c690", w, h, legs, texts)
    return part, (min(xa, xb) - 0.5, min(ya, yb) - 0.5)


def rail_labels():
    texts = [(250, 100 * ROW_Y[r] + 22, 50, RAIL_USE[r] if RAIL_USE[r] != "not used" else "unused") for r in RAILS]
    return GridPart("rail_labels", "rail labels", "#ffffff", 0.5, 2.1, [], texts, box=False)


def px(xy):
    return (xy[0] * 0.1 * DPI, xy[1] * 0.1 * DPI)


def bb_pin(h):
    return "pin%d%s" % (h[2], h[1])


def part_inst(idx, module, path, title, origin, conns, z=2.5):
    g = '<geometry z="%.2f" x="%.3f" y="%.3f"/>' % (z, origin[0], origin[1])
    return ('<instance moduleIdRef="%s" modelIndex="%d" path="%s"><title>%s</title><views>'
            '<breadboardView layer="breadboard">%s<connectors>%s</connectors></breadboardView>'
            '<schematicView layer="schematic">%s</schematicView><pcbView layer="copper0">%s</pcbView>'
            '</views></instance>' % (module, idx, escape(path), escape(title), g, connects_xml(conns, "breadboard"), g, g))


def build():
    members, segs = check()
    cross = check_crossings(segs)
    pins = device_pins()
    files = dict(load_bp_files())
    bb_conns, insts, wires = {}, [], []
    dev_idx = {key: 100 + n for n, (key, *_rest) in enumerate(DEVICES)}
    dev_conns = {key: {} for key in dev_idx}

    def attach(p, cid, idx, layer):
        """Connect the end of wire or part (cid, idx) to hole or device pin p, both ways."""
        if p[0] == "bb":
            bb_conns.setdefault(bb_pin(p), []).append((cid, idx, layer))
            return (bb_pin(p), BB_IDX, "breadboardbreadboard")
        key, pin = p[1], p[2]
        n = [pn for pn, _ in DEVICES[[d[0] for d in DEVICES].index(key)][6]].index(pin)
        dev_conns[key].setdefault("connector%d" % n, []).append((cid, idx, layer))
        return ("connector%d" % n, dev_idx[key], "breadboard")

    bp_conns = {}
    for h, cid, _, _ in bp_legs():
        bp_conns[cid] = [attach(h, cid, BP_IDX, "breadboard")]
    x0, y0 = px(point(hole(TOP, 0), {}))
    insts.append(part_inst(BP_IDX, BP_MODULE, BP_MODULE + ".fzp", "WeAct Black Pill F411CE",
                           (x0 - 0.120 * DPI, y0 - 0.108 * DPI), bp_conns))

    for n, (key, title, a, b, _) in enumerate(RESISTORS):
        part, origin = resistor_part(key, title, a, b)
        idx = 20 + n
        conns = {"connector0": [attach(a, "connector0", idx, "breadboard")],
                 "connector1": [attach(b, "connector1", idx, "breadboard")]}
        insts.append(part_inst(idx, part.module_id, part.module_id + ".fzp", title, px(origin), conns))
        files.update(part.files())

    widx = 1000
    for title, net, color, pts in WIRES:
        xy = [point(p, pins) for p in pts]
        ids = list(range(widx, widx + len(xy) - 1))
        widx += 10 * ((len(xy) + 9) // 10)
        for i, (a, b) in enumerate(zip(xy, xy[1:])):
            wc = {}
            if i == 0:
                wc["connector0"] = [attach(pts[0], "connector0", ids[i], "breadboardWire")]
            else:
                wc["connector0"] = [("connector1", ids[i - 1], "breadboardWire")]
            if i == len(ids) - 1:
                wc["connector1"] = [attach(pts[-1], "connector1", ids[i], "breadboardWire")]
            else:
                wc["connector1"] = [("connector0", ids[i + 1], "breadboardWire")]
            (sx, sy), (ex, ey) = px(a), px(b)
            wires.append(
                '<instance moduleIdRef="WireModuleID" modelIndex="%d" path=":/resources/parts/core/wire.fzp">'
                '<title>%s</title><views><breadboardView layer="breadboardWire">'
                '<geometry z="3.5" x="%.3f" y="%.3f" x1="0" y1="0" x2="%.3f" y2="%.3f" wireFlags="64"/>'
                '<wireExtras mils="22.2222" color="%s" opacity="1" banded="0"/>'
                '<connectors>%s</connectors></breadboardView></views></instance>'
                % (ids[i], escape(title), sx, sy, ex - sx, ey - sy, COLORS[color], connects_xml(wc, "breadboardWire")))

    for key, title, fill, top, height, side, dpins in DEVICES:
        part, origin = box_part(key, title, fill, top, height, side, dpins)
        insts.append(part_inst(dev_idx[key], part.module_id, part.module_id + ".fzp", part.title, px(origin),
                               dev_conns[key]))
        files.update(part.files())

    labels = rail_labels()
    insts.append(part_inst(50, labels.module_id, labels.module_id + ".fzp", labels.title, px((-5.5, 0)), {}))
    files.update(labels.files())

    bb = ('<instance moduleIdRef="%s" modelIndex="%d" path="breadboard2.fzp"><title>Breadboard1</title><views>'
          '<breadboardView layer="breadboardbreadboard"><geometry z="1.5" x="0" y="0"/>'
          '<connectors>%s</connectors></breadboardView></views></instance>'
          % (BB_ID, BB_IDX, connects_xml(bb_conns, "breadboardbreadboard")))
    fz = ('<?xml version="1.0" encoding="UTF-8"?>\n<module fritzingVersion="0.9.6">'
          '<views><view name="breadboardView" backgroundColor="#ffffff" gridSize="0.1in" showGrid="0" alignToGrid="1" viewFromBelow="0"/>'
          '<view name="schematicView" backgroundColor="#ffffff" gridSize="0.1in" showGrid="1" alignToGrid="1" viewFromBelow="0"/>'
          '<view name="pcbView" backgroundColor="#333333" gridSize="0.05in" showGrid="1" alignToGrid="1" viewFromBelow="0"/></views>'
          '<instances>%s%s%s</instances></module>\n' % (bb, "".join(insts), "".join(wires)))
    files["breadboard.fz"] = fz
    with zipfile.ZipFile(os.path.join(HERE, "breadboard.fzz"), "w", zipfile.ZIP_DEFLATED) as z:
        for fname, data in files.items():
            z.writestr(fname, data)
    return members, segs, cross


def report(members, segs, cross):
    nets = {}
    for node, (who, net) in sorted(members.items(), key=lambda kv: str(kv[0])):
        where = name(node) if node[0] == "bb" else "off-board"
        nets.setdefault(net, []).append("%s@%s" % (who, where))
    for net in sorted(nets):
        if not net.startswith("NC_"):
            print("%-8s %s" % (net, ", ".join(nets[net])))
    (a, b), = cross
    print("crossing: %s x %s" % (a, b))
    for title, net, color, pts in WIRES:
        ends = [name(p) if p[0] == "bb" else "%s %s" % (p[1], p[2]) for p in (pts[0], pts[-1])]
        print("wire  %-24s %-8s %-7s %s -> %s, %d bends" % (title, net, color, ends[0], ends[1], len(pts) - 2))
    for key, title, a, b, net in RESISTORS:
        print("res   %-24s %s -> %s" % (title, name(a), name(b)))
    print("Black Pill: %s-%s and %s-%s" % (name(hole(TOP, 0)), name(hole(TOP, 19)), name(hole(BOT, 0)), name(hole(BOT, 19))))


if __name__ == "__main__":
    m, s, c = build()
    print("net check passed, 1 crossing among %d wire and resistor segments" % len(s))
    report(m, s, c)
