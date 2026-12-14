"""Shared pieces for the wiring generators: signal map, wire colours and simple custom parts."""
from xml.sax.saxutils import escape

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

COLORS = {
    "red": "#cc1414", "black": "#404040", "blue": "#418dd9", "green": "#47cc79",
    "yellow": "#ffe24d", "white": "#e8e8e8", "orange": "#ef6100", "purple": "#ab58a2",
    "brown": "#8c3b00", "grey": "#999999", "pink": "#ff6699",
}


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


def connects_xml(conns, layer):
    out = []
    for cid, items in conns.items():
        out.append('<connector connectorId="%s" layer="%s"><geometry x="0" y="0"/><connects>' % (cid, layer))
        for (ocid, oidx, olayer) in items:
            out.append('<connect connectorId="%s" modelIndex="%d" layer="%s"/>' % (ocid, oidx, olayer))
        out.append('</connects></connector>')
    return "".join(out)
