"""Generate the carrier board schematic and its project symbol library.

Each block (power, S3 Pico with its pull-downs, ribbons, strobe limiter) is drawn with
real wires; only the signals between blocks use net labels. Junction dots are added
where three or more connections meet. Run with any Python 3:  python gen_sch.py
"""
import copy
import os
import uuid

import design
from sexpr import QStr, dump, find, find_all, parse, q

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
KICAD_SYM = f"{design.KICAD_SHARE}/symbols"
PROJECT = "flipdot_carrier"
SCH_VERSION = "20250114"

_ns = uuid.UUID("5d0c8a52-61b6-4a33-9a39-9f3b0e0b2f10")


def uid(*key):
    """Stable UUIDs, so regenerating does not churn the files."""
    return QStr(str(uuid.uuid5(_ns, "/".join(str(k) for k in key))))


ROOT = uid("root")
_libs = {}


def lib(name):
    if name not in _libs:
        with open(f"{KICAD_SYM}/{name}.kicad_sym", encoding="utf8") as f:
            tree = parse(f.read())
        _libs[name] = {s[1]: s for s in find_all(tree, "symbol")}
    return _libs[name]


def flatten(libname, name):
    syms = lib(libname)
    node = copy.deepcopy(syms[name])
    ext = find(node, "extends")
    if not ext:
        return node
    parent = flatten(libname, ext[1])
    props = find_all(node, "property")
    out = [x for x in parent if not (isinstance(x, list) and x[0] == "property")]
    out[1] = QStr(name)
    for x in out:
        if isinstance(x, list) and x[0] == "symbol":
            x[1] = QStr(x[1].replace(parent[1], name, 1))
    # properties go right after the flags, before the drawing units
    idx = next(i for i, x in enumerate(out) if isinstance(x, list) and x[0] == "symbol")
    return out[:idx] + props + out[idx:]


def font(hide=False, justify=None):
    e = ["effects", ["font", ["size", 1.27, 1.27]]]
    if justify:
        e.append(["justify"] + justify)
    if hide:
        e.append(["hide", "yes"])
    return e


def prop(name, value, x, y, hide=False, n=0):
    return ["property", q(name), q(value), ["at", x, y, 0], font(hide)]


def pico_symbol():
    pins = []
    for n in range(1, 41):
        name = design.PICO_PIN_NAMES.get(n, "~")
        if n <= 20:
            at = ["at", -17.78, round(24.13 - (n - 1) * 2.54, 2), 0]
        else:
            at = ["at", 17.78, round(24.13 - (40 - n) * 2.54, 2), 180]
        pins.append(["pin", "passive", "line", at, ["length", 5.08],
                     ["name", q(name), font()], ["number", q(str(n)), font()]])
    return ["symbol", q("ESP32-S3-Pico"),
            ["pin_names", ["offset", 1.016]],
            ["exclude_from_sim", "no"], ["in_bom", "yes"], ["on_board", "yes"],
            ["property", q("Reference"), q("U"), ["at", 0, 29.21, 0], font()],
            ["property", q("Value"), q("ESP32-S3-Pico"), ["at", 0, -29.21, 0], font()],
            ["property", q("Footprint"), q("Module:RaspberryPi_Pico_Common_THT"),
             ["at", 0, -31.75, 0], font(True)],
            ["property", q("Datasheet"), q("https://www.waveshare.com/wiki/ESP32-S3-Pico"),
             ["at", 0, -34.29, 0], font(True)],
            ["property", q("Description"),
             q("Waveshare ESP32-S3-Pico, Raspberry Pi Pico header numbering, top view, USB at the top"),
             ["at", 0, -36.83, 0], font(True)],
            ["symbol", q("ESP32-S3-Pico_0_1"),
             ["rectangle", ["start", -12.7, 26.67], ["end", 12.7, -26.67],
              ["stroke", ["width", 0.254], ["type", "default"]], ["fill", ["type", "background"]]],
             ["text", q("USB"), ["at", 0, 24.13, 0], font()]],
            ["symbol", q("ESP32-S3-Pico_1_1")] + pins]


