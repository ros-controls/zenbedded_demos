#!/usr/bin/env python3
"""Generate wiring.fzz (Fritzing 0.9.6 sketch) for the Black Pill diff drive.

Edit PINS to move a signal, then run the commands below. The Fritzing binary
under ~/.local is the copy the Debian /usr/bin/fritzing wrapper makes on first
start. Calling /usr/bin/fritzing.real directly does not find the parts.

  python3 gen_wiring.py
  QT_QPA_PLATFORM=offscreen ~/.local/lib/fritzing/app/Fritzing -svg "$PWD"
  inkscape wiring_breadboard.svg --export-type=png --export-dpi=200 --export-background=white
"""
import os
import zipfile
from xml.sax.saxutils import escape

HERE = os.path.dirname(os.path.abspath(__file__))
DPI = 90.0

PINS = {
    "L_PWM": "A8",
    "L_DIR": "B0",
    "L_ENC_A": "B6",
    "L_ENC_B": "B7",
    "R_PWM": "B1",
    "R_DIR": "B12",
    "R_ENC_A": "A15",
    "R_ENC_B": "B3",
    "SCL": "B8",
    "SDA": "B9",
    "IMU_INT": "B13",
}

BLUEPILL_ID = "STM32F103C8T6_blue_mini_db4c63b0e434949d3cc651e6f45c9298_3"
BLUEPILL_PATH = "/usr/share/fritzing/parts/core/STM32F103C8T6 blue mini board.fzp"
BOTTOM_ROW = ["B12", "B13", "B14", "B15", "A8", "A9", "A10", "A11", "A12", "A15",
              "B3", "B4", "B5", "B6", "B7", "B8", "B9", "5V", "G", "3.3V"]
TOP_ROW = {"B0": 32, "B1": 33, "G_TOP": 38, "3.3V_TOP": 37}

COLORS = {
    "red": "#cc1414", "black": "#404040", "blue": "#418dd9", "green": "#47cc79",
    "yellow": "#ffe24d", "white": "#e8e8e8", "orange": "#ef6100", "purple": "#ab58a2",
    "brown": "#8c3b00", "grey": "#999999", "pink": "#ff6699",
}


def bluepill_pin(name):
    """Connector id and offset in inches, measured from the core part's breadboard SVG."""
    if name in BOTTOM_ROW:
        i = BOTTOM_ROW.index(name)
        return "connector%d" % i, ((12.89 + 9.6 * i) / 96.0, 71.94 / 96.0)
    cid = TOP_ROW[name]
    k = 39 - cid
    return "connector%d" % cid, ((12.88 + 9.6 * k) / 96.0, 14.32 / 96.0)


