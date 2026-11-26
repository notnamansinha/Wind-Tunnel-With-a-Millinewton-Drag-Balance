"""ENR206 R3.2 Electronics Manual (LEGO style): where every board sits on the tunnel, and every pin, wire and check.

    python make_electronics_manual.py --render [keys]   -> 3D pictures into build/elec_img/ (slow, ~10 s each)
    python make_electronics_manual.py                   -> PDF + coverage list (re-uses the pictures)
    python make_electronics_manual.py --check           -> also renders every page to build/elec_img/check/*.png

Facts come only from: 04_Electronics/wire_list.csv, breadboard_holes.csv, electrical_connections.csv,
parts_cross_reference.csv, ELECTRICAL_NOTES.md, the Wiring Guide (Wiring/wg_*.py data copied below), the firmware
(05_Firmware_and_Logger), design/tunnel_spec.json and the R3.2 Build Guide / LEGO manual. Every dimension is in mm.
"""
import csv
import json
import sys
from collections import OrderedDict, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parent                                   # 99_Source_Files
REPO = ROOT.parent
EL = REPO / "04_Electronics"
IMG = ROOT / "build" / "elec_img"
CHECK = IMG / "check"
OUT = REPO / "01_START_HERE" / "ENR206_R3.2_2_Electronics_Manual.pdf"
COVER_MD = ROOT / "build" / "new_docs" / "Electronics_Manual_coverage.md"
IMG.mkdir(parents=True, exist_ok=True)
CHECK.mkdir(parents=True, exist_ok=True)


# =================================================================================================== 3D pictures
def _scene():
    import step_images as si
    return si


def trim_off(im, pad=14):
    a = np.asarray(im)[..., 3]
    ys, xs = np.nonzero(a > 6)
    if not len(xs):
        return im, (0, 0)
    x0, y0 = max(0, xs.min() - pad), max(0, ys.min() - pad)
    x1, y1 = min(im.width, xs.max() + pad + 1), min(im.height, ys.max() + pad + 1)
    return im.crop((x0, y0, x1, y1)), (x0, y0)


def xray(im, cam, objs, view, size, fit_pts, alpha=0.8):
    """blend the parts of objs hidden behind other parts into the picture (see-through), with a dark outline."""
    from scipy import ndimage
    from raster import render
    im2, cam2 = render(objs, view=view, size=size, fit_pts=fit_pts)
    d1, d2 = cam.extra["depth"], cam2.extra["depth"]
    sil = np.isfinite(d2)
    hid = sil & (d1 < d2 - 0.3)
    A = np.asarray(im).astype(np.float32)
    B = np.asarray(im2).astype(np.float32)
    A[hid, :3] = A[hid, :3] * (1 - alpha) + B[hid, :3] * alpha
    edge = sil & ~ndimage.binary_erosion(sil, iterations=3) & ndimage.binary_dilation(hid, iterations=3)
    A[edge, :3] = (40, 40, 48)
    A[edge | hid, 3] = 255
    return Image.fromarray(A.astype(np.uint8), "RGBA")


def shoot(key, focus, view, lo, hi, anchors=None, size=(1100, 820), ghost_elec=True, see_through=(), hide=(),
          extra=(), margin=0.02, all_colour=False):
    """render one 'where is it' picture. focus = instance names drawn in full colour; everything else faded.
    anchors = {name: 3-D point} projected to final picture pixels and stored next to the PNG (for the PDF overlay)."""
    si = _scene()
    from raster import render, finish
    S = si.S
    ctx = [n for n in CTX if n not in focus and n not in hide and n not in see_through]
    elec = [n for n in ELEC_ALL if n not in focus and n not in hide and n not in see_through]
    objs = si.G(ctx)
    if all_colour:
        objs += si.O(elec, fit=False)
    else:
        objs += si.G(elec) if ghost_elec else si.O(elec, fit=False)
    objs += si.X(list(see_through))
    foc = si.O(focus, fit=False) + list(extra)
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    fp = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    im, cam = render(objs + foc, view=view, size=size, fit_pts=fp, margin=margin)
    if foc:
        im = xray(im, cam, foc, view, size, fp)
    fin = finish(im)
    fin, (ox, oy) = trim_off(fin)
    fin.save(IMG / ("%s.png" % key))
    pts = {}
    for n in focus:
        pts[n] = (si.centre([n]))
    for k, p in (anchors or {}).items():
        pts[k] = np.asarray(p, float)
    proj = {k: [float(cam.p(p)[0] / cam.ss - ox), float(cam.p(p)[1] / cam.ss - oy)] for k, p in pts.items()}
    (IMG / ("%s.json" % key)).write_text(json.dumps({"size": list(fin.size), "pts": proj,
                                                     "xdir": [float(v) for v in cam.dir2d((1, 0, 0))]}, indent=1))
    print("rendered", key, fin.size, flush=True)


def _lists():
    si = _scene()
    S = si.S
    global CTX, ELEC_ALL
    CTX = si.STRUCT + si.SAD23 + si.BOX + si.BAL + ["M24 Sting"] + [p for p in si.PRINTS if p not in si.BAL] + \
        ["R17 NTC probe", "R18 NTC probe", "M23 Control panel"]
    ELEC_ALL = [n for n in si.ELEC if n in S.inst]
    return si, S


CTX, ELEC_ALL = [], []
U9N = "R12 LM2596 buck #2 (U9, optional SG90 supply 5.0 V)"
U10N = "R14 BMP280 #2 (U10, 0x77) in the balance box"
U5N = "R14 BMP280 module"
BBPARTS = ["R06 Breadboard 830-pt", "R05 ESP32 DevKit V1 30-pin", "R16 Logic level converter BSS138 4-ch", "Q1 2N2222 TO-92",
           "R1 Resistor 1k", "R2 Resistor 10k", "R3 Resistor 10k", "R6 Resistor 10k", "C3 100 nF", "C4 100 nF",
           "R9 Resistor 10k", "C5 100 nF"]
PBPARTS = ["R24 Perfboard 70 x 50", "R11 PCB fuse holder 5x20 with lid", "C1 100 uF 25 V Rubycon", "J2 Fan header 1x4",
           "R7 Resistor 4.7k", "R8 Resistor 47k", "D1 Schottky 1N5822 reverse-polarity"]
V_E = (0.18, 1.0, 0.95)            # the electronics (+Y) side, from above


def render_map():
    """the whole tunnel from the +Y (electronics) side: every board in colour, the structure faded, hidden boards see-through."""
    si, S = _lists()
    import scene as sc
    from raster import render, finish
    view, size = (0.10, 1.0, 1.05), (1600, 1040)
    elec = ELEC_ALL + ["R03 Load cell", "R17 NTC probe", "R18 NTC probe", "R01 Fan P12 Pro"]
    ctx = [n for n in CTX if n not in elec]
    objs = si.G(ctx, fit=True) + si.O(elec, fit=False)
    for o in objs:
        if o.name == "M23 Control panel":
            o.alpha = 0.25
    fp = np.array([[-25, -125, 0], [675, 135, 0], [-25, 135, 0], [675, -125, 0], [0, 0, 210], [600, 0, 190]])
    im, cam = render(objs, view=view, size=size, fit_pts=fp, margin=0.015)
    hidden = si.O([n for n in ELEC_ALL + ["R03 Load cell", "R17 NTC probe", "R18 NTC probe"]], fit=False)
    im = xray(im, cam, hidden, view, size, fp, alpha=0.85)
    fin = finish(im)
    fin, (ox, oy) = trim_off(fin)
    fin.save(IMG / "map.png")
    pts = {n: si.centre([n]) for n in ELEC_ALL + ["R03 Load cell", "R17 NTC probe", "R18 NTC probe", "R01 Fan P12 Pro"]}
    pts["fan_hub"] = np.array([592.0, 0, 120])
    pts["flow_a"] = np.array([150.0, 125, 3])
    pts["flow_b"] = np.array([40.0, 125, 3])
    for i, (cname, cpts) in enumerate(sc.SPEC["cables"]):          # CAD lead routes (tunnel_spec.json "cables")
        for j, q in enumerate(cpts):
            pts["cab%d_%d" % (i, j)] = np.asarray(q, float)
    proj = {k: [float(cam.p(p)[0] / cam.ss - ox), float(cam.p(p)[1] / cam.ss - oy)] for k, p in pts.items()}
    (IMG / "map.json").write_text(json.dumps({"size": list(fin.size), "pts": proj,
                                              "xdir": [float(v) for v in cam.dir2d((1, 0, 0))]}, indent=1))
    print("rendered map", fin.size, flush=True)


def renders():
    si, S = _lists()
    from scene import box_obj
    R = {}
    R["w_power"] = lambda: shoot("w_power", ["R10 DC jack screw-terminal adapter", "R09 Power switch"] + PBPARTS,
                                 (0.55, 1.0, 1.0), (420, 30, 0), (675, 135, 95),
                                 anchors={"jack": (663.5, 95, 16), "sw": (440, 128, 50), "pb": (603, 101, 12.6),
                                          "f1": (615.7, 120, 26), "d1": (611.8, 109.8, 18), "c1": (578, 86, 22),
                                          "j2": (598, 87, 21)})
    R["w_perf"] = lambda: shoot("w_perf", PBPARTS, (0.25, 0.55, 1.0), (560, 70, 0), (645, 132, 30),
                                anchors={"f1": (615.7, 120, 26), "d1": (611.8, 109.8, 18), "c1": (578, 86, 22),
                                         "j2": (598, 87, 21)}, size=(1000, 760))
    R["w_lm2596"] = lambda: shoot("w_lm2596", ["R12 LM2596 buck module"], V_E, (430, 20, 0), (650, 135, 60),
                                  anchors={"u2": (541.5, 108.5, 17)})
    R["w_ina219"] = lambda: shoot("w_ina219", ["R13 INA219 module"], V_E, (400, 20, 0), (620, 135, 60),
                                  anchors={"u7": (474.8, 111, 7)})
    R["w_fan"] = lambda: shoot("w_fan", ["R01 Fan P12 Pro", "J2 Fan header 1x4"], (0.75, 1.0, 0.6), (480, -90, 0),
                               (680, 135, 190), anchors={"j2": (598, 87, 21), "fan": (592, 40, 150)})
    R["w_bb"] = lambda: shoot("w_bb", BBPARTS, (0.0, -0.32, 1.0), (275, 40, 0), (470, 135, 20),
                              anchors={"esp": (325.8, 87, 26), "u3": (367.5, 71.5, 17), "q1": (384, 94, 17)},
                              hide=["R07 LCD 1602 + I2C backpack"], size=(900, 640))
    R["w_lcd"] = lambda: shoot("w_lcd", ["R07 LCD 1602 + I2C backpack", "R16 Logic level converter BSS138 4-ch"],
                               (0.1, 1.0, 0.75), (260, 20, 0), (480, 140, 110),
                               anchors={"lcd": (330, 128, 75), "u3": (367.5, 71.5, 17)})
    R["w_panel"] = lambda: shoot("w_panel", ["R08 Speed knob", "R09 Power switch", "C3 100 nF"], (0.1, 1.0, 0.45),
                                 (260, 20, 0), (480, 160, 110), anchors={"knob": (400, 140, 50), "sw": (440, 131, 50),
                                                                        "lcd": (330, 131, 73)})
    R["w_hx711"] = lambda: shoot("w_hx711", ["R04 HX711 module", "R03 Load cell"], (-0.25, 1.0, 0.75), (250, -100, 0),
                                 (390, 80, 130), see_through=["M28 Balance box side +Y", "M30 Box end plate S2 side",
                                                             "M30 Box end plate S3 side", "M29 Balance box cover"],
                                 anchors={"hx": (317, 33, 22.5), "cell": (319.66, -27.5, 63.65),
                                          "hole": (341.16, 38, 42.5)})
    R["w_u5"] = lambda: shoot("w_u5", [U5N, "P10 BMP280 tap pod"], (0.15, 1.0, 0.55), (-30, -40, 60), (130, 120, 220),
                              see_through=[], anchors={"u5": (49, 79.5, 120), "pod": (49, 85, 134), "tap": (57, 73, 120)})
    R["w_u10"] = lambda: shoot("w_u10", [U10N], (-0.25, 1.0, 0.75), (250, -100, 0), (390, 80, 130),
                               see_through=["M28 Balance box side +Y", "M30 Box end plate S2 side",
                                            "M30 Box end plate S3 side", "M29 Balance box cover"],
                               anchors={"u10": (343.5, 33.5, 57.75), "hole": (341.16, 38, 42.5),
                                        "sting": (319.66, 0, 82)})
    R["w_mpu"] = lambda: shoot("w_mpu", ["R15 MPU6050 GY-521", "P09 MPU mount"], (0.95, 0.75, 0.45), (540, -90, 0),
                               (690, 100, 200), anchors={"mpu": (586.9, 0, 36)})
    R["w_ntc"] = lambda: shoot("w_ntc", ["R17 NTC probe", "P06 Collar ambient NTC"], (-0.35, -1.0, 0.95),
                               (240, -80, 60), (400, 80, 200), hide=["P06 Collar ambient NTC"],
                               anchors={"ntc": (274.66, -18, 140), "collar": (274.66, -18, 163),
                                        "heat": (289.66, 18, 163)})
    R["w_heat"] = lambda: shoot("w_heat", ["R18 NTC probe", "R7 Resistor 4.7k", "R8 Resistor 47k"], (0.05, 1.0, 1.0),
                                (240, -60, 0), (650, 135, 200), anchors={"probe": (289.66, 18, 163), "r7": (615, 87, 14),
                                                                         "r8": (615, 97, 14)})
    R["w_servo"] = lambda: shoot("w_servo", [U9N], (0.1, 1.0, 1.0), (430, -40, 0), (650, 135, 60),
                                 anchors={"u9": (521.5, 54.5, 20)})
    R["map"] = render_map
    return R


# =================================================================================================== source data
def read_csv(p):
    with open(p, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


WIRES = read_csv(EL / "wire_list.csv")
WIRE = OrderedDict((w["wire"], w) for w in WIRES)
USED = [w for w in WIRES if w["status"] != "NOT USED"]
HOLES = read_csv(EL / "breadboard_holes.csv")
CONN = read_csv(EL / "electrical_connections.csv")
XREF = read_csv(EL / "parts_cross_reference.csv")
assert len(USED) == 88, len(USED)
NOT_USED = [w["wire"] for w in WIRES if w["status"] == "NOT USED"]

# ------------------------------------------------------------------ layout data copied from Wiring/wg_model.py (R3.2)
BB_ROW_OFF = {"TOP-GND": 1.6, "TOP-3V3": 2.6, "a": 4.4, "b": 5.4, "c": 6.4, "d": 7.4, "e": 8.4,
              "f": 11.4, "g": 12.4, "h": 13.4, "i": 14.4, "j": 15.4, "BOT-5V": 17.4, "BOT-GND": 18.4}
RAIL_COLS = [c for c in range(2, 61) if (c - 2) % 6 != 5]
NCOLS = 63
ESP_TOP = ["VIN", "GND", "D13", "D12", "D14", "D27", "D26", "D25", "D33", "D32", "D35", "D34", "VN", "VP", "EN"]   # row b, cols 6-20
ESP_BOT = ["3V3", "GND", "D15", "D2", "D4", "RX2", "TX2", "D5", "D18", "D19", "D21", "RX0", "TX0", "D22", "D23"]  # row j
PB_ROWS = "ABCDEFGHIJKLMNOPQR"
PB_TRACKS = OrderedDict([
    ("12V_RAW", ["B1", "B2", "B3"]),
    ("12V_FUSED", ["%s12" % r for r in "BCDEF"]),
    ("12V_PROT", ["F4", "F5", "F6"]),
    ("12V_SW", ["H%d" % c for c in range(1, 17)] + ["%s15" % r for r in "BCDEFG"] + ["%s1" % r for r in "IJKLMNOPQ"]),
    ("GND", ["R%d" % c for c in range(2, 25)] + ["%s17" % r for r in "BCDEFGHIJKLMNOPQ"] + ["%s19" % r for r in "FGHIJKLMNOPQ"] + ["E19"]),
    ("HEAT_NODE", ["L%d" % c for c in range(8, 13)]),
    ("NTC_HEAT", ["P%d" % c for c in range(12, 16)] + ["Q15"]),
    ("12V_FAN", ["%s20" % r for r in "ABCDE"]),
    ("FAN_TACH", ["%s21" % r for r in "EFGH"] + ["H%d" % c for c in range(22, 25)]),
    ("FAN_PWM", ["%s22" % r for r in "EFG"] + ["G%d" % c for c in range(23, 25)]),
    ("SERVO_GND", ["%s22" % r for r in "MNOP"] + ["P23", "P24"]),
    ("SERVO_5V_PWR", ["%s23" % r for r in "MNO"] + ["O24"]),
    ("SERVO_SIG", ["M24", "N24"]),
])
TRACK_STYLE = {"12V_RAW": ("red", None), "12V_FUSED": ("red", None), "12V_PROT": ("red", None), "12V_SW": ("red", None),
               "GND": ("black", None), "HEAT_NODE": ("grey", "HOLD"), "NTC_HEAT": ("grey", "HOLD"), "12V_FAN": ("red", None),
               "FAN_TACH": ("yellow", None), "FAN_PWM": ("yellow", None), "SERVO_GND": ("black", "OPTIONAL"),
               "SERVO_5V_PWR": ("orange", "OPTIONAL"), "SERVO_SIG": ("yellow", "OPTIONAL")}

# wire end -> breadboard / perfboard hole
RAILMAP = {"BB top 3V3 rail": "TOP-3V3", "BB top GND rail": "TOP-GND", "BB bottom 5V rail": "BOT-5V", "BB bottom GND rail": "BOT-GND"}
RAILTXT = {"TOP-3V3": "top 3V3 rail", "TOP-GND": "top GND rail", "BOT-5V": "bottom 5V rail", "BOT-GND": "bottom GND rail"}


def bb_hole(pt, detail):
    if pt in RAILMAP:
        return "%s@%s" % (RAILMAP[pt], detail.split()[-1])
    if pt.startswith("BB "):
        return pt[3:]
    return None


def pb_hole(pt):
    return pt[3:] if pt.startswith("PB ") else None


def hole_txt(h):
    if "@" in h:
        r, col = h.split("@")
        return "%s @%s" % (RAILTXT[r], col)
    return h


def ends(w):
    return (w["from"], w["from_detail"]), (w["to"], w["to_detail"])


# ------------------------------------------------------------------ wire helpers
FANC = {"W10": "black", "W11": "yellow", "W12": "green", "W13": "blue"}
CELLC = {"W63": "red", "W64": "black", "W65": "green", "W66": "white"}


def wcol(wid):
    w = WIRE[wid]
    if wid in FANC:
        return FANC[wid]
    if wid in CELLC:
        return CELLC[wid]
    if w["colour"] == "usb":
        return "usb"
    return w["colour"]


KIT = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 30, 40, 50]


def kit_piece(w):
    import math
    span = float(w["length_basis"].split()[1])
    need = math.ceil(span - 1e-6)
    return next(k for k in KIT if k >= need)


def stock_txt(w, short=False):
    s, q = w["stock"], int(w["qty"] or 0)
    if s == "U-kit":
        t = "U-kit %d-hole" % kit_piece(w)
        if w["kind"] == "link":
            t += ", soldered on the back pads"
        elif w["kind"] == "flat":
            t += ", laid flat"
        return t
    if s == "M-F 30 cm":
        t = "2 x M-F 30 cm, chained" if q == 2 else "M-F 30 cm jumper"
    elif s == "M-M 20 cm":
        t = "M-M 20 cm, 1 end cut + soldered" if "cut" in w["length_basis"] else "M-M 20 cm jumper"
    elif s.startswith("silicone"):
        t = "%s, %s mm" % (s, w["length_mm"])
        if "tape" in w["stock_colour"]:
            t += " + grey tape"
    elif s == "own lead":
        t = "fan's own lead" if w["wire"] in FANC else "cell's own lead"
    elif s == "USB cable":
        t = "micro-USB data cable"
    else:
        t = s
    if w["header_pins"] == "1" and not short:
        t += " + header pin"
    return t


def wstatus(wid):
    st = WIRE[wid]["status"]
    return st if st in ("HOLD", "OPTIONAL") else ""


# ------------------------------------------------------------------ coverage register (filled while drawing)
REG = {"wire": defaultdict(set), "part": defaultdict(set), "item": [], "pin": defaultdict(set)}
CUR = {"page": 0, "key": ""}


def reg_w(*wids):
    for w in wids:
        REG["wire"][w].add(CUR["page"])


def reg_pin(ref, label):
    REG["pin"][(ref, label)].add(CUR["page"])


def reg_p(*refs):
    for r in refs:
        REG["part"][r].add(CUR["page"])


def reg_i(src, what):
    REG["item"].append((src, what, CUR["page"], CUR["key"]))


# =================================================================================================== drawing kit
from reportlab.lib.colors import Color, HexColor  # noqa: E402

import docstyle as ds  # noqa: E402
from docstyle import (Doc, para, bullets, heading, img, box, warn, tag, table, wrap, PW, PH, MM, NAVY, ORANGE,  # noqa: E402
                      ORANGE_D, INK, GREY, LINE, PALE, PALE_B, RED, PALE_R, GREEN, PALE_G, WHITE)

WHEX = {"red": "#D7263D", "orange": "#F28E2B", "white": "#FFFFFF", "black": "#1E1E1E", "yellow": "#F4C20D",
        "blue": "#1F63C6", "green": "#2E9E44", "purple": "#8248B5", "grey": "#8E8E8E", "brown": "#8B5A2B", "usb": "#6B7280"}
WC = {k: HexColor(v) for k, v in WHEX.items()}
LIGHT_TXT = {"white", "yellow", "orange"}
FADE = HexColor("#D5D7DB")
FADE_T = HexColor("#9DA2A8")
BOARD = HexColor("#F4F1EA")
HOLE = HexColor("#BDB7AA")
AMBER = HexColor("#C27C00")
OPTB = HexColor("#2F6699")
DNPC = HexColor("#888888")
STC = {"HOLD": (AMBER, HexColor("#FFEFD2")), "OPTIONAL": (OPTB, HexColor("#E1ECF7")), "DNP": (DNPC, HexColor("#E6E6E6"))}
PCB_G = HexColor("#2E7D4F")
PCB_B = HexColor("#2B5CA8")
PCB_P = HexColor("#6B4C9A")
PCB_K = HexColor("#2A2D33")
GOLD = HexColor("#E8B923")
TOP = PH - 28 * MM
X0 = 12 * MM
XR = PW - 12 * MM
YB = 14 * MM


def st_pill(c, x, y, st, size=7.5):
    """status pill (HOLD / OPTIONAL / DNP) with its baseline-left at x, y; returns the width."""
    if st not in STC:
        return 0
    size = max(size, 7.0)
    fg, bg = STC[st]
    w = c.stringWidth(st, "Bold", size) + 7
    c.setFillColor(bg)
    c.setStrokeColor(fg)
    c.setLineWidth(0.7)
    c.roundRect(x, y - 2.2, w, size + 3.4, (size + 3.4) / 2, fill=1, stroke=1)
    c.setFillColor(fg)
    c.setFont("Bold", size)
    c.drawString(x + 3.5, y, st)
    return w


def wline(c, pts, col, lw=2.6, dash=None, alpha=None):
    """polyline in a wire colour (white / yellow get a dark outline)."""
    k = WC.get(col, col) if isinstance(col, str) else col
    c.saveState()
    c.setLineCap(1)
    c.setLineJoin(1)
    if dash:
        c.setDash(*dash)
    p = c.beginPath()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if col in ("white", "yellow"):
        c.setStrokeColor(INK)
        c.setLineWidth(lw + 1.1)
        c.drawPath(p, stroke=1, fill=0)
    c.setStrokeColor(k)
    c.setLineWidth(lw)
    c.drawPath(p, stroke=1, fill=0)
    c.restoreState()


def wcurve(c, a, b, ctrl1, ctrl2, col, lw=2.2, dash=None):
    c.saveState()
    c.setLineCap(1)
    if dash:
        c.setDash(*dash)
    p = c.beginPath()
    p.moveTo(*a)
    p.curveTo(ctrl1[0], ctrl1[1], ctrl2[0], ctrl2[1], b[0], b[1])
    if col in ("white", "yellow"):
        c.setStrokeColor(INK)
        c.setLineWidth(lw + 1.1)
        c.drawPath(p, stroke=1, fill=0)
    c.setStrokeColor(WC.get(col, col) if isinstance(col, str) else col)
    c.setLineWidth(lw)
    c.drawPath(p, stroke=1, fill=0)
    c.restoreState()


def wpill(c, x, y, wid, col=None, size=8, fade=False):
    """W-number pill centred at x, y (wire colour border)."""
    col = col or wcol(wid)
    t = wid
    w = c.stringWidth(t, "Bold", size) + 7
    h = size + 4
    c.setFillColor(WHITE)
    c.setStrokeColor(FADE if fade else (INK if col == "white" else WC[col]))
    c.setLineWidth(1.4)
    c.roundRect(x - w / 2, y - h / 2, w, h, h / 2, fill=1, stroke=1)
    c.setFillColor(FADE_T if fade else INK)
    c.setFont("Bold", size)
    c.drawCentredString(x, y - size * 0.35, t)
    return w


def disc(c, x, y, r, col, text=None, fade=False, size=None, dash=False):
    """wire-end disc filled with the wire colour, the W number inside."""
    c.saveState()
    if fade:
        c.setFillColor(HexColor("#ECEDEF"))
        c.setStrokeColor(FADE)
    else:
        c.setFillColor(WC[col])
        c.setStrokeColor(INK if col in LIGHT_TXT else WHITE)
    c.setLineWidth(0.9)
    if dash:
        c.setDash(1.5, 1.2)
    c.circle(x, y, r, fill=1, stroke=1)
    if text:
        size = max(7.0, size or min(8.2, r * 0.95))
        c.setFont("Bold", size)
        c.setFillColor(FADE_T if fade else (INK if col in LIGHT_TXT else WHITE))
        c.drawCentredString(x, y - size * 0.36, text)
    c.restoreState()


def label_box(c, x, y, text, size=8.6, fill=NAVY, fg=WHITE, pad=3.5, anchor="c", border=None, font="Bold"):
    """rounded label (one or more lines); x, y = anchor point; returns (x0, y0, w, h)."""
    lines = text.split("\n")
    w = max(c.stringWidth(t, font, size) for t in lines) + 2 * pad
    h = len(lines) * size * 1.2 + 2 * pad - size * 0.2
    x0 = {"c": x - w / 2, "l": x, "r": x - w}[anchor]
    y0 = y - h / 2
    c.setFillColor(fill)
    if border is not None:
        c.setStrokeColor(border)
        c.setLineWidth(1)
    c.roundRect(x0, y0, w, h, 3.5, fill=1, stroke=1 if border is not None else 0)
    c.setFillColor(fg)
    c.setFont(font, size)
    yy = y0 + h - pad - size * 0.85
    for t in lines:
        c.drawCentredString(x0 + w / 2, yy, t)
        yy -= size * 1.2
    return x0, y0, w, h


def caption(c, x, y, text, size=8.3, color=GREY, font="Bold"):
    c.setFillColor(color)
    c.setFont(font, size)
    c.drawString(x, y, text)


def sec(c, x, y, text, color=NAVY, size=10.5):
    c.setFillColor(color)
    c.setFont("Black", size)
    c.drawString(x, y, text)
    return y - size - 5


def check_box(c, x, y_top, w, items, title="CHECK WITH THE METER", size=8.6, color=GREEN, fill=PALE_G):
    """green box: title + bullets; returns y below."""
    lines = 0
    for t in items:
        lines += len(wrap(c, t, "Body", size, w - 22))
    h = 18 + lines * size * 1.3 + len(items) * 2.5 + 7
    box(c, x, y_top - h, w, h, fill, color)
    c.setFillColor(color)
    c.setFont("Black", 9.2)
    c.drawString(x + 7, y_top - 13, title)
    y = y_top - 13 - size * 1.45
    for t in items:
        y = para(c, t, x + 7, y, w - 14, "Body", size, bullet="-") - 2.5
    return y_top - h - 5


def note_box(c, x, y_top, w, items, title=None, size=8.6, fill=PALE_B, color=NAVY):
    lines = sum(len(wrap(c, t, "Body", size, w - 22)) for t in items)
    h = (16 if title else 6) + lines * size * 1.3 + len(items) * 2.5 + 5
    box(c, x, y_top - h, w, h, fill)
    y = y_top - 6
    if title:
        c.setFillColor(color)
        c.setFont("Black", 9.2)
        c.drawString(x + 7, y_top - 13, title)
        y = y_top - 13
    y -= size * 1.45
    for t in items:
        y = para(c, t, x + 7, y, w - 14, "Body", size, bullet="-") - 2.5
    return y_top - h - 5


def warnbox(c, x, y_top, w, text):
    return warn(c, text, x, y_top, w, 8.8)