def plus20_symbol():
    node = flatten("power", "+24V")
    node[1] = QStr("+20V")
    for p in find_all(node, "property"):
        if p[1] == "Value":
            p[2] = QStr("+20V")
        if p[1] == "Description":
            p[2] = QStr('Power symbol creates a global label with name "+20V"')
    for x in node:
        if isinstance(x, list) and x[0] == "symbol":
            x[1] = QStr(x[1].replace("+24V", "+20V", 1))
            for p in find_all(x, "pin"):
                nm = find(p, "name")
                if nm and nm[1] == "+24V":
                    nm[1] = QStr("+20V")
    return node


PROJECT_SYMBOLS = {"ESP32-S3-Pico": pico_symbol(), "+20V": plus20_symbol()}


def get_symbol(lib_id):
    libname, name = lib_id.split(":")
    if libname == "flipdot":
        return copy.deepcopy(PROJECT_SYMBOLS[name])
    return flatten(libname, name)




def pins_of(sym, unit=1):
    """(number, x, y, angle) of the pins of one unit, in library coordinates (y up)."""
    out = []
    for sub in find_all(sym, "symbol"):
        u, style = sub[1].rsplit("_", 2)[-2:]
        if u not in ("0", str(unit)) or style not in ("0", "1"):
            continue
        for p in find_all(sub, "pin"):
            at = find(p, "at")
            out.append((str(find(p, "number")[1]), float(at[1]), float(at[2]), int(float(at[3]))))
    return out


COS = {0: 1, 90: 0, 180: -1, 270: 0}
SIN = {0: 0, 90: 1, 180: 0, 270: -1}
# outward direction (sheet, y down) of a pin whose library angle points into the body
PIN_OUT = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}
LABEL_ANG = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}


def r2(v):
    return round(v + 0.0, 2)


def xform(px, py, x, y, rot, mirror):
    if mirror == "y":
        px = -px
    rx = px * COS[rot] - py * SIN[rot]
    ry = px * SIN[rot] + py * COS[rot]
    return r2(x + rx), r2(y - ry)


class Part:
    def __init__(self, ref, pins):
        self.ref = ref
        self.pins = pins  # number -> (x, y, outward dx, dy)

    def p(self, num):
        x, y, _, _ = self.pins[str(num)]
        return (x, y)

    def out(self, num):
        return self.pins[str(num)][2:]