class Custom:
    """Labelled box with pins on its edges, bundled into the .fzz as a custom part."""

    def __init__(self, key, title, label, fill, w, h, pins):
        self.key, self.title, self.label, self.fill, self.w, self.h = key, title, label, fill, w, h
        self.module_id = "zbd_wiring_" + key
        self.pins = []
        for edge in ("top", "bottom", "left", "right"):
            names = [p for p, e in pins if e == edge]
            for n, pname in enumerate(names):
                frac = (n + 1) / (len(names) + 1)
                if edge in ("top", "bottom"):
                    xy = (w * frac, 0.0 if edge == "top" else h)
                else:
                    xy = (0.0 if edge == "left" else w, h * frac)
                self.pins.append((pname, edge, xy))

    def pin(self, name):
        for i, (pname, _, xy) in enumerate(self.pins):
            if pname == name:
                return "connector%d" % i, xy
        raise KeyError(name)

    def svg(self, layer):
        m = 1000.0
        out = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<svg xmlns="http://www.w3.org/2000/svg" version="1.2" width="%.3fin" height="%.3fin" viewBox="0 0 %d %d">'
               % (self.w, self.h, self.w * m, self.h * m)]
        if layer == "pcb":
            out.append('<g id="silkscreen"><rect x="10" y="10" width="%d" height="%d" fill="none" stroke="#000" stroke-width="10"/></g>'
                       % (self.w * m - 20, self.h * m - 20))
            for lid in ("copper0", "copper1"):
                out.append('<g id="%s">' % lid)
                for i, (_, _, (x, y)) in enumerate(self.pins):
                    out.append('<circle id="connector%dpad" cx="%d" cy="%d" r="30" fill="none" stroke="#F7BD13" stroke-width="20"/>'
                               % (i, min(max(x * m, 40), self.w * m - 40), min(max(y * m, 40), self.h * m - 40)))
                out.append('</g>')
            out.append('</svg>')
            return "\n".join(out)
        out.append('<g id="%s">' % layer)
        out.append('<rect x="30" y="30" width="%d" height="%d" rx="40" fill="%s" stroke="#222" stroke-width="12"/>'
                   % (self.w * m - 60, self.h * m - 60, self.fill))
        lines = self.label.split("\n")
        for n, line in enumerate(lines):
            out.append('<text x="%d" y="%d" font-family="Droid Sans" font-size="85" text-anchor="middle" fill="#111">%s</text>'
                       % (self.w * m / 2, self.h * m / 2 - 50 * (len(lines) - 1) + 100 * n + 30, escape(line)))
        for i, (pname, edge, (x, y)) in enumerate(self.pins):
            x, y = x * m, y * m
            out.append('<rect id="connector%dpin" x="%d" y="%d" width="60" height="60" fill="#c0c0c0" stroke="#333" stroke-width="8"/>'
                       % (i, x - 30, y - 30))
            tx, ty, anchor = x, y, "middle"
            if edge == "top":
                ty = y + 120
            elif edge == "bottom":
                ty = y - 60
            elif edge == "left":
                tx, ty, anchor = x + 60, y + 25, "start"
            else:
                tx, ty, anchor = x - 60, y + 25, "end"
            out.append('<text x="%d" y="%d" font-family="Droid Sans" font-size="65" text-anchor="%s" fill="#000">%s</text>'
                       % (tx, ty, anchor, escape(pname)))
        out.append('</g></svg>')
        return "\n".join(out)

    def fzp(self):
        img = lambda v: "%s/%s_%s.svg" % (v, self.module_id, v)
        conns = []
        for i, (pname, _, _) in enumerate(self.pins):
            conns.append(
                '<connector id="connector%d" name="%s" type="male"><description>%s</description><views>'
                '<breadboardView><p layer="breadboard" svgId="connector%dpin"/></breadboardView>'
                '<schematicView><p layer="schematic" svgId="connector%dpin"/></schematicView>'
                '<pcbView><p layer="copper0" svgId="connector%dpad"/><p layer="copper1" svgId="connector%dpad"/></pcbView>'
                '</views></connector>' % (i, escape(pname), escape(pname), i, i, i, i))
        return ('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<module fritzingVersion="0.9.6" moduleId="%s"><version>1</version>'
                '<title>%s</title><label>U</label><author>zenbedded_demos</author>'
                '<description>Wiring stand-in. Not a real Fritzing library part.</description>'
                '<properties><property name="family">zenbedded wiring stand-in</property>'
                '<property name="variant">%s</property></properties>'
                '<views>'
                '<iconView><layers image="%s"><layer layerId="icon"/></layers></iconView>'
                '<breadboardView><layers image="%s"><layer layerId="breadboard"/></layers></breadboardView>'
                '<schematicView><layers image="%s"><layer layerId="schematic"/></layers></schematicView>'
                '<pcbView><layers image="%s"><layer layerId="copper0"/><layer layerId="silkscreen"/><layer layerId="copper1"/></layers></pcbView>'
                '</views><connectors>%s</connectors></module>\n'
                % (self.module_id, escape(self.title), self.key, img("icon"), img("breadboard"),
                   img("schematic"), img("pcb"), "".join(conns)))

    def files(self):
        f = {"part.%s.fzp" % self.module_id: self.fzp()}
        for v in ("icon", "breadboard", "schematic", "pcb"):
            f["svg.%s.%s_%s.svg" % (v, self.module_id, v)] = self.svg(v)
        return f


def motor(key, side):
    return Custom(key, "Pololu #4755 gearmotor, %s (stand-in)" % side,
                  "Pololu #4755\n12V gearmotor %s\n6-wire cable" % side, "#d8d8d8", 2.0, 0.9,
                  [(p, "top") for p in ("M1", "M2", "GND", "VCC", "A", "B")])


def md10c(key, side, inner):
    return Custom(key, "Cytron MD10C, %s motor (stand-in)" % side,
                  "Cytron MD10C\n%s motor" % side, "#e94b4b", 1.3, 1.5,
                  [("POWER+", "top"), ("POWER-", "top"), ("MA", "bottom"), ("MB", "bottom"),
                   ("GND", inner), ("PWM", inner), ("DIR", inner)])