def step_box(c, x, y_top, w, step, text, when="BEFORE", size=8.5):
    """orange 'do this BEFORE / AT Assembly step X' box (1 Assembly Manual step IDs). Returns y below."""
    lines = wrap(c, text, "Body", size, w - 14)
    h = 19 + len(lines) * size * 1.28 + 6
    box(c, x, y_top - h, w, h, PALE, ORANGE)
    c.setFillColor(ORANGE)
    c.roundRect(x, y_top - 15, w, 15, 5, fill=1, stroke=0)
    c.rect(x, y_top - 15, w, 6, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.setFont("Black", 8.8)
    c.drawString(x + 7, y_top - 11, "%s ASSEMBLY %s  (1 Assembly Manual)" % (when, step if step.startswith("PART") else "STEP " + step))
    y = y_top - 15 - size * 1.3
    c.setFillColor(INK)
    c.setFont("Body", size)
    for ln in lines:
        c.drawString(x + 7, y, ln)
        y -= size * 1.28
    return y_top - h - 5


# ------------------------------------------------------------------ 3-D picture with a vector overlay
def pic(c, key, x, y, w, h, rings=(), labels=(), flow=True, anchor="c"):
    """place build/elec_img/<key>.png in the box; rings = [(anchor, r_pt)]; labels = [(anchor, text, (dx, dy), kind)].
    returns a function anchor -> page point."""
    meta = json.loads((IMG / ("%s.json" % key)).read_text())
    dx, dy, dw, dh = img(c, IMG / ("%s.png" % key), x, y, w, h, anchor)
    s = dw / meta["size"][0]

    def P(name):
        px, py = meta["pts"][name]
        return dx + px * s, dy + dh - py * s
    for name, r in rings:
        px, py = P(name)
        c.setStrokeColor(RED)
        c.setLineWidth(2.4)
        c.circle(px, py, r, fill=0, stroke=1)
    for name, text, (ox, oy), kind in labels:
        px, py = P(name)
        fill, fg, br = {"part": (NAVY, WHITE, None), "focus": (RED, WHITE, None), "note": (PALE, INK, ORANGE),
                        "print": (ORANGE, WHITE, None), "w": (WHITE, INK, NAVY)}[kind]
        c.setStrokeColor(RED if kind == "focus" else NAVY)
        c.setLineWidth(1.2)
        c.line(px, py, px + ox, py + oy)
        c.setFillColor(RED if kind == "focus" else NAVY)
        c.circle(px, py, 2.2, fill=1, stroke=0)
        label_box(c, px + ox, py + oy, text, 8.4, fill, fg, border=br)
    if flow and "xdir" in meta:
        ux, uy = meta["xdir"]
        L = 34
        cx, cy = dx + dw - 30, dy + 16
        ax, ay = cx - ux * L / 2, cy + uy * L / 2
        bx, by = cx + ux * L / 2, cy - uy * L / 2
        arrow(c, ax, ay, bx, by, HexColor("#1478D2"), 4.5)
        c.setFillColor(HexColor("#1478D2"))
        c.setFont("Black", 8)
        c.drawCentredString(cx, cy + 8, "FLOW")
    return P


def arrow(c, ax, ay, bx, by, col=NAVY, lw=2.2, head=7):
    import math
    c.saveState()
    c.setStrokeColor(col)
    c.setFillColor(col)
    c.setLineWidth(lw)
    c.setLineCap(1)
    L = math.hypot(bx - ax, by - ay) or 1
    ux, uy = (bx - ax) / L, (by - ay) / L
    c.line(ax, ay, bx - ux * head * 0.8, by - uy * head * 0.8)
    p = c.beginPath()
    p.moveTo(bx, by)
    p.lineTo(bx - ux * head - uy * head * 0.55, by - uy * head + ux * head * 0.55)
    p.lineTo(bx - ux * head + uy * head * 0.55, by - uy * head - ux * head * 0.55)
    p.close()
    c.drawPath(p, fill=1, stroke=0)
    c.restoreState()


# ------------------------------------------------------------------ pin panel: board pins -> wire -> where it plugs in
def W_(wid, show=None):
    """a wire on this pin; show = 'from' / 'to' forces which end is printed (for wires that share a breadboard strip)."""
    return ("w", wid, show)


def LEG(hole, sub=""):
    return ("leg", hole, sub)


def ON(text):
    return ("on", text)


def NC(text="not used"):
    return ("nc", text)


def other_end(wid, ref, pin=None, show=None):
    w = WIRE[wid]
    (f, fd), (t, td) = ends(w)
    if show == "from":
        return "x", f, fd
    if show == "to":
        return "x", t, td
    if f.startswith(ref + ".") and t.startswith(ref + "."):
        fp, tp = f.split(".", 1)[1], t.split(".", 1)[1]
        return "link", (tp if fp == pin else fp), ""
    if f.startswith(ref + "."):
        return "x", t, td
    if t.startswith(ref + "."):
        return "x", f, fd
    # wire not touching the ref (e.g. a hop shown for context): show to
    return "x", t, td


def ep_words(pt, detail):
    """(main, sub) words for a wire end."""
    h = bb_hole(pt, detail)
    if h:
        if "@" in h:
            return hole_txt(h), ""
        return "breadboard " + h, detail
    if pt.startswith("PB "):
        return "perfboard " + pt[3:], detail
    if "." in pt:
        ref, pin = pt.split(".", 1)
        return "%s %s" % (ref, pin), detail
    return pt, detail


def pin_panel(c, x, y_top, w, ref, groups, board="", bcol=PCB_G, bw=74, sub_h=21, pin_w=None, Lw=64, size=8.6):
    """draw the module (coloured block, pins on its right edge) and one line per connection. groups = [(title, rows)],
    rows = [(pin, [conn, ...])]. Returns y below. Registers the wires."""
    y = y_top
    rows_all = []
    for gt, rows in groups:
        rows_all.append(("G", gt))
        for r in rows:
            rows_all.append(("R", r))
    # height of the block
    hts = []
    for kind, r in rows_all:
        if kind == "G":
            hts.append(13 if r else 0)
        else:
            hts.append(max(1, len(r[1])) * sub_h + 3)
    H = sum(hts)
    yb = y_top - H
    # board block
    c.setFillColor(bcol)
    c.roundRect(x, yb - 2, bw, H + 4, 6, fill=1, stroke=0)
    if board:
        c.saveState()
        c.translate(x + 11, yb + H / 2)
        c.rotate(90)
        c.setFillColor(Color(1, 1, 1, alpha=0.85))
        c.setFont("Black", 8.2 if len(board) < 26 else 7.4)
        c.drawCentredString(0, -3, board)
        c.restoreState()
    xp = x + bw
    xd = xp + Lw + 8                       # destination text starts here
    yy = y_top
    for (kind, r), hgt in zip(rows_all, hts):
        if kind == "G":
            if r:
                c.setFillColor(GREY)
                c.setFont("Bold", 7.4)
                c.drawString(xd, yy - 9.5, r.upper())
            yy -= hgt
            continue
        pin, conns = r
        reg_pin(ref, pin)
        ymid = yy - hgt / 2
        # pin + its label on the board
        c.setFillColor(GOLD)
        c.setStrokeColor(INK)
        c.setLineWidth(0.6)
        c.rect(xp - 5, ymid - 3.6, 7.2, 7.2, fill=1, stroke=1)
        c.setFillColor(WHITE)
        c.setFont("Bold", size if c.stringWidth(pin, "Bold", size) < bw - 30 else size - 1.2)
        c.drawRightString(xp - 8, ymid - size * 0.35, pin)
        n = max(1, len(conns))
        for k, cn in enumerate(conns or [NC()]):
            ys = yy - 2 - sub_h * (k + 0.5) if n > 1 else ymid
            t = cn[0]
            if t == "w":
                wid = cn[1]
                reg_w(wid)
                col = wcol(wid)
                st = wstatus(wid)
                dash = (4, 2.5) if st else None
                if n > 1:
                    wline(c, [(xp + 2, ymid), (xp + 12, ys), (xp + Lw, ys)], col, 2.8, dash)
                else:
                    wline(c, [(xp + 2, ys), (xp + Lw, ys)], col, 2.8, dash)
                wpill(c, xp + Lw * 0.58, ys, wid, col, 7.6)
                kindx, a, b = other_end(wid, ref, pin.split()[-1] if pin else None, cn[2] if len(cn) > 2 else None)
                if kindx == "link":
                    main, subt = "link to %s on the module" % a, stock_txt(WIRE[wid])
                else:
                    main, subt = ep_words(a, b)
                    st_txt = stock_txt(WIRE[wid])
                    subt = (subt + "  |  " if subt else "") + st_txt
                c.setFillColor(INK)
                c.setFont("Bold", size)
                c.drawString(xd, ys + 1.2, main)
                mw = c.stringWidth(main, "Bold", size)
                if st:
                    st_pill(c, xd + mw + 5, ys + 1.2, st, 6.8)
                c.setFillColor(GREY)
                fs = 7.2
                while c.stringWidth(subt, "Body", fs) > x + w - xd and fs > 6.4:
                    fs -= 0.2
                c.setFont("Body", fs)
                c.drawString(xd, ys - 7.6, subt)
            elif t == "leg":
                c.setStrokeColor(HexColor("#777777"))
                c.setLineWidth(1.6)
                c.line(xp + 2, ys, xp + Lw, ys)
                c.setFillColor(HexColor("#555555"))
                c.rect(xp + Lw - 3, ys - 3, 6, 6, fill=1, stroke=0)
                c.setFillColor(INK)
                c.setFont("Bold", size)
                h = cn[1]
                main = ("leg into " + ("perfboard " + h[3:] if h.startswith("PB ") else
                                       (hole_txt(h) if "@" in h else "breadboard " + h)))
                c.drawString(xd, ys + 1.2, main)
                if cn[2]:
                    c.setFillColor(GREY)
                    c.setFont("Body", 7.2)
                    c.drawString(xd, ys - 7.6, cn[2])
            elif t == "on":
                c.setStrokeColor(GREY)
                c.setLineWidth(1)
                c.setDash(2, 2)
                c.line(xp + 2, ys, xp + Lw, ys)
                c.setDash()
                c.setFillColor(GREY)
                c.setFont("Bold", size - 0.4)
                c.drawString(xd, ys - 3, cn[1])
            else:
                c.setFillColor(FADE_T)
                c.setFont("Body", size - 0.6)
                c.drawString(xd, ys - 3, cn[1])
        yy -= hgt
        c.setStrokeColor(LINE)
        c.setLineWidth(0.5)
        c.line(xd, yy + 1, x + w, yy + 1)
    reg_p(ref)
    return yb - 8


# ------------------------------------------------------------------ breadboard drawing (top view, as printed)
def bb_parts():
    parts = defaultdict(list)
    for r in HOLES:
        if r["board"] == "BB" and r["item"].startswith("part leg") and r["ref"]:
            parts[r["ref"]].append((r["hole"].replace("TOP-3V3@", "TOP-3V3@").replace("TOP-GND@", "TOP-GND@"), r["pin_label"], r["status"]))
    return parts


BBP = bb_parts()


def part_status(ref):
    for r in XREF:
        if r["ref"] == ref:
            return r["status"]
    return "OK"


def bb_wires():
    """wires with at least one end on the breadboard: (wid, hole_a or None, hole_b or None)."""
    out = []
    for w in USED:
        (f, fd), (t, td) = ends(w)
        ha, hb = bb_hole(f, fd), bb_hole(t, td)
        if ha or hb:
            out.append((w["wire"], ha, hb))
    return out


BBW = bb_wires()
FLAT_PATH = {"W17": [("f", 6), ("f", 24), ("TOP-3V3", 24)], "W30": [("g", 16), ("g", 25), ("e", 25)],
             "W31": [("h", 19), ("h", 26), ("e", 26)], "W78": [("i", 14), ("i", 27), ("e", 27)]}


def parse_h(h):
    if "@" in h:
        r, col = h.split("@")
        return r, int(col)
    return h[0], int(h[1:])


class BB:
    """breadboard geometry inside a box: columns c0..c1 fill width w; y_top = top edge of the board."""

    def __init__(self, x, y_top, w, c0, c1, above=0.0, pmax=19.0):
        self.c0, self.c1 = c0, c1
        self.p = min(w / (c1 - c0 + 1 + 1.9), pmax)
        self.w = self.p * (c1 - c0 + 1 + 1.9)
        self.x, self.y0 = x, y_top - above
        self.above = above

    def X(self, col):
        return self.x + (col - self.c0 + 1.45) * self.p

    def Y(self, row):
        return self.y0 - BB_ROW_OFF[row] * self.p

    def H(self, h):
        r, col = parse_h(h)
        return self.X(col), self.Y(r)

    @property
    def height(self):
        return 20 * self.p + self.above

    def inside(self, h):
        r, col = parse_h(h)
        return self.c0 - 0.5 <= col <= self.c1 + 0.5


def draw_bb(c, x, y_top, w, c0, c1, hl=(), hl_parts=(), above=0.0, nums=True, fade_rest=True, show_wires=True,
            u3_alt=False, labels=True, rows="all", pmax=19.0):
    """draws the breadboard window; hl = wire ids in colour, hl_parts = refs drawn strong. rows = all / top (rails + a-e)
    / bottom (f-j + rails). Returns the BB geometry (g.drawn = drawn height, g.w = drawn width)."""
    g = BB(x, y_top, w, c0, c1, above * 0, pmax)
    p = g.p
    w = g.w
    ab = above * p
    if rows == "bottom":
        g.y0 = y_top + 10.05 * p
        lo_y, hi_y = g.y0 - 20 * p - 3, y_top
    elif rows == "top":
        g.y0 = y_top - ab
        lo_y, hi_y = g.y0 - 9.85 * p, y_top
    else:
        g.y0 = y_top - ab
        lo_y, hi_y = g.y0 - 20 * p - 3, y_top
    g.lo_y = lo_y
    g.drawn = hi_y - lo_y
    hl = set(hl)
    hl_parts = set(hl_parts)
    xl, xr = g.X(c0) - 1.25 * p, g.X(c1) + 1.25 * p
    yt, yb = g.y0, g.y0 - 20 * p
    c.saveState()
    clip = c.beginPath()
    clip.rect(x - 2, lo_y, w + 4, hi_y - lo_y + 2)
    c.clipPath(clip, stroke=0, fill=0)
    # body
    c.setFillColor(BOARD)
    c.setStrokeColor(HexColor("#B8B2A4"))
    c.setLineWidth(0.8)
    c.roundRect(xl, yb, xr - xl, yt - yb, 0.5 * p, fill=1, stroke=1)
    c.setFillColor(HexColor("#E6E1D5"))
    c.rect(xl + 2, g.Y("e") - 1.45 * p, xr - xl - 4, 1.0 * p, fill=1, stroke=0)
    # rails
    for rail, col in (("TOP-GND", "#2B6CB0"), ("TOP-3V3", "#C53030"), ("BOT-5V", "#C53030"), ("BOT-GND", "#2B6CB0")):
        yr = g.Y(rail)
        off = {"TOP-GND": 0.55, "TOP-3V3": -0.55, "BOT-5V": 0.55, "BOT-GND": -0.55}[rail] * p
        c.setStrokeColor(HexColor(col))
        c.setLineWidth(0.9)
        lo, hi = max(c0, 1.5), min(c1, 61.5)
        if lo <= 31:
            c.line(g.X(lo), yr + off, g.X(min(hi, 31.0)), yr + off)
        if hi >= 32:
            c.line(g.X(max(lo, 32.0)), yr + off, g.X(hi), yr + off)
        if c0 <= 31.5 <= c1:
            c.setStrokeColor(HexColor("#B3261E"))
            c.setLineWidth(1.2)
            c.line(g.X(31.5), yr - 0.5 * p, g.X(31.5), yr + 0.5 * p)
        for cc in RAIL_COLS:
            if c0 - 0.5 <= cc <= c1 + 0.5:
                c.setFillColor(HOLE)
                c.rect(g.X(cc) - 0.11 * p, yr - 0.11 * p, 0.22 * p, 0.22 * p, fill=1, stroke=0)
    for cc in range(c0, c1 + 1):
        for r in "abcdefghij":
            c.setFillColor(HOLE)
            c.rect(g.X(cc) - 0.11 * p, g.Y(r) - 0.11 * p, 0.22 * p, 0.22 * p, fill=1, stroke=0)
    fs = max(7.0, min(7.8, p * 0.42))
    if nums:
        c.setFont("Body", fs)
        c.setFillColor(GREY)
        for cc in range(c0, c1 + 1):
            if p >= 14 or cc % 5 == 0 or cc == 1:
                c.drawCentredString(g.X(cc), g.Y("TOP-GND") + 0.75 * p, str(cc))
                c.drawCentredString(g.X(cc), g.Y("BOT-GND") - 1.15 * p, str(cc))
        c.setFont("Bold", fs)
        for r in "abcdefghij":
            c.drawCentredString(xl + 0.55 * p, g.Y(r) - fs * 0.35, r)
            c.drawCentredString(xr - 0.55 * p, g.Y(r) - fs * 0.35, r)
        c.setFont("Bold", 7)
        for rail, t, col in (("TOP-GND", "GND", "#2B6CB0"), ("TOP-3V3", "3V3", "#C53030"), ("BOT-5V", "5V", "#C53030"),
                             ("BOT-GND", "GND", "#2B6CB0")):
            c.setFillColor(HexColor(col))
            c.drawCentredString(xl + 0.75 * p, g.Y(rail) - fs * 0.35, t)
    # ---- parts
    for ref, legs in BBP.items():
        strong = (not fade_rest) or ref in hl_parts
        draw_bb_part(c, g, ref, legs, strong, u3_alt)
    # ---- wires
    if show_wires:
        order = sorted(BBW, key=lambda t: (t[0] in hl))
        for wid, ha, hb in order:
            draw_bb_wire(c, g, wid, ha, hb, wid in hl or not fade_rest, nums=labels)
    c.restoreState()
    return g


def draw_bb_part(c, g, ref, legs, strong, u3_alt=False):
    p = g.p
    st = part_status(ref)
    edge = STC[st][0] if st in STC else INK
    a = 1.0 if strong else 0.35
    if ref == "U1":
        x1, x2 = g.X(2.85), g.X(23.15)
        y1, y2 = g.Y("b") + 0.57 * p, g.Y("j") - 0.57 * p
        c.setFillColor(Color(0.12, 0.16, 0.22, alpha=0.16 if strong else 0.07))
        c.setStrokeColor(Color(0.12, 0.16, 0.22, alpha=a))
        c.setLineWidth(1.0)
        c.roundRect(x1, y2, x2 - x1, y1 - y2, 0.3 * p, fill=1, stroke=1)
        c.setFillColor(Color(0.79, 0.81, 0.84, alpha=a))
        c.roundRect(x1 - 0.5 * p, (y1 + y2) / 2 - 0.75 * p, 0.9 * p, 1.5 * p, 0.15 * p, fill=1, stroke=0)
        if g.c0 <= 13 <= g.c1:
            c.setFillColor(Color(0.1, 0.1, 0.12, alpha=a))
            c.setFont("Bold", max(6.5, min(9, p * 0.5)))
            c.drawCentredString((max(x1, g.x) + min(x2, g.x + g.w)) / 2, g.Y("d") - p * 0.2, "U1  ESP32 DevKit V1  (USB end toward column 1)")
        for k, pin in enumerate(ESP_TOP):
            xx = g.X(6 + k)
            used = k in (1, 5, 6, 7, 8, 9, 10, 11)
            c.setFillColor(Color(0.91, 0.73, 0.14, alpha=a) if used else Color(0.85, 0.85, 0.85, alpha=a))
            c.rect(xx - 0.3 * p, g.Y("b") - 0.3 * p, 0.6 * p, 0.6 * p, fill=1, stroke=0)
            if p >= 15:
                c.setFillColor(Color(0.1, 0.1, 0.12, alpha=a if used else a * 0.6))
                c.setFont("Bold" if used else "Body", 7)
                c.drawCentredString(xx, g.Y("c") - 0.15 * p, pin.replace("D", "") if used and pin != "GND" else pin)
        for k, pin in enumerate(ESP_BOT):
            xx = g.X(6 + k)
            used = k in (0, 8, 10, 13)
            c.setFillColor(Color(0.91, 0.73, 0.14, alpha=a) if used else Color(0.85, 0.85, 0.85, alpha=a))
            c.rect(xx - 0.3 * p, g.Y("j") - 0.3 * p, 0.6 * p, 0.6 * p, fill=1, stroke=0)
            if p >= 15:
                c.setFillColor(Color(0.1, 0.1, 0.12, alpha=a if used else a * 0.6))
                c.setFont("Bold" if used else "Body", 7)
                c.drawCentredString(xx, g.Y("i") - 0.15 * p, pin.replace("D", "") if used and pin != "3V3" else pin)
        return
    if ref == "U3":
        hv = "h" if u3_alt else "g"
        x1, x2 = g.X(35.45), g.X(41.55)
        c.setFillColor(Color(0.85, 0.92, 0.88, alpha=0.95 if strong else 0.45))
        c.setStrokeColor(Color(0.1, 0.1, 0.1, alpha=a))
        c.setLineWidth(0.9)
        c.roundRect(x1, g.Y(hv) - 0.55 * p, x2 - x1, g.Y("e") - g.Y(hv) + 1.1 * p, 0.25 * p, fill=1, stroke=1)
        c.setFillColor(Color(0.1, 0.1, 0.12, alpha=a))
        c.setFont("Bold", max(7.0, min(8.5, p * 0.42)))
        if g.c0 <= 36 and g.c1 >= 41:
            c.drawCentredString((x1 + x2) / 2, (g.Y("e") + g.Y(hv)) / 2 - 3, "U3 level converter" if p >= 14 else "U3")
        fs = 7.0 if p >= 14 else 0
        for k, (lv, hvn) in enumerate(zip(["LV1", "LV2", "LV", "GND", "LV3", "LV4"], ["HV1", "HV2", "HV", "GND", "HV3", "HV4"])):
            xx = g.X(36 + k)
            for row, t, dy in (("e", lv, -0.95), (hv, hvn, 0.6)):
                c.setFillColor(Color(0.91, 0.73, 0.14, alpha=a))
                c.rect(xx - 0.27 * p, g.Y(row) - 0.27 * p, 0.54 * p, 0.54 * p, fill=1, stroke=0)
                if fs:
                    c.setFillColor(Color(0.1, 0.1, 0.12, alpha=a))
                    c.setFont("Bold", fs)
                    c.drawCentredString(xx, g.Y(row) + dy * p - (0 if dy < 0 else fs * 0.6), t)
        return
    if ref == "Q1":
        pts = [g.H(h) for h, _, _ in legs]
        xs = [q[0] for q in pts]
        y = pts[0][1]
        c.setFillColor(Color(0.13, 0.13, 0.15, alpha=a))
        p2 = c.beginPath()
        r = (max(xs) - min(xs)) / 2 + 0.45 * p
        cx = (max(xs) + min(xs)) / 2
        p2.moveTo(cx - r, y - 0.05 * p)
        p2.arcTo(cx - r, y - 0.05 * p + r * 0.9, cx + r, y - 0.05 * p - r * 0.9, startAng=180, extent=180)
        p2.close()
        c.drawPath(p2, fill=1, stroke=0)
        for (h, lab, _), (xx, yy) in zip(legs, pts):
            c.setFillColor(Color(0.85, 0.65, 0.1, alpha=a))
            c.rect(xx - 0.2 * p, yy - 0.2 * p, 0.4 * p, 0.4 * p, fill=1, stroke=0)
            if p >= 14:
                c.setFillColor(WHITE if strong else Color(1, 1, 1, alpha=0.5))
                c.setFont("Bold", 7)
                c.drawCentredString(xx, yy - 0.75 * p, lab)
        c.setFillColor(Color(0.1, 0.1, 0.12, alpha=a))
        c.setFont("Bold", max(7.0, min(8.5, p * 0.45)))
        c.drawString(max(xs) + 0.65 * p, y - 0.55 * p, "Q1")
        return
    # two-leg parts: resistors / capacitors
    (h1, _, _), (h2, _, _) = legs[0], legs[1]
    (xa, ya), (xb, yb) = g.H(h1), g.H(h2)
    c.setStrokeColor(Color(0.45, 0.45, 0.45, alpha=a))
    c.setLineWidth(1.0)
    dash = st in ("HOLD", "DNP")
    c.line(xa, ya, xb, yb)
    import math
    L = math.hypot(xb - xa, yb - ya) or 1
    ux, uy = (xb - xa) / L, (yb - ya) / L
    cx, cy = (xa + xb) / 2, (ya + yb) / 2
    if ref.startswith("R"):
        ln, wd, fill = min(L * 0.62, 2.6 * p), 0.62 * p, HexColor("#E9D8B4")
    else:
        ln, wd, fill = min(L * 0.45, 1.1 * p), 0.8 * p, HexColor("#F2D46B")
    c.saveState()
    c.translate(cx, cy)
    c.rotate(math.degrees(math.atan2(uy, ux)))
    c.setFillColor(Color(fill.red, fill.green, fill.blue, alpha=a if not dash else 0.45))
    c.setStrokeColor(Color(edge.red, edge.green, edge.blue, alpha=a))
    c.setLineWidth(0.8)
    if dash:
        c.setDash(2, 1.5)
    c.roundRect(-ln / 2, -wd / 2, ln, wd, wd / 2.2, fill=1, stroke=1)
    c.restoreState()
    for xx, yy in ((xa, ya), (xb, yb)):
        c.setFillColor(Color(0.33, 0.33, 0.33, alpha=a))
        c.circle(xx, yy, 0.16 * p, fill=1, stroke=0)
    lab = ref + (" " + st if st in ("HOLD", "OPTIONAL") else "")
    if p < 13 and st in STC:
        return
    c.setFillColor(Color(edge.red, edge.green, edge.blue, alpha=a))
    c.setFont("Bold", max(7.0, min(8.0, p * 0.4)))
    vertical = abs(uy) > abs(ux)
    if vertical and ref in ("R9", "R6"):
        c.drawRightString(cx - 0.5 * p, cy - 3, lab)
    elif vertical:
        c.drawString(cx + 0.5 * p, cy - 3, lab)
    else:
        c.drawCentredString(cx, cy + 0.5 * p, lab)


def draw_bb_wire(c, g, wid, ha, hb, strong, nums=True):
    p = g.p
    col = wcol(wid)
    st = wstatus(wid)
    dash = (3, 2) if st else None
    lc = col if strong else FADE
    lw = (0.30 if strong else 0.2) * p
    r = 0.43 * p
    num = wid[1:] if nums and p >= 13 else None
    w = WIRE[wid]
    if ha and hb:
        pa, pb = g.H(ha), g.H(hb)
        if wid in FLAT_PATH:
            pts = [g.H("%s%d" % (rr, cc)) if len(rr) == 1 else g.H("%s@%d" % (rr, cc)) for rr, cc in FLAT_PATH[wid]]
            wline(c, pts, lc, lw * 0.9, dash or (None if strong else None))
        elif w["kind"] == "jumper" and w["stock"].startswith("M-M"):
            top = g.Y("TOP-GND") + (1.6 + 0.045 * abs(pa[0] - pb[0]) / p) * p
            wcurve(c, pa, pb, (pa[0], top + 0.4 * p), (pb[0], top + 0.4 * p), lc, lw * 0.8, dash)
        else:
            wline(c, [pa, pb], lc, lw, dash)
        for q in (pa, pb):
            disc(c, q[0], q[1], r, col, num, fade=not strong, dash=bool(st))
    else:
        h = ha or hb
        q = g.H(h)
        disc(c, q[0], q[1], r, col, num, fade=not strong, dash=bool(st))


# ------------------------------------------------------------------ perfboard (component side, seen from above)
class PBG:
    def __init__(self, x, y_top, w):
        self.p = w / 26.0
        self.x, self.y = x, y_top

    def X(self, col):                       # column 1 on the RIGHT (toward the DC jack, +X)
        return self.x + (24 - col + 1.5) * self.p

    def Y(self, row):                       # row A at the TOP (toward the control panel, +Y)
        return self.y - (PB_ROWS.index(row) + 1.5) * self.p

    def H(self, h):
        return self.X(int(h[1:])), self.Y(h[0])


def draw_pb(c, x, y_top, w, hl=None, labels=True):
    g = PBG(x, y_top, w)
    p = g.p
    W, Hh = 26 * p, 20 * p
    c.setFillColor(HexColor("#EFE3C3"))
    c.setStrokeColor(HexColor("#B9A77A"))
    c.setLineWidth(1)
    c.roundRect(x, y_top - Hh, W, Hh, 0.4 * p, fill=1, stroke=1)
    for r in PB_ROWS:
        for col in range(1, 25):
            xx, yy = g.X(col), g.Y(r)
            c.setFillColor(WHITE)
            c.setStrokeColor(HexColor("#C9B98E"))
            c.setLineWidth(0.5)
            c.circle(xx, yy, 0.2 * p, fill=1, stroke=1)
    c.setFillColor(GREY)
    c.setFont("Bold", 7.2)
    for r in PB_ROWS:
        c.drawCentredString(x + 0.6 * p, g.Y(r) - 2.5, r)
        c.drawCentredString(x + W - 0.6 * p, g.Y(r) - 2.5, r)
    c.setFont("Body", 7)
    for col in range(1, 25):
        c.drawCentredString(g.X(col), y_top - 0.7 * p, str(col))
        c.drawCentredString(g.X(col), y_top - Hh + 0.35 * p, str(col))
    # tracks (solder bridges)
    for name, holes in PB_TRACKS.items():
        colk, st = TRACK_STYLE[name]
        k = WC[colk]
        hs = set(holes)
        c.saveState()
        c.setStrokeColor(Color(k.red, k.green, k.blue, alpha=0.55 if not st else 0.35))
        c.setLineWidth(0.42 * p)
        c.setLineCap(1)
        if st:
            c.setDash(0.5 * p, 0.35 * p)
        for h in holes:
            r, col = h[0], int(h[1:])
            for nb in ("%s%d" % (r, col + 1), "%s%d" % (PB_ROWS[min(17, PB_ROWS.index(r) + 1)], col)):
                if nb in hs and nb != h:
                    (xa, ya), (xb, yb) = g.H(h), g.H(nb)
                    c.line(xa, ya, xb, yb)
        if len(holes) == 1:
            pass
        c.restoreState()
    # parts
    def body_rect(h1, h2, wd, fill, edge=INK, dash=False, rad=2):
        (xa, ya), (xb, yb) = g.H(h1), g.H(h2)
        x0, x1 = min(xa, xb) - wd / 2, max(xa, xb) + wd / 2
        y0, y1 = min(ya, yb) - wd / 2, max(ya, yb) + wd / 2
        c.saveState()
        c.setFillColor(fill)
        c.setStrokeColor(edge)
        c.setLineWidth(1)
        if dash:
            c.setDash(3, 2)
        c.roundRect(x0, y0, x1 - x0, y1 - y0, rad, fill=1, stroke=1)
        c.restoreState()
        return x0, y0, x1, y1
    # F1 holder A3-C12, pins B3 / B12
    x0, y0, x1, y1 = body_rect("A3", "C12", 0.8 * p, HexColor("#2A2D33"))
    xa, ya = g.H("B3")
    xb, yb = g.H("B12")
    c.setFillColor(HexColor("#DDE6EE"))
    c.roundRect(min(xa, xb) + 0.4 * p, ya - 0.32 * p, abs(xb - xa) - 0.8 * p, 0.64 * p, 0.3 * p, fill=1, stroke=0)
    c.setFillColor(HexColor("#B0B6BE"))
    for xx in (min(xa, xb) + 0.4 * p, max(xa, xb) - 1.3 * p):
        c.rect(xx, ya - 0.34 * p, 0.9 * p, 0.68 * p, fill=1, stroke=0)
    # D1 body F7-F11, band at the F6 end (cathode)
    xa, ya = g.H("F6")
    xb, yb = g.H("F12")
    c.setStrokeColor(HexColor("#888888"))
    c.setLineWidth(1.2)
    c.line(xa, ya, xb, yb)
    x0, y0, x1, y1 = body_rect("F7", "F11", 0.62 * p, HexColor("#1E1E1E"), rad=3)
    c.setFillColor(HexColor("#C9CED6"))
    bx = max(x0, x1) - 0.55 * p                # cathode band toward F6 (column 6 is right of 7..11)
    c.rect(bx, y0, 0.32 * p, y1 - y0, fill=1, stroke=0)
    # C1 radial at H16 (+) / H17 (-)
    xa, ya = g.H("H16")
    xb, yb = g.H("H17")
    cx, cy = (xa + xb) / 2, ya - 0.05 * p
    c.setFillColor(HexColor("#1F3A5F"))
    c.setStrokeColor(INK)
    c.circle(cx, cy, 0.95 * p, fill=1, stroke=1)
    c.setFillColor(HexColor("#C9CED6"))
    c.rect(xb - 0.25 * p, cy - 0.85 * p, 0.32 * p, 1.7 * p, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.setFont("Black", 8)
    c.drawCentredString(xa + 0.05 * p, cy - 3, "+")
    # J2 header E19-E22
    for k, h in enumerate(["E19", "E20", "E21", "E22"]):
        xx, yy = g.H(h)
        c.setFillColor(HexColor("#1E1E1E"))
        c.rect(xx - 0.45 * p, yy - 0.45 * p, 0.9 * p, 0.9 * p, fill=1, stroke=0)
        c.setFillColor(GOLD)
        c.rect(xx - 0.15 * p, yy - 0.15 * p, 0.3 * p, 0.3 * p, fill=1, stroke=0)
        c.setFillColor(INK)
        c.setFont("Black", 7.4)
        c.drawCentredString(xx, yy + 0.62 * p, str(k + 1))
    # J4 (optional) M22-M24
    for h, t in (("M22", "B"), ("M23", "R"), ("M24", "O")):
        xx, yy = g.H(h)
        c.saveState()
        c.setStrokeColor(OPTB)
        c.setDash(2, 1.5)
        c.setFillColor(HexColor("#DCE7F3"))
        c.rect(xx - 0.45 * p, yy - 0.45 * p, 0.9 * p, 0.9 * p, fill=1, stroke=1)
        c.restoreState()
        c.setFillColor(OPTB)
        c.setFont("Bold", 7)
        c.drawCentredString(xx, yy - 2.4, t)
    # R7 (H8-L8) and R8 (L12-P12): HOLD, holes stay empty
    for a_, b_, lab in (("H8", "L8", "R7"), ("L12", "P12", "R8")):
        (xa, ya), (xb, yb) = g.H(a_), g.H(b_)
        c.saveState()
        c.setStrokeColor(AMBER)
        c.setDash(2, 1.5)
        c.setLineWidth(0.9)
        c.setFillColor(Color(1, 0.94, 0.82, alpha=0.7))
        c.roundRect(xa - 0.3 * p, yb + 0.45 * p, 0.6 * p, ya - yb - 0.9 * p, 0.25 * p, fill=1, stroke=1)
        c.restoreState()
        c.setFillColor(AMBER)
        c.setFont("Bold", 7)
        c.drawString(xa + 0.45 * p, (ya + yb) / 2 - 2.5, lab)
    # wire ends
    for w in USED:
        for pt in (w["from"], w["to"]):
            h = pb_hole(pt)
            if h:
                xx, yy = g.H(h)
                strong = hl is None or w["wire"] in hl
                disc(c, xx, yy, 0.47 * p, wcol(w["wire"]), w["wire"][1:], fade=not strong, dash=bool(wstatus(w["wire"])))
    return g


# ------------------------------------------------------------------ small vector icons (what you need)
def _rr(c, x, y, w, h, fill, r=3, stroke=None, lw=0.8):
    c.setFillColor(fill)
    if stroke is not None:
        c.setStrokeColor(stroke)
        c.setLineWidth(lw)
    c.roundRect(x, y, w, h, r, fill=1, stroke=1 if stroke is not None else 0)


def _pins(c, x, y, n, step=4.2, horiz=True):
    for k in range(n):
        c.setFillColor(GOLD)
        if horiz:
            c.rect(x + k * step, y, 2.4, 2.4, fill=1, stroke=0)
        else:
            c.rect(x, y + k * step, 2.4, 2.4, fill=1, stroke=0)


def ic_board(c, cx, cy, w, h, col, pins=6, chip=True, extra=None):
    _rr(c, cx - w / 2, cy - h / 2, w, h, col, 2.5, INK, 0.6)
    if chip:
        _rr(c, cx - w * 0.18, cy - h * 0.15, w * 0.36, h * 0.36, PCB_K, 1)
    if pins:
        _pins(c, cx - (pins - 1) * 2.1 - 1.2, cy + h / 2 - 5, pins)
    if extra:
        extra(c, cx, cy, w, h)


def ic_wire(c, x0, y0, x1, y1, col, lw=2.4):
    wcurve(c, (x0, y0), (x1, y1), (x0 + (x1 - x0) * 0.35, y0 + 14), (x0 + (x1 - x0) * 0.65, y1 - 14), col, lw)


ICONS = {}


def icon(name):
    def deco(f):
        ICONS[name] = f
        return f
    return deco


@icon("esp32")
def _(c, cx, cy):
    _rr(c, cx - 34, cy - 12, 68, 24, HexColor("#1D2B44"), 2.5, INK, 0.6)
    _rr(c, cx - 8, cy - 8, 26, 16, HexColor("#B9BEC6"), 1.5)
    _rr(c, cx - 40, cy - 5, 8, 10, HexColor("#C9CED6"), 1)
    _pins(c, cx - 30, cy + 8, 15, 4.1)
    _pins(c, cx - 30, cy - 10.5, 15, 4.1)


@icon("breadboard")
def _(c, cx, cy):
    _rr(c, cx - 36, cy - 16, 72, 32, WHITE, 2, HexColor("#B8B2A4"))
    for k in range(14):
        for r in range(6):
            c.setFillColor(HOLE)
            c.rect(cx - 31 + k * 4.6, cy - 9 + r * 3.6, 1.4, 1.4, fill=1, stroke=0)
    c.setStrokeColor(HexColor("#C53030"))
    c.line(cx - 32, cy + 13, cx + 32, cy + 13)
    c.setStrokeColor(HexColor("#2B6CB0"))
    c.line(cx - 32, cy - 13, cx + 32, cy - 13)


@icon("perfboard")
def _(c, cx, cy):
    _rr(c, cx - 30, cy - 20, 60, 40, HexColor("#EFE3C3"), 2, HexColor("#B9A77A"))
    for k in range(9):
        for r in range(6):
            c.setFillColor(WHITE)
            c.circle(cx - 25 + k * 6.2, cy - 15 + r * 6, 1.1, fill=1, stroke=0)


@icon("lm2596")
def _(c, cx, cy):
    _rr(c, cx - 30, cy - 15, 60, 30, PCB_B, 2.5, INK, 0.6)
    c.setFillColor(HexColor("#222222"))
    c.circle(cx - 6, cy, 9, fill=1, stroke=0)
    _rr(c, cx + 10, cy - 7, 9, 14, HexColor("#3E7CC9"), 1, INK, 0.5)
    c.setFillColor(GOLD)
    c.circle(cx + 14.5, cy + 3, 1.8, fill=1, stroke=0)
    for xx in (cx - 27, cx + 23):
        c.setFillColor(HexColor("#D0D4DA"))
        c.circle(xx + 2, cy + 9, 2.2, fill=1, stroke=0)
        c.circle(xx + 2, cy - 9, 2.2, fill=1, stroke=0)


@icon("ina219")
def _(c, cx, cy):
    ic_board(c, cx, cy, 44, 34, PCB_P, 6, True)
    _rr(c, cx - 20, cy - 16, 14, 8, HexColor("#2E6FD8"), 1)


@icon("bmp280")
def _(c, cx, cy):
    ic_board(c, cx, cy, 34, 26, PCB_P, 6, False)
    _rr(c, cx - 4, cy - 6, 8, 8, HexColor("#D9D9D9"), 1)


@icon("hx711")
def _(c, cx, cy):
    ic_board(c, cx, cy, 46, 28, PCB_G, 4, True)


@icon("loadcell")
def _(c, cx, cy):
    _rr(c, cx - 34, cy - 6, 56, 12, HexColor("#C8CDD3"), 1.5, HexColor("#8A9098"))
    c.setFillColor(WHITE)
    c.circle(cx - 6, cy, 3.2, fill=1, stroke=0)
    c.circle(cx + 4, cy, 3.2, fill=1, stroke=0)
    for k, col in enumerate(("red", "black", "green", "white")):
        wline(c, [(cx + 22, cy - 3 + k * 2), (cx + 34, cy - 10 + k * 6)], col, 1.4)


@icon("mpu6050")
def _(c, cx, cy):
    ic_board(c, cx, cy, 40, 28, PCB_B, 8, True)


@icon("levelconv")
def _(c, cx, cy):
    ic_board(c, cx, cy, 34, 30, HexColor("#2F8F7A"), 6, False)
    _pins(c, cx - 11.7, cy - 13, 6)


@icon("lcd")
def _(c, cx, cy):
    _rr(c, cx - 36, cy - 17, 72, 34, HexColor("#2E7D4F"), 2, INK, 0.6)
    _rr(c, cx - 29, cy - 9, 58, 18, HexColor("#9CC48A"), 1)
    for k in range(16):
        c.setFillColor(HexColor("#7FAA6E"))
        c.rect(cx - 27 + k * 3.5, cy + 1, 2.6, 5, fill=1, stroke=0)
        c.rect(cx - 27 + k * 3.5, cy - 7, 2.6, 5, fill=1, stroke=0)


@icon("fan")
def _(c, cx, cy):
    _rr(c, cx - 20, cy - 20, 40, 40, HexColor("#2A2D33"), 3)
    c.setFillColor(HexColor("#4A4E57"))
    c.circle(cx, cy, 16, fill=1, stroke=0)
    c.setFillColor(HexColor("#2A2D33"))
    c.circle(cx, cy, 6, fill=1, stroke=0)
    for k in range(4):
        wline(c, [(cx + 21, cy - 8 + k * 2.5), (cx + 34, cy - 14 + k * 4)], ["black", "yellow", "green", "blue"][k], 1.3)


@icon("adapter")
def _(c, cx, cy):
    _rr(c, cx - 30, cy - 12, 26, 24, HexColor("#2A2D33"), 3)
    c.setStrokeColor(HexColor("#2A2D33"))
    c.setLineWidth(2)
    p = c.beginPath()
    p.moveTo(cx - 4, cy)
    p.curveTo(cx + 10, cy + 14, cx + 18, cy - 14, cx + 26, cy)
    c.drawPath(p, stroke=1, fill=0)
    _rr(c, cx + 24, cy - 3, 9, 6, HexColor("#888888"), 1)


@icon("jack")
def _(c, cx, cy):
    _rr(c, cx - 14, cy - 12, 28, 24, HexColor("#2A2D33"), 2)
    c.setFillColor(HexColor("#555A63"))
    c.circle(cx - 14, cy, 5, fill=1, stroke=0)
    for xx in (cx + 2, cx + 9):
        c.setFillColor(HexColor("#2F6FD0"))
        c.rect(xx - 3, cy + 6, 6, 9, fill=1, stroke=0)
        c.setFillColor(HexColor("#C0C4CA"))
        c.circle(xx, cy + 12, 1.8, fill=1, stroke=0)


@icon("servo")
def _(c, cx, cy):
    _rr(c, cx - 18, cy - 10, 36, 20, HexColor("#2E6FD8"), 2)
    c.setFillColor(WHITE)
    c.circle(cx + 9, cy + 3, 4.5, fill=1, stroke=0)
    for k, col in enumerate(("brown", "red", "orange")):
        wline(c, [(cx - 18, cy - 4 + k * 3), (cx - 30, cy - 10 + k * 5)], col, 1.3)


@icon("fuse")
def _(c, cx, cy):
    _rr(c, cx - 26, cy - 8, 52, 16, HexColor("#2A2D33"), 2)
    _rr(c, cx - 18, cy - 4, 36, 8, HexColor("#DDE6EE"), 4)
    c.setFillColor(HexColor("#B0B6BE"))
    c.rect(cx - 18, cy - 4, 6, 8, fill=1, stroke=0)
    c.rect(cx + 12, cy - 4, 6, 8, fill=1, stroke=0)


@icon("diode")
def _(c, cx, cy):
    c.setStrokeColor(HexColor("#888888"))
    c.setLineWidth(1.3)
    c.line(cx - 28, cy, cx + 28, cy)
    _rr(c, cx - 11, cy - 5, 22, 10, HexColor("#1E1E1E"), 4)
    c.setFillColor(HexColor("#C9CED6"))
    c.rect(cx + 5, cy - 5, 3, 10, fill=1, stroke=0)


@icon("resistor")
def _(c, cx, cy):
    c.setStrokeColor(HexColor("#888888"))
    c.setLineWidth(1.2)
    c.line(cx - 26, cy, cx + 26, cy)
    _rr(c, cx - 12, cy - 4.5, 24, 9, HexColor("#8FB7E0"), 4)
    for k, col in enumerate(("#8B5A2B", "#1E1E1E", "#F28E2B", "#D4AF37")):
        c.setFillColor(HexColor(col))
        c.rect(cx - 8 + k * 4.5, cy - 4.5, 2, 9, fill=1, stroke=0)


@icon("ceramic")
def _(c, cx, cy):
    c.setStrokeColor(HexColor("#888888"))
    c.setLineWidth(1.2)
    c.line(cx - 3, cy - 14, cx - 3, cy)
    c.line(cx + 3, cy - 14, cx + 3, cy)
    c.setFillColor(HexColor("#F2D46B"))
    c.circle(cx, cy + 3, 7, fill=1, stroke=0)


@icon("electrolytic")
def _(c, cx, cy):
    c.setStrokeColor(HexColor("#888888"))
    c.setLineWidth(1.2)
    c.line(cx - 3, cy - 18, cx - 3, cy - 8)
    c.line(cx + 3, cy - 18, cx + 3, cy - 8)
    _rr(c, cx - 8, cy - 9, 16, 24, HexColor("#1F3A5F"), 3)
    c.setFillColor(HexColor("#C9CED6"))
    c.rect(cx + 3, cy - 9, 3.5, 24, fill=1, stroke=0)


@icon("transistor")
def _(c, cx, cy):
    c.setStrokeColor(HexColor("#888888"))
    c.setLineWidth(1.2)
    for dx in (-5, 0, 5):
        c.line(cx + dx, cy - 16, cx + dx, cy - 4)
    p = c.beginPath()
    p.moveTo(cx - 10, cy - 4)
    p.lineTo(cx + 10, cy - 4)
    p.lineTo(cx + 10, cy + 6)
    p.curveTo(cx + 10, cy + 16, cx - 10, cy + 16, cx - 10, cy + 6)
    p.close()
    c.setFillColor(HexColor("#1E1E1E"))
    c.drawPath(p, fill=1, stroke=0)


@icon("pot")
def _(c, cx, cy):
    c.setFillColor(HexColor("#2F6FD0"))
    c.circle(cx, cy, 12, fill=1, stroke=0)
    c.setFillColor(HexColor("#B0B6BE"))
    c.circle(cx, cy, 5, fill=1, stroke=0)
    c.setStrokeColor(HexColor("#888888"))
    c.setLineWidth(1.4)
    for dx in (-7, 0, 7):
        c.line(cx + dx, cy - 12, cx + dx, cy - 20)


@icon("switch")
def _(c, cx, cy):
    _rr(c, cx - 14, cy - 10, 28, 20, HexColor("#1E1E1E"), 2)
    _rr(c, cx - 9, cy - 6, 18, 12, HexColor("#D7263D"), 2)
    c.setFillColor(WHITE)
    c.setFont("Bold", 6.5)
    c.drawCentredString(cx - 4, cy - 2, "I")
    c.drawCentredString(cx + 4, cy - 2, "O")


@icon("ntc")
def _(c, cx, cy):
    c.setStrokeColor(HexColor("#888888"))
    c.setLineWidth(1.0)
    c.line(cx - 26, cy, cx + 26, cy)
    _rr(c, cx - 6, cy - 3.5, 12, 7, HexColor("#D6E6EE"), 3, HexColor("#7A8A96"))
    c.setFillColor(HexColor("#B3261E"))
    c.circle(cx, cy, 1.8, fill=1, stroke=0)


@icon("header")
def _(c, cx, cy):
    _rr(c, cx - 32, cy - 3, 64, 6, HexColor("#1E1E1E"), 0.5)
    for k in range(15):
        c.setFillColor(GOLD)
        c.rect(cx - 30 + k * 4.2, cy - 9, 1.2, 18, fill=1, stroke=0)


@icon("standoff")
def _(c, cx, cy):
    c.setFillColor(HexColor("#B0B6BE"))
    c.rect(cx - 2, cy - 14, 4, 28, fill=1, stroke=0)
    for yy in (cy - 6, cy + 2, cy + 9):
        c.rect(cx - 6, yy, 12, 4, fill=1, stroke=0)
    c.circle(cx, cy + 16, 6, fill=1, stroke=0)


@icon("mf")
def _(c, cx, cy):
    ic_wire(c, cx - 26, cy - 6, cx + 22, cy + 6, "blue")
    _rr(c, cx - 34, cy - 9, 10, 6, HexColor("#1E1E1E"), 1)
    c.setFillColor(HexColor("#C0C4CA"))
    c.rect(cx + 22, cy + 5, 9, 2, fill=1, stroke=0)
    _rr(c, cx + 16, cy + 3, 7, 6, HexColor("#1E1E1E"), 1)


@icon("mm")
def _(c, cx, cy):
    ic_wire(c, cx - 22, cy - 6, cx + 22, cy + 6, "yellow")
    for xx, yy, d in ((cx - 22, cy - 6, -1), (cx + 22, cy + 6, 1)):
        _rr(c, xx - 3.5, yy - 3, 7, 6, HexColor("#1E1E1E"), 1)
        c.setFillColor(HexColor("#C0C4CA"))
        c.rect(xx + (3.5 if d > 0 else -12.5), yy - 1, 9, 2, fill=1, stroke=0)


@icon("ukit")
def _(c, cx, cy):
    for k, (col, L) in enumerate((("orange", 12), ("yellow", 20), ("green", 30), ("blue", 40))):
        y = cy - 12 + k * 7
        wline(c, [(cx - L / 2, y - 4), (cx - L / 2, y), (cx + L / 2, y), (cx + L / 2, y - 4)], col, 2.0)


@icon("silicone")
def _(c, cx, cy):
    for col, dy in (("red", 4), ("black", -4)):
        c.setStrokeColor(WC[col])
        c.setLineWidth(2.2)
        for k in range(3):
            c.ellipse(cx - 22 + k * 4, cy + dy - 8, cx + 4 + k * 4, cy + dy + 8, stroke=1, fill=0)


@icon("usb")
def _(c, cx, cy):
    _rr(c, cx - 30, cy - 5, 14, 10, HexColor("#555A63"), 1.5)
    c.setStrokeColor(HexColor("#555A63"))
    c.setLineWidth(2.2)
    p = c.beginPath()
    p.moveTo(cx - 16, cy)
    p.curveTo(cx - 4, cy + 14, cx + 6, cy - 14, cx + 18, cy)
    c.drawPath(p, stroke=1, fill=0)
    _rr(c, cx + 18, cy - 3, 10, 6, HexColor("#555A63"), 1)


@icon("meter")
def _(c, cx, cy):
    _rr(c, cx - 14, cy - 20, 28, 40, HexColor("#F2B705"), 4, INK, 0.6)
    _rr(c, cx - 10, cy + 6, 20, 10, HexColor("#C9D6C3"), 1)
    c.setFillColor(HexColor("#2A2D33"))
    c.circle(cx, cy - 6, 6.5, fill=1, stroke=0)
    wline(c, [(cx - 6, cy - 20), (cx - 18, cy - 26)], "red", 1.4)
    wline(c, [(cx + 6, cy - 20), (cx + 18, cy - 26)], "black", 1.4)


@icon("iron")
def _(c, cx, cy):
    c.saveState()
    c.translate(cx, cy)
    c.rotate(25)
    _rr(c, -26, -4, 26, 8, HexColor("#2F6FD0"), 3)
    c.setFillColor(HexColor("#B0B6BE"))
    c.rect(0, -2, 16, 4, fill=1, stroke=0)
    p = c.beginPath()
    p.moveTo(16, -2)
    p.lineTo(26, 0)
    p.lineTo(16, 2)
    c.drawPath(p, fill=1, stroke=0)
    c.restoreState()


@icon("tweezers")
def _(c, cx, cy):
    c.setStrokeColor(HexColor("#8A9098"))
    c.setLineWidth(2.2)
    c.line(cx - 24, cy + 3, cx + 22, cy + 1)
    c.line(cx - 24, cy - 3, cx + 22, cy - 1)
    c.setStrokeColor(HexColor("#555A63"))
    c.line(cx - 6, cy + 12, cx + 20, cy - 14)


@icon("glue")
def _(c, cx, cy):
    _rr(c, cx - 22, cy - 2, 30, 14, HexColor("#3C9A5F"), 4)
    _rr(c, cx - 14, cy - 18, 10, 18, HexColor("#3C9A5F"), 3)
    c.setFillColor(HexColor("#B0B6BE"))
    p = c.beginPath()
    p.moveTo(cx + 8, cy + 2)
    p.lineTo(cx + 20, cy + 5)
    p.lineTo(cx + 8, cy + 8)
    c.drawPath(p, fill=1, stroke=0)


@icon("tape")
def _(c, cx, cy):
    c.setFillColor(HexColor("#E6D9B8"))
    c.circle(cx - 8, cy, 13, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.circle(cx - 8, cy, 6, fill=1, stroke=0)
    c.setFillColor(HexColor("#5BA4D9"))
    c.roundRect(cx + 8, cy - 9, 18, 18, 5, fill=1, stroke=0)


@icon("drill")
def _(c, cx, cy):
    c.setFillColor(HexColor("#8A9098"))
    c.rect(cx - 24, cy - 2, 36, 4, fill=1, stroke=0)
    p = c.beginPath()
    p.moveTo(cx + 12, cy - 2)
    p.lineTo(cx + 22, cy)
    p.lineTo(cx + 12, cy + 2)
    c.drawPath(p, fill=1, stroke=0)


def tile(c, x, y, w, h, ico, name, sub="", qty="", st="", scale=None):
    c.setFillColor(WHITE)
    c.setStrokeColor(LINE)
    c.setLineWidth(0.8)
    c.roundRect(x, y, w, h, 5, fill=1, stroke=1)
    s = scale or max(1.0, min(1.8, (h - 44) / 52.0, (w - 10) / 82.0))
    c.saveState()
    c.translate(x + w / 2, y + 36 + (h - 44) / 2)
    c.scale(s, s)
    ICONS[ico](c, 0, 0)
    c.restoreState()
    c.setFillColor(INK)
    fs = 8.4
    while c.stringWidth(name, "Bold", fs) > w - 8 and fs > 7:
        fs -= 0.2
    c.setFont("Bold", fs)
    lines = wrap(c, name, "Bold", fs, w - 8)
    yy = y + 22 if len(lines) == 1 else y + 27
    for ln in lines[:2]:
        c.drawCentredString(x + w / 2, yy, ln)
        yy -= fs * 1.15
    if sub:
        c.setFillColor(GREY)
        c.setFont("Body", 7.2)
        c.drawCentredString(x + w / 2, y + 5, sub)
    if qty:
        c.setFillColor(NAVY)
        c.setFont("Black", 11)
        c.drawRightString(x + w - 5, y + h - 14, qty)
    if st:
        st_pill(c, x + 5, y + h - 12, st, 6.6)


# =================================================================================================== pages
PAGES = []
PNO = {}


def page(key):
    def deco(f):
        PAGES.append((key, f))
        return f
    return deco


def pref(key):
    return "p.%d" % PNO[key]


MAP = [  # (n, short name, where on the tunnel, page key, map anchor)
    (1, "12 V jack J1", "base, +X end, X 657-670 mm", "power_entry", "R10 DC jack screw-terminal adapter"),
    (2, "12 V perfboard", "base segment M03, X 568-638 mm", "perfboard", "R24 Perfboard 70 x 50"),
    (3, "Power switch SW1", "control panel M23, X 440 mm", "power_entry", "R09 Power switch"),
    (4, "LM2596 U2 (5 V)", "base, X 520-563 mm", "lm2596", "R12 LM2596 buck module"),
    (5, "INA219 U7", "base, X 462-488 mm", "ina219", "R13 INA219 module"),
    (6, "Fan + plug", "fan plate M25 at the outlet", "fan", "fan_hub"),
    (7, "Breadboard + ESP32 U1", "base beside the test section, X 290-455 mm", "esp32_place", "R05 ESP32 DevKit V1 30-pin"),
    (8, "Level converter U3", "breadboard, columns 36-41", "i2c_u3", "R16 Logic level converter BSS138 4-ch"),
    (9, "LCD DS1", "behind control panel M23", "lcd", "R07 LCD 1602 + I2C backpack"),
    (10, "Speed knob RV1", "control panel M23, X 400 mm", "panel", "R08 Speed knob"),
    (11, "HX711 U4 + load cell", "inside the balance box", "hx711", "R04 HX711 module"),
    (12, "BMP280 #1 U5", "pod P10, settling chamber +Y wall", "bmp1", U5N),
    (13, "BMP280 #2 U10", "inside the balance box, +Y wall", "bmp2", U10N),
    (14, "MPU6050 U6", "plate P09 on fan saddle S5", "mpu", "R15 MPU6050 GY-521"),
    (15, "Ambient NTC RT1", "lid collar P06, X 274.7 mm", "ntc", "R17 NTC probe"),
    (16, "Heated probe RT2", "lid collar P06, X 289.7 mm", "heated", "R18 NTC probe"),
    (17, "LM2596 U9", "splice plate M04, X 500-543 mm", "servo", U9N),
]
MAP_ST = {14: "OPTIONAL", 16: "HOLD", 17: "OPTIONAL"}
LX, LW = X0, 292                       # left column of a part page
RX = X0 + LW + 16
RW = XR - RX


def part_page(d, big, title, sub, band=NAVY):
    return d.page(title, sub, band=band, big=big)


def where_caption(c, x, y, w, text):
    c.setFillColor(NAVY)
    c.setFont("Black", 9)
    c.drawString(x, y, "WHERE IT SITS")
    return para(c, text, x, y - 11, w, "Body", 8.4, color=INK)


# ------------------------------------------------------------------ front pages
@page("cover")
def pg_cover(d):
    c = d.page("2  ELECTRONICS MANUAL", "ENR206 desktop suction wind tunnel  |  design R3.2")
    reg_i("brief", "cover: what this manual is")
    P = pic(c, "map", X0, 246, 520, 266, flow=True)
    c.setFillColor(INK)
    para(c, "Where every board and sensor sits on the tunnel, and every wire from pin to pin: 88 wires, W01 to W95. "
            "One part per page: a picture of where it goes, then its pins.", X0, 234, 516, "Body", 9.2)
    x, w = 560, XR - 560
    y = sec(c, x, TOP - 8, "FOUR RULES - READ FIRST", RED, 11)
    for t in ["Set the LM2596 to 5.00 V with a meter BEFORE anything is connected to it.",
              "The ESP32 runs on the laptop USB only. Its VIN pin stays EMPTY.",
              "Never put 5 V or 12 V on an ESP32 pin. 12 V stays on the perfboard.",
              "If USB or the firmware stops, the fan runs at FULL speed. SW1 is the stop."]:
        y = warn(c, t, x, y, w, 9.2) - 3
    reg_i("WG p1 safety 1-6", "four rules on the cover (detail on the power pages)")
    y -= 4
    c.setFillColor(ORANGE_D)
    c.setFont("Black", 10)
    c.drawString(x, y, "JOBS TIED TO ASSEMBLY STEPS")
    y -= 6
    for step, t, key in (("C2", "BEFORE C2: prepare both BMP280s; U5's wires through the pod hole, solder, test, then glue.", "bmp1"),
                         ("C7", "BEFORE C7 closes the box: load cell to the HX711; 8 leads out.", "hx711"),
                         ("C9", "AT C9: GY-521 on P09, then its 4 leads.", "mpu")):
        lines = wrap(c, t, "Body", 8.4, w - 46)
        h = len(lines) * 10.6 + 8
        box(c, x, y - h, w, h, PALE, ORANGE)
        c.setFillColor(ORANGE)
        c.roundRect(x + 4, y - h / 2 - 8, 30, 16, 4, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 9)
        c.drawCentredString(x + 19, y - h / 2 - 3, step)
        yy = y - 13
        c.setFillColor(INK)
        c.setFont("Body", 8.4)
        for ln in lines:
            c.drawString(x + 40, yy, ln)
            yy -= 10.6
        c.setFillColor(NAVY)
        c.setFont("Bold", 8.2)
        c.drawRightString(x + w - 4, y - h + 4, "p.%d" % PNO[key])
        y -= h + 4
    reg_i("coordinator: jobs tied to Assembly C2 / C7 / C9", "cover list + step boxes on the part pages")
    # contents
    sections = [("What you need", "need_boards"), ("The map: where everything sits", "map"), ("Routing the leads", "routing"),
                ("Power: the 12 V path", "power"),
                ("Switch on / switch off", "onoff"), ("Jack, fuse, diode, switch", "power_entry"), ("Solder the 12 V perfboard", "perfboard"),
                ("LM2596: set 5.00 V", "lm2596"), ("INA219 fan meter", "ina219"), ("Fan and its plug", "fan"),
                ("Breadboard map", "bb_overview"), ("ESP32 and the flat wires", "esp32_place"), ("ESP32: every pin", "esp32_pins"),
                ("Fan driver Q1 + tach", "fan_driver"), ("I2C bus + level converter", "i2c_u3"), ("I2C pull-ups: decide", "pullups"),
                ("LCD", "lcd"), ("Speed knob + panel", "panel"), ("HX711 + load cell", "hx711"), ("BMP280 #1 (pod)", "bmp1"),
                ("BMP280 #2 (box)", "bmp2"), ("MPU6050 (optional)", "mpu"), ("Ambient NTC", "ntc"), ("Heated probe (HOLD)", "heated"),
                ("Servo (optional)", "servo"), ("Before first power", "before_power"), ("First power-on", "first_power"),
                ("Firmware + serial monitor", "firmware"), ("Firmware checks", "fw_checks"), ("Wire checklist", "wires1"),
                ("Parts index", "parts_index")]
    cols = 3
    per = (len(sections) + cols - 1) // cols
    cw = (XR - X0) / cols
    y0 = 200
    c.setFillColor(NAVY)
    c.setFont("Black", 10)
    c.drawString(X0, y0 + 4, "CONTENTS")
    for i, (t, k) in enumerate(sections):
        col, row = i // per, i % per
        xx, yy = X0 + col * cw, y0 - 13 - row * 13.2
        c.setFillColor(INK)
        c.setFont("Body", 8.8)
        c.drawString(xx, yy, t)
        c.setFont("Bold", 8.8)
        c.drawRightString(xx + cw - 18, yy, str(PNO[k]))
        c.setStrokeColor(LINE)
        c.setLineWidth(0.4)
        c.line(xx + c.stringWidth(t, "Body", 8.8) + 3, yy + 1, xx + cw - 18 - c.stringWidth(str(PNO[k]), "Bold", 8.8) - 3, yy + 1)


@page("read")
def pg_read(d):
    c = d.page("HOW TO READ A WIRING PAGE", "one wire = one W number, the same in every ENR206 document")
    reg_i("WG p1 how to read", "how to read: W numbers, holes, colours, status")
    y = sec(c, X0, TOP - 4, "1  PINS -> WIRE -> WHERE IT PLUGS IN")
    para(c, "Left: the board and its pins in the order they sit on the part. Middle: the wire with its number. "
            "Right: where the other end goes, then the wire to use (grey).", X0, y, 380, "Body", 8.8)
    pin_panel(c, X0, y - 34, 380, "U7", [("", [("SDA", [W_("W41")]), ("VCC", [W_("W38")])])], "INA219", PCB_P, bw=70)
    y2 = y - 34 - 2 * 24 - 16
    y2 = sec(c, X0, y2, "2  BREADBOARD HOLES")
    g = draw_bb(c, X0, y2 - 2, 380, 22, 29, hl=("W41", "W35", "W38", "W32", "W40"), rows="top")
    yb = y2 - 2 - g.drawn - 8
    bullets(c, ["Hole name = row letter + column number: b25 = row b, column 25.",
                "Holes a-e of one column are joined; f-j of one column are joined. The centre gap separates them.",
                "Rails: top = 3V3 (inner, +) and GND (outer, -); bottom = 5V (inner, +) and GND (outer, -). "
                "'top 3V3 rail @27' = the rail hole beside column 27.",
                "A coloured disc = a wire end; the number in it is the W number."], X0, yb, 380, 8.6, 2)
    x = X0 + 410
    w = XR - x
    y = sec(c, x, TOP - 4, "3  WIRE COLOURS IN THE DRAWINGS")
    key = [("red", "+12 V nets (12V_RAW, 12V_FUSED, 12V_PROT, 12V_SW, 12V_FAN)"), ("orange", "5V_AUX (LM2596 output)"),
           ("white", "3V3 (ESP32 3.3 V pin)"), ("black", "GND (one common ground)"),
           ("yellow", "fan PWM / tach (and the optional servo signal)"), ("blue", "I2C SDA (3.3 V and LCD 5 V side)"),
           ("green", "I2C SCL (3.3 V and LCD 5 V side)"), ("purple", "HX711 DT / SCK"),
           ("grey", "analog: knob, NTC, heated probe"), ("brown", "load-cell bridge (the cell's own leads)")]
    for col, t in key:
        wline(c, [(x, y + 2.5), (x + 26, y + 2.5)], col, 4)
        c.setFillColor(INK)
        c.setFont("Body", 8.6)
        c.drawString(x + 34, y, t)
        y -= 13.5
    y = para(c, "Fan and load-cell leads are drawn in their real colours. Real wires: silicone is red / black only "
                "(tape-code the signals: blue = SDA, green = SCL, grey = NTC); U-kit colours follow the kit length code; "
                "jumpers: any colour + a W label on both ends.", x, y - 2, w, "Body", 8.2, color=GREY)
    y = sec(c, x, y - 6, "4  STATUS")
    for st, t in (("HOLD", "do not build yet: the heated probe (bead power rating unknown)."),
                  ("OPTIONAL", "only if that feature is fitted: MPU6050, servo. Drawn dashed."),
                  ("DNP", "do not populate: R4 / R5 / R10 / R11 4.7 kOhm. Holes reserved only.")):
        wd = st_pill(c, x, y, st, 7.6)
        para(c, t, x + wd + 6, y, w - wd - 6, "Body", 8.6)
        y -= 15
    para(c, "No tag = OK, wire it. Check the pin order printed on YOUR part before wiring.", x, y, w, "Body", 8.6)
    y = sec(c, x, y - 18, "5  WIRE STOCK WORDS")
    for t in ["M-F 30 cm / M-M 20 cm = Dupont jumpers (no F-F were bought).",
              "U-kit n-hole = 22 AWG solid piece spanning n holes.",
              "silicone red / black = 22 AWG stranded, soldered (12 V and NTC leads).",
              "header pin = one pin cut from the 1 x 40 strip, soldered on the end."]:
        y = para(c, t, x, y, w, "Body", 8.6, bullet="-") - 1.5
    y -= 4
    para(c, "W01-W95: 88 wires in use. Not used (numbers kept so other documents stay valid): %s." %
         ", ".join(NOT_USED), x, y, w, "Bold", 8.6, color=NAVY)
    reg_i("WG p1 wire colours / status labels / breadboard basics", "how-to-read page")


@page("need_boards")
def pg_need_boards(d):
    c = d.page("WHAT YOU NEED  1/2", "boards and modules - all bought or owned (R3.1 frozen parts list)")
    reg_i("ELECTRICAL_NOTES parts list", "what-you-need tiles")
    T = [("esp32", "ESP32 DevKit V1 30-pin", "U1, micro-USB, classic WROOM-32", "x1", ""),
         ("breadboard", "Breadboard 830-point", "logic only: 3.3 V and 5 V", "x1", ""),
         ("perfboard", "Perfboard 5 x 7 cm", "24 x 18 holes expected: count", "x1", ""),
         ("lm2596", "LM2596 buck module", "U2 = 5 V,  U9 = servo supply", "x2", ""),
         ("ina219", "INA219 CJMCU-219", "U7, 0.1 Ohm shunt, 0x40", "x1", ""),
         ("bmp280", "BMP280 GY-BMP280 6-pin", "U5 pod, U10 box (pack of 2)", "x2", ""),
         ("hx711", "HX711 module, green", "U4, 4-pin header", "x1", ""),
         ("loadcell", "Load cell 1 kg bar", "LC1, 80 x 12.7 x 12.7 mm", "x1", ""),
         ("mpu6050", "MPU6050 GY-521", "U6, vibration", "x1", "OPTIONAL"),
         ("levelconv", "Level converter BSS138 4-ch", "U3, 10 kOhm pull-ups", "x1", ""),
         ("lcd", "LCD 16x2 JHD162A + I2C backpack", "DS1, black MH PCF8574", "x1", ""),
         ("fan", "Fan Arctic P12 Pro 120 mm", "FAN1, 12 V 0.33 A, 4-pin PWM", "x1", ""),
         ("adapter", "12 V 2 A adapter", "RIVER FOX, 5.5 x 2.1 mm plug", "x1", ""),
         ("jack", "DC jack, screw terminal", "J1, female 5.5 x 2.1 mm", "x1", ""),
         ("servo", "SG90 micro servo", "J4, own supply U9", "x1", "OPTIONAL")]
    cols, rows = 5, 3
    gw, gh = (XR - X0) / cols, (TOP - YB) / rows
    for i, (ic, n, s, q, st) in enumerate(T):
        col, row = i % cols, i // cols
        tile(c, X0 + col * gw + 3, TOP - (row + 1) * gh + 3, gw - 6, gh - 6, ic, n, s, q, st)


@page("need_parts")
def pg_need_parts(d):
    c = d.page("WHAT YOU NEED  2/2", "small parts, wire stock and tools")
    reg_i("ELECTRICAL_NOTES parts list + WG p24 stock budget", "small parts, wires, tools, budget")
    T = [("fuse", "Fuse 1 A 5x20 + holder", "F1: 1 fitted + 2 spares", "x3", ""),
         ("diode", "Schottky 1N5822", "D1, 3 A 40 V", "x1", ""),
         ("switch", "Rocker switch KCD1-101", "SW1, SPST", "x1", ""),
         ("transistor", "NPN 2N2222A (ALJ)", "Q1, pins E-B-C", "x1", ""),
         ("resistor", "Resistor 1 kOhm", "R1", "x1", ""),
         ("resistor", "Resistor 10 kOhm", "R2  R3  R6  R9", "x4", ""),
         ("resistor", "Resistor 4.7 kOhm", "R7 + 3 spares (DNP)", "x4", ""),
         ("resistor", "Resistor 47 kOhm", "R8 (HOLD)", "x1", ""),
         ("ceramic", "Capacitor 100 nF", "C3  C4  C5", "x3", ""),
         ("electrolytic", "Capacitor 100 uF 25 V", "C1, Rubycon", "x1", ""),
         ("pot", "Potentiometer 10 kOhm", "RV1, speed knob", "x1", ""),
         ("ntc", "NTC 10 kOhm B3950 MF58", "RT1, glass axial", "x1", ""),
         ("header", "Header strip 1 x 40", "J2 + pins on lead ends", "x1", ""),
         ("standoff", "Perfboard standoff", "4x M3 x 12 + 12 M3 nuts", "x4", "")]
    cols = 7
    gw, gh = (XR - X0) / cols, 84
    y_top = TOP
    for i, (ic, n, s, q, st) in enumerate(T):
        col, row = i % cols, i // cols
        tile(c, X0 + col * gw + 3, y_top - (row + 1) * gh + 3, gw - 6, gh - 6, ic, n, s, q, st, scale=1.0)
    y = y_top - 2 * gh - 4
    W2 = [("mf", "Dupont M-F 30 cm", "module leads", "x40"), ("mm", "Dupont M-M 20 cm", "ESP32 arcs, knob", "x40"),
          ("ukit", "U-kit 22 AWG solid", "hops + 4 flat wires", "140"), ("silicone", "Silicone 22 AWG", "red 2 m + black 2 m", "4 m"),
          ("usb", "micro-USB data cable", "ESP32 to the laptop", "x1")]
    TL = [("meter", "Multimeter", "beep, diode, 20 kOhm, DC V"), ("iron", "Soldering iron", "+ solder, heat-shrink"),
          ("tweezers", "Tweezers / craft knife", "lift pull-up resistors"), ("drill", "Drill 1.3-1.5 mm", "open perfboard holes"),
          ("glue", "Hot glue + CA glue", "modules, pod, P09"), ("tape", "Foam tape, Blu-Tack", "mount, seal, W labels")]
    c.setFillColor(NAVY)
    c.setFont("Black", 9.5)
    c.drawString(X0, y - 9, "WIRE STOCK")
    for i, (ic, n, s, q) in enumerate(W2):
        tile(c, X0 + i * gw + 3, y - 14 - gh + 3, gw - 6, gh - 6, ic, n, s, q, scale=1.0)
    xn = X0 + 5 * gw + 6
    para(c, "BMP280 and MPU6050 leads run on 2 chained 30 cm M-F jumpers (W32-W35, W42-W45): a deviation from the silicone "
            "rule, approved by the team on 31 Oct 2026 (the literal rule needs 2.72 m red silicone: FAIL).",
         xn, y - 26, XR - xn, "Body", 8, color=INK)
    y -= 14 + gh
    c.setFillColor(NAVY)
    c.setFont("Black", 9.5)
    c.drawString(X0, y - 9, "TOOLS")
    for i, (ic, n, s) in enumerate(TL):
        tile(c, X0 + i * gw + 3, y - 14 - gh + 3, gw - 6, gh - 6, ic, n, s, scale=1.0)
    y -= 14 + gh + 4
    c.setFillColor(NAVY)
    c.setFont("Black", 9.5)
    c.drawString(X0, y - 9, "WIRE STOCK BUDGET - active plan (wire_list.csv)")
    rows = [["scenario", "M-F 30 cm", "M-M 20 cm", "U-kit", "silicone red", "silicone black", "header pins", "result"],
            ["available", "40", "40", "140", "2.0 m", "2.0 m", "40", ""],
            ["base build", "29", "9", "21", "1.71 m", "0.72 m", "11", "PASS"],
            ["+ OPTIONAL (servo, MPU6050)", "38", "9", "22", "1.95 m", "0.96 m", "15", "PASS"],
            ["+ HOLD heated probe", "39", "10", "22", "2.68 m", "1.67 m", "16", "FAIL: red - buy ~1 m more"]]
    table(c, rows, X0, y - 14, [170, 70, 70, 56, 84, 90, 76, 158], 8.2)
    reg_i("WG p24 budget table A (literal rule)", "one line on need_parts")


@page("map")
def pg_map(d):
    c = d.page("THE MAP: WHERE EVERYTHING SITS", "seen from the electronics (+Y) side; hidden boards drawn see-through")
    reg_i("LEGO D1 / WG CAD positions", "map")
    W_img, H_img = 600, 290
    y_img = TOP - 24 - H_img
    P = pic(c, "map", X0, y_img, W_img, H_img, flow=True)
    top_rail, bot_rail = TOP - 9, y_img - 13
    groups = {"top": [6, 9, 11, 12, 13, 14, 15, 16], "bot": [1, 2, 3, 4, 5, 7, 8, 10, 17]}
    for side, nums_ in groups.items():
        items = sorted(((P(m[4])[0], m) for m in MAP if m[0] in nums_), key=lambda t: t[0])
        xs = [t[0] for t in items]
        for _ in range(300):
            moved = False
            for i in range(len(xs) - 1):
                need = 24 - (xs[i + 1] - xs[i])
                if need > 0.01:
                    xs[i] -= need / 2
                    xs[i + 1] += need / 2
                    moved = True
            xs[0] = max(xs[0], X0 + 10)
            xs[-1] = min(xs[-1], X0 + W_img - 10)
            if not moved:
                break
        yr = top_rail if side == "top" else bot_rail
        for (ax, m), bx in zip(items, xs):
            n = m[0]
            px, py = P(m[4])
            c.setStrokeColor(NAVY)
            c.setLineWidth(1.0)
            c.line(px, py, bx, yr)
            c.setFillColor(NAVY)
            c.circle(px, py, 2.4, fill=1, stroke=0)
            st = MAP_ST.get(n)
            c.setFillColor(STC[st][0] if st else RED)
            c.setStrokeColor(WHITE)
            c.setLineWidth(1.4)
            c.circle(bx, yr, 9.5, fill=1, stroke=1)
            c.setFillColor(WHITE)
            c.setFont("Black", 9.5)
            c.drawCentredString(bx, yr - 3.4, str(n))
    # table
    x = X0 + W_img + 12
    w = XR - x
    y = TOP - 2
    c.setFillColor(NAVY)
    c.setFont("Black", 9)
    c.drawString(x, y, "#   PART")
    c.drawRightString(XR, y, "PAGE")
    y -= 6
    for n, name, where, key, anc in MAP:
        st = MAP_ST.get(n)
        c.setFillColor(STC[st][0] if st else RED)
        c.circle(x + 7, y - 9, 7, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 8)
        c.drawCentredString(x + 7, y - 11.8, str(n))
        c.setFillColor(INK)
        c.setFont("Bold", 8.4)
        c.drawString(x + 19, y - 8, name)
        c.setFont("Body", 7.2)
        c.setFillColor(GREY)
        c.drawString(x + 19, y - 16.5, where)
        c.setFillColor(NAVY)
        c.setFont("Black", 9)
        c.drawRightString(XR, y - 11, str(PNO[key]))
        y -= 22.2
    # under the picture: what lives on the breadboard / perfboard
    y = bot_rail - 22
    y = sec(c, X0, y, "ON THE BREADBOARD (7)", NAVY, 9.5)
    para(c, "ESP32 U1, level converter U3, fan driver Q1 + R1 + R2, tach pull-up R3, knob filter C3, NTC divider R6 + C4, "
            "heated-probe R9 + C5 (HOLD). Logic only: no 12 V on this board.", X0, y, 290, "Body", 8.4)
    y = sec(c, X0 + 310, bot_rail - 22, "ON THE 12 V PERFBOARD (2)", NAVY, 9.5)
    para(c, "Fuse F1 in its PCB holder, diode D1, capacitor C1, fan header J2, servo header J4 (OPTIONAL), "
            "R7 / R8 (HOLD). All 12 V stays here.", X0 + 310, y, 290, "Body", 8.4)
    y = bot_rail - 82
    note_box(c, X0, y, W_img, ["Tidy the wires along the base edges. Keep the HX711 leads away from the 12 V wires (noise).",
                               "Tie leads to the base within 5 cm and label both ends of every wire with its W number."],
             size=8.5)
    reg_i("LEGO D2 item 5 (tidy wires, HX711 away from 12 V)", "map page note")


ROUTES = [  # (cable index in tunnel_spec.json "cables", colour, short name, wires, how)
    (0, "#8B5A2B", "Load cell -> HX711", "W63-W66", "cell's own leads, inside the box, about 15 cm from the fixed end"),
    (1, "#8248B5", "HX711 -> breadboard", "W59-W62", "out through the 6 mm M28 hole, to U3 HV / bottom rails"),
    (4, "#2F8F7A", "BMP280 #2 U10 -> breadboard", "W89-W92", "same 6 mm hole, with the HX711 leads; Blu-Tack it"),
    (3, "#1F63C6", "BMP280 #1 U5 (pod) -> breadboard", "W32-W35", "from the pod's top hole down the wall, along the +Y base edge"),
    (2, "#6B7280", "NTC -> breadboard", "W72-W73", "silicone 460 mm, from the lid collar over the +Y wall"),
    (6, "#2B5CA8", "MPU6050 -> breadboard", "W42-W45", "from saddle S5 along the base"),
    (5, "#1E1E1E", "Fan -> J2 on the perfboard", "W10-W13", "the fan's own lead"),
    (7, "#D7263D", "12 V: jack -> perfboard -> switch", "W01 W08 W03 W04", "silicone, along the +Y edge to the panel"),
    (8, "#F28E2B", "12 V switched -> INA219 / LM2596", "W05 W06 W07 W09", "silicone, short, on the base"),
    (9, "#E8B923", "5 V / I2C -> LCD", "W53-W56", "behind the panel; 30 cm or less"),
]


@page("routing")
def pg_routing(d):
    c = d.page("ROUTING THE LEADS", "CAD routes (tunnel_spec.json): every lead runs on the +Y side, low along the base")
    reg_i("LEGO D1 item 4 (sensor leads) + D2 item 5 (tidy wires) + tunnel_spec.json cables", "lead routing page")
    W_img, H_img = 600, 290
    y_img = TOP - 10 - H_img
    P = pic(c, "map", X0, y_img, W_img, H_img, flow=True)
    meta = json.loads((IMG / "map.json").read_text())
    for k, (ci, col, name, wires, how) in enumerate(ROUTES):
        pts = []
        j = 0
        while "cab%d_%d" % (ci, j) in meta["pts"]:
            pts.append(P("cab%d_%d" % (ci, j)))
            j += 1
        k_col = HexColor(col)
        c.saveState()
        c.setStrokeColor(WHITE)
        c.setLineWidth(5.2)
        c.setLineCap(1)
        c.setLineJoin(1)
        pth = c.beginPath()
        pth.moveTo(*pts[0])
        for q in pts[1:]:
            pth.lineTo(*q)
        c.drawPath(pth, stroke=1, fill=0)
        c.setStrokeColor(k_col)
        c.setLineWidth(3)
        c.drawPath(pth, stroke=1, fill=0)
        c.restoreState()
        c.setFillColor(k_col)
        c.setStrokeColor(WHITE)
        c.setLineWidth(1.2)
        c.circle(pts[0][0], pts[0][1], 7.5, fill=1, stroke=1)
        c.setFillColor(WHITE)
        c.setFont("Black", 8)
        c.drawCentredString(pts[0][0], pts[0][1] - 2.8, str(k + 1))
    x = X0 + W_img + 12
    w = XR - x
    y = TOP - 4
    for k, (ci, col, name, wires, how) in enumerate(ROUTES):
        c.setFillColor(HexColor(col))
        c.circle(x + 7, y - 4, 7, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 8)
        c.drawCentredString(x + 7, y - 6.8, str(k + 1))
        c.setFillColor(INK)
        c.setFont("Bold", 8.2)
        c.drawString(x + 18, y - 2, name)
        c.setFillColor(NAVY)
        c.setFont("Bold", 7.4)
        c.drawString(x + 18, y - 11, wires)
        yy = para(c, how, x + 18, y - 20, w - 18, "Body", 7.3, color=GREY)
        y = yy - 4
    y = y_img - 12
    w2 = (W_img - 12) / 2
    note_box(c, X0, y, w2, ["Tidy every lead along the base edges and tie it to the base within 5 cm.",
                            "Label both ends of every wire with its W number.",
                            "Keep the HX711 and load-cell leads away from the 12 V wires (noise)."], "RULES", size=8.4)
    check_box(c, X0 + w2 + 12, y, w2, ["Seal the 6 mm M28 hole with Blu-Tack once the 8 leads are through, and the "
                                       "pod's wire hole with hot glue: both are part of the airspeed sensor.",
                                       "Chained jumpers: tape every joint."], title="SEAL", size=8.4)


# ------------------------------------------------------------------ power
def block(c, x, y, w, h, title, sub="", fill=WHITE, edge=NAVY, tcol=INK, st=None, dash=False):
    c.saveState()
    c.setFillColor(fill)
    c.setStrokeColor(edge)
    c.setLineWidth(1.4)
    if dash:
        c.setDash(4, 2.5)
    c.roundRect(x, y, w, h, 5, fill=1, stroke=1)
    c.restoreState()
    c.setFillColor(tcol)
    c.setFont("Bold", 9)
    lines = title.split("\n")
    yy = y + h / 2 + (len(lines) - 1) * 5.5 + (4 if sub else -3)
    for t in lines:
        c.drawCentredString(x + w / 2, yy, t)
        yy -= 11
    if sub:
        c.setFillColor(GREY)
        c.setFont("Body", 7.4)
        c.drawCentredString(x + w / 2, y + 5, sub)
    if st:
        st_pill(c, x + w - c.stringWidth(st, "Bold", 6.6) - 10, y + h + 2, st, 6.6)


def flowline(c, pts, col, label=None, at=0.5, lw=3.2, dash=None, side=1, wid=None):
    wline(c, pts, col, lw, dash)
    ax, ay = pts[-2]
    bx, by = pts[-1]
    arrow(c, ax + (bx - ax) * 0.4, ay + (by - ay) * 0.4, bx, by, WC[col] if col != "white" else INK, 0.01, 8)
    if label:
        (xa, ya), (xb, yb) = pts[0], pts[1]
        mx, my = xa + (xb - xa) * at, ya + (yb - ya) * at
        c.setFillColor(INK)
        c.setFont("Bold", 7.6)
        if abs(yb - ya) < 1:
            c.drawCentredString(mx, my + 6 * side if side > 0 else my - 12, label)
        else:
            c.drawString(mx + 6, my, label)
    if wid:
        (xa, ya), (xb, yb) = pts[-2], pts[-1]
        wpill(c, (xa + xb) / 2, (ya + yb) / 2, wid, col if col in WC else "black", 7.2)


@page("power")
def pg_power(d):
    c = d.page("POWER: THE 12 V PATH", "12 V never enters the breadboard; the ESP32 has its own supply (laptop USB)")
    reg_i("brief/ELECTRICAL_NOTES architecture", "power path diagram")
    y1 = TOP - 50
    bw, bh = 74, 44
    xs = [X0 + k * 106 for k in range(5)]
    names = [("12 V adapter", "2 A, centre +"), ("J1 DC jack", "screw terminal"), ("F1 fuse 1 A", "on the perfboard"),
             ("D1 1N5822", "reverse block"), ("SW1 rocker", "the stop")]
    for (t, s), x in zip(names, xs):
        block(c, x, y1, bw, bh, t, s, fill=HexColor("#FDECEE"), edge=WC["red"])
    nets = ["12V_RAW", "12V_RAW", "12V_FUSED", "12V_PROT"]
    wires = [None, "W01", None, "W03"]
    for k in range(4):
        flowline(c, [(xs[k] + bw, y1 + bh / 2), (xs[k + 1], y1 + bh / 2)], "red", None, wid=wires[k])
        c.setFillColor(INK)
        c.setFont("Bold", 7)
        c.drawCentredString(xs[k] + bw + 16, y1 + bh / 2 + 10, nets[k])
    # 12V_SW bus
    xb = X0 + 520
    flowline(c, [(xs[4] + bw, y1 + bh / 2), (xb, y1 + bh / 2)], "red", None, wid="W04")
    xr, brw = X0 + 540, 100
    br = [(y1 - 6, "INA219 U7", "VIN+ -> shunt -> VIN-", "W05", None),
          (y1 - 72, "LM2596 U2", "set 5.00 V first", "W06", None),
          (y1 - 150, "C1 100 uF", "on the perfboard", None, None),
          (y1 - 216, "LM2596 U9", "servo supply 5.0 V", "W87", "OPTIONAL"),
          (y1 - 282, "R7 -> heated probe", "on the perfboard", None, "HOLD")]
    c.setStrokeColor(WC["red"])
    c.setLineWidth(5)
    c.line(xb, y1 + bh / 2, xb, br[-1][0] + bh / 2)
    c.saveState()
    c.translate(xb - 6, y1 - 60)
    c.rotate(90)
    c.setFillColor(WC["red"])
    c.setFont("Black", 9)
    c.drawRightString(0, 0, "12V_SW")
    c.restoreState()
    for yy, t, s, wid, st in br:
        flowline(c, [(xb, yy + bh / 2), (xr, yy + bh / 2)], "red", None, dash=(4, 3) if st else None)
        block(c, xr, yy, brw, bh, t, s, fill=HexColor("#FDECEE") if not st else WHITE, edge=WC["red"] if not st else STC[st][0],
              st=st, dash=bool(st))
        if wid:
            wpill(c, (xb + xr) / 2 + 1, yy + bh / 2 - 11, wid, "red", 7)
    # INA219 -> fan, LM2596 -> 5 V rail, U9 -> servo
    xf, fw = X0 + 676, 98
    flowline(c, [(xr + brw, y1 - 6 + bh / 2), (xf, y1 - 6 + bh / 2)], "red", None, wid="W07")
    block(c, xf, y1 - 6, fw, bh, "J2 -> fan", "0.30 A run, 0.33 A rated", fill=HexColor("#FDECEE"), edge=WC["red"])
    flowline(c, [(xr + brw, y1 - 72 + bh / 2), (xf, y1 - 72 + bh / 2)], "orange", None, wid="W15")
    block(c, xf, y1 - 72, fw, bh, "5 V rail (5V_AUX)", "breadboard, bottom", fill=HexColor("#FFF1E3"), edge=WC["orange"])
    para(c, "feeds the LCD, HX711 and the U3 HV side", xf, y1 - 84, fw, "Body", 7.6, color=GREY)
    flowline(c, [(xr + brw, y1 - 216 + bh / 2), (xf, y1 - 216 + bh / 2)], "orange", None, dash=(4, 3), wid="W84")
    block(c, xf, y1 - 216, fw, bh, "SG90 servo J4", "own supply", st="OPTIONAL", dash=True, edge=OPTB)
    for yy, t in ((y1 - 6, "12V_FAN"), (y1 - 72, "5V_AUX"), (y1 - 216, "5V_SERVO")):
        c.setFillColor(INK)
        c.setFont("Bold", 7)
        c.drawCentredString((xr + brw + xf) / 2, yy + bh / 2 + 9, t)
    # USB / ESP32 / 3V3 row
    yu = y1 - 110
    block(c, X0, yu, 84, bh, "Laptop USB", "power + serial", fill=HexColor("#EEF1F5"), edge=WC["usb"])
    block(c, X0 + 130, yu, 104, bh, "ESP32 U1", "VIN stays EMPTY", fill=HexColor("#EEF1F5"), edge=WC["usb"])
    flowline(c, [(X0 + 84, yu + bh / 2), (X0 + 130, yu + bh / 2)], "usb", None, wid="W14")
    flowline(c, [(X0 + 182, yu), (X0 + 182, yu - 46)], "white", None, wid="W17")
    block(c, X0 + 130, yu - 46 - bh, 104, bh, "3V3 rail", "breadboard, top", fill=WHITE, edge=INK)
    para(c, "3.3 V parts: BMP280 x2, INA219 logic, MPU6050, NTC divider, knob, tach pull-up, U3 LV side.",
         X0, yu - 46 - bh - 12, 240, "Body", 8, color=GREY)
    # ground bus
    yg = YB + 80
    c.setStrokeColor(WC["black"])
    c.setLineWidth(5)
    c.line(X0, yg, XR, yg)
    c.setFillColor(INK)
    c.setFont("Black", 9.5)
    c.drawString(X0, yg + 7, "ONE COMMON GROUND")
    para(c, "J1 minus (W08) - perfboard GND track - LM2596 minus (W09, W16) - both breadboard GND rails (W23) - "
            "ESP32 GND (W18) - fan GND reference (W28). All joined.", X0 + 128, yg + 9.5, XR - X0 - 128, "Body", 8.2)
    reg_w("W01", "W03", "W04", "W05", "W06", "W07", "W08", "W09", "W14", "W15", "W16", "W17", "W18", "W23", "W28", "W84", "W87")
    # notes
    x = X0 + 268
    note_box(c, x, y1 - 36, 224, ["SW1 switches off the fan, the 5 V rail and the servo supply. The ESP32 stays on USB.",
                                  "INA219 sits in the fan branch only, so it measures fan power.",
                                  "Never join the 5 V rail to the ESP32 VIN pin."], "WHAT THIS MEANS", size=8.4)


@page("onoff")
def pg_onoff(d):
    c = d.page("SWITCH ON / SWITCH OFF", "every time - the firmware is written for this order")
    reg_i("Build Guide 5 + WG checklist B + firmware header", "switch-on / off order")
    y = sec(c, X0, TOP - 4, "SWITCH ON", GREEN, 12)
    steps = [("switch", "SW1 OFF", "fan, LCD, HX711 have no power"), ("usb", "Plug in the laptop USB", "the ESP32 boots"),
             ("pot", "Knob to ZERO", "clears the start interlock"), ("switch", "SW1 ON", "fan follows the knob")]
    tw = (XR - X0 - 3 * 24) / 4
    for k, (ic, t, s) in enumerate(steps):
        x = X0 + k * (tw + 24)
        box(c, x, y - 120, tw, 112, PALE_G)
        c.setFillColor(GREEN)
        c.circle(x + 18, y - 22, 12, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 13)
        c.drawCentredString(x + 18, y - 27, str(k + 1))
        ICONS[ic](c, x + tw / 2 + 14, y - 48)
        c.setFillColor(INK)
        c.setFont("Black", 11)
        c.drawCentredString(x + tw / 2, y - 88, t)
        c.setFillColor(GREY)
        c.setFont("Body", 8.6)
        c.drawCentredString(x + tw / 2, y - 103, s)
        if k < 3:
            arrow(c, x + tw + 3, y - 60, x + tw + 21, y - 60, GREEN, 3, 8)
    y -= 146
    y = sec(c, X0, y, "SWITCH OFF", RED, 12)
    steps2 = [("switch", "SW1 OFF", "fan and 5 V off"), ("usb", "Then unplug the USB", "")]
    for k, (ic, t, s) in enumerate(steps2):
        x = X0 + k * (tw + 24)
        box(c, x, y - 100, tw, 92, PALE_R)
        c.setFillColor(RED)
        c.circle(x + 18, y - 22, 12, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 13)
        c.drawCentredString(x + 18, y - 27, str(k + 1))
        ICONS[ic](c, x + tw / 2 + 14, y - 44)
        c.setFillColor(INK)
        c.setFont("Black", 11)
        c.drawCentredString(x + tw / 2, y - 76, t)
        if s:
            c.setFillColor(GREY)
            c.setFont("Body", 8.6)
            c.drawCentredString(x + tw / 2, y - 89, s)
        if k < 1:
            arrow(c, x + tw + 3, y - 50, x + tw + 21, y - 50, RED, 3, 8)
    x = X0 + 2 * (tw + 24)
    w = XR - x
    yy = warn(c, "USB unplugged, ESP32 resetting or firmware stopped with SW1 on = fan at FULL speed. "
                 "This is NOT a safe state: SW1 is the stop.", x, y - 8, w, 9)
    yy = warn(c, "No fan guard (R3.2): keep fingers and loose wires away from the fan while it can run.", x, yy - 2, w, 9)
    note_box(c, x, yy - 2, w, ["Flash or reset the ESP32 only with SW1 OFF.",
                               "SW1 OFF, USB in: the LCD shows nothing, the serial monitor reports NO_12V; the fan stays off."],
             size=8.5)
    y -= 112
    wa = 2 * tw + 24
    yy2 = step_box(c, X0, y, wa, "PART A", "12 V-ONLY FAN CHECK - no ESP32, no breadboard needed. Wire only: J1 -> F1 "
                   "-> D1 -> SW1 (W01, W08, W03, W04; page %d), the INA219 shunt VIN+ / VIN- (W05, W07; page %d) and the fan "
                   "plug on J2 (W10-W13; page %d). The fan PWM pin is left open, so the fan runs at FULL speed: check it "
                   "spins and blows out of the back, then tissue-test every seam."
                   % (PNO["power_entry"], PNO["ina219"], PNO["fan"]), when="AFTER", size=8.3)
    para(c, "Knob or serial duty below 6 % = fan stop. Duty changes are slew-limited (20 % per s).", X0, yy2 - 6, wa,
         "Body", 8.2, color=GREY)
    reg_w("W01", "W08", "W03", "W04", "W05", "W07", "W10", "W11", "W12", "W13")
    reg_i("LEGO D2 air test with 12 V only + Assembly Manual p.23 fan check", "onoff: 12 V-only fan check box")


@page("power_entry")
def pg_power_entry(d):
    c = part_page(d, "J1 F1", "JACK, FUSE, DIODE, SWITCH", "12 V in: adapter -> J1 -> F1 1 A -> D1 1N5822 -> SW1 -> 12V_SW")
    P = pic(c, "w_power", LX, TOP - 248, LW, 248, rings=[("jack", 16), ("sw", 16), ("f1", 15), ("d1", 12)],
            labels=[("jack", "J1 jack", (-30, -40), "focus"), ("sw", "SW1 on panel M23", (-40, 40), "focus"),
                    ("f1", "F1 fuse", (10, 34), "focus"), ("d1", "D1", (-36, 26), "focus")])
    y = where_caption(c, LX, TOP - 262, LW, "J1 on the base at the +X end (X 657 mm). F1, D1, C1 on the 12 V perfboard "
                                         "(X 568-638 mm). SW1 in the control panel M23 (X 440 mm).")
    y = check_box(c, LX, y - 6, LW, ["Adapter: meter on DC V, red on the centre pin: +12 V (centre-positive) BEFORE "
                                     "the first plug-in. D1 blocks a reversed adapter.",
                                     "D1 on diode test, red on anode F12, black on band F6: 0.2-0.4 V; reversed: open.",
                                     "12V_SW track to GND track: no beep (C1 may chirp once)."])
    yr = TOP - 4
    yr = pin_panel(c, RX, yr, RW, "J1", [("screw terminals", [("+ (centre)", [W_("W01")]), ("- (sleeve)", [W_("W08")])])],
                   "J1 jack", HexColor("#2A2D33"), sub_h=20)
    yr = pin_panel(c, RX, yr, RW, "F1", [("PCB holder pins, either way round", [
        ("IN", [LEG("PB B3", "12V_RAW track (W01 from J1 +)")]), ("OUT", [LEG("PB B12", "12V_FUSED track -> D1 anode")])])],
        "F1 1 A", HexColor("#2A2D33"), sub_h=20)
    yr = pin_panel(c, RX, yr, RW, "D1", [("leads - band = cathode", [
        ("Anode", [LEG("PB F12", "12V_FUSED track, from F1 OUT")]), ("Cathode", [LEG("PB F6", "band end; 12V_PROT track -> W03")])])],
        "D1", HexColor("#1E1E1E"), sub_h=20)
    yr = pin_panel(c, RX, yr, RW, "SW1", [("tabs, SPST, either way round", [("COM", [W_("W03")]), ("NO", [W_("W04")])])],
                   "SW1", HexColor("#1E1E1E"), sub_h=20)
    yr = pin_panel(c, RX, yr, RW, "C1", [("leads - observe polarity (stripe = -)", [
        ("+", [LEG("PB H16", "12V_SW track")]), ("-", [LEG("PB H17", "GND track")])])], "C1", HexColor("#1F3A5F"), sub_h=20)
    reg_p("J1", "F1", "D1", "SW1", "C1")
    note_box(c, RX, yr + 2, RW, ["F1: 3 fuses bought, 1 fitted + 2 spares. Write down the end-cap marking (F1A or T1A).",
                                 "SW1: confirm the DC rating on the switch body. Adapter: RIVER FOX 12 V / 2 A, 5.5 x 2.1 mm."],
             size=8.2)


def small_label(c, x, y, text, col, size=7.0, anchor="c"):
    w = c.stringWidth(text, "Bold", size) + 5
    x0 = {"c": x - w / 2, "l": x, "r": x - w}[anchor]
    c.setFillColor(Color(1, 1, 1, alpha=0.88))
    c.roundRect(x0, y - 3, w, size + 4, 2, fill=1, stroke=0)
    c.setFillColor(col)
    c.setFont("Bold", size)
    c.drawString(x0 + 2.5, y, text)


@page("perfboard")
def pg_perfboard(d):
    c = d.page("SOLDER THE 12 V PERFBOARD", "count the holes first: this plan needs 24 columns x 18 rows (A-R, 1-24)")
    reg_i("WG p18 perfboard layout + notes", "perfboard page")
    bw = 440
    y_top = TOP - 16
    c.setFillColor(NAVY)
    c.setFont("Black", 8.6)
    c.drawCentredString(X0 + bw / 2, TOP - 6, "CONTROL PANEL SIDE (+Y): row A")
    g = draw_pb(c, X0, y_top, bw)
    p = g.p
    c.saveState()
    c.translate(X0 + bw + 10, y_top - 10 * p)
    c.rotate(-90)
    c.setFillColor(NAVY)
    c.setFont("Black", 8.6)
    c.drawCentredString(0, 0, "DC JACK END (+X): column 1")
    c.restoreState()
    c.saveState()
    c.translate(X0 - 6, y_top - 10 * p)
    c.rotate(90)
    c.setFillColor(GREY)
    c.setFont("Bold", 8)
    c.drawCentredString(0, 0, "toward the INA219 / breadboard (-X)")
    c.restoreState()
    # track + part labels
    lab = [("B2", "12V_RAW", "red", (0, 0.55)), ("E12", "12V_FUSED", "red", (1.9, 0)), ("F5", "12V_PROT", "red", (0, 0.55)),
           ("H11", "12V_SW", "red", (0, -0.95)), ("R13", "GND", "black", (0, 0.55)), ("B21", "12V_FAN", "red", (-1.2, 0)),
           ("H23", "TACH", "yellow", (0, -0.95)), ("G23", "PWM", "yellow", (0, 0.55)), ("L10", "HEAT_NODE (HOLD)", "grey", (0, 0.55)),
           ("P14", "NTC_HEAT (HOLD)", "grey", (0, 0.55)), ("O21", "servo tracks (OPTIONAL)", "orange", (1.2, 0))]
    for h, t, col, (dx, dy) in lab:
        xx, yy = g.H(h)
        small_label(c, xx + dx * p, yy + dy * p, t, WC[col] if col not in ("yellow", "orange") else HexColor("#9A6B00"))
    for h, t, col, (dx, dy) in (("D8", "F1 1 A fuse in its PCB holder (pins B3 / B12)", INK, (0, 0.1)),
                                ("F9", "D1 1N5822 - band at F6", INK, (0, -1.05)), ("H17", "C1 100 uF", INK, (2.1, -1.1)),
                                ("C21", "J2 fan plug: pin 1 = GND = E19", INK, (0, 0.0)), ("M23", "J4 servo", OPTB, (0, 0.9))):
        xx, yy = g.H(h)
        if col == WHITE:
            c.setFillColor(WHITE)
            c.setFont("Bold", 7.4)
            c.drawCentredString(xx + dx * p, yy + dy * p - 2.5, t)
        else:
            small_label(c, xx + dx * p, yy + dy * p - 2.5, t, col, 7.2)
    yb = y_top - 20 * p - 12
    para(c, "Component side, seen from above - the same way round as on the tunnel. Hole names are what count: the wiring "
            "is the same whichever way you hold the board.", X0, yb, bw, "Body", 8.2, color=GREY)
    # right column: wire ends
    x = X0 + bw + 26
    w = XR - x
    y = sec(c, x, TOP - 4, "WIRE ENDS ON THIS BOARD")
    ends_pb = []
    for wv in USED:
        for pt, other, od in ((wv["from"], wv["to"], wv["to_detail"]), (wv["to"], wv["from"], wv["from_detail"])):
            h = pb_hole(pt)
            if h:
                ends_pb.append((wv["wire"], h, other, od))
    for wid, h, other, od in ends_pb:
        main, sub = ep_words(other, od)
        disc(c, x + 7, y + 2.5, 6.5, wcol(wid), wid[1:], size=6.6, dash=bool(wstatus(wid)))
        c.setFillColor(INK)
        c.setFont("Bold", 8.2)
        c.drawString(x + 17, y, "%s  %s" % (h, main))
        c.setFillColor(GREY)
        c.setFont("Body", 7.2)
        tw = c.stringWidth("%s  %s" % (h, main), "Bold", 8.2)
        st = wstatus(wid)
        txt = stock_txt(WIRE[wid], short=True)
        c.drawString(x + 21 + tw, y, txt)
        if st:
            st_pill(c, x + 25 + tw + c.stringWidth(txt, "Body", 7.2), y, st, 6.2)
        reg_w(wid)
        y -= 13.6
    c.setFillColor(INK)
    c.setFont("Bold", 8.2)
    c.drawString(x + 17, y, "J2  fan plug W10-W13 (page %d)" % PNO["fan"])
    reg_w("W10", "W11", "W12", "W13")
    y -= 16
    y = sec(c, x, y, "ORDER OF WORK", NAVY, 9.5)
    for t in ["Count the holes. 26 columns: leave 25-26 empty, column 1 on the jack side. Fewer than 24 x 18: stop and re-plan.",
              "Tracks first: 12V_RAW B1-B3, 12V_FUSED B12-F12, 12V_PROT F4-F6, 12V_SW row H 1-16 + B15-G15 + column 1 I-Q, "
              "GND row R + columns 17 and 19 (servo tracks only if fitted).",
              "Then F1 holder (fuse in, lid closed), D1, C1, J2; then the leads. R7 / R8 are HOLD: leave H8 / L8 and L12 / P12 empty.",
              "F1 pins are about 22.6 mm apart = 9 holes: measure yours. Leads ~1.3 mm thick: open tight holes with a 1.3-1.5 mm drill.",
              "Every 12 V lead: silicone, red = +, black = GND, soldered. G24, H24, R24 (and Q15, N24) get a header pin "
              "for a 30 cm M-F jumper.",
              "Mount on 4 standoffs: each an M3 x 12 + 3 nuts (4 screws, 12 nuts), 8 mm high. The base has no holes: "
              "CA / hot-glue them to M03."]:
        y = para(c, t, x, y, w, "Body", 7.9, bullet="-") - 1.5
    reg_i("LEGO D1 perfboard standoffs", "perfboard order of work")
    yc = yb - 14
    check_box(c, X0, yc, bw, ["INA219 leads (W05, W07) NOT yet fitted: 12V_SW to GND no beep (C1 may chirp); J2 pin 1 "
                              "(E19) to GND beeps; 12V_FAN (A20-E20) to 12V_SW no beep.",
                              "Once the INA219 is wired, 12V_FAN to 12V_SW reads ~0.1 Ohm (its shunt): expected.",
                              "D1 diode test F12 -> F6: 0.2-0.4 V; reversed: open."], size=8.2)


def lm2596_set(c, x, y, w):
    """picture: LM2596 module, meter on OUT+ / OUT-, 5.00 V."""
    ICONS["lm2596"](c, x + 45, y)
    ICONS["meter"](c, x + 150, y + 4)
    label_box(c, x + 150, y + 38, "5.00 V", 9, WHITE, INK, border=INK, font="Black")
    c.setStrokeColor(INK)
    c.setLineWidth(0.8)
    c.line(x + 150, y + 31, x + 150, y + 20)
    wcurve(c, (x + 68, y + 9), (x + 132, y - 24), (x + 100, y + 18), (x + 110, y - 30), "red", 1.6)
    wcurve(c, (x + 68, y - 9), (x + 168, y - 24), (x + 100, y - 40), (x + 150, y - 40), "black", 1.6)
    c.setFillColor(GREY)
    c.setFont("Bold", 7.4)
    c.drawCentredString(x + 45, y - 26, "OUT+   OUT-")
    arrow(c, x + 60, y + 30, x + 59, y + 8, RED, 1.6, 6)
    c.setFillColor(RED)
    c.setFont("Bold", 7.6)
    c.drawString(x + 22, y + 33, "turn the trimmer screw")


@page("lm2596")
def pg_lm2596(d):
    c = part_page(d, "U2", "LM2596: THE 5 V RAIL", "12V_SW in -> 5V_AUX out for the LCD, HX711 and level converter HV side")
    pic(c, "w_lm2596", LX, TOP - 236, LW, 236, rings=[("u2", 22)], labels=[("u2", "LM2596 U2", (-20, 46), "focus")])
    y = where_caption(c, LX, TOP - 250, LW, "On the base, X 520-563 mm, beside the 12 V perfboard. 2 bought: U2 = 5 V rail, "
                                            "U9 = optional servo supply.")
    y = sec(c, LX, y - 8, "SET 5.00 V FIRST", RED, 10.5)
    lm2596_set(c, LX + 30, y - 44, LW)
    y -= 94
    bullets(c, ["SW1 ON, nothing on OUT (W15 / W16 off), ESP32 not connected: meter OUT+ to OUT-.",
                "Turn until it reads 5.00 V. Only then fit W15 / W16: bottom 5V rail to GND = 5.0 V."], LX, y, LW, 8.4, 2)
    yr = pin_panel(c, RX, TOP - 4, RW, "U2", [
        ("input pads", [("IN+", [W_("W06"), W_("W87")]), ("IN-", [W_("W09"), W_("W88"), ON("= OUT- on the module (same copper)")])]),
        ("output pads", [("OUT+", [W_("W15")]), ("OUT-", [W_("W16"), ON("= IN- on the module")])])], "LM2596 U2", PCB_B)
    yr = warn(c, "Set OUT to 5.00 V with the meter BEFORE W15 / W16 go on: the LCD, HX711 and level converter run on this rail.",
              RX, yr, RW, 9)
    yr = warn(c, "Never join the 5 V rail to the ESP32 VIN pin.", RX, yr - 2, RW, 9)
    note_box(c, RX, yr - 2, RW, ["W87 / W88 are second wires on the IN+ / IN- pads, only if the servo supply U9 is fitted.",
                                 "W15 / W16: a header pin is soldered on each output pad, the M-F jumper plugs onto it."], size=8.4)
    reg_p("U2")


@page("ina219")
def pg_ina219(d):
    c = part_page(d, "U7", "INA219: FAN POWER METER", "high-side shunt 0.1 Ohm in the fan branch only, so it measures fan power")
    pic(c, "w_ina219", LX, TOP - 236, LW, 236, rings=[("u7", 18)], labels=[("u7", "INA219 U7", (-10, 44), "focus")])
    y = where_caption(c, LX, TOP - 250, LW, "On the base, X 462-488 mm, between the breadboard and the LM2596.")
    g = draw_bb(c, LX, y - 6, LW, 23, 29, hl=("W38", "W39", "W40", "W41"), rows="top")
    caption(c, LX, y - 6 - g.drawn - 9, "breadboard: W38-W41 land on columns 25-27", 7.8)
    yr = pin_panel(c, RX, TOP - 4, RW, "U7", [
        ("logic header (follow the silkscreen)", [("VCC", [W_("W38")]), ("GND", [W_("W39")]), ("SCL", [W_("W40")]),
                                                  ("SDA", [W_("W41")])]),
        ("screw terminal", [("VIN-", [W_("W07")]), ("VIN+", [W_("W05")])])], "INA219 U7", PCB_P)
    yr = note_box(c, RX, yr, RW, ["I2C address 0x40 (A0 = A1 = GND, the default).",
                                  "VIN+ takes 12V_SW (perfboard B15), VIN- feeds the fan (12V_FAN, perfboard A20).",
                                  "Firmware: bus voltage under 10 V = NO_12V (SW1 off): fan duty 0, knob interlock re-armed."],
                  size=8.4)
    check_box(c, RX, yr, RW, ["Wired, power off: 12V_FAN to 12V_SW reads ~0.1 Ohm (the shunt) - expected.",
                              "Running at full speed: INA219 current at most 0.33 A (fan rating)."])
    reg_p("U7")


def fan_plug(c, x, y):
    """J2 header on the perfboard + the fan plug, pin 1 = GND."""
    pins = [("1", "GND", "black", "E19", "W10"), ("2", "+12V", "yellow", "E20", "W11"), ("3", "TACH", "green", "E21", "W12"),
            ("4", "PWM", "blue", "E22", "W13")]
    pitch = 38
    _rr(c, x - 10, y - 24, 4 * pitch + 2, 40, HexColor("#2A2D33"), 4)
    # the arrow moulded on the plug over pin 1 (Arctic P12 Pro, seen on the real fan)
    tx = x + 8
    c.setFillColor(WHITE)
    p_ = c.beginPath()
    p_.moveTo(tx - 5, y + 11)
    p_.lineTo(tx + 5, y + 11)
    p_.lineTo(tx, y + 3)
    p_.close()
    c.drawPath(p_, fill=1, stroke=0)
    xr_ = x + 4 * pitch + 2
    c.setStrokeColor(INK)
    c.setLineWidth(0.8)
    c.line(tx + 6, y + 7, xr_ - 4, y + 7)
    c.setFillColor(INK)
    c.setFont("Bold", 8.2)
    c.drawString(xr_, y + 9, u"▼ on the plug = pin 1 = GND")
    c.setFont("Body", 7.6)
    c.drawString(xr_, y, "still check the keyed plug")
    for k, (n, t, col, h, wid) in enumerate(pins):
        xx = x + 8 + k * pitch
        c.setFillColor(GOLD)
        c.rect(xx - 3, y - 50, 6, 30, fill=1, stroke=0)
        wline(c, [(xx, y + 16), (xx, y + 60)], col, 4.5)
        c.setFillColor(WHITE)
        c.setFont("Black", 11)
        c.drawCentredString(xx, y - 8, n)
        c.setFillColor(INK)
        c.setFont("Bold", 8.6)
        c.drawCentredString(xx, y - 64, t)
        c.setFont("Body", 7.6)
        c.setFillColor(GREY)
        c.drawCentredString(xx, y - 74, "J2 " + h)
        wpill(c, xx, y + 64, wid, col, 7.4)
    c.setFillColor(INK)
    c.setFont("Body", 7.6)
    c.drawString(x + 4 * pitch + 2, y - 36, "J2 header")
    c.drawString(x + 4 * pitch + 2, y - 45, "on the perfboard")


@page("fan")
def pg_fan(d):
    c = part_page(d, "FAN1", "FAN AND ITS PLUG", "Arctic P12 Pro 120 mm PWM fan, 12 V 0.33 A, plugs onto header J2 on the perfboard")
    pic(c, "w_fan", LX, TOP - 250, LW, 250, rings=[("j2", 14), ("fan", 26)],
        labels=[("j2", "J2 on the perfboard", (-46, -44), "focus"), ("fan", "fan lead", (-40, 36), "focus")])
    y = where_caption(c, LX, TOP - 264, LW, "Fan on fan plate M25 at the outlet. Its lead runs down to J2 (perfboard E19-E22).")
    y = check_box(c, LX, y - 6, LW, ["Fan alone on J2, W27 not yet on the breadboard, SW1 on: J2 pin 3 (tach) to GND "
                                     "must read 3.3 V or less - else stop.",
                                     "Airflow arrow on the fan frame points AWAY from the tunnel."])
    fan_plug(c, RX + 30, TOP - 110)
    yr = pin_panel(c, RX, TOP - 200, RW, "J2", [(u"J2 1 x 4 male header - plug pin 1 (under the ▼ arrow) on E19", [
        ("1 GND", [LEG("PB E19", "GND track"), W_("W10")]), ("2 +12V", [LEG("PB E20", "12V_FAN track (W07 from INA219 VIN-)"), W_("W11")]),
        ("3 TACH", [LEG("PB E21", "FAN_TACH track -> W27 -> R3 / GPIO27"), W_("W12")]),
        ("4 PWM", [LEG("PB E22", "FAN_PWM track -> W26 -> Q1 collector"), W_("W13")])])], "J2", HexColor("#2A2D33"), sub_h=19)
    yr = warn(c, "Never drive fan pin 4 (PWM) from 3.3 V or 5 V: Q1 only pulls it low. Do not PWM the +12 V line.", RX, yr, RW, 9)
    note_box(c, RX, yr - 2, RW, ["PWM 25 kHz, inverted: GPIO25 HIGH = Q1 on = fan PWM low. The fan has its own pull-up.",
                                 "Tach: open collector, pulled to 3.3 V by R3. RPM = 60 x f / PPR, PPR = 2 assumed (not verified).",
                                 u"Pin 1 = GND = the pin under the ▼ arrow on the plug. Check the keyed plug before pushing it on."],
             size=8.3)
    reg_p("FAN1", "J2")
    reg_pin("FAN1", "4-pin plug")


# ------------------------------------------------------------------ breadboard pages
def ep_short(pt, detail):
    h = bb_hole(pt, detail)
    if h:
        return hole_txt(h), ("" if "@" in h else detail)
    return ep_words(pt, detail)


def wire_rows(c, x, y, w, wids, size=8.3, rh=21, title=None):
    """one row per wire: disc | from -> to | stock (grey). Returns y below."""
    if title:
        y = sec(c, x, y, title, NAVY, 9.5)
    for wid in wids:
        wv = WIRE[wid]
        st = wstatus(wid)
        disc(c, x + 8, y + 1, 8, wcol(wid), wid[1:], size=7.4, dash=bool(st))
        fm, fs_ = ep_short(wv["from"], wv["from_detail"])
        tm, ts = ep_short(wv["to"], wv["to_detail"])
        a = fm + (" (%s)" % fs_ if fs_ else "")
        b = tm + (" (%s)" % ts if ts else "")
        txt = "%s  ->  %s" % (a, b)
        avail = w - 22 - (c.stringWidth(st, "Bold", 6.4) + 14 if st else 0)
        fz = size
        while c.stringWidth(txt, "Bold", fz) > avail and fz > 7.0:
            fz -= 0.2
        if c.stringWidth(txt, "Bold", fz) > avail:
            txt = "%s  ->  %s" % (fm, tm)
        c.setFillColor(INK)
        c.setFont("Bold", fz)
        c.drawString(x + 21, y + 2, txt)
        c.setFillColor(GREY)
        c.setFont("Body", 7.2)
        sub = "%s  |  %s" % (stock_txt(wv), wv["purpose"])
        if c.stringWidth(sub, "Body", 7.2) > w - 22:
            words = sub.split()
            while words and c.stringWidth(" ".join(words) + " ...", "Body", 7.2) > w - 22:
                words.pop()
            sub = " ".join(words) + " ..."
        c.drawString(x + 21, y - 7, sub)
        if st:
            st_pill(c, x + w - c.stringWidth(st, "Bold", 6.4) - 7, y + 2, st, 6.4)
        reg_w(wid)
        y -= rh
    return y


ZONES = [(1, 23, "ESP32 U1 + flat wires", "esp32_place"), (24, 28, "I2C bus", "i2c_u3"), (33, 42, "U3 + LCD + HX711 leads", "i2c_u3"),
         (43, 50, "fan driver", "fan_driver"), (53, 54, "knob", "panel"), (56, 58, "NTC", "ntc"), (59, 60, "HOLD", "heated")]


@page("bb_overview")
def pg_bb_overview(d):
    c = d.page("THE BREADBOARD: MAP AND RAILS", "logic only: 3.3 V and 5 V, never 12 V")
    reg_i("WG p17 breadboard layout + rail notes", "breadboard overview")
    g = draw_bb(c, X0, TOP - 4, XR - X0, 1, 62, fade_rest=False, above=2.6, nums=True, labels=False)
    p = g.p
    yb = g.lo_y - 4
    for k, (c0, c1, t, key) in enumerate(ZONES):
        xa, xb = g.X(c0) - 0.45 * p, g.X(c1) + 0.45 * p
        c.setStrokeColor(NAVY)
        c.setLineWidth(1.2)
        c.line(xa, yb, xb, yb)
        c.line(xa, yb, xa, yb + 4)
        c.line(xb, yb, xb, yb + 4)
        c.setFillColor(NAVY)
        c.setFont("Bold", 7.6)
        tt = "%s  p.%d" % (t, PNO[key])
        dy = 10 if (c1 - c0 > 6 or k % 2 == 0) else 20
        c.drawCentredString((xa + xb) / 2, yb - dy, tt)
    caption(c, X0, TOP + 1, "top view, as printed on the board; every coloured disc = one wire end", 7.8)
    y = yb - 34
    x2 = X0 + 262
    x3 = X0 + 524
    w = 250
    sec(c, X0, y, "1  CHECK THE RAILS FIRST", NAVY, 10)
    yy = para(c, "Rails are assumed split at mid-board, between columns 31 and 32 (red ticks).", X0, y - 15, w, "Body", 8.5)
    yy = check_box(c, X0, yy - 2, w, ["Meter on continuity: each rail from column 2 to column 60. No beep = split: walk the "
                                      "probe to find the gap.",
                                      "The 4 bridges at columns 29-33 work only if your gap lies between 29 and 33. "
                                      "If it is elsewhere, move the bridges to straddle it."], size=8.2)
    sec(c, x2, y, "2  THE 5 SHORT RAIL WIRES", NAVY, 10)
    wire_rows(c, x2, y - 20, w, ["W19", "W20", "W21", "W22", "W23"], size=8, rh=20)
    sec(c, x3, y, "3  BUILD ORDER", NAVY, 10)
    yy = y - 16
    for k, (t, key) in enumerate([("4 flat wires FJ1-FJ4 under the ESP32", "esp32_place"), ("ESP32, then U3", "esp32_place"),
                                  ("small parts: Q1, R1-R3, C3, R6, C4", "fan_driver"), ("U-kit hops, then the jumpers", "i2c_u3"),
                                  ("module leads last, one module at a time", "lcd")]):
        c.setFillColor(NAVY)
        c.circle(x3 + 7, yy + 3, 7, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 8)
        c.drawCentredString(x3 + 7, yy, str(k + 1))
        c.setFillColor(INK)
        c.setFont("Body", 8.6)
        c.drawString(x3 + 19, yy, t)
        c.setFillColor(GREY)
        c.setFont("Bold", 8.6)
        c.drawRightString(XR, yy, "p.%d" % PNO[key])
        yy -= 16
    para(c, "Rails: top = 3V3 (inner, +) / GND (outer, -); bottom = 5V (inner, +) / GND (outer, -). W23 joins the two GND "
            "rails. Hole-by-hole list: breadboard_holes.csv.", x3, yy - 2, XR - x3, "Body", 8.2, color=GREY)


@page("esp32_place")
def pg_esp32_place(d):
    c = part_page(d, "U1", "ESP32 + THE 4 FLAT WIRES", "flat wires FIRST, then press the ESP32 in: it covers rows c-i, columns 3-23")
    bw = 486
    g = draw_bb(c, X0, TOP - 4, bw, 1, 29, hl=("W17", "W18", "W30", "W31", "W78"), hl_parts=("U1",), above=1.6)
    c.setFillColor(GREY)
    para(c, "Faded = wires of other pages (they leave row a as arcs). Dashed = OPTIONAL (FJ4 only with the servo).",
         X0, g.lo_y - 10, bw, "Body", 8)
    x = X0 + bw + 18
    w = XR - x
    pic(c, "w_bb", x, TOP - 150, w, 146, rings=[("esp", 20)], labels=[("esp", "ESP32 U1", (-30, 34), "focus")])
    y = TOP - 160
    para(c, "Breadboard on the base beside the test section, X 290-455 mm; ESP32 at X 300-351 mm.", x, y, w, "Body", 8, color=GREY)
    y -= 26
    y = sec(c, x, y, "DO THIS", NAVY, 10)
    for k, t in enumerate(["Bend 4 U-kit pieces into an L and lay them flat: FJ1 (W17), FJ2 (W30), FJ3 (W31); "
                           "FJ4 (W78) only with the servo.",
                           "Press the ESP32 in: pins in rows b and j, columns 6-20, USB end toward column 1.",
                           "W18: a7 -> top GND rail @8.",
                           "W14: micro-USB to the laptop - its ONLY supply."]):
        c.setFillColor(NAVY)
        c.circle(x + 6, y + 3, 6, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 7.5)
        c.drawCentredString(x + 6, y + 0.5, str(k + 1))
        y = para(c, t, x + 16, y, w - 16, "Body", 8.3) - 3
    reg_w("W14")
    warn(c, "VIN (b6) stays EMPTY: never the 5 V rail or USB 5 V into it. Never 5 V or 12 V on any GPIO.", x, y - 4, w, 8.6)
    wire_rows(c, X0, g.lo_y - 30, bw / 2 - 8, ["W17", "W30", "W31", "W78"], size=8, rh=21, title="FLAT WIRES (U-kit, under the ESP32)")
    wire_rows(c, X0 + bw / 2 + 8, g.lo_y - 30, bw / 2 - 8, ["W18", "W14"], size=8, rh=21, title="GROUND + USB")
    reg_p("U1")


ESP_FN = {"VIN": ("b6", None, "LEAVE EMPTY", "red"), "GND": ("b7", "W18", "-> top GND rail @8", None),
          "D27": ("b11", "W29", "a11 -> b50: fan tach", None), "D26": ("b12", "W58", "a12 -> d41: HX711 SCK via U3", None),
          "D25": ("b13", "W24", "a13 -> c43: fan PWM via R1", None), "D33": ("b14", "W57", "a14 -> d40: HX711 DT via U3", None),
          "D32": ("b15", "W74", "a15 -> c59: heated probe", "HOLD"), "D35": ("b16", "W71", "a16 -> c56: ambient NTC", None),
          "D34": ("b17", "W67", "a17 -> b53: speed knob", None),
          "3V3": ("j6", "W17", "FJ1 f6 -> top 3V3 rail @24", None), "D18": ("j14", "W78", "FJ4 i14 -> e27: servo", "OPTIONAL"),
          "D21": ("j16", "W30", "FJ2 g16 -> e25: I2C SDA", None), "D22": ("j19", "W31", "FJ3 h19 -> e26: I2C SCL", None)}


@page("esp32_pins")
def pg_esp32_pins(d):
    c = part_page(d, "U1", "ESP32: EVERY PIN", "DevKit V1 30-pin (classic WROOM-32) - check the silkscreen on YOUR board against this map")
    reg_i("WG p7 ESP32 every header pin", "ESP32 pin map")
    bwid = 150
    bx = PW / 2 - bwid / 2
    yt = TOP - 26
    pitch = 26
    bh = 15 * pitch + 18
    cxb = bx + bwid / 2
    _rr(c, bx, yt - bh, bwid, bh, HexColor("#1D2B44"), 8)
    _rr(c, cxb - 27, yt - bh + 22, 54, 92, HexColor("#B9BEC6"), 3)
    c.setFillColor(INK)
    c.setFont("Bold", 7.5)
    c.drawCentredString(cxb, yt - bh + 64, "WROOM-32")
    _rr(c, cxb - 16, yt - 4, 32, 18, HexColor("#C9CED6"), 2, INK)
    c.setFillColor(INK)
    c.setFont("Bold", 7.5)
    c.drawCentredString(cxb, yt + 18, "USB (micro) - toward column 1")
    c.setFillColor(WHITE)
    c.setFont("Black", 10)
    c.drawCentredString(cxb, yt - 40, "ESP32")
    c.setFont("Body", 7.5)
    c.drawCentredString(cxb, yt - 52, "top view")
    sides = [("left", ESP_BOT, "row j (bottom header)", bx), ("right", ESP_TOP, "row b (top header)", bx + bwid)]
    for side, pins, title, xe in sides:
        c.setFillColor(NAVY)
        c.setFont("Black", 8.6)
        if side == "left":
            c.drawRightString(xe - 8, yt + 4, title.upper())
        else:
            c.drawString(xe + 8, yt + 4, title.upper())
        for k, pn in enumerate(pins):
            y = yt - 18 - k * pitch
            used = pn in ESP_FN and ESP_FN[pn][1]
            c.setFillColor(GOLD if used or pn == "VIN" else HexColor("#9AA0A6"))
            c.rect(xe - 4, y - 4, 8, 8, fill=1, stroke=0)
            c.setFillColor(WHITE)
            c.setFont("Bold", 8.4)
            lab = ("GPIO" + pn[1:]) if pn.startswith("D") and used else pn
            if side == "left":
                c.drawString(xe + 7, y - 3, lab)
            else:
                c.drawRightString(xe - 7, y - 3, lab)
            hole = "%s%d" % ("j" if side == "left" else "b", 6 + k)
            fn = ESP_FN.get(pn) if (pn != "GND" or side == "right") else None
            if fn and fn[1]:
                reg_pin("U1", ("GPIO" + pn[1:]) if pn.startswith("D") else pn)
            sgn = -1 if side == "left" else 1
            x1 = xe + sgn * 12
            c.setFillColor(GREY)
            c.setFont("Bold", 8)
            if side == "left":
                c.drawRightString(x1, y - 3, hole)
            else:
                c.drawString(x1, y - 3, hole)
            xt = x1 + sgn * 26
            if fn and fn[1]:
                wid = fn[1]
                wline(c, [(xt + sgn * 4, y), (xt + sgn * 34, y)], wcol(wid), 3)
                disc(c, xt + sgn * 34, y, 8.5, wcol(wid), wid[1:], size=7.4, dash=bool(fn[3]))
                c.setFillColor(INK)
                c.setFont("Bold", 8.6)
                txt = "%s  %s" % (wid, fn[2])
                xx = xt + sgn * 48
                if side == "left":
                    c.drawRightString(xx, y - 3, txt)
                    if fn[3]:
                        st_pill(c, xx - c.stringWidth(txt, "Bold", 8.6) - 46, y - 3, fn[3], 6.4)
                else:
                    c.drawString(xx, y - 3, txt)
                    if fn[3]:
                        st_pill(c, xx + c.stringWidth(txt, "Bold", 8.6) + 5, y - 3, fn[3], 6.4)
                reg_w(wid)
            elif pn == "VIN":
                c.setFillColor(RED)
                c.setFont("Black", 8.6)
                c.drawString(xt, y - 3, "LEAVE EMPTY - never 5 V here")
            else:
                c.setFillColor(FADE_T)
                c.setFont("Body", 8)
                t = "not used" if pn != "GND" else "2nd GND - not needed"
                if side == "left":
                    c.drawRightString(xt, y - 3, t)
                else:
                    c.drawString(xt, y - 3, t)
    y = yt - bh - 14
    c.setFillColor(INK)
    para(c, "Top-header pins (row b) each have ONE free hole in row a - the jumpers start there. Bottom-header pins (row j) have "
            "NO free hole: 3V3, GPIO21, GPIO22 (and GPIO18) leave through the flat wires laid first. GPIO34 / 35 are input-only "
            "(fine for the knob and the NTC). W14 = the USB cable: power + serial. This pin map is for a classic ESP32 only, "
            "not C3 / S3.", X0, y, XR - X0, "Body", 8.4)
    reg_w("W14")
    reg_p("U1")
    reg_pin("U1", "USB")


def wire_rows_page_parts(c, x, y, w, items, size=8.4):
    """parts with their legs: [(ref, value, [(pin, hole), ...], note)]"""
    for ref, val, legs, note in items:
        st = part_status(ref)
        c.setFillColor(INK)
        c.setFont("Black", 9)
        c.drawString(x, y, ref)
        c.setFont("Bold", 8.4)
        c.drawString(x + 30, y, val)
        xl = x + 110
        if st in STC:
            pw_ = st_pill(c, x + 30 + c.stringWidth(val, "Bold", 8.4) + 6, y, st, 6.4)
            xl = max(xl, x + 30 + c.stringWidth(val, "Bold", 8.4) + 12 + pw_)
        c.setFont("Body", 8.2)
        c.setFillColor(INK)
        c.drawString(xl, y, "   ".join("%s: %s" % (pn, hole_txt(h)) for pn, h in legs))
        reg_p(ref)
        for pn, h in legs:
            reg_pin(ref, pn)
        if note:
            c.setFillColor(GREY)
            c.setFont("Body", 7.4)
            c.drawString(xl, y - 9, note)
            y -= 9
        y -= 15
    return y


@page("fan_driver")
def pg_fan_driver(d):
    c = part_page(d, "Q1", "FAN DRIVER Q1 + TACH PULL-UP R3", "GPIO25 -> R1 1 kOhm -> Q1 base; Q1 pulls the fan PWM pin low (signal inverted)")
    bw = 262
    g = draw_bb(c, X0, TOP - 2, bw, 41, 51, hl=("W24", "W25", "W26", "W27", "W28", "W29"),
                hl_parts=("Q1", "R1", "R2", "R3"), above=2.4)
    caption(c, X0, g.lo_y - 9, "columns 41-51; arcs = jumpers from the ESP32 row a", 7.6)
    x = X0 + bw + 18
    w = XR - x
    # Q1 pinout
    cx, cy = x + 40, TOP - 46
    p2 = c.beginPath()
    p2.moveTo(cx - 24, cy - 10)
    p2.lineTo(cx + 24, cy - 10)
    p2.lineTo(cx + 24, cy + 6)
    p2.curveTo(cx + 24, cy + 30, cx - 24, cy + 30, cx - 24, cy + 6)
    p2.close()
    c.setFillColor(HexColor("#1E1E1E"))
    c.drawPath(p2, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.setFont("Bold", 7.2)
    c.drawCentredString(cx, cy + 6, "2N2222A")
    c.drawCentredString(cx, cy - 3, "flat face")
    for k, t in enumerate("EBC"):
        xx = cx - 14 + k * 14
        c.setFillColor(HexColor("#B0B6BE"))
        c.rect(xx - 1.5, cy - 34, 3, 24, fill=1, stroke=0)
        c.setFillColor(INK)
        c.setFont("Black", 10)
        c.drawCentredString(xx, cy - 46, t)
    para(c, "Flat face toward you, legs down: E - B - C (ALJ pinout). On the breadboard the flat face points to row d.",
         x + 82, TOP - 22, w - 82, "Body", 8.6)
    y = TOP - 100
    y = wire_rows_page_parts(c, x, y, w, [
        ("Q1", "2N2222A", [("E", "c46"), ("B", "c47"), ("C", "c48")], ""),
        ("R1", "1 kOhm", [("1", "b43"), ("2", "b47")], "base series resistor"),
        ("R2", "10 kOhm", [("1", "a47"), ("2", "TOP-GND@47")], "keeps Q1 OFF while the ESP32 boots"),
        ("R3", "10 kOhm", [("1", "TOP-3V3@50"), ("2", "a50")], "tach pull-up to 3.3 V (never 5 V / 12 V)")])
    y = wire_rows(c, x, y - 4, w, ["W24", "W25", "W26", "W27", "W28", "W29"], size=8.2, rh=20.5, title="WIRES")
    y = check_box(c, x, y - 2, w, ["Q1 on diode test, red on the middle leg: 0.6-0.7 V to both outer legs = B.",
                                   "E vs C: meter hFE socket (NPN) or the ALJ datasheet - the higher hFE (~100-300) is the right way."],
                  size=8.2)
    warn(c, "Never drive fan pin 4 from 3.3 V: only Q1 pulls it low. W28 (GND reference) runs with W26 / W27.", x, y, w, 8.6)


@page("i2c_u3")
def pg_i2c_u3(d):
    c = part_page(d, "U3", "I2C BUS + LEVEL CONVERTER", "3.3 V I2C on GPIO21 / 22; U3 channels 1-2 = LCD (5 V), 3-4 = HX711 (5 V)")
    bw = 382
    g = draw_bb(c, X0, TOP - 2, bw, 23, 42, hl=("W30", "W31", "W47", "W48", "W49", "W50", "W51", "W52", "W95"),
                hl_parts=("U3", "R4", "R5", "R10", "R11"), pmax=17.4)
    para(c, "SDA bus = column 25 (a-e). SCL bus = column 26, carried to column 28 by link L2 (W95). Column 24 lies under "
            "FJ1: not usable.", X0, g.lo_y - 8, bw, "Bold", 7.6, color=GREY)
    x = X0 + bw + 16
    w = XR - x
    y = sec(c, x, TOP - 4, "MEASURE U3 FIRST", RED, 10)
    # spacing sketch
    for k, (lab, row, d_) in enumerate((("0.4 in = 10.2 mm", "row g", 10.2), ("0.5 in = 12.7 mm", "row h", 12.7))):
        xx = x + k * (w / 2)
        _rr(c, xx, y - 40, 62, 36, HexColor("#2F8F7A"), 3)
        _pins(c, xx + 6, y - 9, 6, 9)
        _pins(c, xx + 6, y - 9 - d_ * 2.2, 6, 9) if d_ * 2.2 < 30 else None
        c.setFillColor(INK)
        c.setFont("Bold", 8.2)
        c.drawString(xx + 66, y - 14, lab)
        c.setFont("Body", 8.2)
        c.drawString(xx + 66, y - 25, "HV pins -> " + row)
    y -= 52
    y = para(c, "LV pins always in row e, columns 36-41. Rows g and h of columns 36-41 stay free, so no wire moves.",
             x, y, w, "Body", 8.4) - 4
    y = wire_rows(c, x, y - 4, w, ["W30", "W31", "W95", "W47", "W48", "W49", "W50", "W51", "W52"], size=8, rh=19.6, title="WIRES")
    reg_p("U3", "R4", "R5")
    for pn in ("LV1", "LV2", "LV", "GND", "LV3", "LV4", "HV1", "HV2", "HV", "HV3", "HV4"):
        reg_pin("U3", pn)
    y = wire_rows_page_parts(c, x, y - 4, w, [
        ("R4", "4.7 kOhm", [("1", "TOP-3V3@35"), ("2", "a36")], "SDA pull-up: fit only if the bus has no pull-ups"),
        ("R5", "4.7 kOhm", [("1", "TOP-3V3@36"), ("2", "a37")], "SCL pull-up: fit only if the bus has no pull-ups")])
    check_box(c, x, y + 6, w, ["Power on: a U3 LV pin to GND = 3.3 V, an HV pin to GND = 5.0 V."], size=8.2)
    rows = [["U3 pin", "hole", "net"], ["LV1 / HV1", "e36 / g36", "SDA 3.3 V / LCD SDA 5 V"], ["LV2 / HV2", "e37 / g37", "SCL / LCD SCL"],
            ["LV / HV", "e38 / g38", "3V3 / 5V_AUX"], ["GND / GND", "e39 / g39", "GND (both to the common ground)"],
            ["LV3 / HV3", "e40 / g40", "HX711 DT"], ["LV4 / HV4", "e41 / g41", "HX711 SCK"]]
    table(c, rows, X0, g.lo_y - 25, [76, 80, 216], 7.8)


@page("pullups")
def pg_pullups(d):
    c = d.page("I2C PULL-UPS: DECIDE FIRST", "too many pull-ups overload the level converter: the LCD lines may sink at most 3 mA")
    reg_i("ELECTRICAL_NOTES pull-ups (PENDING_CHANGES row 6) + Build Guide 5.22 + LEGO C2", "pull-up decision page")
    # diagram: one SDA line with the pull-ups
    x0, y0 = X0 + 10, TOP - 34
    wline(c, [(x0, y0), (x0 + 450, y0)], "white", 3)
    c.setFillColor(INK)
    c.setFont("Bold", 8.6)
    c.drawString(x0, y0 + 8, "3V3 rail")
    wline(c, [(x0, y0 - 110), (x0 + 450, y0 - 110)], "blue", 3)
    c.drawString(x0, y0 - 124, "SDA bus (SCL is the same)")
    mods = [("U3 LV side", "10 kOhm", "keep", GREEN), ("INA219 U7", "10 kOhm", "keep", GREEN), ("MPU6050 U6", "4.7 kOhm", "keep (OPTIONAL)", GREEN),
            ("BMP280 #1 U5", "10 kOhm", "lift if U6 fitted", AMBER), ("BMP280 #2 U10", "10 kOhm", "LIFT always", RED)]
    for k, (m, r, act, col) in enumerate(mods):
        xx = x0 + 46 + k * 88
        c.setStrokeColor(HexColor("#777777"))
        c.setLineWidth(1.4)
        c.line(xx, y0, xx, y0 - 30)
        c.line(xx, y0 - 80, xx, y0 - 110)
        c.setFillColor(HexColor("#E9D8B4"))
        c.setStrokeColor(col)
        c.setLineWidth(2)
        c.roundRect(xx - 8, y0 - 80, 16, 50, 4, fill=1, stroke=1)
        if act.startswith("LIFT") or act.startswith("lift"):
            c.setStrokeColor(col)
            c.setLineWidth(2.5)
            c.line(xx - 14, y0 - 34, xx + 14, y0 - 76)
            c.line(xx + 14, y0 - 34, xx - 14, y0 - 76)
        c.setFillColor(INK)
        c.setFont("Bold", 8.4)
        c.drawString(xx + 12, y0 - 48, r)
        c.setFont("Bold", 8.4)
        c.drawCentredString(xx, y0 - 140, m)
        c.setFillColor(col)
        c.setFont("Black", 8.4)
        c.drawCentredString(xx, y0 - 152, act)
    x = X0 + 480
    w = XR - x
    rows = [["fitted / lifted", "per line", "LCD sink"], ["all keep their pull-ups", "1.63 kOhm", "3.22 mA: too much"],
            ["U10 lifted, U6 fitted, U5 kept", "1.95 kOhm", "under 2.2 kOhm"],
            ["U10 + U5 lifted, U6 fitted", "2.42 kOhm", "2.64 mA: OK"], ["U10 lifted, no U6 (U5 kept)", "3.33 kOhm", "2.31 mA: OK"]]
    sec(c, x, TOP - 4, "WHAT THE BUS READS", NAVY, 10)
    yt = table(c, rows, x, TOP - 14, [146, 64, w - 210], 8)
    step_box(c, x, yt - 8, w, "C2", "Prepare BOTH BMP280s before Assembly C2: address links, pull-ups lifted (U10 always; "
                                     "U5 too in the normal build with the MPU6050), U5's 4 wires. U5 cannot be reached once "
                                     "the pod is sealed. No MPU6050: U5 keeps its pair (bus 3.33 kOhm).")
    y = TOP - 222
    x1, w1 = X0, 370
    y1 = sec(c, x1, y, "LIFT A PULL-UP PAIR (module unpowered)", RED, 10)
    for k, t in enumerate(["Meter on 20 kOhm, one probe on the module's VCC pin.",
                           "Find the tiny resistor joining SDA to VCC (about 10 kOhm), then the one joining SCL to VCC.",
                           "Lift both: soldering iron + tweezers, or break them off with the tip of a craft knife. "
                           "Leave the resistors on CSB / SDO.",
                           "Check: SDA-VCC and SCL-VCC now read far above 10 kOhm."]):
        c.setFillColor(RED)
        c.circle(x1 + 6, y1 + 3, 6, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 7.5)
        c.drawCentredString(x1 + 6, y1 + 0.5, str(k + 1))
        y1 = para(c, t, x1 + 16, y1, w1 - 16, "Body", 8.6) - 3
    warn(c, "U5 is sealed in the pod and U10 in the balance box: decide BEFORE fitting them. MPU6050 to be fitted (normal "
            "build) = lift U5's pair too.", x1, y1 - 2, w1, 9)
    x2 = X0 + 396
    w2 = XR - x2
    y2 = sec(c, x2, y, "THE BUS CHECK (before first power)", GREEN, 10)
    y2 = check_box(c, x2, y2 + 4, w2, ["Everything wired, NOTHING powered (USB out, SW1 off).",
                                       "Red probe on the top 3V3 rail, black on the SDA bus (column 25), then on the SCL bus (column 26).",
                                       "2.2-4.0 kOhm on both = OK.",
                                       "Under 2.2 kOhm: U5's pair is still on - lift it (the pod has to come off). Over 4.0 kOhm: "
                                       "do not power up - a lead or link is missing."], title="METER, 20 kOhm RANGE", size=8.5)
    note_box(c, x2, y2 - 2, w2, ["R4 / R5 (3.3 V side) and R10 / R11 (LCD side) stay OFF. The LCD backpack has its own "
                                 "pull-ups: R10 / R11 on top would sink 3.79 mA."], size=8.3)


# ------------------------------------------------------------------ modules and sensors
@page("lcd")
def pg_lcd(d):
    c = part_page(d, "DS1", "LCD 16x2 WITH I2C BACKPACK", "JHD162A + black MH PCF8574 backpack at 5 V, behind U3 channels 1-2; address 0x27 or 0x3F")
    pic(c, "w_lcd", LX, TOP - 224, LW, 224, rings=[("lcd", 24), ("u3", 13)],
        labels=[("lcd", "LCD DS1 (behind panel M23)", (-10, 44), "focus"), ("u3", "U3", (34, -26), "part")])
    y = where_caption(c, LX, TOP - 238, LW, "Behind the control panel M23, window centred at X 330 mm. Panel M23 is HOLD: "
                                            "cut it after you measure the LCD, knob and switch.")
    g = draw_bb(c, LX, y - 6, LW, 33, 42, hl=("W53", "W54", "W55", "W56"), hl_parts=("U3", "R10", "R11"), rows="bottom")
    caption(c, LX, y - 6 - g.drawn - 8, "breadboard, lower half: LCD leads at i36 / i37 and the bottom rails @35", 7.6)
    yr = pin_panel(c, RX, TOP - 4, RW, "DS1", [("I2C backpack header", [("GND", [W_("W53")]), ("VCC", [W_("W54")]),
                                                                       ("SDA", [W_("W55")]), ("SCL", [W_("W56")])])],
                   "LCD backpack", HexColor("#1E1E1E"))
    yr = wire_rows_page_parts(c, RX, yr - 4, RW, [("R10", "4.7 kOhm", [("1", "BOT-5V@34"), ("2", "j36")], "LCD SDA pull-up to 5 V"),
                                                ("R11", "4.7 kOhm", [("1", "BOT-5V@36"), ("2", "j37")], "LCD SCL pull-up to 5 V")])
    yr = warn(c, "R10 / R11 stay OFF: the backpack already has pull-ups; both together would sink 3.79 mA (limit 3 mA). "
                 "Fit them only on a backpack WITHOUT pull-ups.", RX, yr + 4, RW, 8.8)
    note_box(c, RX, yr - 2, RW, ["Keep the LCD wires at 30 cm or less (~100 pF). The bus runs at 100 kHz (PCF8574 limit); if the "
                                 "LCD misbehaves, lower Wire.setClock() to 50000.",
                                 "Firmware tries 0x27 (PCF8574) and 0x3F (PCF8574A). With SW1 off at boot the LCD has no power: "
                                 "it is found again every 2 s.",
                                 "Shows: row 1 'RPM ... A ..%', row 2 the most important status or the force."], size=8.2)
    reg_p("DS1")


@page("panel")
def pg_panel(d):
    c = part_page(d, "RV1", "SPEED KNOB, SWITCH AND PANEL", "control panel M23 (HOLD) on the +Y edge of the base: LCD window, knob, rocker switch")
    pic(c, "w_panel", LX, TOP - 222, LW, 222, rings=[("knob", 16), ("sw", 14)],
        labels=[("knob", "knob RV1", (46, 44), "focus"), ("sw", "switch SW1", (-50, 44), "focus"), ("lcd", "LCD window", (10, -40), "part")])
    y = where_caption(c, LX, TOP - 236, LW, "Panel M23 180 x 90 mm on 2 P11 brackets. Knob X 400 mm, rocker X 440 mm, LCD "
                                            "centred X 330 mm. HOLD: cut the panel after measuring the three parts.")
    g = draw_bb(c, LX, y - 6, LW, 49, 57, hl=("W67", "W68", "W69", "W70"), hl_parts=("C3",), rows="top", above=2.0, pmax=15.5)
    caption(c, LX, y - 6 - g.drawn - 8, "breadboard columns 49-57: C3 and the knob leads", 7.6)
    yr = pin_panel(c, RX, TOP - 4, RW, "RV1", [("pins, shaft toward you", [("CCW", [W_("W68")]), ("wiper", [W_("W69")]),
                                                                          ("CW", [W_("W70")])])], "knob RV1", HexColor("#2F6FD0"))
    yr = wire_rows_page_parts(c, RX, yr - 4, RW, [("C3", "100 nF", [("1", "a53"), ("2", "TOP-GND@53")], "knob ADC filter")])
    yr = wire_rows(c, RX, yr + 2, RW, ["W67"], size=8.2)
    yr = note_box(c, RX, yr, RW, ["Knob gives 0-3.3 V on GPIO34 (ADC1, input only). Fully anticlockwise = 0 V, clockwise = 3.3 V.",
                                  "Linear (B10K) taper expected: check the marking. W68-W70: M-M 20 cm, one end cut and soldered "
                                  "to the pot lug.",
                                  "Interlock: the fan stays off until the knob has been at zero once. SW1 wiring: page %d."
                                  % PNO["power_entry"]], size=8.3)
    check_box(c, RX, yr, RW, ["Power on: c53 to GND = about 0 V fully anticlockwise, about 3.3 V fully clockwise."])
    reg_p("RV1", "C3", "SW1")


def m28_sketch(c, x, y_top, w, show_u10=True, show_hx=True):
    """inside face of the +Y balance-box wall M28 (seen from inside the box, flow to the right), to scale."""
    s = w / 80.0
    X0w, Z0w = 286.16, 3.0
    W_, H_ = 67.0, 79.0

    def P(X, Z):
        return x + 6 * s + (X - X0w) * s, y_top - 4 * s - (Z0w + H_ - Z) * s
    xa, ya = P(X0w, Z0w)
    xb, yb = P(X0w + W_, Z0w + H_)
    c.setFillColor(HexColor("#EFE3C3"))
    c.setStrokeColor(HexColor("#9A8556"))
    c.setLineWidth(1)
    c.rect(xa, ya, xb - xa, yb - ya, fill=1, stroke=1)
    hx, hz = 341.16, 42.5
    cx, cy = P(hx, hz)
    c.setFillColor(WHITE)
    c.setStrokeColor(INK)
    c.circle(cx, cy, 3 * s, fill=1, stroke=1)
    if show_hx:
        a, b = P(300, 12), P(334, 33)
        c.setFillColor(HexColor("#3C9A5F") if show_hx == "hl" else HexColor("#CFE5D6"))
        c.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], fill=1, stroke=1)
        c.setFillColor(WHITE if show_hx == "hl" else INK)
        c.setFont("Bold", 7.6)
        c.drawCentredString((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 3, "HX711 U4")
        for k in range(4):
            c.setFillColor(GOLD)
            c.rect(b[0] - 3, a[1] + 4 + k * 4.4, 2.4, 2.4, fill=1, stroke=0)
    if show_u10:
        a, b = P(336, 52), P(351, 63.5)
        c.setFillColor(PCB_P if show_u10 == "hl" else HexColor("#DCD0EC"))
        c.rect(a[0], a[1], b[0] - a[0], b[1] - a[1], fill=1, stroke=1)
        c.setFillColor(WHITE if show_u10 == "hl" else INK)
        c.setFont("Bold", 7.2)
        c.drawCentredString((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 3, "U10")
        for k in range(6):
            c.setFillColor(GOLD)
            c.rect(a[0] + 1.5 + k * (b[0] - a[0] - 3) / 6, b[1] - 3, 2, 2, fill=1, stroke=0)
    dim = HexColor("#B3261E")

    def hdim(x1, x2, yy, t, up=True):
        c.setStrokeColor(dim)
        c.setLineWidth(0.8)
        c.line(x1, yy, x2, yy)
        for xx in (x1, x2):
            c.line(xx, yy - 3, xx, yy + 3)
        c.setFillColor(dim)
        c.setFont("Bold", 7.4)
        c.drawCentredString((x1 + x2) / 2, yy + (3 if up else -9), t)

    def vdim(xx, y1, y2, t, left=False):
        c.setStrokeColor(dim)
        c.setLineWidth(0.8)
        c.line(xx, y1, xx, y2)
        for yy in (y1, y2):
            c.line(xx - 3, yy, xx + 3, yy)
        c.setFillColor(dim)
        c.setFont("Bold", 7.4)
        if left:
            c.drawRightString(xx - 4, (y1 + y2) / 2 - 3, t)
        else:
            c.drawString(xx + 4, (y1 + y2) / 2 - 3, t)
    hdim(xa, xb, yb + 8, "67 mm")
    vdim(xb + 44, ya, yb, "79 mm")
    hdim(cx, xb, cy - 3 * s - 8, "12 mm", up=False)
    vdim(xa - 6, ya, cy, "39.5 mm", left=True)
    if show_u10:
        a, b = P(336, 52), P(351, 63.5)
        vdim(b[0] + 12, cy + 3 * s, a[1], "6.5 mm")
        hdim(a[0], b[0], b[1] + 5, "15 mm")
    c.setFillColor(INK)
    c.setFont("Bold", 7.4)
    c.drawRightString(cx - 3.5 * s - 2, cy - 2.5, "6 mm hole")
    c.setFillColor(GREY)
    c.setFont("Body", 7.2)
    c.drawString(xa + 3, ya + 3, "M28 +Y wall, inside face (flow ->)")


@page("hx711")
def pg_hx711(d):
    c = part_page(d, "U4", "HX711 + LOAD CELL", "the force balance: 1 kg bar cell under the model, HX711 at 5 V inside the sealed balance box")
    pic(c, "w_hx711", LX, TOP - 214, LW, 214, rings=[("hx", 18), ("cell", 22)],
        labels=[("hx", "HX711 U4", (-40, 38), "focus"), ("cell", "load cell LC1", (40, 40), "focus"), ("hole", "6 mm hole", (46, -12), "part")])
    y = where_caption(c, LX, TOP - 228, LW, "Foam-taped upright inside the +Y box wall M28 (X 300-334, Z 12-33 mm), header toward +X. "
                                            "Its 4 leads leave through the 6 mm M28 hole with the U10 leads.")
    m28_sketch(c, LX + 34, y - 4, 200, show_u10=True, show_hx="hl")
    yr = pin_panel(c, RX, TOP - 4, RW, "U4", [
        ("logic header (male pins)", [("VCC", [W_("W62")]), ("SCK", [W_("W61")]), ("DT", [W_("W60")]), ("GND", [W_("W59")])]),
        ("bridge pads", [("E+", [W_("W63")]), ("E-", [W_("W64")]), ("A-", [W_("W66")]), ("A+", [W_("W65")]),
                         ("B-", [NC("channel B - not used")]), ("B+", [NC("channel B - not used")])])], "HX711 U4", PCB_G, sub_h=19.5)
    reg_p("LC1")
    for pn in ("Red (E+)", "Black (E-)", "Green (A+)", "White (A-)"):
        reg_pin("LC1", pn)
    yr = step_box(c, RX, yr, RW, "C7", "Before C7 closes the balance box: foam-tape the HX711 (and U10) inside the +Y M28, connect "
                                       "the cell leads to its pads - red E+, black E-, green A+, white A- - and pass the 8 leads "
                                       "(4 HX711 + 4 U10) out through the 6 mm hole. Seal it with Blu-Tack.")
    yr = note_box(c, RX, yr, RW, ["Owned 1 kg cell: green = A+ (S+), white = A- (S-). The cable runs inside the box from the "
                                  "fixed end, about 15 cm.",
                                  "ESP32 side: W57 GPIO33 -> d40 (U3 LV3), W58 GPIO26 -> d41 (U3 LV4) - page %d." % PNO["i2c_u3"]],
                  size=8.2)
    reg_w("W57", "W58")
    check_box(c, RX, yr, RW, ["Power on: press the sting lightly - the reading changes.",
                              "Keep the HX711 leads away from the 12 V wires (noise)."], size=8.3)
    reg_p("U4")


@page("bmp1")
def pg_bmp1(d):
    c = part_page(d, "U5", "BMP280 #1 IN THE PRESSURE POD", "settling-chamber static pressure + temperature; first half of the airspeed pair; address 0x76")
    pic(c, "w_u5", LX, TOP - 196, 148, 192, rings=[("u5", 14)], labels=[("u5", "U5 in pod P10", (10, 52), "focus")])
    pod_section(c, LX + 152, TOP - 4, LW - 152)
    y = where_caption(c, LX, TOP - 230, LW, "Pod P10 glued AIRTIGHT on the outside of the settling-chamber +Y wall M08, "
                                            "X 32-66 mm from the inlet face, over the 2 mm tap at X 57 mm, mid-height.")
    y = step_box(c, LX, y - 4, LW, "C2", "1 Links + pull-ups (page %d).  2 Thread the 4 thin wires in through the pod's 4 mm "
                                         "top hole FIRST.  3 Solder them to VCC, GND, SCL, SDA.  4 Test the pair side by side "
                                         "(3 Test Manual, T6.1).  5 Only then glue the pod." % PNO["pullups"])
    y = warn(c, "Any leak at the pod = wrong airspeed. A continuous glue bead all round; seal the wire hole with hot glue.",
             LX, y, LW, 8.6)
    u5_joint(c, LX, y - 2, LW)
    yr = pin_panel(c, RX, TOP - 4, RW, "U5", [("header", [("VCC", [W_("W32"), W_("W36")]), ("GND", [W_("W33"), W_("W37")]),
                                                         ("SCL", [W_("W34")]), ("SDA", [W_("W35")]), ("CSB", [W_("W36")]),
                                                         ("SDO", [W_("W37")])])], "BMP280 #1 U5", PCB_P, sub_h=19)
    yr = note_box(c, RX, yr, RW, ["Links on the back pads: CSB -> VCC (I2C mode), SDO -> GND (0x76). The two links cross: "
                                  "raise or insulate one.",
                                  "Inside the pod: 4 thin wires, 1.66 mm OD max (4 Dupont housings do not pass the 4 mm hole).",
                                  "Foam tape on the bare BACK, chip facing the tap, vent hole free."], size=8.1)
    g = draw_bb(c, RX, yr - 2, 200, 22, 29, hl=("W32", "W33", "W34", "W35", "W95"), rows="top", pmax=18)
    xc = RX + g.w + 10
    check_box(c, xc, yr - 2, XR - xc, ["Blow gently near the rim: no whistle, no leak.",
                                       "The tap (X 57 mm) sits inside the cavity (X 35-63 mm)."], size=8.2)
    caption(c, RX, yr - 2 - g.drawn - 8, "SDA a25, SCL b28 (via L2), rails @26", 7.6)
    reg_p("U5")


def u5_joint(c, x, y_top, w):
    """outside the pod: thin wire (about 50 mm) -> solder + heat-shrink -> male header pin -> female end of W32-W35."""
    c.setFillColor(NAVY)
    c.setFont("Black", 8.8)
    c.drawString(x, y_top - 9, "OUTSIDE THE POD: ONE JOINT PER WIRE (W32-W35)")
    wl = y_top - 36                                   # wire level
    c.setFillColor(ORANGE)
    c.rect(x, wl - 22, 18, 12, fill=1, stroke=0)
    c.rect(x + 22, wl - 22, 18, 12, fill=1, stroke=0)
    c.setFillColor(HexColor("#C9A227"))
    c.rect(x + 18, wl - 22, 4, 12, fill=1, stroke=0)   # hot-glue seal in the 4 mm hole
    c.setStrokeColor(HexColor("#555A63"))
    c.setLineWidth(1.6)
    c.setLineCap(1)
    p_ = c.beginPath()
    p_.moveTo(x + 20, wl - 22)
    p_.lineTo(x + 20, wl - 8)
    p_.curveTo(x + 20, wl, x + 26, wl, x + 34, wl)
    p_.lineTo(x + 138, wl)
    c.drawPath(p_, stroke=1, fill=0)
    dim = HexColor("#B3261E")
    c.setStrokeColor(dim)
    c.setLineWidth(0.8)
    c.line(x + 20, wl + 7, x + 138, wl + 7)
    for xx in (x + 20, x + 138):
        c.line(xx, wl + 4, xx, wl + 10)
    c.setFillColor(dim)
    c.setFont("Bold", 7.4)
    c.drawCentredString(x + 79, wl + 11, "about 50 mm outside the hole")
    c.setFillColor(HexColor("#3A3F47"))
    c.roundRect(x + 134, wl - 4, 28, 8, 2, fill=1, stroke=0)    # heat-shrink over the joint
    c.setFillColor(GOLD)
    c.rect(x + 162, wl - 1.2, 14, 2.4, fill=1, stroke=0)        # male header pin
    c.setFillColor(HexColor("#1E1E1E"))
    c.rect(x + 175, wl - 4, 22, 8, fill=1, stroke=0)            # female end of the jumper
    wline(c, [(x + 197, wl), (x + w - 14, wl)], "blue", 2.2)
    c.setFillColor(HexColor("#1E1E1E"))
    c.rect(x + (197 + w - 14) / 2 - 7, wl - 4, 14, 8, fill=1, stroke=0)   # chain joint (taped)
    arrow(c, x + w - 20, wl, x + w - 4, wl, HexColor("#1F63C6"), 2.2, 6)
    c.setFillColor(INK)
    c.setFont("Bold", 7.4)
    c.drawRightString(x + w, wl + 11, "2 chained M-F -> breadboard")
    c.drawCentredString(x + 148, wl - 14, "strip 5 mm, solder, heat-shrink")
    c.drawString(x + 132, wl - 25, "male pin into the jumper's female end")
    c.setFont("Body", 7.4)
    c.drawString(x, wl - 34, "pod top: 4 mm hole + hot-glue seal")
    c.setFillColor(GREY)
    c.drawString(x, wl - 46, "or: solder the thin wire straight onto the jumper's male pin")
    return wl - 52


def pod_section(c, x, y_top, w):
    """section through the +Y settling wall at the tap (X 57 mm), seen from downstream: wall, 2 mm tap, pod P10, BMP280 #1."""
    s = w / 36.0
    Y0, Z1 = 58.0, 140.0

    def P(Y, Z):
        return x + (Y - Y0) * s, y_top - 10 - (Z1 - Z) * s

    def R(Ya, Za, Yb, Zb, fill, edge=None):
        (xa, ya), (xb, yb) = P(Ya, Za), P(Yb, Zb)
        c.setFillColor(fill)
        if edge is not None:
            c.setStrokeColor(edge)
            c.setLineWidth(0.6)
        c.rect(min(xa, xb), min(ya, yb), abs(xb - xa), abs(yb - ya), fill=1, stroke=1 if edge is not None else 0)
    c.setFillColor(GREY)
    c.setFont("Bold", 7.6)
    c.drawString(x, y_top - 4, "SECTION AT THE TAP")
    wall, foam = HexColor("#D8B98A"), HexColor("#F2E6A8")
    R(70, 101, 73, 119, wall, HexColor("#9A8556"))
    R(70, 121, 73, 140, wall, HexColor("#9A8556"))
    R(73, 106, 85, 109, ORANGE)
    R(73, 131, 85, 134, ORANGE)
    R(82, 109, 85, 131, ORANGE)
    R(81, 114.25, 82, 125.75, foam)
    R(78, 114.25, 81, 125.75, PCB_P)
    R(77.2, 118.5, 78, 121.5, HexColor("#C9CED6"))
    ax, ay = P(60.5, 120)
    bx, by = P(76.6, 120)
    arrow(c, ax, ay, bx, by, HexColor("#1478D2"), 1.8, 6)
    px, py = P(64, 126)
    c.setFillColor(HexColor("#1478D2"))
    c.setFont("Bold", 7.4)
    c.drawCentredString(px, py, "chamber")
    c.drawCentredString(px, py - 9, "air")
    yl = P(0, 101)[1] - 12
    for col, t in ((wall, "settling wall M08, 3 mm"), (RED, "2 mm tap (in the wall)"), (ORANGE, "pod P10, open side on the wall"),
                   (PCB_P, "BMP280 #1: chip faces the tap"), (foam, "foam tape on its bare back")):
        c.setFillColor(col)
        c.setStrokeColor(INK)
        c.setLineWidth(0.4)
        c.rect(x, yl - 1, 9, 8, fill=1, stroke=1)
        c.setFillColor(INK)
        c.setFont("Body", 7.4)
        c.drawString(x + 13, yl, t)
        yl -= 10.5


@page("bmp2")
def pg_bmp2(d):
    c = part_page(d, "U10", "BMP280 #2 IN THE BALANCE BOX", "test-section static pressure via the 8 mm sting hole; second half of the airspeed pair; address 0x77")
    pic(c, "w_u10", LX, TOP - 200, LW, 196, rings=[("u10", 15)], labels=[("u10", "U10", (-36, 36), "focus"), ("hole", "6 mm hole", (40, -20), "part")])
    y = where_caption(c, LX, TOP - 214, LW, "Foam-taped inside the +Y box wall M28 at X 336-351, Z 52-63.5 mm, header up, "
                                            "just above the 6 mm cable hole.")
    m28_sketch(c, LX + 34, y - 4, 200, show_u10="hl", show_hx=True)
    yr = pin_panel(c, RX, TOP - 4, RW, "U10", [("header", [("VCC", [W_("W89"), W_("W93"), W_("W94")]), ("GND", [W_("W90")]),
                                                          ("SCL", [W_("W91")]), ("SDA", [W_("W92")]), ("CSB", [W_("W93")]),
                                                          ("SDO", [W_("W94")])])], "BMP280 #2 U10", PCB_P, sub_h=19)
    yr = step_box(c, RX, yr, RW, "C2", "Prepare U10 together with U5: solder its links CSB -> VCC and SDO -> VCC (0x77) and lift "
                                       "its SDA / SCL pull-ups (page %d; leave the CSB / SDO resistors). It is foam-taped into the "
                                       "box at Assembly C7." % PNO["pullups"])
    g = draw_bb(c, RX, yr - 2, RW * 0.62, 24, 37, hl=("W89", "W90", "W91", "W92", "W95"), rows="top")
    xn = RX + RW * 0.62 + 10
    para(c, "VCC / GND on the rails at column 34 (rail holes 30 / 32 lie under the bridges). SCL in c28 (via L2). SDA in c36: "
            "the U3 LV1 strip, joined to column 25 by W47.", xn, yr - 8, XR - xn, "Body", 7.8)
    yb = yr - 2 - g.drawn - 6
    note_box(c, RX, yb, RW, ["Links on the back pads: CSB -> VCC and SDO -> VCC = 0x77 (U5 has SDO -> GND). They do not cross.",
                             "The box must stay airtight except for the sting hole: Blu-Tack the 6 mm hole after the 8 leads pass."],
             size=8.1)
    reg_p("U10")


@page("mpu")
def pg_mpu(d):
    c = part_page(d, "U6", "MPU6050 VIBRATION SENSOR", "GY-521 on fan saddle S5; address 0x68", band=NAVY)
    st_pill(c, PW - 70 * MM, PH - 19 * MM, "OPTIONAL", 9)
    pic(c, "w_mpu", LX, TOP - 236, LW, 236, rings=[("mpu", 16)], labels=[("mpu", "GY-521 on P09", (-40, 40), "focus")])
    y = where_caption(c, LX, TOP - 250, LW, "Plate P09 (26 x 22 x 4 mm) glued on the downstream face of saddle S5, centred, lower "
                                            "edge 22 mm above the base top. GY-521 hot-glued flat on it, pins free.")
    g = draw_bb(c, LX, y - 6, LW, 22, 29, hl=("W42", "W43", "W44", "W45"), rows="top", pmax=15.5)
    caption(c, LX, y - 6 - g.drawn - 8, "breadboard: SDA c25, SCL c26, rails @28", 7.6)
    yr = pin_panel(c, RX, TOP - 4, RW, "U6", [("header", [("VCC", [W_("W42")]), ("GND", [W_("W43")]), ("SCL", [W_("W44")]),
                                                         ("SDA", [W_("W45")]), ("XDA", [NC("aux I2C - not used")]),
                                                         ("XCL", [NC("aux I2C - not used")]),
                                                         ("AD0", [ON("pulled low on the module = 0x68: no wire (W46 not used)")]),
                                                         ("INT", [NC("interrupt - not used")])])], "GY-521 U6", PCB_B, sub_h=19.5)
    yr = step_box(c, RX, yr, RW, "C9", "At Assembly C9: glue P09 on S5, hot-glue the GY-521 flat on it with its pins free, then "
                                       "plug the 4 lead chains W42-W45 onto VCC, GND, SCL, SDA.", when="AT")
    note_box(c, RX, yr, RW, ["Leads: 2 chained 30 cm M-F jumpers each, routed along the base to the breadboard.",
                             "Keep the module off the fan frame: it measures the vibration through the saddle. Axes are printed "
                             "on the board.",
                             "Fitting it brings the I2C bus to about 1.95 kOhm: lift U5's pull-ups too (page %d)." % PNO["pullups"]],
             size=8.3)
    reg_p("U6")


@page("ntc")
def pg_ntc(d):
    c = part_page(d, "RT1", "AMBIENT TEMPERATURE PROBE", "3V3 -> R6 10 kOhm -> GPIO35 -> NTC 10 kOhm B3950 -> GND, filtered by C4 100 nF")
    pic(c, "w_ntc", LX, TOP - 220, LW, 220, rings=[("collar", 14)],
        labels=[("collar", "collar P06: NTC port", (-40, 40), "focus"), ("heat", "heated-probe port (HOLD, taped)", (30, 46), "part")])
    y = where_caption(c, LX, TOP - 234, LW, "Through collar P06 in the lid, upstream port: X 274.7, Y -18 mm. Bead about 22 mm "
                                            "below the lid. Seal the port with Blu-Tack.")
    g = draw_bb(c, LX, y - 6, LW, 52, 59, hl=("W71", "W72", "W73"), hl_parts=("R6", "C4"), rows="top", above=2.0, pmax=15.5)
    caption(c, LX, y - 6 - g.drawn - 8, "breadboard columns 52-59", 7.6)
    yr = pin_panel(c, RX, TOP - 4, RW, "RT1", [("glass bead, 2 leads", [("1", [W_("W72")]), ("2", [W_("W73")])])],
                   "NTC RT1", HexColor("#7A8A96"))
    yr = wire_rows_page_parts(c, RX, yr - 4, RW, [("R6", "10 kOhm", [("1", "TOP-3V3@56"), ("2", "a56")], "divider top"),
                                                ("C4", "100 nF", [("1", "b56"), ("2", "TOP-GND@57")], "ADC filter")])
    yr = wire_rows(c, RX, yr + 2, RW, ["W71"], size=8.2)
    yr = note_box(c, RX, yr, RW, ["HaiWang MF58 10 kOhm, B = 3950 K (set in the firmware). Measure R6's real value and enter it "
                                  "(NTC_R_TOP).",
                                  "Uncalibrated error up to +/-4.9 C: calibrate at two temperatures against a reference thermometer.",
                                  "Firmware flags NTC_FAULT above 3000 mV (open) or below 20 mV (short)."], size=8.3)
    check_box(c, RX, yr, RW, ["Power on, room temperature: c56 to GND about 1.65 V at 25 C."])
    reg_p("RT1", "R6", "C4")


@page("heated")
def pg_heated(d):
    c = part_page(d, "RT2", "HEATED PROBE - DO NOT BUILD YET", "HOLD until the bead power rating is confirmed; holes and wire numbers are reserved",
                  band=HexColor("#9A5B00"))
    pic(c, "w_heat", LX, TOP - 236, LW, 236, rings=[("probe", 14)],
        labels=[("probe", "heated-probe port (taped shut)", (-30, 40), "focus"), ("r7", "R7 / R8 on the perfboard", (20, -30), "part")])
    y = where_caption(c, LX, TOP - 250, LW, "Probe through the second collar P06 at X 289.7, Y 18 mm (tape it shut until then). "
                                            "R7 / R8 on the perfboard, R9 / C5 on the breadboard.")
    g = draw_bb(c, LX, y - 6, LW, 53, 61, hl=("W74", "W75"), hl_parts=("R9", "C5"), rows="top", above=2.0, pmax=15.5)
    caption(c, LX, y - 6 - g.drawn - 8, "breadboard: R9 / C5 holes reserved (leave empty)", 7.6)
    yr = warn(c, "HOLD: leave all of this out. Perfboard H8 / L8 and L12 / P12, breadboard a59 / b59 stay EMPTY.", RX, TOP - 4, RW, 9.2)
    yr = wire_rows_page_parts(c, RX, yr - 8, RW, [
        ("R7", "4.7 kOhm", [("1", "PB H8"), ("2", "PB L8")], "12V_SW -> HEAT_NODE: heater current limit"),
        ("RT2", "10 kOhm NTC", [("1", "W76 -> PB L10"), ("2", "W77 -> PB R10")], "self-heated bead (type HOLD)"),
        ("R8", "47 kOhm", [("1", "PB L12"), ("2", "PB P12")], "HEAT_NODE -> NTC_HEAT: divider upper"),
        ("R9", "10 kOhm", [("1", "a59"), ("2", "TOP-GND@59")], "divider lower"),
        ("C5", "100 nF", [("1", "b59"), ("2", "TOP-GND@60")], "ADC filter")])
    yr = wire_rows(c, RX, yr, RW, ["W74", "W75", "W76", "W77"], size=8.2, title="RESERVED WIRES")
    note_box(c, RX, yr, RW, ["HEAT_NODE can reach 12 V: never connect it to a GPIO. Open-NTC worst case at the ADC: 1.945 V.",
                             "Candidate bead once checked: an MF58 10 kOhm B3950. Its leads need about 0.7 m more red silicone "
                             "than was bought: buy about 1 m first."], size=8.3)


@page("servo")
def pg_servo(d):
    c = part_page(d, "J4", "SG90 SERVO + ITS OWN 5 V SUPPLY U9", "OPTIONAL: own LM2596 (U9) on switched 12 V, signal straight from GPIO18 at 3.3 V")
    st_pill(c, PW - 70 * MM, PH - 19 * MM, "OPTIONAL", 9)
    pic(c, "w_servo", LX, TOP - 236, LW, 236, rings=[("u9", 18)], labels=[("u9", "LM2596 U9 on splice M04", (-30, 40), "focus")])
    y = where_caption(c, LX, TOP - 250, LW, "U9 on the base splice plate M04 (X 500-543 mm). Servo plug on perfboard header J4 "
                                            "(M22-M24). Fit only with SERVO_ENABLED 1 in the firmware.")
    y = warn(c, "Set U9 OUT to 5.0 V with the meter BEFORE the servo is plugged in.", LX, y - 6, LW, 8.8)
    warn(c, "Servo current returns only through the perfboard servo track to U9 OUT-, never through the breadboard or the "
            "load-cell wiring.", LX, y - 2, LW, 8.8)
    yr = pin_panel(c, RX, TOP - 4, RW, "U9", [
        ("input pads", [("IN+", [W_("W87")]), ("IN-", [W_("W88"), ON("= OUT- on the module")])]),
        ("output pads", [("OUT+", [W_("W84")]), ("OUT-", [W_("W85")])])], "LM2596 U9", PCB_B, sub_h=19.5)
    yr = pin_panel(c, RX, yr, RW, "J4", [("servo plug onto a 1 x 3 header", [
        ("brown", [LEG("PB M22", "SERVO_GND track -> W85")]), ("red", [LEG("PB M23", "SERVO_5V_PWR track -> W84")]),
        ("orange", [LEG("PB M24", "SERVO_SIG track -> W86")])])], "SG90 J4", HexColor("#2E6FD8"), sub_h=19.5)
    yr = wire_rows(c, RX, yr, RW, ["W86", "W78"], size=8.2, title="SIGNAL")
    note_box(c, RX, yr, RW, ["A 3.3 V signal is not guaranteed by the SG90 listing: bench-check it. W84 / W85 = a twisted pair.",
                             "U9's own module capacitors replace C2 (not bought). Without the servo the firmware drives GPIO18 LOW.",
                             "Servo firmware: install the ESP32Servo library, set SERVO_ENABLED 1 (build 2 not compiled yet)."],
             size=8.1)
    reg_p("U9", "J4")


# ------------------------------------------------------------------ checks, firmware
def check_table(c, rows, x, y, widths, size=8.2, head=("CHECK", "EXPECT", "YOUR READING")):
    rr = [list(head)] + [[a, b, ""] for a, b in rows]
    y2 = table(c, rr, x, y, widths, size)
    return y2


@page("before_power")
def pg_before_power(d):
    c = d.page("BEFORE FIRST POWER", "adapter + USB unplugged; meter on continuity unless stated; stop at the first surprise")
    reg_i("WG p27 section A (11 rows)", "before-power checklist")
    c.saveState()
    c.translate(XR - 50, YB + 60)
    c.scale(1.8, 1.8)
    ICONS["meter"](c, 0, 0)
    c.restoreState()
    rows = [("Perfboard: count the holes; the plan uses columns 1-24, rows A-R only", "at least 24 x 18"),
            ("Level converter: gap between its two pin rows, before plugging it in", "0.4 in: HV row g;  0.5 in: HV row h"),
            ("Each breadboard rail, column 2 to column 60, before the bridges", "no beep = split: gap must be between columns 29 and 33"),
            ("Each rail, column 2 to column 60, bridges W19-W22 fitted", "beep"),
            ("Perfboard 12V_SW track to GND track", "no beep (C1 may chirp once)"),
            ("Breadboard 3V3 rail to GND, and 5V rail to GND", "no beep"),
            ("J1 sleeve - perfboard GND - both breadboard GND rails - ESP32 GND (b7)", "beep everywhere (one ground)"),
            ("ESP32 VIN (b6) to the 5V rail; any 12 V point to any breadboard hole", "no beep"),
            ("Q1 on diode test, red on the middle leg", "0.6-0.7 V to both outer legs = B"),
            ("Q1 E vs C: meter hFE socket (NPN) or the ALJ datasheet", "higher hFE (~100-300) = right way"),
            ("D1 on diode test: red on anode (PB F12), black on band (PB F6)", "0.2-0.4 V; reversed: open"),
            ("I2C pull-ups, 20 kOhm range: red on top 3V3 rail, black on SDA (col 25), then SCL (col 26)",
             "2.2-4.0 kOhm; under 2.2: lift U5's too")]
    y = check_table(c, [(("%d   " % (i + 1)) + a, b) for i, (a, b) in enumerate(rows)], X0, TOP - 4, [430, 230, 110], 9.4)
    y = warn(c, "Over 4.0 kOhm on the I2C check, or any beep that should not be there: do NOT power up - find the missing or "
                "wrong wire first.", X0, y - 10, 660, 9.2)
    note_box(c, X0, y - 2, 660, ["Also: the adapter is centre-positive (meter on its plug: + on the centre pin) - page %d."
                                 % PNO["power_entry"]], size=8.4)


@page("first_power")
def pg_first_power(d):
    c = d.page("FIRST POWER-ON", "one step at a time; design values - write what your meter shows; stop at the first surprise")
    reg_i("WG p27 section B (9 rows)", "first power-on")
    rows = [("Adapter in, SW1 OFF: J1 + to -", "12 V nominal (regulated adapter)"),
            ("SW1 ON, LM2596 OUT NOT connected, ESP32 not connected: adjust LM2596 OUT", "5.00 V before any load"),
            ("Fan alone on J2, W27 not yet on the breadboard: J2 pin 3 (tach) to GND", "3.3 V or less - else STOP"),
            ("SW1 OFF. Fit W15 / W16, SW1 ON: bottom 5V rail to GND", "5.0 V"),
            ("ESP32 on the laptop USB only: top 3V3 rail to GND", "3.3 V"),
            ("Probe every ESP32 jumper hole (a11-a17) and the SDA / SCL buses", "never above 3.3 V"),
            ("From now on: SW1 OFF -> plug the USB -> SW1 ON", "fan stays off until the knob has been at zero once"),
            ("U3: an LV pin to GND, an HV pin to GND", "LV 3.3 V, HV 5.0 V"),
            ("Servo only: LM2596 U9 OUT with nothing connected (adjust), then plug J4", "5.0 V before the servo goes on")]
    y = check_table(c, [(("%d   " % (i + 1)) + a, b) for i, (a, b) in enumerate(rows)], X0, TOP - 4, [430, 230, 110], 9.8)
    yy = warn(c, "Step 3 above 3.3 V: STOP - the fan's own tach pull-up is too high for GPIO27. Do not fit W27.",
              X0, y - 10, 520, 9)
    warn(c, "USB unplugged / ESP32 reset with SW1 ON = fan at FULL speed. SW1 is the stop.", X0, yy - 2, 520, 9)
    lm2596_set(c, X0 + 560, y - 60, 200)


@page("firmware")
def pg_firmware(d):
    c = d.page("FIRMWARE + SERIAL MONITOR", "05_Firmware_and_Logger; the same steps are F1-F3 of the 3 Test and Calibration Manual")
    reg_i("Build Guide 6.1 / 6.2 + firmware README + .ino setup()", "flash + serial monitor")
    x, w = X0, 360
    y = sec(c, x, TOP - 4, "FLASH IT (SW1 OFF)", NAVY, 10.5)
    for k, t in enumerate(["Arduino IDE 2 -> Boards Manager: esp32 by Espressif 3.3.12. Board: ESP32 Dev Module.",
                           "Library Manager: LiquidCrystal I2C 1.1.2 (Frank de Brabander), Adafruit BMP280 3.0.0, Adafruit "
                           "INA219 1.2.3, Adafruit MPU6050 2.2.9. The HX711 needs no library.",
                           "Open ENR206_WindTunnel/ENR206_WindTunnel.ino, plug a DATA micro-USB cable, upload.",
                           "No COM port: install the driver printed on the board's USB chip (CP210x or CH340). Stuck at "
                           "'Connecting...': hold BOOT.",
                           "No IDE: python -m esptool --chip esp32 --port COM5 write_flash 0x0 "
                           "compiled_binaries/ENR206_WindTunnel.ino.merged.bin (your COM port)."]):
        c.setFillColor(NAVY)
        c.circle(x + 6, y + 3, 6, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 7.5)
        c.drawCentredString(x + 6, y + 0.5, str(k + 1))
        y = para(c, t, x + 16, y, w - 16, "Body", 8.5) - 3
    y = sec(c, x, y - 6, "THEN OPEN THE SERIAL MONITOR: 115200 BAUD", NAVY, 10)
    lines = ["# ENR206 wind tunnel firmware - classic ESP32 DevKit V1",
             "# Arduino-ESP32 core 3.3.12",
             "# tach PPR = 2 (UNVERIFIED), PWM 25000 Hz inverted",
             "# LCD    : MISSING (0x27/0x3F) - looking again every 2 s",
             "# BMP280 : ok (0x76)",
             "# BMP280b: ok (0x77, balance box) - airspeed from the pressure pair",
             "# INA219 : ok (0x40)",
             "# MPU6050: ok (0x68)",
             "# servo  : disabled - GPIO18 driven LOW",
             "# load cell: not calibrated - force = NA (use: cal <counts_per_N>)",
             "# INTERLOCK: fan stays off until the knob is turned to zero",
             "# tare: pending - waits for valid HX711 data (SW1 on) with the fan stopped",
             "millis,duty_cmd_pct,rpm,tach_hz,hx_raw,force_N_or_NA,p_Pa,...",
             "... after SW1 ON:   # LCD    : found at 0x27"]
    h = len(lines) * 10.4 + 10
    box(c, x, y - h + 6, w, h, HexColor("#1E1E24"))
    yy = y - 4
    for ln in lines:
        c.setFillColor(HexColor("#9BE59B") if not ln.startswith("...") else HexColor("#F4C20D"))
        c.setFont("Mono", 7.3)
        c.drawString(x + 6, yy, ln)
        yy -= 10.4
    para(c, "With SW1 OFF at boot (the normal order) the LCD has no power: it shows as MISSING, then 'found' a few seconds after "
            "SW1 ON. One CSV line every 100 ms (10 Hz); lines starting with # are info.", x, y - h - 2, w, "Body", 8, color=GREY)
    x2 = X0 + 384
    w2 = XR - x2
    y2 = sec(c, x2, TOP - 4, "TYPE i2cscan AND ENTER", GREEN, 10.5)
    box(c, x2, y2 - 26, w2, 30, HexColor("#1E1E24"))
    c.setFillColor(HexColor("#9BE59B"))
    c.setFont("Mono", 7.6)
    c.drawString(x2 + 6, y2 - 6, "# i2c scan: 0x27 0x40 0x68 0x76 0x77  (5 devices)")
    c.drawString(x2 + 6, y2 - 17, "# expected: 0x27/0x3F LCD, 0x40 INA219, 0x68 MPU6050, 0x76 + 0x77 BMP280")
    y2 -= 40
    y2 = sec(c, x2, y2, "STATUS FLAGS (CSV column status_flags, hex)", NAVY, 9.5)
    flags = [("0x0001", "INTERLOCK: knob not yet at zero"), ("0x0002", "OVERRIDE: duty set over serial"),
             ("0x0004", "TARING (fan held off, max 3 s)"), ("0x0008", "HX_MISSING: no HX711 data > 1 s"),
             ("0x0010", "NO_CAL: force = NA until 'cal'"), ("0x0020", "BMP_MISSING (0x76)"), ("0x0040", "INA_MISSING"),
             ("0x0080", "MPU_MISSING (optional)"), ("0x0100", "LCD_MISSING (searched every 2 s)"),
             ("0x0200", "NTC_FAULT: open / short"), ("0x0400", "TACH_FAULT: duty > 20 %, no pulses 3 s"),
             ("0x0800", "NO_12V: INA219 bus < 10 V"), ("0x1000", "TARE_PENDING"), ("0x2000", "BMP2_MISSING (0x77)"),
             ("0x4000", "DP_NOZERO: stop the fan ~10 s or 'pzero'")]
    for k, (f, t) in enumerate(flags):
        col, row = k % 2, k // 2
        xx, yy = x2 + col * (w2 / 2), y2 - row * 11.5
        c.setFillColor(NAVY)
        c.setFont("Mono", 7.6)
        c.drawString(xx, yy, f)
        c.setFillColor(INK)
        c.setFont("Body", 7.6)
        c.drawString(xx + 36, yy, t)
    y2 -= 8 * 11.5 + 6
    y2 = sec(c, x2, y2, "COMMANDS", NAVY, 9.5)
    cmds = [("help", "list the commands"), ("i2cscan", "list the I2C addresses that answer"), ("tare", "zero the load cell (fan stopped)"),
            ("cal <counts_per_N>", "store the force calibration"), ("duty <pct>", "serial fan duty (knob ignored)"),
            ("auto", "back to the knob (turn it to zero first)"), ("pzero", "zero the airspeed pair (fan stopped)"),
            ("header", "print the CSV header again"), ("servo <deg>", "only with SERVO_ENABLED 1")]
    for k, (a, b) in enumerate(cmds):
        col, row = k % 2, k // 2
        xx, yy = x2 + col * (w2 / 2), y2 - row * 11.5
        c.setFillColor(NAVY)
        c.setFont("Mono", 7.6)
        c.drawString(xx, yy, a)
        c.setFillColor(GREY)
        c.setFont("Body", 7.4)
        c.drawString(xx + 6 + c.stringWidth(a, "Mono", 7.6), yy, b)
    y2 -= 5 * 11.5 + 6
    note_box(c, x2, y2, w2, ["Live plot on the laptop: pip install pyserial matplotlib numpy, then python "
                             "Logger/wind_tunnel_logger.py --port COM5 --plot (--list shows the ports).",
                             "LCD row 2 shows the most important status: 12V OFF (SW1?), KNOB TO ZERO, TARING..., HX711 NO DATA, "
                             "TARE PENDING, CHECK FAN/TACH - else the force."], size=8.1)


@page("fw_checks")
def pg_fw_checks(d):
    c = d.page("FIRMWARE CHECKS", "serial monitor or logger, normal start-up order (SW1 OFF -> USB -> SW1 ON)")
    reg_i("WG p27 section C (13 rows) + calibration note", "firmware checks")
    rows = [("i2cscan (bus at 100 kHz)", "0x40 INA219, 0x76 + 0x77 BMP280 pair, 0x27 or 0x3F LCD, 0x68 MPU6050 (if fitted)"),
            ("Device missing from the scan", "re-check its 4 leads; R4 / R5, R10 / R11 stay off"),
            ("Airspeed pair: fan stopped 10 s after start-up, read dp_Pa / v_dp_mps", "dp near 0 Pa, v_dp 0; no 0x2000 / 0x4000 flag"),
            ("Knob fully anticlockwise / clockwise (GPIO34)", "about 0 V / 3.3 V; fan off until the knob was at zero"),
            ("Fan speed with the knob; INA219 current at full speed", "rises smoothly; at most 0.33 A (fan rating)"),
            ("Knob just above 6 % (fan stop below 6 %): J2 pin 4 duty / fan speed", "fan turns slowly and steadily"),
            ("Tach: RPM = 60 x f / PPR, PPR = 2 assumed", "compare with a phone strobe / tachometer"),
            ("Ambient NTC on GPIO35 at room temperature", "about 1.65 V at 25 C; then 2-point calibration"),
            ("HX711: press the sting lightly", "reading changes (clock 6 us high / 6 us low, under 50 us)"),
            ("SW1 OFF, USB in: serial / LCD status", "12 V reported off (INA219 < 10 V); fan off; no error loop"),
            ("SW1 OFF, USB in: U3 LV pins with the meter", "3.3 V logic (no back-feed from the 5 V rail)"),
            ("Servo only: sweep it from GPIO18 (3.3 V signal - bench-check)", "moves, no ESP32 reset"),
            ("Unplug the USB with the fan running", "fan runs at FULL speed (not safe): SW1 is the stop")]
    y = check_table(c, [(("%d   " % (i + 1)) + a, b) for i, (a, b) in enumerate(rows)], X0, TOP - 4, [330, 340, 100], 8.4)
    y -= 10
    w = (XR - X0 - 16) / 2
    note_box(c, X0, y, w, ["Ambient NTC: uncalibrated error up to +/-4.9 C from part tolerances. Calibrate against a reference "
                           "thermometer at two temperatures before using it. The heated probe stays HOLD.",
                           "Force: 'tare' with the fan stopped, then 'cal <counts_per_N>' = (raw with mass - raw tared) / (m x 9.81)."],
             "CALIBRATION", size=8.2)
    x2 = X0 + w + 16
    rows2 = [["page", "what"], ["F1 / F2", "flash the firmware; live logger and serial commands"], ["F3", "first start: firmware checks"],
             ["T6.1", "BMP280 pair on the bench - before pod P10 is glued (Assembly C2)"], ["Leak, T4", "tissue leak test, air acceptance"],
             ["T6, T1, T2", "BMP280 pair installed; HX711 noise; force calibration"], ["T3, T5", "PWM sweep; NTC 2-point calibration"]]
    yy = note_box(c, x2, y, w, ["Wired and checked? All tests (T1-T6 = the old bench tests B1-B6), calibration and the test runs "
                                "are in the 3 Test and Calibration Manual. They are not repeated here."], "NEXT: 3 TEST AND CALIBRATION MANUAL",
                  size=8.2)
    table(c, rows2, x2, yy - 2, [70, w - 70], 7.8)
    reg_i("Build Guide 6.3 bench tests B1-B6", "pointer to the 3 Test and Calibration Manual (T1-T6)")


# ------------------------------------------------------------------ wire checklist + parts index
WIRE_PAGE = {}            # wire -> part page key (where it is drawn pin by pin)


def wire_check_pages():
    groups = OrderedDict()
    for w in WIRES:
        groups.setdefault(w["group"], []).append(w)
    items = []
    for gname, ws in groups.items():
        items.append(("G", gname))
        for w in ws:
            if w["status"] != "NOT USED":
                items.append(("W", w))
    return items


def draw_wire_page(c, items, x, y_top, w):
    y = y_top
    for kind, it in items:
        if kind == "G":
            c.setFillColor(NAVY)
            c.setFont("Black", 8.4)
            c.drawString(x, y - 9, it.upper())
            c.setStrokeColor(NAVY)
            c.setLineWidth(0.6)
            c.line(x, y - 12, x + w, y - 12)
            y -= 15
            continue
        wv = it
        wid = wv["wire"]
        st = wstatus(wid)
        c.setStrokeColor(INK)
        c.setLineWidth(0.8)
        c.rect(x, y - 11, 8.5, 8.5, fill=0, stroke=1)
        disc(c, x + 22, y - 6.8, 7, wcol(wid), wid[1:], size=6.8, dash=bool(st))
        fm, fs_ = ep_short(wv["from"], wv["from_detail"])
        tm, ts = ep_short(wv["to"], wv["to_detail"])
        a_ = fm + (" (%s)" % fs_ if fs_ and fs_ not in ("fan", "load cell") else "")
        b_ = tm + (" (%s)" % ts if ts and ts not in ("fan", "load cell", "fan header") else "")
        txt = "%s  ->  %s" % (a_, b_)
        if c.stringWidth(txt, "Bold", 7.2) > w - 96:
            txt = "%s  ->  %s" % (fm, tm)
        fz = 8.2
        while c.stringWidth(txt, "Bold", fz) > w - 96 and fz > 7:
            fz -= 0.2
        c.setFillColor(INK)
        c.setFont("Bold", fz)
        c.drawString(x + 34, y - 6, txt)
        c.setFillColor(GREY)
        c.setFont("Body", 7.1)
        sub = stock_txt(wv)
        c.drawString(x + 34, y - 14.5, sub)
        if st:
            c.setFillColor(STC[st][0])
            c.setFont("Black", 7.1)
            c.drawString(x + 40 + c.stringWidth(sub, "Body", 7.1), y - 14.5, st)
        pg = sorted(REG["wire"].get(wid, []))
        pg = [p for p in pg if p >= PNO["power_entry"] and p < PNO["wires1"]]
        c.setFillColor(NAVY)
        c.setFont("Bold", 7.8)
        c.drawRightString(x + w, y - 6, ("p." + ", ".join(str(p) for p in pg[:3])) if pg else "")
        y -= 18.2
    return y


def _wire_split():
    items = wire_check_pages()
    # 4 columns over 2 pages, ~ equal height
    cap = (TOP - YB - 10)
    cols, cur, h = [], [], 0
    for it in items:
        dh = 15 if it[0] == "G" else 18.2
        need = dh + (18.2 if it[0] == "G" else 0)          # never leave a group title alone at the foot of a column
        if h + need > cap:
            cols.append(cur)
            cur, h = [], 0
        cur.append(it)
        h += dh
    cols.append(cur)
    return cols


@page("wires1")
def pg_wires1(d):
    c = d.page("WIRE CHECKLIST  1/2", "all 88 wires - tick each one when it is in; page = where it is drawn pin by pin")
    cols = _wire_split()
    w = (XR - X0 - 20) / 2
    for k in range(2):
        if k < len(cols):
            draw_wire_page(c, cols[k], X0 + k * (w + 20), TOP - 2, w)


@page("wires2")
def pg_wires2(d):
    c = d.page("WIRE CHECKLIST  2/2", "not used (numbers kept so other documents stay valid): " + ", ".join(NOT_USED))
    cols = _wire_split()
    w = (XR - X0 - 20) / 2
    for k in range(2, 4):
        if k < len(cols):
            draw_wire_page(c, cols[k], X0 + (k - 2) * (w + 20), TOP - 2, w)
    assert len(cols) <= 4, "wire checklist needs more than 2 pages"
    reg_i("WG p19-23 wire table (88 wires)", "wire checklist")


PART_PAGE = {"J1": "power_entry", "F1": "power_entry", "D1": "power_entry", "SW1": "power_entry", "C1": "power_entry",
             "U7": "ina219", "J2": "fan", "FAN1": "fan", "U2": "lm2596", "Q1": "fan_driver", "R1": "fan_driver", "R2": "fan_driver",
             "R3": "fan_driver", "U1": "esp32_pins", "U3": "i2c_u3", "DS1": "lcd", "RV1": "panel", "C3": "panel", "U4": "hx711",
             "LC1": "hx711", "U5": "bmp1", "U10": "bmp2", "U6": "mpu", "R4": "i2c_u3", "R5": "i2c_u3", "R10": "lcd", "R11": "lcd",
             "R6": "ntc", "RT1": "ntc", "C4": "ntc", "R7": "heated", "RT2": "heated", "R8": "heated", "R9": "heated", "C5": "heated",
             "U9": "servo", "J4": "servo"}


@page("parts_index")
def pg_parts_index(d):
    c = d.page("PARTS INDEX", "every part: reference, status, where it connects, CAD position (tunnel_spec.json, mm), page")
    reg_i("WG p25-26 cross-reference (BOM / ref / physical / CAD)", "parts index")
    cols = [("ref", 32), ("part", 318), ("status", 58), ("connects", 214), ("CAD X, Y, Z (mm)", 116), ("page", 36)]
    y = TOP - 2
    rh = 11.6
    c.setFillColor(NAVY)
    c.rect(X0, y - rh - 1, sum(w for _, w in cols), rh + 1, fill=1, stroke=0)
    xx = X0
    c.setFillColor(WHITE)
    c.setFont("Bold", 7.6)
    for t, w in cols:
        c.drawString(xx + 3, y - rh + 2.5, t)
        xx += w
    y -= rh + 1
    for i, r in enumerate(XREF):
        ref = r["ref"]
        cad = r["cad_origin_xyz_mm"] or "not modelled"
        if ref == "U9":
            cad = "500, 44, 6 (spec)"
        pg = PNO[PART_PAGE[ref]] if ref in PART_PAGE else (PNO["bb_overview"] if "Breadboard" in r["bom_item"] else PNO["perfboard"])
        vals = [ref, r["bom_item"], r["status"], r["physical_connection"], cad, str(pg)]
        if i % 2 == 0:
            c.setFillColor(Color(0.96, 0.96, 0.97))
            c.rect(X0, y - rh, sum(w for _, w in cols), rh, fill=1, stroke=0)
        xx = X0
        for (t, w), v in zip(cols, vals):
            font = "Bold" if t in ("ref", "page") else "Body"
            v = str(v)
            while c.stringWidth(v, font, 7.2) > w - 6 and len(v) > 4:
                v = v[:-4] + "..."
            c.setFillColor(STC[v][0] if (t == "status" and v in STC) else INK)
            c.setFont(font, 7.2)
            c.drawString(xx + 3, y - rh + 3, v)
            xx += w
        if ref in PART_PAGE:
            reg_p(ref)
        y -= rh


# =================================================================================================== build + coverage
def _norm(s):
    s = s.lower().replace(" end", "").split(" (")[0].strip()
    return s


def pin_cover():
    """every CSV pin -> pages where it is drawn."""
    out = []
    for r in CONN:
        ref, lab = r["ref"], r["pin_label"]
        pages = set()
        for (rf, pl), pg in REG["pin"].items():
            if rf != ref:
                continue
            a, b = _norm(lab), _norm(pl)
            if a == b or a in b.split() or (ref == "U3" and a == "gnd" and b == "gnd"):
                pages |= pg
        out.append((ref, lab, r["net"], r["status"], sorted(pages)))
    return out


def write_coverage():
    P = PNO
    L = []
    A = L.append
    A("# Electronics Manual R3.2 - coverage checklist")
    A("")
    A("Generated by `99_Source_Files/manual/make_electronics_manual.py` together with "
      "`01_START_HERE/ENR206_R3.2_2_Electronics_Manual.pdf` (%d pages). "
      "Page numbers below are pages of the new manual." % len(PAGES))
    A("")
    A("## 1. Pages")
    A("")
    A("| page | content |")
    A("|---|---|")
    for k, (key, f) in enumerate(PAGES):
        A("| %d | %s |" % (k + 1, (f.__doc__ or key).strip().split("\n")[0] if f.__doc__ else TITLES.get(key, key)))
    A("")
    # wires
    A("## 2. Every wire (88 in use, W01-W95)")
    A("")
    miss = [w["wire"] for w in USED if not REG["wire"].get(w["wire"])]
    A("Result: %d of 88 wires drawn on a part page; missing: %s. Every wire is also a row of the wire checklist (pages %d-%d)."
      % (88 - len(miss), ", ".join(miss) or "none", P["wires1"], P["wires2"]))
    A("")
    A("| wire | from -> to | status | pages |")
    A("|---|---|---|---|")
    for w in WIRES:
        if w["status"] == "NOT USED":
            A("| %s | not used (number kept) | NOT USED | %d (listed) |" % (w["wire"], P["wires2"]))
            continue
        pg = sorted(REG["wire"].get(w["wire"], []))
        A("| %s | %s -> %s | %s | %s |" % (w["wire"], w["from"], w["to"], w["status"], ", ".join(map(str, pg))))
    A("")
    # parts
    A("## 3. Every part (parts_cross_reference.csv, 37 rows)")
    A("")
    A("| ref | part | status | pages |")
    A("|---|---|---|---|")
    pm = []
    for r in XREF:
        ref = r["ref"]
        if ref == "-":
            key = "bb_overview" if "Breadboard" in r["bom_item"] else "perfboard"
            pg = [P[key], P["need_boards"], P["parts_index"]]
        else:
            pg = sorted(REG["part"].get(ref, []))
        if not pg:
            pm.append(ref)
        A("| %s | %s | %s | %s |" % (ref, r["bom_item"].split(",")[0], r["status"], ", ".join(map(str, pg))))
    A("")
    A("Missing parts: %s." % (", ".join(pm) or "none"))
    A("")
    # pins
    pc = pin_cover()
    pmiss = [(a, b) for a, b, n, s, pg in pc if not pg]
    A("## 4. Every pin (electrical_connections.csv, %d rows)" % len(pc))
    A("")
    A("Result: %d of %d CSV pins drawn on a part page; missing: %s." % (len(pc) - len(pmiss), len(pc),
                                                                         ", ".join("%s.%s" % m for m in pmiss) or "none"))
    A("")
    A("| ref | pin | net | status | pages |")
    A("|---|---|---|---|---|")
    for a, b, n, s, pg in pc:
        A("| %s | %s | %s | %s | %s |" % (a, b, n, s, ", ".join(map(str, pg))))
    A("")
    # wiring guide page map
    A("## 5. Current Wiring Guide (04_Electronics/ENR206_Wiring_Guide.pdf, 27 pages) -> new pages")
    A("")
    wg = [
        ("1 Cover: how to read, breadboard basics, wire colours, status labels", "%d (how to read), %d (cover)" % (P["read"], P["cover"])),
        ("1 Safety 1: LM2596 5.00 V before connecting", "%d, %d, %d, %d" % (P["cover"], P["lm2596"], P["first_power"], P["power"])),
        ("1 Safety 2: ESP32 on laptop USB only, VIN empty", "%d, %d, %d, %d" % (P["cover"], P["esp32_place"], P["esp32_pins"], P["power"])),
        ("1 Safety 3: never 5 V / 12 V on a GPIO; 5 V parts via U3; servo 3.3 V direct", "%d, %d, %d, %d" % (P["cover"], P["esp32_place"], P["i2c_u3"], P["servo"])),
        ("1 Safety 4: 12 V stays on the perfboard behind F1 / D1 / SW1", "%d, %d, %d" % (P["cover"], P["power"], P["power_entry"])),
        ("1 Safety 5: USB / firmware stop = fan FULL speed, SW1 is the stop", "%d, %d, %d, %d" % (P["cover"], P["onoff"], P["first_power"], P["fw_checks"])),
        ("1 Safety 6: one common ground", "%d (ground bus), %d (continuity check 7)" % (P["power"], P["before_power"])),
        ("2 System block diagram (nets, power path, signals)", "%d (power path), %d (map), %d (ESP32 pins)" % (P["power"], P["map"], P["esp32_pins"])),
        ("3 Power entry J1, F1, D1, SW1, C1", "%d, %d" % (P["power_entry"], P["perfboard"])),
        ("4 LM2596 U2 + INA219 U7", "%d, %d" % (P["lm2596"], P["ina219"])),
        ("5 Fan FAN1 + J2", "%d" % P["fan"]),
        ("6 Fan driver Q1, R1, R2 + tach R3", "%d" % P["fan_driver"]),
        ("7 ESP32 every header pin", "%d, %d" % (P["esp32_pins"], P["esp32_place"])),
        ("8 Level converter U3 + R4 / R5 (DNP)", "%d, %d" % (P["i2c_u3"], P["pullups"])),
        ("9 LCD DS1 + R10 / R11 (DNP)", "%d" % P["lcd"]),
        ("10 Speed knob RV1 + C3", "%d" % P["panel"]),
        ("11 BMP280 #1 U5 + MPU6050 U6", "%d, %d" % (P["bmp1"], P["mpu"])),
        ("12 BMP280 #2 U10 (links, place on M28 with dims, leads, breadboard, pull-ups, airspeed)", "%d, %d" % (P["bmp2"], P["pullups"])),
        ("13 HX711 U4 + load cell LC1", "%d" % P["hx711"]),
        ("14 Ambient NTC R6, RT1, C4", "%d" % P["ntc"]),
        ("15 Heated probe R7, RT2, R8, R9, C5 (HOLD)", "%d" % P["heated"]),
        ("16 Optional servo U9 + J4", "%d" % P["servo"]),
        ("17 Breadboard layout + notes (rails, break, FJ1-FJ4, U3 spacing, L2, drawing key)", "%d, %d, %d, %d" % (P["bb_overview"], P["esp32_place"], P["i2c_u3"], P["read"])),
        ("18 12 V perfboard + power modules + notes (count holes, F1 pitch, drill, orientation, order, checks, stock)", "%d" % P["perfboard"]),
        ("19-23 Wire table, 88 wires with stock and length", "%d-%d (checklist) + every part page" % (P["wires1"], P["wires2"])),
        ("24 Wire stock budget A (literal) + B (active), what to do", "%d" % P["need_parts"]),
        ("25-26 Cross-reference BOM / ref / physical / CAD", "%d (parts index)" % P["parts_index"]),
        ("27 Bring-up A (power off)", "%d" % P["before_power"]),
        ("27 Bring-up B (first power)", "%d" % P["first_power"]),
        ("27 Bring-up C (firmware) + calibration", "%d" % P["fw_checks"]),
    ]
    A("| Wiring Guide page / item | new page(s) |")
    A("|---|---|")
    for a, b in wg:
        A("| %s | %s |" % (a, b))
    A("")
    A("## 6. Retiring Build Guide (01_START_HERE/ENR206_R3.2_Build_Guide.pdf): electronics, wiring and bring-up sections")
    A("")
    bg = [("p.2 the tunnel at a glance (P10 pressure pod in the parts table)", "%d (map)" % P["map"]),
          ("p.26 4.8 step 4: lift U10 pull-ups first, foam-tape HX711 + U10 inside +Y M28", "%d, %d, %d" % (P["pullups"], P["hx711"], P["bmp2"])),
          ("p.28 4.10 step 2: fan airflow arrow points away from the tunnel; step 4: no guard", "%d, %d" % (P["fan"], P["onoff"])),
          ("p.29 4.11 step 1: P10 pod X 32-66 mm, airtight, BMP280 #1 on foam tape, seal wire hole", "%d" % P["bmp1"]),
          ("p.29 4.11 step 4-5: Blu-Tack the M28 cable hole; box and pod airtight", "%d, %d, %d" % (P["hx711"], P["bmp2"], P["bmp1"])),
          ("p.30 5 order of work (12 V side, breadboard, modules one at a time + i2cscan)", "%d (build order), %d, %d" % (P["bb_overview"], P["perfboard"], P["firmware"])),
          ("p.30 5 LM2596 5.00 V; adapter centre-positive", "%d, %d" % (P["lm2596"], P["power_entry"])),
          ("p.30 5 switch-on order; ESP32 reset with SW1 on = full speed", "%d" % P["onoff"]),
          ("p.30 5 ESP32 on USB only, never 5 V / 12 V on VIN", "%d, %d" % (P["esp32_pins"], P["cover"])),
          ("p.30 5 I2C bus check 2.2-4.0 kOhm before first power", "%d, %d" % (P["pullups"], P["before_power"])),
          ("p.31-51 5.1-5.21 Wiring Guide pages reproduced", "see section 5 (same content)"),
          ("p.52 5.22 U10 wires in one place (W95, W34 moved, W89-W94)", "%d, %d" % (P["bmp2"], P["i2c_u3"])),
          ("p.52 5.22 pull-up lift procedure, bus check, why (3.22 mA / 2.76 mA / 2.64 mA)", "%d" % P["pullups"]),
          ("p.52 5.22 i2cscan expected addresses; seal M28 hole after 8 leads", "%d, %d, %d" % (P["firmware"], P["fw_checks"], P["hx711"])),
          ("p.53 6.1 flash the firmware (IDE, libraries, upload with SW1 OFF, esptool)", "%d" % P["firmware"]),
          ("p.53 6.2 live graph / logger", "%d" % P["firmware"]),
          ("p.53 6.3 bench tests B1-B6 + leak", "%d (pointer: now T1-T6 + Leak in the 3 Test and Calibration Manual)" % P["fw_checks"]),
          ("p.53 6.4 test matrix (runs A-D, 30-100 % duty)", "not copied: now R1 of the 3 Test and Calibration Manual")]
    A("| Build Guide item | new page(s) |")
    A("|---|---|")
    for a, b in bg:
        A("| %s | %s |" % (a, b))
    A("")
    A("## 7. LEGO manual Part D (D1-D23) and E1")
    A("")
    lg = [("D1 where the electronics sit + order + perfboard standoffs", "%d, %d, %d" % (P["map"], P["perfboard"], P["bb_overview"])),
          ("D1 watch-out: VIN; I2C 2.2-4.0 kOhm; i2cscan; Blu-Tack the M28 hole", "%d, %d, %d, %d" % (P["esp32_pins"], P["pullups"], P["firmware"], P["hx711"])),
          ("D2 switch-on rules, fuse 1 A + 2 spares, U9 on the M04 splice, tidy wires / HX711 away from 12 V, air test with 12 V only, modules list",
           "%d, %d, %d, %d, %d" % (P["onoff"], P["power_entry"], P["servo"], P["map"], P["need_boards"])),
          ("D3-D23 = Wiring Guide pages 2-14, 17-23, 27", "see section 5"),
          ("C2 prepare both BMP280s (links, pull-ups), thin wires through the 4 mm hole", "%d, %d, %d" % (P["bmp1"], P["bmp2"], P["pullups"])),
          ("C7 HX711 + U10 on +Y M28, cell colours, 8 leads through the 6 mm hole", "%d, %d" % (P["hx711"], P["bmp2"])),
          ("C9 P09 + GY-521 on S5 (22 mm above the base top, keep off the fan frame)", "%d" % P["mpu"]),
          ("C10 panel M23 HOLD, P11 brackets, knob, switch, LCD", "%d, %d" % (P["panel"], P["lcd"])),
          ("E1 firmware + logger + serial commands", "%d" % P["firmware"])]
    A("| LEGO manual item | new page(s) |")
    A("|---|---|")
    for a, b in lg:
        A("| %s | %s |" % (a, b))
    A("")
    A("### LEGO D3-D23: each Wiring Guide page with its one-line instruction")
    A("")
    d3 = [("D3 WG p2: 'power path on top, every signal into the ESP32 below; net names used everywhere'", "power"),
          ("D4 WG p18: 'count the perfboard holes first (24 x 18); F1, D1, C1, J2; standoffs M3 x 12 + 3 nuts'", "perfboard"),
          ("D5 WG p3: 'check the adapter is centre-positive before the first plug-in'", "power_entry"),
          ("D6 WG p4: 'set the LM2596 to 5.00 V BEFORE anything is connected'", "lm2596"),
          ("D7 WG p5: 'the fan plug pushes onto the 4-pin header; key toward pin 1'", "fan"),
          ("D8 WG p6: '2N2222A E-B-C, flat face toward you, legs down - check with the meter'", "fan_driver"),
          ("D9 WG p17: 'logic only, no 12 V; flat wires FJ1-FJ4 first, then the ESP32, then U3, then the parts'", "bb_overview"),
          ("D10 WG p7: 'laptop USB only - never 5 V or 12 V on VIN; check the silkscreen'", "esp32_pins"),
          ("D11 WG p8: 'measure the row spacing first; 2.2-4.0 kOhm bus check'", "i2c_u3"),
          ("D12 WG p9: 'backpack 0x27 or 0x3F; its pull-ups stay; 4.7 kOhm DNP stay unfitted'", "lcd"),
          ("D13 WG p10: '0-3.3 V into GPIO34; fan off until the knob was at zero (interlock)'", "panel"),
          ("D14 WG p11: 'U5 in the P10 pod (C2); MPU6050 on S5 (C9)'", "bmp1"),
          ("D15 WG p12: 'lift U10's pull-ups BEFORE fitting it; CSB -> VCC, SDO -> VCC'", "bmp2"),
          ("D16 WG p13: 'red E+, black E-, green A+, white A-; HX711 on the +Y M28; 4 leads out the 6 mm hole'", "hx711"),
          ("D17 WG p14: 'R6 + NTC + C4 into GPIO35 (heated probe HOLD, servo optional)'", "ntc"),
          ("D18-D22 WG p19-23: wire tables, 'tick each box as it goes in'", "wires1"),
          ("D23 WG p27: 'bring-up in order, nothing powered until the bus check passes'", "before_power")]
    A("| LEGO page / instruction | new page |")
    A("|---|---|")
    for a, k in d3:
        A("| %s | %d |" % (a, P[k]))
    A("")
    A("## 7b. Items moved out of the new 1 Assembly Manual (coordinator list) -> new pages")
    A("")
    co = [("Old D1 placement map", "map"), ("Old D1 12 V chain J1, F1 1 A, D1 1N5822, SW1, INA219 VIN+ / VIN- (W05, W07), J2, C1 100 uF", "power"),
          ("Old D1 perfboard on 4 standoffs (4x M3 x 12 + 12 M3 nuts), glued to M03 (base has no holes)", "perfboard"),
          ("Old D1 adapter centre-positive check", "power_entry"), ("Old D1 LM2596 5.00 V before connecting", "lm2596"),
          ("Old D1 breadboard build order", "bb_overview"), ("Old D1 how each sensor's leads are routed", "routing"),
          ("Old D1 ESP32 on laptop USB only, never 5 V / 12 V on VIN", "esp32_pins"),
          ("Old D1 I2C bus check 2.2-4.0 kOhm + what low / high means", "pullups"),
          ("Old D2 power picture", "power"), ("Old D2 F1 1 A + 2 spares", "power_entry"),
          ("Old D2 fan draws 0.30 A (rated 0.33 A)", "power"), ("Old D2 optional SG90 on its own LM2596 U9 on M04", "servo"),
          ("Old D2 wire routing along the base edges", "routing"), ("Old D2 module list with designators", "need_boards"),
          ("Old D3-D23 the 21 Wiring Guide pages with their one-line instructions", "power"),
          ("Old C2 U5 links CSB -> VCC, SDO -> GND (0x76), links cross: raise / insulate one", "bmp1"),
          ("Old C2 lift U5's SDA / SCL pull-ups", "pullups"), ("Old C2 U10 links CSB -> VCC, SDO -> VCC (0x77); lift its pull-ups", "bmp2"),
          ("Old C7 load-cell colours to the HX711: red E+, black E-, green A+, white A-", "hx711"),
          ("Old C9 wiring the GY-521", "mpu"), ("Multimeter in the tool list", "need_parts"),
          ("12 V-only fan check after Part A (its wiring chain)", "onoff"),
          ("Build Guide bring-up C: HX711 clock 6 us; no back-feed into U3 with SW1 off; servo sweep; R4/R5, R10/R11 stay off", "fw_checks"),
          ("Jobs tied to assembly steps list (C2, C7, C9) near the front", "cover"),
          ("BEFORE Assembly C2 box: U5 + U10 prepared; U5's 4 wires through the P10 hole BEFORE soldering, then tested, then glued", "bmp1"),
          ("BEFORE Assembly C7 box: load cell wired to the HX711", "hx711"), ("AT Assembly C9 box: GY-521 wired", "mpu"),
          ("Tests now in the 3 Test and Calibration Manual (T1-T6 = B1-B6, F1 flash, F3 first start): pointer at the end", "fw_checks"),
          ("BMP280 in pod P10: foam tape on the bare BACK, chip facing the tap, vent hole free (newer wording)", "bmp1"),
          ("U5 leads outside the pod: ~50 mm thin wire, strip 5 mm, solder to a male header pin into the W32-W35 female end "
           "(or straight onto the jumper's male pin), heat-shrink / tape (sketch)", "bmp1"),
          ("Fan plug: pin 1 = GND = the pin under the arrow moulded on the plug; keep 'check the keyed plug'", "fan")]
    A("| item | new page |")
    A("|---|---|")
    for a, k in co:
        extra = ""
        if k == "power" and a.startswith("Old D3"):
            extra = " (and every part page %d-%d; see the table above)" % (P["power"], P["servo"])
        if k == "bmp1" and a.startswith("BEFORE"):
            extra = ", %d (U10), %d (pull-ups)" % (P["bmp2"], P["pullups"])
        A("| %s | %d%s |" % (a, P[k], extra))
    A("")
    A("## 8. Dropped or shortened - and why")
    A("")
    for t in DROPPED:
        A("- " + t)
    A("")
    A("## 9. Conflicts between the sources (what the manual does)")
    A("")
    for t in CONFLICTS:
        A("- " + t)
    A("")
    COVER_MD.write_text("\n".join(L), encoding="utf-8")
    print("wrote", COVER_MD)
    return miss, pm, pmiss


TITLES = {"cover": "Cover: map picture, 4 rules, contents", "read": "How to read a wiring page (W numbers, holes, colours, status, stock)",
          "need_boards": "What you need 1/2: boards and modules", "need_parts": "What you need 2/2: small parts, wire stock, tools, stock budget",
          "map": "The map: every board numbered on the tunnel + table", "routing": "Routing the leads (CAD cable routes) + rules",
          "power": "Power: the 12 V path diagram + common ground",
          "onoff": "Switch on / switch off order + safety", "power_entry": "J1 jack, F1 fuse, D1 diode, SW1 switch, C1 (pins)",
          "perfboard": "Solder the 12 V perfboard (layout, order, checks)", "lm2596": "LM2596 U2: set 5.00 V + pins",
          "ina219": "INA219 U7 fan power meter (pins)", "fan": "Fan + plug on J2 (pins)", "bb_overview": "Breadboard map, rails, bridges, build order",
          "esp32_place": "ESP32 + the 4 flat wires (close-up)", "esp32_pins": "ESP32 every pin", "fan_driver": "Fan driver Q1, R1, R2 + tach R3",
          "i2c_u3": "I2C bus + level converter U3 (+ R4 / R5 DNP)", "pullups": "I2C pull-ups: decide, lift, bus check",
          "lcd": "LCD DS1 (+ R10 / R11 DNP)", "panel": "Speed knob RV1, C3, switch, panel M23", "hx711": "HX711 U4 + load cell LC1",
          "bmp1": "BMP280 #1 U5 in pod P10", "bmp2": "BMP280 #2 U10 in the balance box", "mpu": "MPU6050 U6 (OPTIONAL)",
          "ntc": "Ambient NTC RT1, R6, C4", "heated": "Heated probe (HOLD): reserved parts and wires", "servo": "Servo J4 + U9 (OPTIONAL)",
          "before_power": "Before first power: meter checks (bring-up A)", "first_power": "First power-on (bring-up B)",
          "firmware": "Firmware: flash, serial monitor, i2cscan, flags, commands", "fw_checks": "Firmware checks (bring-up C), calibration, bench tests",
          "wires1": "Wire checklist 1/2", "wires2": "Wire checklist 2/2", "parts_index": "Parts index (ref, status, connects, CAD position, page)"}

DROPPED = [
    "Wiring Guide p.25-26 'Simulation' column (how each part is represented in SPICE / Wokwi): design documentation, not build or "
    "check information; it stays unchanged in 04_Electronics/parts_cross_reference.csv. The parts index keeps ref, status, "
    "connection and CAD position.",
    "Wiring Guide 'THEN REACHES' / 'shares with' columns (every other member of a net): replaced by the breadboard close-ups, "
    "which show every hole of the strip; true duplicates of the same nets.",
    "Wiring Guide 'Wire stock budget' table A (literal silicone rule, all FAIL rows): reduced to one line on the 'What you need "
    "2/2' page; table B (the active plan) is kept in full.",
    "Wire lengths in mm for jumper / U-kit wires (e.g. W15 200 mm): the stock item is given instead (M-F 30 cm, U-kit n-hole); "
    "silicone leads keep their mm length because they are cut to length. All lengths remain in wire_list.csv.",
    "Wiring Guide p.18 CAD coordinates of F1 / D1 bodies and the note 'the old inline holder at X 645 is gone': obsolete "
    "history; the manual shows the board and the 3D position instead.",
    "Build Guide 6.3 bench tests B1-B6 and 6.4 test matrix: not repeated - they now live in the 3 Test and Calibration Manual "
    "(T1-T6 = B1-B6, Leak, R1 runs A-D). The firmware-checks page points there with a page list (F1-F3, T6.1, T1-T6).",
]

CONFLICTS = [
    "U5 pull-ups - timing. 04_Electronics/ELECTRICAL_NOTES.md lines 44-47 and Build Guide p.52: lift U5's SDA / SCL pull-ups only "
    "when the bus measures under 2.2 kOhm (about 1.95 kOhm with the MPU6050). Wiring Guide p.11 header: 'U5 keeps its I2C pull-ups'. "
    "LEGO manual C2 (p.27): lift U5's pull-ups always in C2, because U5 cannot be reached once the pod is sealed; LEGO D1 (p.36) then "
    "says under 2.2 kOhm means 'the pod must come off'. Manual (page pullups): same rule as the notes, but decided BEFORE sealing - "
    "MPU6050 to be fitted (normal build) = lift U5's pair; no MPU6050 = U5 keeps them (ELECTRICAL_NOTES case B, 3.33 kOhm); "
    "the meter check confirms 2.2-4.0 kOhm. The coordinator's 'lift U5's SDA / SCL pull-ups' is the normal-build case.",
    "U5 leads through the pod. 04_Electronics/wire_list.csv lines 33-36 (W32-W35): stock '2 x M-F 30 cm, chained' from the U5 header. LEGO manual C2 (p.27): "
    "4 thin wires (1.66 mm OD max) soldered to U5 and threaded through the 4 mm pod hole first, because Dupont housings do not "
    "pass. RESOLVED by the coordinator: thin soldered wires inside the pod; about 50 mm left outside the hole; each thin wire "
    "stripped about 5 mm and soldered to a male header pin that plugs into the female end of its W32-W35 chain (or soldered "
    "straight onto the jumper's male pin), joint heat-shrunk or taped. Drawn as one sketch on the BMP280 #1 page.",
    "Perfboard drawing orientation. Wiring Guide p.18 says 'column 1 toward the DC jack (+X), row A toward the control panel "
    "(+Y)', but its drawing shows column 1 on the left with row A at the top - that is a mirror image of the component side "
    "(a solder-side view). Manual page perfboard draws the component side as seen from above (row A at the top, column 1 on the "
    "right). Hole names are unchanged, so the wiring is identical either way.",
    "Fan current. LEGO manual D2 (p.37): 'The fan draws 0.30 A at full speed'. Wiring Guide p.2 / p.27, BOM and LEGO E2: "
    "0.33 A (fan rating, 'at most 0.33 A'). Not a real conflict (running draw vs rating): the power page shows both "
    "('0.30 A run, 0.33 A rated'); the checks use the 0.33 A limit.",
    "BMP280 #1 orientation in the pod. design/tunnel_spec.json line 4577 (P10 pod notes) says 'chip away from the tap'; the LEGO manual C2 and the build pictures say "
    "'foam tape on the bare BACK, chip facing the tap, vent hole free'. Manual uses the newer wording (as the coordinator asked); "
    "the spec note is being raised with the user separately.",
    "Knob test at low duty. Wiring Guide p.27 section C: 'Knob at 5-10 %: fan turns slowly (about 5-10 % duty)'. Firmware "
    "(ENR206_WindTunnel.ino line 147, FAN_STOP_PCT = 6): below 6 % the fan is stopped. Manual follows the firmware: 'knob just "
    "above 6 %'.",
    "U9 position. 04_Electronics/parts_cross_reference.csv line 37 (U9) and ELECTRICAL_NOTES.md line 74 ('LM2596 U9 beside it - not modelled'): "
    "not in the CAD. design/tunnel_spec.json has instance 'R12 LM2596 buck #2 (U9, optional SG90 supply 5.0 V)' at X 500, Y 44, "
    "Z 6 (on splice plate M04), as LEGO D2 says. Manual uses the CAD position.",
    "F1 / D1 CAD note. 04_Electronics/ELECTRICAL_NOTES.md line 79: 'tunnel_spec.json still has R11 at X 600 / Y 113 and D1 at X 618 / "
    "Y 104'. tunnel_spec.json now has R11 at 602.2, 115.3, 12.6 and D1 at 607.1, 107.2, 12.6 (matching the Wiring Guide): the note "
    "is stale. No effect on the wiring.",
    "Stale KiCad exports. 04_Electronics/KiCad_Schematic/pin_netlist.csv and netlist_check.md are R3.1 (122 rows, no U10), as "
    "04_Electronics/README.md already warns. The manual uses electrical_connections.csv (R3.2, 128 rows) and sch_parse_check.md.",
    "Fan pin 1 marking. The repo sources only say 'key / ridge toward pin 1, confirm the keyed plug orientation' (Wiring Guide p.5). "
    "RESOLVED by the user (real Arctic P12 Pro in hand): a small arrow is moulded over the leftmost pin = pin 1 = GND. Manual (fan "
    "page): 'pin 1 = GND = the pin under the arrow on the plug', arrow drawn on the plug, 'check the keyed plug' kept.",
]


def build():
    PNO.update({k: i + 1 for i, (k, f) in enumerate(PAGES)})
    d = Doc(OUT, "ENR206 R3.2 - Electronics Manual", "Electronics manual")
    for i, (k, f) in enumerate(PAGES):
        CUR["page"], CUR["key"] = i + 1, k
        f(d)
        assert d.n == i + 1, (k, d.n)
    d.save()
    miss, pm, pmiss = write_coverage()
    print("wires missing:", miss, " parts missing:", pm, " pins missing:", pmiss)


def check_png(dpi=80):
    import fitz
    doc = fitz.open(str(OUT))
    for f in CHECK.glob("page_*.png"):
        f.unlink()
    for i, pg in enumerate(doc, 1):
        pg.get_pixmap(dpi=dpi).save(str(CHECK / ("page_%02d.png" % i)))
    print("rendered %d pages to %s" % (len(doc), CHECK))


if __name__ == "__main__":
    if "--render" in sys.argv:
        want = [a for a in sys.argv[1:] if not a.startswith("--")]
        R = renders()
        import time
        for k, f in R.items():
            if not want or k in want:
                t = time.time()
                f()
                print("  %s %.1f s" % (k, time.time() - t), flush=True)
        sys.exit(0)
    build()
    if "--check" in sys.argv:
        check_png()