class Sheet:
    def __init__(self):
        self.lib_symbols = {}
        self.items = []
        self.pwr_n = 0
        self.segs = []      # wire segments ((x1, y1), (x2, y2))
        self.conn = []      # pin connection points (symbols, power symbols, test points)
        self.anchors = []   # label anchors

    def use(self, lib_id):
        if lib_id not in self.lib_symbols:
            sym = get_symbol(lib_id)
            sym[1] = QStr(lib_id)
            self.lib_symbols[lib_id] = sym
        return self.lib_symbols[lib_id]

    def place(self, lib_id, ref, value, x, y, rot=0, mirror=None, unit=1, footprint=None,
              extra=None, texts=None):
        """texts: {"Reference" | "Value": (x, y, justify) in sheet coordinates}, else the
        library offset, turned with the symbol."""
        sym = self.use(lib_id)
        node = ["symbol", ["lib_id", q(lib_id)], ["at", x, y, rot]]
        if mirror:
            node.append(["mirror", mirror])
        node += [["unit", unit], ["exclude_from_sim", "no"],
                 ["in_bom", find(sym, "in_bom")[1] if find(sym, "in_bom") else "yes"],
                 ["on_board", "yes"], ["dnp", "no"], ["uuid", uid("sym", ref) if unit == 1 else uid("sym", ref, unit)]]
        for p in find_all(sym, "property"):
            name = str(p[1])
            at = find(p, "at")
            val = {"Reference": ref, "Value": value}.get(name, p[2])
            if name == "Footprint" and footprint:
                val = footprint
            eff = copy.deepcopy(find(p, "effects"))
            # KiCad 10 keeps "hidden" on the field itself, not in its effects
            hidden = (find(p, "hide") or [None, "no"])[1] == "yes" or bool(find(eff, "hide"))
            ang = float(at[3]) if len(at) > 3 else 0
            if texts and name in texts:
                tx, ty, just = texts[name]
                # KiCad shows a field at its own angle plus the symbol's, turned to read
                # left to right, and then (as for a mirrored symbol) flips its justification
                ang = 90 if rot in (90, 270) else 0
                if just and (((ang + rot) % 360 == 180) != (mirror is not None)):
                    just = {"left": "right", "right": "left"}[just]
                eff = [e for e in eff if not (isinstance(e, list) and e[0] == "justify")]
                if just:
                    eff.append(["justify", just])
            else:
                tx, ty = xform(float(at[1]), float(at[2]), x, y, rot, mirror)
                if rot:
                    ang = 90 if rot in (90, 270) else 0
            pr = ["property", q(name), q(val), ["at", tx, ty, ang]]
            if hidden:
                pr.append(["hide", "yes"])
            node.append(pr + [eff])
        for k, v in (extra or {}).items():
            node.append(["property", q(k), q(v), ["at", x, y, 0], ["hide", "yes"], font(True)])
        pins = {}
        for num, px, py, ang in pins_of(sym, unit):
            sx, sy = xform(px, py, x, y, rot, mirror)
            a = ((180 - ang) % 360 if mirror == "y" else ang)
            a = (a + rot) % 360
            pins[num] = (sx, sy) + PIN_OUT[a]
            node.append(["pin", q(num), ["uuid", uid("pin", ref, num)]])
            self.conn.append((sx, sy))
        node.append(["instances", ["project", q(PROJECT),
                                   ["path", q("/" + ROOT), ["reference", q(ref)], ["unit", unit]]]])
        self.items.append(node)
        return Part(ref, pins)

    # --- drawing -----------------------------------------------------------------
    def path(self, *pts):
        pts = [(r2(x), r2(y)) for x, y in pts]
        for a, b in zip(pts, pts[1:]):
            if a != b:
                self.segs.append((a, b))

    def label(self, net, x, y, ang):
        just = {0: ["left", "bottom"], 90: ["left", "bottom"],
                180: ["right", "bottom"], 270: ["right", "bottom"]}[ang]
        self.anchors.append((r2(x), r2(y)))
        self.items.append(["label", q(net), ["at", r2(x), r2(y), ang],
                           ["effects", ["font", ["size", 1.27, 1.27]], ["justify"] + just],
                           ["uuid", uid("label", net, x, y)]])

    def power(self, net, x, y, d=None):
        """A power symbol at (x, y), its body pointing d (sheet direction)."""
        self.pwr_n += 1
        lib_id = "flipdot:+20V" if net == "+20V" else f"power:{net}"
        down = net == "GND"
        d = d or ((0, 1) if down else (0, -1))
        rot = ({(0, 1): 0, (1, 0): 90, (0, -1): 180, (-1, 0): 270} if down else
               {(0, -1): 0, (-1, 0): 90, (0, 1): 180, (1, 0): 270})[tuple(d)]
        t = None
        if d[1] == 0:  # on its side: the name beyond the symbol, not across it
            t = {"Value": (r2(x + d[0] * 4.32), y, "left" if d[0] > 0 else "right")}
        self.place(lib_id, f"#PWR{self.pwr_n:02d}", net, x, y, rot=rot, texts=t)

    def flag(self, x, y):
        self.pwr_n += 1
        self.place("power:PWR_FLAG", f"#FLG{self.pwr_n:02d}", "PWR_FLAG", x, y)

    def no_connect(self, x, y):
        self.items.append(["no_connect", ["at", x, y], ["uuid", uid("nc", x, y)]])

    def text(self, s, x, y, size=1.27):
        self.items.append(["text", q(s), ["exclude_from_sim", "no"], ["at", x, y, 0],
                           ["effects", ["font", ["size", size, size]], ["justify", "left", "bottom"]],
                           ["uuid", uid("text", s)]])

    def stub(self, part, num, net, length=2.54):
        """A short wire out of a pin, ending in a label or a power symbol."""
        x, y = part.p(num)
        dx, dy = part.out(num)
        ex, ey = r2(x + dx * length), r2(y + dy * length)
        self.path((x, y), (ex, ey))
        if net in design.POWER_NETS:
            self.power(net, ex, ey, (dx, dy))
        else:
            self.label(net, ex, ey, LABEL_ANG[(dx, dy)])

    def stubs(self, part, nets, skip=()):
        for num in part.pins:
            if num in skip:
                continue
            net = nets.get(int(num)) if num.isdigit() else None
            if net is None:
                self.no_connect(*part.p(num))
            else:
                self.stub(part, num, net)

    # --- output --------------------------------------------------------------------
    def _wires(self):
        pts = set(self.conn) | set(self.anchors)
        for a, b in self.segs:
            pts.add(a)
            pts.add(b)
        segs = []
        for a, b in self.segs:
            inner = []
            for p in pts:
                if p in (a, b):
                    continue
                if a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1]):
                    inner.append(p)
                elif a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0]):
                    inner.append(p)
            chain = [a] + sorted(inner, key=lambda p: abs(p[0] - a[0]) + abs(p[1] - a[1])) + [b]
            segs += list(zip(chain, chain[1:]))
        deg = {}
        for a, b in segs:
            deg[a] = deg.get(a, 0) + 1
            deg[b] = deg.get(b, 0) + 1
        for p in self.conn:
            if p in deg:
                deg[p] += 1
        out = []
        for a, b in sorted(set(segs)):
            out.append(["wire", ["pts", ["xy", a[0], a[1]], ["xy", b[0], b[1]]],
                        ["stroke", ["width", 0], ["type", "default"]],
                        ["uuid", uid("wire", a, b)]])
        for p in sorted(p for p, n in deg.items() if n >= 3):
            out.append(["junction", ["at", p[0], p[1]], ["diameter", 0], ["color", 0, 0, 0, 0],
                        ["uuid", uid("junction", p)]])
        return out

    def write(self, path):
        doc = ["kicad_sch", ["version", SCH_VERSION], ["generator", q("eeschema")],
               ["generator_version", q("10.0")], ["uuid", ROOT], ["paper", q("A3")],
               ["title_block", ["title", q("Flipdot S3 Pico driver")], ["date", q("2026-11-21")],
                ["rev", q("A")],
                ["comment", 1, q("Waveshare ESP32-S3-Pico to two Mobitec ribbons, 20 V coil rail")]],
               ["lib_symbols"] + list(self.lib_symbols.values())]
        doc += self.items + self._wires()
        doc.append(["sheet_instances", ["path", q("/"), ["page", q("1")]]])
        doc.append(["embedded_fonts", "no"])
        with open(path, "w", encoding="utf8", newline="\n") as f:
            f.write(dump(doc) + "\n")