PARTS = {
    "md_l": (md10c("md10c_left", "LEFT", "right"), (0.6, 1.0)),
    "md_r": (md10c("md10c_right", "RIGHT", "left"), (7.6, 1.0)),
    "mot_l": (motor("motor_left", "LEFT"), (0.1, 3.9)),
    "mot_r": (motor("motor_right", "RIGHT"), (7.6, 3.9)),
    "psu": (Custom("psu12v", "12 V supply (stand-in)", "12 V motor supply\nNOT from USB", "#f2d16b", 1.6, 0.7,
                   [("+12V", "bottom"), ("GND", "bottom")]), (4.1, -0.4)),
    "tof": (Custom("vl53l0x", "VL53L0X breakout (stand-in)", "VL53L0X\nI2C 0x29", "#b48ee0", 1.9, 0.7,
                   [(p, "top") for p in ("VIN", "GND", "SCL", "SDA", "GPIO1", "XSHUT")]), (3.3, 3.9)),
    "imu": (Custom("imu_tbd", "IMU - TBD (placeholder)", "IMU - TBD\nI2C1, 3V3", "#ffffff", 1.4, 0.7,
                   [(p, "top") for p in ("VCC", "GND", "SCL", "SDA", "INT")]), (5.5, 3.9)),
    "r_l": (Custom("r10k_left", "10k pull-down, left PWM (stand-in)", "10k", "#e6c690", 0.5, 0.35,
                   [("1", "top"), ("2", "bottom")]), (3.3, 2.6)),
    "r_r": (Custom("r10k_right", "10k pull-down, right PWM (stand-in)", "10k", "#e6c690", 0.5, 0.35,
                   [("1", "bottom"), ("2", "top")]), (6.1, 0.6)),
}
BOARD_POS = (3.7, 1.4)

P = PINS
WIRES = [
    (("md_l", "PWM"), ("bp", P["L_PWM"]), "orange"),
    (("md_l", "DIR"), ("bp", P["L_DIR"]), "purple"),
    (("md_l", "GND"), ("bp", "G"), "black"),
    (("md_r", "PWM"), ("bp", P["R_PWM"]), "orange"),
    (("md_r", "DIR"), ("bp", P["R_DIR"]), "purple"),
    (("md_r", "GND"), ("bp", "G_TOP"), "black"),
    (("psu", "+12V"), ("md_l", "POWER+"), "red"),
    (("psu", "GND"), ("md_l", "POWER-"), "black"),
    (("psu", "+12V"), ("md_r", "POWER+"), "red"),
    (("psu", "GND"), ("md_r", "POWER-"), "black"),
    (("psu", "GND"), ("bp", "G_TOP"), "black"),
    (("md_l", "MA"), ("mot_l", "M1"), "red"),
    (("md_l", "MB"), ("mot_l", "M2"), "black"),
    (("md_r", "MA"), ("mot_r", "M1"), "red"),
    (("md_r", "MB"), ("mot_r", "M2"), "black"),
    (("mot_l", "GND"), ("bp", "G"), "green"),
    (("mot_l", "VCC"), ("bp", "5V"), "blue"),
    (("mot_l", "A"), ("bp", P["L_ENC_A"]), "yellow"),
    (("mot_l", "B"), ("bp", P["L_ENC_B"]), "white"),
    (("mot_r", "GND"), ("bp", "G"), "green"),
    (("mot_r", "VCC"), ("bp", "5V"), "blue"),
    (("mot_r", "A"), ("bp", P["R_ENC_A"]), "yellow"),
    (("mot_r", "B"), ("bp", P["R_ENC_B"]), "white"),
    (("tof", "VIN"), ("bp", "3.3V"), "red"),
    (("tof", "GND"), ("bp", "G"), "black"),
    (("tof", "SCL"), ("bp", P["SCL"]), "brown"),
    (("tof", "SDA"), ("bp", P["SDA"]), "grey"),
    (("imu", "VCC"), ("bp", "3.3V"), "red"),
    (("imu", "GND"), ("bp", "G"), "black"),
    (("imu", "SCL"), ("bp", P["SCL"]), "brown"),
    (("imu", "SDA"), ("bp", P["SDA"]), "grey"),
    (("imu", "INT"), ("bp", P["IMU_INT"]), "pink"),
    (("r_l", "1"), ("bp", P["L_PWM"]), "orange"),
    (("r_l", "2"), ("bp", "G"), "black"),
    (("r_r", "1"), ("bp", P["R_PWM"]), "orange"),
    (("r_r", "2"), ("bp", "G_TOP"), "black"),
]

NOTE = ("Black Pill F411CE (Blue Pill footprint used as stand-in: wire by the silkscreen labels, "
        "not by position). Power the Black Pill from the laptop over USB-C. "
        "12 V only goes to the MD10C POWER terminals. See WIRING.md.")