def write_project_lib(path):
    doc = ["kicad_symbol_lib", ["version", "20251024"], ["generator", q("kicad_symbol_editor")],
           ["generator_version", q("10.0")]]
    for name, sym in PROJECT_SYMBOLS.items():
        doc.append(copy.deepcopy(sym))
    with open(path, "w", encoding="utf8", newline="\n") as f:
        f.write(dump(doc) + "\n")


# --- the sheet, block by block ---------------------------------------------------------
PARTS = {p[0]: p for p in design.PARTS}


def put(sh, ref, x, y, rot=0, mirror=None, unit=1, texts=None):
    _ref, lib_id, value, fp, _nets, _sch, _board, extra = PARTS[ref]
    return sh.place(lib_id, ref, value, x, y, rot=rot, mirror=mirror, unit=unit,
                    footprint=fp, extra=extra, texts=texts)


def nets_of(ref):
    return PARTS[ref][4]


def upright(sh, ref, x, y, top_pin=1, left=False):
    """A two-pin part standing upright at (x, y), top_pin at the top, labels to its right."""
    lib = PARTS[ref][1]
    if lib in ("Device:D_Schottky", "Device:D_TVS"):
        rot = 270 if top_pin == 1 else 90
    else:
        rot = 0 if top_pin == 1 else 180
    side, just = (-2.54, "right") if left else (2.54, "left")
    t = {"Reference": (r2(x + side), r2(y - 1.27), just),
         "Value": (r2(x + side), r2(y + 1.27), just)}
    return put(sh, ref, x, y, rot=rot, texts=t)


def across(sh, ref, x, y, left_pin=1):
    """A two-pin part lying across at (x, y), left_pin on the left, labels above and below."""
    lib = PARTS[ref][1]
    if lib in ("Device:D_Schottky", "Device:D_TVS", "Jumper:Jumper_2_Open"):
        rot = 0 if left_pin == 1 else 180
    else:
        rot = 90 if left_pin == 1 else 270
    t = {"Reference": (x, r2(y - 3.3), None), "Value": (x, r2(y + 3.3), None)}
    return put(sh, ref, x, y, rot=rot, texts=t)


def testpoint(sh, ref, x, y, d=(0, -1)):
    """A test point on (x, y), its loop pointing d; labels beside the loop."""
    rot = {(0, -1): 0, (-1, 0): 90, (0, 1): 180, (1, 0): 270}[d]
    value = PARTS[ref][2]
    if d == (0, -1):
        t = None
    elif d == (-1, 0):
        t = {"Value": (r2(x - 4.45), y, "right"),
             "Reference": (r2(x - 6.0 - 1.1 * len(value)), y, "right")}
    elif d == (1, 0):
        t = {"Value": (r2(x + 4.45), y, "left"),
             "Reference": (r2(x + 6.0 + 1.1 * len(value)), y, "left")}
    else:
        t = {"Reference": (x, r2(y + 6.86), None), "Value": (x, r2(y + 5.08), None)}
    return put(sh, ref, x, y, rot=rot, texts=t)


def power_block(sh):
    """20 V in, TVS, bulk cap, current sense, buck and the diode into VSYS, along one rail."""
    RAIL, GB = 45.72, 71.12
    sh.text("Power: 20 V from the USB-C PD trigger module (Joy-IT ZY12PDN, set to 20 V) into J3.\n"
            "+20V reaches the coils (ribbon pin 26) through R11, 0.1 ohm for measuring the coil current\n"
            "on a scope across test points I+ and I- (100 mV = 1 A). D2 and the R-78E make 5 V for the S3 Pico;\n"
            "D3 lets the S3 Pico's own USB-C stay plugged in for flashing. NEVER 20 V on VSYS.",
            15.24, 90.17)
    j3 = put(sh, "J3", 25.4, RAIL, mirror="y",
             texts={"Reference": (25.4, 40.64, None), "Value": (15.24, 38.1, "left")})
    sh.path(j3.p(1), (91.44, RAIL))
    sh.path(j3.p(2), (33.02, j3.p(2)[1]), (33.02, GB), (157.48, GB))
    sh.power("+20V", 35.56, RAIL)
    sh.flag(53.34, RAIL)
    sh.power("GND", 38.1, GB)
    sh.flag(88.9, GB)
    for ref, x in (("D1", 45.72), ("C1", 60.96), ("C2", 116.84), ("C3", 152.4)):
        part = upright(sh, ref, x, 58.42)
        top = RAIL
        sh.path((x, top), part.p(1))
        sh.path(part.p(2), (x, GB))
    testpoint(sh, "TP9", 71.12, RAIL)
    # current sense, up from the rail
    sh.path((78.74, RAIL), (78.74, 33.02))
    r11 = across(sh, "R11", 82.55, 33.02)
    testpoint(sh, "TP13", 78.74, 33.02)
    sh.path(r11.p(2), (99.06, 33.02))
    testpoint(sh, "TP14", 91.44, 33.02)
    sh.label("COIL_20V", 99.06, 33.02, 0)
    # buck input
    d2 = across(sh, "D2", 95.25, RAIL, left_pin=2)
    sh.path(d2.p(1), (129.54, RAIL))
    sh.label("VIN_BUCK", 100.33, RAIL, 0)
    sh.flag(114.3, RAIL)
    testpoint(sh, "TP15", 124.46, RAIL)
    u2 = put(sh, "U2", 137.16, RAIL,
             texts={"Reference": (137.16, 38.1, None), "Value": (137.16, 40.64, None)})
    sh.path(u2.p(2), (137.16, GB))
    sh.path(u2.p(3), (162.56, RAIL))
    sh.power("+5V", 147.32, RAIL)
    testpoint(sh, "TP10", 157.48, RAIL)
    d3 = across(sh, "D3", 166.37, RAIL, left_pin=2)
    sh.path(d3.p(1), (185.42, RAIL))
    testpoint(sh, "TP11", 177.8, RAIL)
    sh.label("VSYS", 185.42, RAIL, 0)
    testpoint(sh, "TP12", 157.48, GB)