def endpoint(ref):
    key, pin = ref
    if key == "bp":
        cid, (dx, dy) = bluepill_pin(pin)
        x0, y0 = BOARD_POS
        return 1, cid, ((x0 + dx) * DPI, (y0 + dy) * DPI)
    part, (x0, y0) = PARTS[key]
    cid, (dx, dy) = part.pin(pin)
    return PARTS_INDEX[key], cid, ((x0 + dx) * DPI, (y0 + dy) * DPI)


PARTS_INDEX = {k: 10 + i for i, k in enumerate(PARTS)}


def connects_xml(conns, layer):
    out = []
    for cid, items in conns.items():
        out.append('<connector connectorId="%s" layer="%s"><geometry x="0" y="0"/><connects>' % (cid, layer))
        for (ocid, oidx, olayer) in items:
            out.append('<connect connectorId="%s" modelIndex="%d" layer="%s"/>' % (ocid, oidx, olayer))
        out.append('</connects></connector>')
    return "".join(out)


def build():
    part_conns = {}
    wire_xml = []
    for n, (a, b, color) in enumerate(WIRES):
        widx = 1000 + n
        ia, ca, (xa, ya) = endpoint(a)
        ib, cb, (xb, yb) = endpoint(b)
        part_conns.setdefault(ia, {}).setdefault(ca, []).append(("connector0", widx, "breadboardWire"))
        part_conns.setdefault(ib, {}).setdefault(cb, []).append(("connector1", widx, "breadboardWire"))
        wc = {"connector0": [(ca, ia, "breadboard")], "connector1": [(cb, ib, "breadboard")]}
        wire_xml.append(
            '<instance moduleIdRef="WireModuleID" modelIndex="%d" path=":/resources/parts/core/wire.fzp">'
            '<title>Wire%d</title><views><breadboardView layer="breadboardWire">'
            '<geometry z="3.5" x="%.3f" y="%.3f" x1="0" y1="0" x2="%.3f" y2="%.3f" wireFlags="64"/>'
            '<wireExtras mils="22.2222" color="%s" opacity="1" banded="0"/>'
            '<connectors>%s</connectors></breadboardView></views></instance>'
            % (widx, n + 1, xa, ya, xb - xa, yb - ya, COLORS[color], connects_xml(wc, "breadboardWire")))

    def views(idx, x, y):
        bb = connects_xml(part_conns.get(idx, {}), "breadboard")
        g = '<geometry z="2.5" x="%.3f" y="%.3f"/>' % (x * DPI, y * DPI)
        return ('<views><breadboardView layer="breadboard">%s<connectors>%s</connectors></breadboardView>'
                '<schematicView layer="schematic">%s</schematicView>'
                '<pcbView layer="copper0">%s</pcbView></views>' % (g, bb, g, g))

    inst = ['<instance moduleIdRef="%s" modelIndex="1" path="%s"><title>Black Pill F411CE (stand-in)</title>%s</instance>'
            % (BLUEPILL_ID, escape(BLUEPILL_PATH), views(1, *BOARD_POS))]
    files = {}
    for key, (part, (x, y)) in PARTS.items():
        idx = PARTS_INDEX[key]
        inst.append('<instance moduleIdRef="%s" modelIndex="%d" path="%s.fzp"><title>%s</title>%s</instance>'
                    % (part.module_id, idx, part.module_id, escape(part.title), views(idx, x, y)))
        files.update(part.files())
    inst.append('<instance moduleIdRef="NoteModuleID" modelIndex="900" path=":/resources/parts/core/note.fzp">'
                '<title>Note1</title><text>%s</text><views><breadboardView layer="breadboardNote">'
                '<geometry z="6.5" x="%.3f" y="%.3f" width="460" height="60"/></breadboardView></views></instance>'
                % (escape(NOTE), 0.1 * DPI, -1.2 * DPI))

    fz = ('<?xml version="1.0" encoding="UTF-8"?>\n<module fritzingVersion="0.9.6">'
          '<views><view name="breadboardView" backgroundColor="#ffffff" gridSize="0.1in" showGrid="1" alignToGrid="1" viewFromBelow="0"/>'
          '<view name="schematicView" backgroundColor="#ffffff" gridSize="0.1in" showGrid="1" alignToGrid="1" viewFromBelow="0"/>'
          '<view name="pcbView" backgroundColor="#333333" gridSize="0.05in" showGrid="1" alignToGrid="1" viewFromBelow="0"/></views>'
          '<instances>%s%s</instances></module>\n' % ("".join(inst), "".join(wire_xml)))
    files["wiring.fz"] = fz
    with zipfile.ZipFile(os.path.join(HERE, "wiring.fzz"), "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)


if __name__ == "__main__":
    assert len({k for k in PINS.values()}) == len(PINS), "two signals share a pin"
    build()