def pico_block(sh):
    """The S3 Pico, its COL-SEL pull-downs wired at the pins, everything else by label."""
    UX, UY = 127.0, 152.4
    u1 = put(sh, "U1", UX, UY)
    pn = nets_of("U1")
    sel_pins = [1, 2, 4, 5, 6, 7, 9, 10]
    GB, RY = 104.14, 113.03
    sh.text("10k pull-downs: hold every COL-SEL line low while the ESP32 boots.", 27.94, 99.06)
    for k, n in enumerate(sel_pins):
        px, py = u1.p(n)
        xk = r2(px - 10.16 * (k + 1))
        r = upright(sh, f"R{k + 1}", xk, RY, top_pin=2)
        sh.path((px, py), (xk, py), r.p(1))
        sh.path(r.p(2), (xk, GB))
        sh.label(pn[n], xk, py, 0)
    sh.path((22.86, GB), (r2(u1.p(1)[0] - 10.16), GB))
    sh.power("GND", 22.86, GB)
    sh.stubs(u1, pn, skip={str(n) for n in sel_pins} | {"36", "38"})
    for n in (36, 38):
        px, py = u1.p(n)
        sh.path((px, py), (r2(px + 15.24), py))
        sh.power(pn[n], r2(px + 15.24), py, (1, 0))
    sh.text("ESP32-S3-Pico pins: Raspberry Pi Pico numbering, see firmware/README.md.\n"
            "GND pins 8, 13, 18, 23, 28 and 33 are joined on the S3 Pico itself and left unconnected here.\n"
            "Pin 18 is next to the antenna, kept clear of copper.", 96.52, 200.66)


def ribbon(sh, ref, x, y, tps):
    """A ribbon header with labels; test points hang on the end of their pin's wire."""
    j = put(sh, ref, x, y)
    nets = nets_of(ref)
    for pin, tp in tps.items():
        px, py = j.p(pin)
        sh.path((px, py), (r2(px - 12.7), py))
        sh.label(nets[pin], r2(px - 2.54), py, 180)
        testpoint(sh, tp, r2(px - 12.7), py, (-1, 0))
    sh.stubs(j, nets, skip={str(p) for p in tps} | {"1", "3"})
    for pin in (1, 3):  # supply symbols beyond the labels of the pins below them
        px, py = j.p(pin)
        sh.path((px, py), (r2(px - 10.16), py))
        sh.power(nets[pin], r2(px - 10.16), py, (-1, 0))


def decoupling(sh, ref, x, y, tps=None):
    """3.3 V decoupling: +3V3 - C - GND, upright, test points on the wires."""
    c = upright(sh, ref, x, y)
    sh.path((x, r2(y - 8.89)), c.p(1))
    sh.path(c.p(2), (x, r2(y + 8.89)))
    sh.power("+3V3", x, r2(y - 8.89))
    sh.power("GND", x, r2(y + 8.89))
    if tps:
        testpoint(sh, tps[0], x, r2(y - 6.35), (-1, 0))
        testpoint(sh, tps[1], x, r2(y + 6.35), (-1, 0))


def ribbon_block(sh):
    ribbon(sh, "J1", 228.6, 132.08, {19: "TP5"})
    ribbon(sh, "J2", 228.6, 190.5, {9: "TP3", 17: "TP4", 19: "TP6"})
    decoupling(sh, "C5", 269.24, 132.08, ("TP7", "TP8"))
    decoupling(sh, "C4", 269.24, 190.5)
    sh.path((269.24, r2(190.5 - 6.35)), (276.86, r2(190.5 - 6.35)))
    sh.flag(276.86, r2(190.5 - 6.35))
    sh.text("Ribbon pins 6 and 7 are crossed on the panel (6 = ROW2, 7 = ROW1).\n"
            "Ribbon A feeds COL-SEL0-3, ribbon B COL-SEL4-7; everything else is shared.\n"
            "C4/C5: 3.3 V decoupling at each ribbon header.", 190.5, 226.06)


def gate_texts(x, y):
    return {"Reference": (x, r2(y - 5.08), None), "Value": (x, r2(y + 5.08), None)}


def limiter_row(sh, y, gpio, out, refs):
    """One strobe: GPIO - R - C - node (R, D, C to GND) - two gates - ribbon, with the
    bypass link drawn above."""
    r_in, c_in, r_n, d_n, c_n, gate1, gate2, r_pd, tp_g, tp_n, tp_r, jp = refs
    ac, node, mid = nets_of(r_in)[2], nets_of(r_n)[1], nets_of("U3")[gate1[2]]
    sh.label(gpio, 205.74, y, 180)
    sh.path((205.74, y), (218.44, y))
    testpoint(sh, tp_g, 209.55, y)
    ri = across(sh, r_in, 222.25, y)
    sh.path(ri.p(2), (234.95, y))
    sh.label(ac, ri.p(2)[0], y, 0)
    ci = across(sh, c_in, 238.76, y)
    sh.path(ci.p(2), (246.38, y))
    # the node, with its parts to GND below it
    g1 = put(sh, "U3", 269.24, y, unit=gate1[0], texts=gate_texts(269.24, y))
    sh.path((246.38, y), g1.p(gate1[1]))
    sh.label(node, 247.65, y, 0)
    testpoint(sh, tp_n, 246.38, y)
    gb = r2(y + 20.32)
    sh.path((246.38, y), (246.38, r2(y + 5.08)), (264.16, r2(y + 5.08)))
    for ref, x in ((r_n, 246.38), (d_n, 254.0), (c_n, 264.16)):
        part = upright(sh, ref, x, r2(y + 11.43), left=(ref == r_n))
        sh.path((x, r2(y + 5.08)), part.p(1))
        sh.path(part.p(2), (x, gb))
    sh.path((246.38, gb), (264.16, gb))
    sh.power("GND", 254.0, gb)
    g2 = put(sh, "U3", 294.64, y, unit=gate2[0], texts=gate_texts(294.64, y))
    sh.path(g1.p(gate1[2]), g2.p(gate2[1]))
    sh.label(mid, g1.p(gate1[2])[0], y, 0)
    # ribbon side: pull-down, test point, bypass, label
    sh.path(g2.p(gate2[2]), (337.82, y))
    rp = upright(sh, r_pd, 307.34, r2(y + 11.43))
    sh.path((307.34, y), rp.p(1))
    sh.path(rp.p(2), (307.34, r2(y + 17.78)))
    sh.power("GND", 307.34, r2(y + 17.78))
    testpoint(sh, tp_r, 314.96, y)
    sh.label(out, 337.82, y, 0)
    by = r2(y - 10.16)
    sh.path((215.9, y), (215.9, by), (r2(270.51 - 5.08), by))
    j = put(sh, jp, 270.51, by, texts={"Reference": (270.51, r2(by - 5.84), None),
                                        "Value": (270.51, r2(by - 3.3), None)})
    sh.path(j.p(2), (325.12, by), (325.12, y))
    return gb


def limiter_block(sh):
    sh.text("Strobe pulse limiter: a stuck ROW-HIGH or ROW-LOW is cut off after 0.5-0.9 ms\n"
            "(100 nF x 10k); normal 260 us pulses pass unchanged. Keep strobe pulses under 0.45 ms.\n"
            "Board: the gates are picked so both node inputs (pins 3 and 5) sit next to GND pin 7,\n"
            "with C9/C10 at those pins. Bypass: pull U3 from its socket and fit wire links in JP1 and JP2.",
            200.66, 25.4)
    # (unit, input pin, output pin) of each gate, as wired in design.HC14
    limiter_row(sh, 43.18, "RH_GPIO", "ROW_HIGH",
                ("R14", "C6", "R12", "D4", "C9", (2, 3, 4), (1, 1, 2), "R9",
                 "TP16", "TP18", "TP1", "JP1"))
    gb = limiter_row(sh, 86.36, "RL_GPIO", "ROW_LOW",
                     ("R15", "C7", "R13", "D5", "C10", (3, 5, 6), (4, 9, 8), "R10",
                      "TP17", "TP19", "TP2", "JP2"))
    testpoint(sh, "TP20", 246.38, gb, (-1, 0))
    # spare gates: inputs to GND, outputs open
    for unit, inp, outp, y in ((5, 11, 10, 129.54), (6, 13, 12, 142.24)):
        g = put(sh, "U3", 335.28, y, unit=unit, texts=gate_texts(335.28, y))
        sh.stub(g, inp, "GND")
        sh.no_connect(*g.p(outp))
    # supply unit with C8 beside it
    pw = put(sh, "U3", 368.3, 135.89, unit=7)
    top, bot = r2(pw.p(14)[1] - 2.54), r2(pw.p(7)[1] + 2.54)
    sh.path(pw.p(14), (368.3, top), (381.0, top))
    c8 = upright(sh, "C8", 381.0, 135.89)
    sh.path((381.0, top), c8.p(1))
    sh.path(c8.p(2), (381.0, bot), (368.3, bot), pw.p(7))
    sh.power("+3V3", 368.3, top)
    sh.power("GND", 368.3, bot)
    sh.text("Spare gates 5 and 6: inputs to GND.", 320.04, 119.38)


def holes(sh):
    for i in range(4):
        ref = f"H{i + 1}"
        put(sh, ref, 30.48 + i * 12.7, 271.78)


def main():
    sh = Sheet()
    power_block(sh)
    pico_block(sh)
    ribbon_block(sh)
    limiter_block(sh)
    holes(sh)
    sh.text("Test points: Keystone 5000-series miniature loops. Mounting holes: M3.", 22.86, 260.35)
    # power flag for +3V3 sits on C5's supply wire (ribbon_block)
    sh.write(os.path.join(OUT, PROJECT + ".kicad_sch"))
    write_project_lib(os.path.join(OUT, "flipdot.kicad_sym"))
    with open(os.path.join(OUT, "sym-lib-table"), "w", newline="\n") as f:
        f.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "flipdot")(type "KiCad")'
                '(uri "${KIPRJMOD}/flipdot.kicad_sym")(options "")(descr "Flip-dot carrier symbols"))\n)\n')


if __name__ == "__main__":
    main()
