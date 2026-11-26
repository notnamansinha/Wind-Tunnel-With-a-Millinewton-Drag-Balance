"""NEW ENR206 R3.2 Electronics Manual, LEGO style: the whole breadboard drawn to scale on every page; each page adds a few
wires or one module (new = full colour + numbered badge, earlier = faded), tests on their own green pages.

    python make_electronics_manual_new.py --render [keys]   -> 3D pictures into build/elec_img/n_*.png (slow)
    python make_electronics_manual_new.py                   -> 01_START_HERE/NEW_ENR206_R3.2_2_Electronics_Manual.pdf
    python make_electronics_manual_new.py --check           -> also renders every page to build/elec_img/check_new/

Same circuit, same holes, same wire numbers as the old manual (04_Electronics/*.csv, Wiring/wg_model.py): only the
order and the drawings change. build() asserts every wire in use is placed on a page and every drawn module pin is
that wire's real end in wire_list.csv.

As-built changes (13 Nov 2026, user: "everything is glued, no screws", balance box glued shut, no sensors fitted yet):
- HX711 U4: foam-taped OUTSIDE the +Y box wall M28 (it was planned inside).
- BMP280 #2 U10: in a second P10 pod glued OUTSIDE the +Y M28 over a new 2 mm hole (the box air = test-section static).
- BMP280 #1 U5: pod P10 as planned; if P10 was already glued on empty, a new P10 over the -Y wall's tap instead.
As-built changes (15 Nov 2026, user photo: "Im using 2 breadboard ... one plus minus of top is removed cuz esp isnt
fitting", and a lab power supply instead of the adapter + switch):
- TWO breadboards. TOP board (small letters, column 1 at its RIGHT) + BOTTOM board (CAPITAL letters, column 1 at its
  LEFT, its top rail strip removed). The ESP32 sits across both: VIN..EN in top row h 37->23, 3V3..D23 in bottom row A
  24->38. Nothing goes under the ESP32 any more (no flat wires).
- Top board: top strip + = 3V3 / - = GND; middle strip (under the ESP32, right part) + = 5V / - = GND. The bottom
  board's strip is not used. 3V3, SDA and SCL come up from the bottom board on 3 jumpers.
- No power switch: the lab supply's OUTPUT button is on / off (W03 = a link on the perfboard).
- Holes and wires: 04_Electronics/NEW_wire_list.csv (tools/make_two_board_wirelist.py), loaded by elec_new_data.py.
"""
import json
import sys
from collections import OrderedDict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import make_electronics_manual as em  # noqa: E402  (drawing kit, wire data, render helpers)
import elec_new_data as nd  # noqa: E402,F401  (swaps NEW_wire_list.csv into em in place - before anything reads WIRE)
from make_electronics_manual import (WIRE, BBP, FLAT_PATH, BB, parse_h, wcol, wstatus, disc, wline, wcurve,  # noqa: E402
                                     label_box, check_box, note_box, sec, pic, arrow, tile, st_pill,
                                     draw_bb_part, draw_pb, lm2596_set, fan_plug, stock_txt, IMG, WC, FADE,
                                     FADE_T, BOARD, HOLE, AMBER, OPTB, DNPC, PCB_G, PCB_B, PCB_P, PCB_K, GOLD, STC,
                                     LIGHT_TXT, U5N, U10N, X0, XR, YB)
from docstyle import (Doc, para, bullets, heading, img, box, warn, tag, table, wrap, PW, PH, MM, NAVY,  # noqa: E402
                      ORANGE, ORANGE_D, INK, GREY, LINE, PALE, PALE_B, RED, PALE_R, GREEN, PALE_G, WHITE)
from reportlab.lib.colors import Color, HexColor  # noqa: E402

REPO = em.REPO
OUT = REPO / "01_START_HERE" / "NEW_ENR206_R3.2_2_Electronics_Manual.pdf"
CHECK = IMG / "check_new"

# ------------------------------------------------------------------------------------------------ as-built geometry
# P10 pod (34 x 12 x 28 mm, cavity 28 x 9 x 22, open face on the wall, 4 mm wire hole on top) is at X 32 Y 73 Z 106 on
# the settling chamber. The second pod goes on the OUTSIDE face of the +Y box wall M28 (Y 38), between saddle S2
# (X 286.2) and the 6 mm cable hole (X 341.2, Z 42.5): pod X 290-324, Z 48-76, its new 2 mm hole at X 315, Z 62
# (the same place in the pod as the settling-chamber tap). Inside the box, Y 15-35 is empty air (P13 / P08 / the cell
# all lie within Y -70..15), so the drill only meets air.
POD_D = np.array([290.0 - 32.0, 38.0 - 73.0, 48.0 - 106.0])
HOLE2 = (315.0, 38.0, 62.0)
HOLE6 = (341.16, 38.0, 42.5)
HX_D = np.array([-10.0, 7.5, 0.0])        # HX711 from inside the wall (X 300-334, Y 31-35) to outside (X 290-324, Y 38.5-42.5)


def _asbuilt():
    """moved copies: (box pod, U10 in it, HX711 outside), and the -Y pod + U5 (case B)."""
    si = em._scene()
    S = si.S
    pod = S.obj("P10 BMP280 tap pod")
    u5 = S.obj(U5N)
    hx = S.obj("R04 HX711 module")
    pod_box, u10_box, hx_out = pod.moved(POD_D), u5.moved(POD_D), hx.moved(HX_D)

    def mirror(o):
        return o.copy(V=o.V * np.array([1.0, -1.0, 1.0]), F=o.F[:, ::-1].copy())
    return pod_box, u10_box, hx_out, mirror(pod), mirror(u5)


def render_map():
    """the whole tunnel from the +Y side, as built: every board in colour, structure faded, hidden parts see-through."""
    si, S = em._lists()
    import scene as sc
    from raster import render, finish
    pod_box, u10_box, hx_out, _, _ = _asbuilt()
    view, size = (0.10, 1.0, 1.05), (1600, 1040)
    hide = {U10N, "R04 HX711 module", "R09 Power switch"}      # 15 Nov: no switch (lab supply)
    elec = [n for n in em.ELEC_ALL if n not in hide] + ["R03 Load cell", "R17 NTC probe", "R01 Fan P12 Pro"]
    ctx = [n for n in em.CTX if n not in elec and n not in hide and n != "R18 NTC probe"]
    objs = si.G(ctx, fit=True) + si.O(elec, fit=False) + [pod_box, u10_box, hx_out]
    for o in objs:
        if o.name == "M23 Control panel":
            o.alpha = 0.25
    fp = np.array([[-25, -125, 0], [675, 135, 0], [-25, 135, 0], [675, -125, 0], [0, 0, 210], [600, 0, 190]])
    im, cam = render(objs, view=view, size=size, fit_pts=fp, margin=0.015)
    hidden = si.O([n for n in elec if n != "R01 Fan P12 Pro"], fit=False) + [hx_out, u10_box]
    im = em.xray(im, cam, hidden, view, size, fp, alpha=0.85)
    fin = finish(im)
    fin, (ox, oy) = em.trim_off(fin)
    fin.save(IMG / "n_map.png")
    pts = {n: si.centre([n]) for n in elec}
    pts.update({"pod_box": np.array([307.0, 50, 62]), "hx_out": np.array([307.0, 42.5, 22.5]),
                "fan_hub": np.array([592.0, 0, 120]), "pod_u5": np.array([49.0, 85, 120])})
    proj = {k: [float(cam.p(p)[0] / cam.ss - ox), float(cam.p(p)[1] / cam.ss - oy)] for k, p in pts.items()}
    (IMG / "n_map.json").write_text(json.dumps({"size": list(fin.size), "pts": proj,
                                                "xdir": [float(v) for v in cam.dir2d((1, 0, 0))]}, indent=1))
    print("rendered n_map", fin.size, flush=True)


def renders():
    si, S = em._lists()
    pod_box, u10_box, hx_out, pod_my, u5_my = _asbuilt()
    R = OrderedDict()
    R["n_map"] = render_map
    R["n_box"] = lambda: em.shoot(
        "n_box", [], (0.14, 1.0, 0.42), (268, 0, 0), (372, 58, 92),
        hide=[U10N, "R04 HX711 module", "R06 Breadboard 830-pt", "R05 ESP32 DevKit V1 30-pin",
              "R16 Logic level converter BSS138 4-ch", "R07 LCD 1602 + I2C backpack", "R08 Speed knob", "R09 Power switch", "M23 Control panel"]
        + [n for n in em.BBPARTS] + si.S.by_part("P11"),
        see_through=[], extra=[pod_box, u10_box, hx_out], size=(1150, 900),
        anchors={"hole2": HOLE2, "hole6": HOLE6, "pod": (307.0, 50, 62), "pod_top": (307.0, 44.5, 76),
                 "hx": (307.0, 42.5, 22.5), "hx_pads": (322.0, 42.5, 22.5), "s2": (284.7, 52, 70),
                 "s3": (354.7, 52, 70), "box": (320.0, 38, 8), "sting": (319.66, 0, 82)})
    R["n_u5a"] = lambda: em.shoot("n_u5a", [U5N, "P10 BMP280 tap pod"], (0.15, 1.0, 0.55), (-30, -40, 60), (130, 120, 220),
                                  anchors={"u5": (49, 79.5, 120), "pod": (49, 85, 134), "tap": (57, 73, 120),
                                           "flange": (74.5, 88, 175)})
    R["n_u5b"] = lambda: em.shoot("n_u5b", [], (0.15, -1.0, 0.55), (-30, -120, 60), (130, 40, 220),
                                  extra=[pod_my, u5_my], hide=[U5N],
                                  anchors={"u5": (49, -79.5, 120), "pod": (49, -85, 134), "tap": (57, -73, 120),
                                           "old": (49, 85, 134)})
    return R


if __name__ == "__main__" and "--render" in sys.argv:
    want = [a for a in sys.argv[1:] if not a.startswith("--")]
    import time
    for k, f in renders().items():
        if not want or k in want:
            t = time.time()
            f()
            print("  %s %.1f s" % (k, time.time() - t), flush=True)
    sys.exit(0)



def bb_end(wid):
    """(breadboard hole, the other end's (point, detail)) for a wire with ONE breadboard end."""
    w = WIRE[wid]
    ha, hb = nd.hole2(w["from"], w["from_detail"]), nd.hole2(w["to"], w["to_detail"])
    if ha and not hb:
        return ha, (w["to"], w["to_detail"])
    if hb and not ha:
        return hb, (w["from"], w["from_detail"])
    return None, None


# =================================================================================================== LEGO engine
# Both breadboards are drawn whole at 1.1x real size, always in the same place, the way the user built them: TOP board
# above (small letters, column 1 at its RIGHT), BOTTOM board below (CAPITAL letters, column 1 at its LEFT), the ESP32
# across both. 3.3 V modules sit above, the 5 V modules and the 12 V perfboard on the right, also to scale. A page adds
# a few things: full colour + orange glow + numbered badge; earlier things faded; later things not drawn.
SC = 1.10 * MM                  # pt per real mm
P = 2.54 * SC                   # one hole pitch, pt
BX, BYT = 40.0, 422.0           # top board left edge, top board top edge (pt)
OLD_A = 0.42                    # opacity of things fitted on earlier pages
GLOW = Color(0.96, 0.52, 0.13)

# row -> pitches below the top board's top edge, spaced as on the user's boards (photo; nd.RAIL_GAP = 2.9 / 3.9):
# top strip  - row 2.9 above row a, + row 3.9 above (+ = 3V3, - = GND); middle strip (under the ESP32) + row 2.9
# below row j, - row 3.9 below (+ = 5V, - = GND); bottom board row A 8.0 below top row j; its strip - row 2.9 below
# row J, + row 3.9 below (not used).
G1, G2 = nd.RAIL_GAP
_A_T, _A_B = 5.2, 5.2 + 11.0 + 8.0                  # top row a, bottom row A
ROW_T = {"T+": _A_T - G2, "T-": _A_T - G1}
ROW_T.update({r: _A_T + k for k, r in enumerate("abcde")})
ROW_T.update({r: _A_T + 7.0 + k for k, r in enumerate("fghij")})
ROW_T.update({"M+": ROW_T["j"] + G1, "M-": ROW_T["j"] + G2})
ROW_B = {r: _A_B + k for k, r in enumerate("ABCDE")}
ROW_B.update({r: _A_B + 7.0 + k for k, r in enumerate("FGHIJ")})
ROW_B.update({"B-": ROW_B["J"] + G1, "B+": ROW_B["J"] + G2})
ROWS = dict(ROW_T, **ROW_B)
T_EDGE, B_EDGE = ROW_T["M-"] + 1.1, ROW_B["B+"] + 1.2   # bottom edge of the top board / of the bottom board


def parse2(h):
    """'f30' -> ('f', 30); 'C24' -> ('C', 24); 'T+@38' -> ('T+', 38)."""
    if "@" in h:
        r, col = h.split("@")
        return r, int(col)
    return h[0], int(h[1:])


class Board:
    x, yt = BX, BYT

    @staticmethod
    def XT(col):                     # top board: column 1 at the right
        return BX + (63 - col + 1.45) * P

    @staticmethod
    def XB(col):                     # bottom board: column 1 at the left; bottom col k is under top col 61 - k
        return BX + (col + 3.45) * P

    @staticmethod
    def Y(row):
        return BYT - ROWS[row] * P

    @classmethod
    def X(cls, col, row):
        return cls.XT(col) if row in ROW_T else cls.XB(col)

    @classmethod
    def H(cls, h):
        r, col = parse2(h)
        return cls.X(col, r), cls.Y(r)

    t_l, t_r, t_t, t_b = BX, BX + 64.9 * P, BYT, BYT - T_EDGE * P
    b_l, b_r, b_t, b_b = BX + 3.0 * P, BX + 67.9 * P, BYT - T_EDGE * P, BYT - B_EDGE * P
    right, bottom = b_r, b_b


ESP_X0, ESP_X1 = Board.XT(40.6), Board.XT(19.5)            # ESP32 board ends (USB end left)
ESP_Y1, ESP_Y0 = Board.Y("h") + 0.75 * P, Board.Y("A") - 0.75 * P


B = Board


def mm_(v):
    return v * SC


class Fade:
    """with Fade(c, old): draw at OLD_A opacity when old."""

    def __init__(self, c, old):
        self.c, self.old = c, old

    def __enter__(self):
        c = self.c
        c.saveState()
        if self.old:
            f0, s0, fa0, sa0 = c.setFillColor, c.setStrokeColor, c.setFillAlpha, c.setStrokeAlpha
            self.orig = (f0, s0, fa0, sa0)
            c.setFillColor = lambda col, alpha=None: (f0(col), fa0(OLD_A))
            c.setStrokeColor = lambda col, alpha=None: (s0(col), sa0(OLD_A))
            c.setFillAlpha = lambda a: fa0(a * OLD_A)
            c.setStrokeAlpha = lambda a: sa0(a * OLD_A)
            fa0(OLD_A)
            sa0(OLD_A)

    def __exit__(self, *a):
        c = self.c
        if self.old:
            c.setFillColor, c.setStrokeColor, c.setFillAlpha, c.setStrokeAlpha = self.orig
            for k in ("setFillColor", "setStrokeColor", "setFillAlpha", "setStrokeAlpha"):
                if k in c.__dict__:
                    del c.__dict__[k]
        c.restoreState()


# ------------------------------------------------------------------------------------------------ the breadboard
RED_L, BLUE_L = "#D33A2C", "#2B6CB0"
BOARD_NAMES = ((B.XT(62), "e", "f", "TOP BOARD"), (B.XB(44), "E", "F", "BOTTOM BOARD"))


def draw_boards(c):
    """both breadboards exactly as they sit on the desk (seen from above)."""
    hs = 0.34 * P
    for x0, x1, yt, yb in ((B.b_l, B.b_r, B.b_t, B.b_b), (B.t_l, B.t_r, B.t_t, B.t_b)):
        c.setFillColor(Color(0, 0, 0, alpha=0.10))
        c.roundRect(x0 + 2.5, yb - 3, x1 - x0, yt - yb, 5, fill=1, stroke=0)
        c.setFillColor(HexColor("#FBFBF6"))
        c.setStrokeColor(HexColor("#C8C8BE"))
        c.setLineWidth(0.8)
        c.roundRect(x0, yb, x1 - x0, yt - yb, 5, fill=1, stroke=1)
    c.setFillColor(HexColor("#E6E6DD"))
    for x0, x1, r1, r2 in ((B.t_l, B.t_r, "e", "f"), (B.b_l, B.b_r, "E", "F")):
        yg = (B.Y(r1) + B.Y(r2)) / 2
        c.rect(x0 + 4, yg - 0.5 * P, x1 - x0 - 8, 1.0 * P, fill=1, stroke=0)
    # strip lines: red next to the + row, blue next to the - row (as printed on the user's boards)
    for x0, x1, ty, col in ((B.t_l, B.t_r, ROWS["T+"] - 0.75, RED_L), (B.t_l, B.t_r, ROWS["T-"] + 0.75, BLUE_L),
                            (B.t_l, B.t_r, ROWS["M+"] - 0.75, RED_L), (B.t_l, B.t_r, ROWS["M-"] + 0.75, BLUE_L),
                            (B.b_l, B.b_r, ROWS["B-"] - 0.75, BLUE_L), (B.b_l, B.b_r, ROWS["B+"] + 0.75, RED_L)):
        c.setStrokeColor(HexColor(col))
        c.setLineWidth(0.8)
        c.line(x0 + 1.6 * P, BYT - ty * P, x1 - 1.6 * P, BYT - ty * P)
    c.setFont("Bold", 6.2)
    for row, t, col, (x0, x1) in (("T+", "+", RED_L, (B.t_l, B.t_r)), ("T-", "-", BLUE_L, (B.t_l, B.t_r)),
                                  ("M+", "+", RED_L, (B.t_l, B.t_r)), ("M-", "-", BLUE_L, (B.t_l, B.t_r)),
                                  ("B-", "-", BLUE_L, (B.b_l, B.b_r)), ("B+", "+", RED_L, (B.b_l, B.b_r))):
        c.setFillColor(HexColor(col))
        c.drawCentredString(x0 + 0.7 * P, B.Y(row) - 2.1, t)
        c.drawCentredString(x1 - 0.7 * P, B.Y(row) - 2.1, t)
    # what each strip carries (left end, where the strips have no holes)
    c.setFont("Bold", 4.3)
    for row, t, col, x0 in (("T+", "3V3", RED_L, B.t_l), ("T-", "GND", BLUE_L, B.t_l), ("M+", "5V", RED_L, B.t_l),
                            ("M-", "GND", BLUE_L, B.t_l)):
        c.setFillColor(HexColor(col))
        c.drawString(x0 + 1.35 * P, B.Y(row) - 1.5, t)
    c.setFillColor(HexColor("#8A8A84"))
    c.drawString(B.b_l + 1.3 * P, (B.Y("B-") + B.Y("B+")) / 2 - 1.5, "not used")
    # holes
    c.setFillColor(HexColor("#5A5A55"))
    for col in range(1, 64):
        for r in "abcdefghij":
            c.rect(B.XT(col) - hs / 2, B.Y(r) - hs / 2, hs, hs, fill=1, stroke=0)
        for r in "ABCDEFGHIJ":
            c.rect(B.XB(col) - hs / 2, B.Y(r) - hs / 2, hs, hs, fill=1, stroke=0)
    for col in nd.RAIL_COLS:
        for r in ("T+", "T-", "M+", "M-"):
            c.rect(B.XT(col) - hs / 2, B.Y(r) - hs / 2, hs, hs, fill=1, stroke=0)
        for r in ("B-", "B+"):
            c.rect(B.XB(col) - hs / 2, B.Y(r) - hs / 2, hs, hs, fill=1, stroke=0)
    # the middle strip's left half (columns 33-61) is a separate rail: not used
    c.setFillColor(Color(0.55, 0.55, 0.52, alpha=0.18))
    xa, xb = B.XT(61.6), B.XT(32.4)
    c.roundRect(xa, B.Y("M-") - 0.55 * P, xb - xa, B.Y("M+") - B.Y("M-") + 1.1 * P, 2, fill=1, stroke=0)
    c.setFillColor(HexColor("#7A7A74"))
    c.setFont("Bold", 4.3)
    c.drawCentredString(B.XT(50.5), (B.Y("M+") + B.Y("M-")) / 2 - 1.5, "not used")
    # column numbers and row letters, as printed on each board
    c.setFillColor(HexColor("#8A8A84"))
    c.setFont("Body", 4.4)
    under_esp = lambda x: ESP_X0 - 3 <= x <= ESP_X1 + 3          # these numbers sit under the ESP32: skip them
    for col in [1] + list(range(5, 64, 5)):
        c.drawCentredString(B.XT(col), B.Y("a") + 0.55 * P, str(col))
        if not under_esp(B.XT(col)):
            c.drawCentredString(B.XT(col), B.Y("j") - 0.85 * P, str(col))
            c.drawCentredString(B.XB(col), B.Y("A") + 0.55 * P, str(col))
        c.drawCentredString(B.XB(col), B.Y("J") - 0.85 * P, str(col))
    c.setFont("Bold", 4.8)
    for r in "abcdefghij":
        c.drawCentredString(B.t_l + 0.7 * P, B.Y(r) - 1.7, r)
        c.drawCentredString(B.t_r - 0.7 * P, B.Y(r) - 1.7, r)
    for r in "ABCDEFGHIJ":
        c.drawCentredString(B.b_l + 0.7 * P, B.Y(r) - 1.7, r)
        c.drawCentredString(B.b_r - 0.7 * P, B.Y(r) - 1.7, r)
    # board names in the middle channel of each board
    c.setFont("Black", 5.0)
    c.setFillColor(HexColor("#9A9A92"))
    for x, r1, r2, t in BOARD_NAMES:
        c.drawString(x - 0.3 * P, (B.Y(r1) + B.Y(r2)) / 2 - 1.8, t)


draw_breadboard = draw_boards


# ------------------------------------------------------------------------------------------------ parts on the board
def pcb(c, x, y, w, h, fill, r=2.5):
    c.setFillColor(HexColor(fill) if isinstance(fill, str) else fill)
    c.setStrokeColor(Color(0, 0, 0, alpha=0.55))
    c.setLineWidth(0.6)
    c.roundRect(x, y, w, h, r, fill=1, stroke=1)


def gold(c, x, y, s=None):
    s = s or 0.5 * P
    c.setFillColor(HexColor("#E2B42D"))
    c.setStrokeColor(HexColor("#8A6A12"))
    c.setLineWidth(0.4)
    c.rect(x - s / 2, y - s / 2, s, s, fill=1, stroke=1)


def silk(c, x, y, t, size=4.4, col=WHITE, anchor="c"):
    c.setFillColor(col)
    c.setFont("Bold", size)
    {"c": c.drawCentredString, "l": c.drawString, "r": c.drawRightString}[anchor](x, y, t)


def vtext(c, x, y, t, size, col=WHITE, down=False):
    """text turned 90 degrees (reads upward); down=True: it ends at (x, y) and runs downward."""
    c.saveState()
    c.translate(x + size * 0.36, y)
    c.rotate(90)
    c.setFillColor(col)
    c.setFont("Bold", size)
    (c.drawRightString if down else c.drawString)(0, 0, t)
    c.restoreState()


def draw_esp32(c):
    xa, xb, ya, yb = ESP_X0, ESP_X1, ESP_Y1, ESP_Y0
    pcb(c, xa, yb, xb - xa, ya - yb, "#1B2130", 3)
    # module shield + antenna (antenna end on the right, like the user's board)
    sx0, sx1, sx2 = B.XT(30.2), B.XT(22.4), B.XT(19.9)
    sy1, sy0 = B.Y("h") - 1.6 * P, B.Y("A") + 1.6 * P
    c.setFillColor(HexColor("#C9CDD3"))
    c.setStrokeColor(HexColor("#8D939C"))
    c.setLineWidth(0.5)
    c.roundRect(sx0, sy0, sx1 - sx0, sy1 - sy0, 1.5, fill=1, stroke=1)
    silk(c, (sx0 + sx1) / 2, (sy0 + sy1) / 2 + 2, "ESP-WROOM-32", 4.6, HexColor("#3A3F48"))
    silk(c, (sx0 + sx1) / 2, (sy0 + sy1) / 2 - 7, "ESP32", 7.5, HexColor("#3A3F48"))
    c.setFillColor(HexColor("#2C3446"))
    c.rect(sx1 + 1, sy0, sx2 - sx1 - 1, sy1 - sy0, fill=1, stroke=0)
    # micro-USB on the left end, EN (top) and BOOT (bottom) buttons beside it, USB chip
    ym = (ya + yb) / 2
    c.setFillColor(HexColor("#B9BEC6"))
    c.setStrokeColor(HexColor("#7D838C"))
    c.roundRect(xa - 0.9 * P, ym - 0.9 * P, 2.1 * P, 1.8 * P, 1, fill=1, stroke=1)
    for t, by in (("EN", B.Y("h") - 2.7 * P), ("BOOT", B.Y("A") + 2.7 * P)):
        bx = B.XT(38.2)
        c.setFillColor(HexColor("#D8D8D8"))
        c.rect(bx - 0.55 * P, by - 0.55 * P, 1.1 * P, 1.1 * P, fill=1, stroke=0)
        c.setFillColor(HexColor("#555555"))
        c.circle(bx, by, 0.32 * P, fill=1, stroke=0)
        silk(c, bx + 1.1 * P, by - 1.5, t, 3.9, anchor="l")
    c.setFillColor(HexColor("#121417"))
    c.rect(B.XT(35.0), ym - 1.2 * P, 2.4 * P, 2.4 * P, fill=1, stroke=0)
    # pins: top row in TOP board row h (VIN col 37 ... EN col 23), bottom row in BOTTOM board row A (3V3 col 24 ... D23 col 38)
    for k, (pt, pb) in enumerate(zip(em.ESP_TOP, em.ESP_BOT)):
        xt, xb_ = B.XT(37 - k), B.XB(24 + k)
        gold(c, xt, B.Y("h"))
        gold(c, xb_, B.Y("A"))
        vtext(c, xt, B.Y("h") - 0.55 * P, pt, 3.7, down=True)
        vtext(c, xb_, B.Y("A") + 0.55 * P, pb, 3.7)


def draw_u3(c):
    x1, x2 = B.XT(17.7), B.XT(11.3)
    y1, y2 = B.Y("e") + 0.75 * P, B.Y("g") - 0.75 * P
    pcb(c, x1, y2, x2 - x1, y1 - y2, "#2F63B8", 2)
    for k, (lv, hv) in enumerate(zip(["LV1", "LV2", "LV", "GND", "LV3", "LV4"], ["HV1", "HV2", "HV", "GND", "HV3", "HV4"])):
        x = B.XT(17 - k)
        gold(c, x, B.Y("e"), 0.42 * P)
        gold(c, x, B.Y("g"), 0.42 * P)
        silk(c, x, B.Y("e") - 0.95 * P, lv, 3.2)
        silk(c, x, B.Y("g") + 0.6 * P, hv, 3.2)
    silk(c, (x1 + x2) / 2, (y1 + y2) / 2 - 1.5, "3.3V <-> 5V", 4.0)


BANDS = {"1k": ("#7B4A1E", "#111111", "#C8281E", "#C9A646"), "10k": ("#7B4A1E", "#111111", "#E07B12", "#C9A646")}


def leg(c, a, b):
    c.setStrokeColor(HexColor("#8F949B"))
    c.setLineWidth(0.9)
    c.line(a[0], a[1], b[0], b[1])
    for q in (a, b):
        c.setFillColor(HexColor("#6F747B"))
        c.circle(q[0], q[1], 0.17 * P, fill=1, stroke=0)


def draw_res(c, h1, h2, val):
    import math
    a, b = B.H(h1), B.H(h2)
    leg(c, a, b)
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    ln, wd = min(2.4 * P, L * 0.72), 0.85 * P
    c.saveState()
    c.translate((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    c.rotate(ang)
    c.setFillColor(HexColor("#E9D5A8"))
    c.setStrokeColor(HexColor("#9C8758"))
    c.setLineWidth(0.5)
    c.roundRect(-ln / 2, -wd / 2, ln, wd, wd / 2.2, fill=1, stroke=1)
    for k, col in enumerate(BANDS[val]):
        c.setFillColor(HexColor(col))
        xx = -ln / 2 + ln * (0.2 + 0.17 * k) if k < 3 else ln / 2 - ln * 0.2
        c.rect(xx - 0.06 * P, -wd / 2, 0.14 * P, wd, fill=1, stroke=0)
    c.restoreState()


def draw_cap(c, h1, h2):
    a, b = B.H(h1), B.H(h2)
    leg(c, a, b)
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
    c.setFillColor(HexColor("#E6A23C"))
    c.setStrokeColor(HexColor("#9A6514"))
    c.setLineWidth(0.5)
    c.circle(mx, my, 0.62 * P, fill=1, stroke=1)
    silk(c, mx, my - 1.4, "104", 3.8, HexColor("#4A3008"))


def draw_q1(c):
    xs = [B.XT(6), B.XT(5), B.XT(4)]           # E, B, C (left to right on the top board)
    y = B.Y("c")
    for x in xs:
        c.setFillColor(HexColor("#6F747B"))
        c.circle(x, y, 0.17 * P, fill=1, stroke=0)
    p2 = c.beginPath()
    r = 1.35 * P
    cx, cy = xs[1], y - 0.35 * P
    p2.moveTo(cx - r, cy)
    p2.arcTo(cx - r, cy - r, cx + r, cy + r, startAng=0, extent=180)
    p2.close()
    c.setFillColor(HexColor("#1D1D1F"))
    c.drawPath(p2, fill=1, stroke=0)
    silk(c, cx, cy + 0.45 * P, "2N2222", 3.8)


PART_LEGS = {"R1": ("b9", "b5", "1k"), "R2": ("a5", "T-@5", "10k"), "R3": ("T+@3", "a2", "10k"),
             "R6": ("T+@55", "a56", "10k"), "C3": ("a53", "T-@53", None), "C4": ("b56", "T-@57", None)}
PART_DRAW = {"U1": draw_esp32, "U3": draw_u3, "Q1": draw_q1}
for _r, (_h1, _h2, _v) in PART_LEGS.items():
    PART_DRAW[_r] = (lambda c, h1=_h1, h2=_h2, v=_v: draw_res(c, h1, h2, v)) if _v else (lambda c, h1=_h1, h2=_h2: draw_cap(c, h1, h2))


def part_anchor(it):
    """(x, y) the badge of a part sits around."""
    if it in PART_LEGS:
        (x1, y1), (x2, y2) = B.H(PART_LEGS[it][0]), B.H(PART_LEGS[it][1])
        return (x1 + x2) / 2, (y1 + y2) / 2
    if it == "U1":
        return B.XT(33.0), (ESP_Y0 + ESP_Y1) / 2
    if it == "U3":                                  # its left edge: the leader must not cross its pin labels
        return B.XT(17.7), (B.Y("e") + B.Y("g")) / 2
    return B.XT(5), B.Y("c") + 0.35 * P             # Q1 body


PART_TXT = {"U1": ("ESP32 (already in): top pins in row h, columns 37-23", "bottom pins: bottom board row A, columns 24-38"),
            "U3": ("Level converter: LV pins e17-e12, HV pins g17-g12", "LV + HV in column 15, GND in 14: read its labels"),
            "Q1": ("Q1 2N2222A: c6 / c5 / c4", "flat side toward row d: E, B, C"),
            "R1": ("R1 1 kOhm: b9 - b5", "brown black red"), "R2": ("R2 10 kOhm: a5 - GND rail column 5", "brown black orange"),
            "R3": ("R3 10 kOhm: 3V3 rail column 3 - a2", "brown black orange"),
            "R6": ("R6 10 kOhm: 3V3 rail column 55 - a56", "brown black orange"),
            "C3": ("C3 100 nF: a53 - GND rail column 53", "marked 104"), "C4": ("C4 100 nF: b56 - GND rail column 57", "marked 104")}


# ------------------------------------------------------------------------------------------------ wires
def glow_path(c, path_fn, lw):
    c.saveState()
    c.setStrokeColor(GLOW)
    c.setStrokeAlpha(0.38)
    c.setLineWidth(lw + 8)
    c.setLineCap(1)
    c.setLineJoin(1)
    path_fn()
    c.restoreState()


def stroke_wire(c, mk, col, lw):
    """mk(c) builds and returns a path; draws it as an insulated wire (dark edge + colour)."""
    k = WC[col]
    c.setLineCap(1)
    c.setLineJoin(1)
    c.setStrokeColor(Color(k.red * 0.55, k.green * 0.55, k.blue * 0.55) if col != "white" else HexColor("#7A7A7A"))
    c.setLineWidth(lw + 1.2)
    c.drawPath(mk(), stroke=1, fill=0)
    c.setStrokeColor(k)
    c.setLineWidth(lw)
    c.drawPath(mk(), stroke=1, fill=0)


def poly(c, pts):
    p = c.beginPath()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    return p


def bez(c, a, c1, c2, b):
    p = c.beginPath()
    p.moveTo(*a)
    p.curveTo(c1[0], c1[1], c2[0], c2[1], b[0], b[1])
    return p


def bez_pt(a, c1, c2, b, t):
    u = 1 - t
    return (u ** 3 * a[0] + 3 * u * u * t * c1[0] + 3 * u * t * t * c2[0] + t ** 3 * b[0],
            u ** 3 * a[1] + 3 * u * u * t * c1[1] + 3 * u * t * t * c2[1] + t ** 3 * b[1])


def plug(c, x, y, vertical=True):
    """black Dupont housing sitting on a hole."""
    c.setFillColor(HexColor("#1E1E20"))               # 0.7 pitch square centred on its own hole: never on a neighbour
    c.roundRect(x - 0.35 * P, y - 0.35 * P, 0.7 * P, 0.7 * P, 0.8, fill=1, stroke=0)
    c.setFillColor(HexColor("#B8BDC4"))
    c.rect(x - 0.1 * P, y - 0.1 * P, 0.2 * P, 0.2 * P, fill=1, stroke=0)


def stub(c, x, y):
    c.setFillColor(HexColor("#9AA0A8"))
    c.circle(x, y, 0.2 * P, fill=1, stroke=0)


def mm_ctrl(wid, ha, hb, a, b):
    """bezier control points of a male-male jumper (it arcs above the boards)."""
    if wid == "W17":                       # bottom C24 -> 3V3 rail: up over the ESP32's USB end, clear of W18 (column 36)
        return (a[0] - 3.6 * P, a[1] + 7 * P), (b[0] - 3.4 * P, b[1] - 9 * P)
    if nd.board_of(ha) != nd.board_of(hb):  # bottom board -> top board, over the ESP32
        lo, hi = (a, b) if a[1] < b[1] else (b, a)
        dx = hi[0] - lo[0]
        p1 = (lo[0] + 0.15 * dx, lo[1] + 0.45 * (hi[1] - lo[1]))
        p2 = (hi[0] - 0.05 * dx, hi[1] - 0.30 * (hi[1] - lo[1]))
        return (p1, p2) if a is lo else (p2, p1)
    top = B.Y("T+") + (1.4 + 0.033 * abs(a[0] - b[0]) / P) * P
    return (a[0], top + 0.6 * P), (b[0], top + 0.6 * P)


def board_wire(c, wid, new):
    """a wire with both ends on the breadboard (solid U-kit, flat, or M-M arc). Returns the badge point."""
    w = WIRE[wid]
    ha, hb = nd.hole2(w["from"], w["from_detail"]), nd.hole2(w["to"], w["to_detail"])
    a, b = B.H(ha), B.H(hb)
    col = wcol(wid)
    if w["stock"].startswith("M-M"):
        c1, c2 = mm_ctrl(wid, ha, hb, a, b)
        if new:
            glow_path(c, lambda: c.drawPath(bez(c, a, c1, c2, b), stroke=1, fill=0), 0.30 * P)
        stroke_wire(c, lambda: bez(c, a, c1, c2, b), col, 0.30 * P)
        plug(c, *a)
        plug(c, *b)
        if nd.board_of(ha) != nd.board_of(hb):           # bottom -> top board: point at the top board end
            return ("hole", a if nd.board_of(ha) == "top" else b)
        return ("hole", b)
    if new:
        glow_path(c, lambda: c.drawPath(poly(c, [a, b]), stroke=1, fill=0), 0.34 * P)
    stroke_wire(c, lambda: poly(c, [a, b]), col, 0.34 * P)
    stub(c, *a)
    stub(c, *b)
    return ("hole", b)


# ------------------------------------------------------------------------------------------------ modules (to scale)
def name_tag(c, x, y, t, new):
    c.setFillColor(ORANGE_D if new else INK)
    c.setFont("Black", 7.6)
    c.drawCentredString(x, y, ("NEW:  " if new else "") + t)


def header_pins(c, cx, y, labels, label_side=1, size=4.2):
    n = len(labels)
    pts = {}
    for i, lab in enumerate(labels):
        x = cx + (i - (n - 1) / 2) * P
        gold(c, x, y, 0.5 * P)
        c.saveState()
        c.translate(x + 1.6, y + label_side * 0.62 * P)
        c.rotate(90)
        c.setFillColor(WHITE)
        c.setFont("Bold", 4.8)
        if label_side > 0:
            c.drawString(0, 0, lab)
        else:
            c.drawRightString(0, 0, lab)
        c.restoreState()
        pts[lab] = (x, y)
    return pts


def m_gy521(c, cx, ye):
    w, h = mm_(21), mm_(15.6)
    pcb(c, cx - w / 2, ye, w, h, "#1F4FA3")
    c.setFillColor(HexColor("#16181C"))
    c.rect(cx - mm_(2), ye + h * 0.45, mm_(4), mm_(4), fill=1, stroke=0)
    return header_pins(c, cx, ye + 0.55 * P, ["VCC", "GND", "SCL", "SDA", "XDA", "XCL", "AD0", "INT"]), ye + h


def m_bmp(c, cx, ye):
    w, h = mm_(15), mm_(11.5)
    pcb(c, cx - w / 2, ye, w, h, "#5A2D8C")
    c.setFillColor(HexColor("#C9CDD3"))
    c.rect(cx - mm_(1.25), ye + h * 0.5, mm_(2.5), mm_(2.5), fill=1, stroke=0)
    return header_pins(c, cx, ye + 0.55 * P, ["VCC", "GND", "SCL", "SDA", "CSB", "SDO"]), ye + h


def m_ina(c, cx, ye):
    w, h = mm_(22.5), mm_(19.5)
    pcb(c, cx - w / 2, ye, w, h, "#5A2D8C")
    c.setFillColor(HexColor("#1F5FBF"))
    c.rect(cx - mm_(5), ye + h - mm_(6), mm_(10), mm_(6), fill=1, stroke=0)
    for k in (-1, 1):
        c.setFillColor(HexColor("#C9CDD3"))
        c.circle(cx + k * mm_(2.5), ye + h - mm_(3), mm_(1.4), fill=1, stroke=0)
    silk(c, cx - mm_(2.5), ye + h - mm_(7.6), "VIN+", 3.8)
    silk(c, cx + mm_(2.5), ye + h - mm_(7.6), "VIN-", 3.8)
    c.setFillColor(HexColor("#16181C"))
    c.rect(cx - mm_(3), ye + mm_(6.2), mm_(6), mm_(3.2), fill=1, stroke=0)
    silk(c, cx, ye + mm_(7.2), "R100", 3.6)
    pins = header_pins(c, cx, ye + 0.55 * P, ["VCC", "GND", "SCL", "SDA", "VIN-", "VIN+"])
    pins["T+"] = (cx - mm_(2.5), ye + h)
    pins["T-"] = (cx + mm_(2.5), ye + h)
    return pins, ye + h


def m_knob(c, cx, ye):
    r = mm_(8)
    yc = ye + mm_(4) + r
    c.setFillColor(HexColor("#3A3F48"))
    c.setStrokeColor(INK)
    c.circle(cx, yc, r, fill=1, stroke=1)
    c.setFillColor(HexColor("#9AA0A8"))
    c.circle(cx, yc, mm_(3), fill=1, stroke=0)
    pts = {}
    for k, lab in enumerate(["1", "2", "3"]):
        x = cx + (k - 1) * mm_(5)
        c.setFillColor(HexColor("#B9BEC6"))
        c.rect(x - mm_(0.8), ye, mm_(1.6), mm_(4.5), fill=1, stroke=0)
        silk(c, x, ye + mm_(5.6), lab, 4.6, WHITE)
        pts[lab] = (x, ye)
    return pts, yc + r


def m_ntc(c, cx, ye):
    yb = ye + mm_(14)
    pts = {}
    for k, lab in enumerate(["2", "1"]):           # lead 1 on the right: no crossing on the mirrored top board
        x = cx + (k - 0.5) * mm_(5)
        c.setStrokeColor(HexColor("#8F949B"))
        c.setLineWidth(0.9)
        c.line(x, ye, cx, yb)
        pts[lab] = (x, ye)
    c.setFillColor(HexColor("#7A4E22"))
    c.circle(cx, yb + mm_(1.5), mm_(1.8), fill=1, stroke=0)
    c.setFillColor(Color(1, 1, 1, alpha=0.45))
    c.circle(cx - mm_(0.5), yb + mm_(2), mm_(0.6), fill=1, stroke=0)
    return pts, yb + mm_(4)


def m_lcd(c, cx, ytop):
    w, h = mm_(42), mm_(18)
    x0, y0 = cx - w / 2, ytop - h
    pcb(c, x0, y0, w, h, "#1E6B3A")
    c.setFillColor(HexColor("#7FB3E8"))
    c.rect(x0 + mm_(3), y0 + mm_(2.5), w - mm_(6), h - mm_(8), fill=1, stroke=0)
    c.setFillColor(HexColor("#2E5F9C"))
    pit = (w - mm_(8)) / 16
    for r in range(2):
        for k in range(16):
            c.rect(x0 + mm_(4) + k * pit, y0 + mm_(3.4) + (1 - r) * mm_(3.6), pit * 0.75, mm_(2.8), fill=1, stroke=0)
    pins = header_pins(c, cx + w / 2 - mm_(8), ytop - 0.55 * P, ["GND", "VCC", "SDA", "SCL"], -1)
    return pins, y0


def m_hx711(c, cx, ytop):
    w, h = mm_(30), mm_(17)
    x0, y0 = cx - w / 2, ytop - h
    pcb(c, x0, y0, w, h, "#1F7A44")
    c.setFillColor(HexColor("#16181C"))
    c.rect(cx - mm_(4), y0 + h * 0.35, mm_(8), mm_(5), fill=1, stroke=0)
    silk(c, cx, y0 + h * 0.35 + mm_(1.7), "HX711", 4.6)
    pins = header_pins(c, x0 + w - mm_(7), ytop - 0.55 * P, ["VCC", "SCK", "DT", "GND"], -1)
    pads = {}
    for k, lab in enumerate(["E+", "E-", "A-", "A+", "B-", "B+"]):
        x = x0 + mm_(3) + k * P
        y = y0 + 0.6 * P
        gold(c, x, y, 0.5 * P)
        silk(c, x, y + 0.65 * P, lab, 3.8)
        pads[lab] = (x, y)
    # the load-cell leads (soldered in step 6), their own colours
    for lab, col in (("E+", "red"), ("E-", "black"), ("A-", "white"), ("A+", "green")):
        x, y = pads[lab]
        stroke_wire(c, lambda x=x, y=y: bez(c, (x, y), (x, y - 14), (x - 20, y - 18), (x - 34, y - 22)), col, 1.6)
    c.setFillColor(GREY)
    c.setFont("Bold", 6.4)
    c.drawRightString(x0 - 6, y0 - 22, "to the load cell")
    pins.update(pads)
    return pins, y0


def m_lm2596(c, cx, ytop):
    w, h = mm_(32), mm_(16)
    x0, y0 = cx - w / 2, ytop - h
    pcb(c, x0, y0, w, h, "#1F4FA3")
    c.setFillColor(HexColor("#2A2A2A"))
    c.rect(cx - mm_(3), y0 + mm_(2.5), mm_(9), mm_(9), fill=1, stroke=0)
    c.setFillColor(HexColor("#2F7FD0"))
    c.rect(x0 + mm_(3), y0 + mm_(3), mm_(4), mm_(7), fill=1, stroke=0)
    c.setFillColor(HexColor("#E2B42D"))
    c.circle(x0 + mm_(5), y0 + mm_(8.5), mm_(0.9), fill=1, stroke=0)
    pins = {}
    for lab, x in (("OUT+", x0 + mm_(3)), ("OUT-", x0 + mm_(8)), ("IN+", x0 + w - mm_(8)), ("IN-", x0 + w - mm_(3))):
        gold(c, x, ytop - 0.55 * P, 0.55 * P)
        silk(c, x, ytop - 1.6 * P, lab, 3.8)
        pins[lab] = (x, ytop - 0.55 * P)
    return pins, y0


def vpins(c, x, yc, labels, size=4.0):
    """a vertical pin header (top to bottom) on a module's left edge; labels inside the board."""
    n = len(labels)
    pts = {}
    for i, lab in enumerate(labels):
        y = yc + ((n - 1) / 2 - i) * P
        gold(c, x, y, 0.5 * P)
        silk(c, x + 0.6 * P, y - 1.4, lab, size, WHITE, "l")
        pts[lab] = (x, y)
    return pts


def m_lcd_r(c, x0, yc):
    """LCD 16x2 with its I2C backpack; the 4-pin header sticks out of the left short edge."""
    w, h = mm_(42), mm_(18)
    y0 = yc - h / 2
    pcb(c, x0, y0, w, h, "#1E6B3A")
    c.setFillColor(HexColor("#7FB3E8"))
    sx = x0 + mm_(7)
    c.rect(sx, y0 + mm_(2.5), x0 + w - mm_(2.5) - sx, h - mm_(5), fill=1, stroke=0)
    c.setFillColor(HexColor("#2E5F9C"))
    pit = (x0 + w - mm_(3.5) - sx - mm_(1)) / 16
    for r in range(2):
        for k in range(16):
            c.rect(sx + mm_(1) + k * pit, y0 + mm_(3.6) + (1 - r) * mm_(5.2), pit * 0.75, mm_(4), fill=1, stroke=0)
    pins = vpins(c, x0 + 0.55 * P, yc, ["GND", "VCC", "SDA", "SCL"])
    return pins, (x0, y0, x0 + w, y0 + h)


def m_hx711_r(c, x0, yc):
    """HX711: 4-pin header on the left edge, load-cell pads on the right edge (their wires go to the box)."""
    w, h = mm_(30), mm_(17)
    y0 = yc - h / 2
    pcb(c, x0, y0, w, h, "#1F7A44")
    c.setFillColor(HexColor("#16181C"))
    c.rect(x0 + w * 0.42, yc - mm_(3), mm_(8), mm_(6), fill=1, stroke=0)
    silk(c, x0 + w * 0.42 + mm_(4), yc - 1.6, "HX711", 4.2)
    pins = vpins(c, x0 + 0.55 * P, yc, ["VCC", "SCK", "DT", "GND"])
    pads = {}
    for i, lab in enumerate(["E+", "E-", "A-", "A+", "B-", "B+"]):
        y = yc + (2.5 - i) * 0.8 * P
        x = x0 + w - 0.55 * P
        gold(c, x, y, 0.45 * P)
        silk(c, x - 0.55 * P, y - 1.3, lab, 3.4, WHITE, "r")
        pads[lab] = (x, y)
    for lab, col in (("E+", "red"), ("E-", "black"), ("A-", "white"), ("A+", "green")):
        x, y = pads[lab]
        stroke_wire(c, lambda x=x, y=y: bez(c, (x, y), (x + 10, y), (x + 14, y0 - 2), (x + 18, y0 - 12)), col, 1.4)
    c.setFillColor(GREY)
    c.setFont("Bold", 5.6)
    c.drawCentredString(x0 + w + 28, y0 - 20, "to the load cell")
    pins.update(pads)
    return pins, (x0, y0, x0 + w, y0 + h)


def m_lm2596_r(c, x0, yc):
    """LM2596: OUT+ / OUT- on the left end (to the 5V rail), IN+ / IN- on the right end (from the perfboard)."""
    w, h = mm_(32), mm_(16)
    y0 = yc - h / 2
    pcb(c, x0, y0, w, h, "#1F4FA3")
    c.setFillColor(HexColor("#2A2A2A"))
    c.rect(x0 + w * 0.45, y0 + mm_(3), mm_(9), mm_(9), fill=1, stroke=0)
    c.setFillColor(HexColor("#2F7FD0"))
    c.rect(x0 + mm_(8), y0 + mm_(3), mm_(4), mm_(7), fill=1, stroke=0)
    c.setFillColor(HexColor("#E2B42D"))
    c.circle(x0 + mm_(10), y0 + mm_(8.5), mm_(0.9), fill=1, stroke=0)
    pins = {}
    for lab, x, y, anc in (("OUT+", x0 + 0.6 * P, yc + 0.8 * P, "l"), ("OUT-", x0 + 0.6 * P, yc - 0.8 * P, "l"),
                           ("IN+", x0 + w - 0.6 * P, yc + 0.8 * P, "r"), ("IN-", x0 + w - 0.6 * P, yc - 0.8 * P, "r")):
        gold(c, x, y, 0.55 * P)
        silk(c, x + (0.7 * P if anc == "l" else -0.7 * P), y - 1.4, lab, 3.6, WHITE, anc)
        pins[lab] = (x, y)
    return pins, (x0, y0, x0 + w, y0 + h)


PBX0, PBX1 = XR - 60, XR
PB_Y1, PB_Y0 = B.yt + 16, B.bottom + 6
RZ = B.right + 18                                       # left edge of the 5 V modules column
PB_PIN_Y = {"PWM": B.Y("T+") + 4, "TACH": B.Y("T+") - 7, "GND": B.Y("T+") - 18}
U2_YC = B.Y("H") - 4


def m_perf(c, new_fan=False):
    """the 12 V perfboard, drawn as a narrow block on the far right (not to scale)."""
    y1, y0 = PB_Y1, PB_Y0
    c.setFillColor(HexColor("#E8D9B0"))
    c.setStrokeColor(HexColor("#A88F5A"))
    c.setLineWidth(0.8)
    c.roundRect(PBX0, y0, PBX1 - PBX0, y1 - y0, 4, fill=1, stroke=1)
    c.setFillColor(HexColor("#CDBB8A"))
    for i in range(int((PBX1 - PBX0 - 8) / 7)):
        for j in range(int((y1 - y0 - 8) / 7)):
            c.circle(PBX0 + 6 + i * 7, y0 + 6 + j * 7, 1.2, fill=1, stroke=0)
    c.setFillColor(HexColor("#1E1E20"))
    ym = (y1 + y0) / 2
    c.rect(PBX0 + 10, ym, 38, 9, fill=1, stroke=0)
    silk(c, PBX0 + 29, ym + 2.5, "fuse", 4.4)
    silk(c, (PBX0 + PBX1) / 2, y0 + 30, "12 V", 9, HexColor("#8A6A12"))
    silk(c, (PBX0 + PBX1) / 2, y0 + 20, "perfboard", 7, HexColor("#8A6A12"))
    pins = {}
    for lab, y in PB_PIN_Y.items():
        gold(c, PBX0 + 4, y, 0.55 * P)
        silk(c, PBX0 + 10, y - 2, lab, 5, HexColor("#5A4A20"), "l")
        pins[lab] = (PBX0 + 4, y)
    pins["J2"] = (PBX0 + 46, y1)
    pins["TOP1"], pins["TOP2"] = (PBX0, y1 - 8), (PBX0, y1 - 15)
    pins["BOT1"], pins["BOT2"] = (PBX0, U2_YC + 0.8 * P), (PBX0, U2_YC - 0.8 * P)
    for k in range(4):                                  # fan header J2
        gold(c, PBX0 + 34 + k * 6.0, y1 - 8, 4.2)
    silk(c, PBX0 + 43, y1 - 17, "fan J2", 4.4, HexColor("#5A4A20"))
    return pins


ABOVE = B.yt + 22            # header edge of the modules above the top board
TAG_DX = {"U7": -mm_(9.5), "RT1": -14}  # INA219 name left of its screw terminal (12 V wires leave to the right)
MODS = OrderedDict([         # id: (name, draw, centre x (above) or (left x, centre y) (right), side, half width mm)
    ("U6", ("MPU6050", m_gy521, B.XT(41.5), "above", 10.5)),
    ("U5", ("BMP280 #1", m_bmp, B.XT(32.5), "above", 7.5)),
    ("U10", ("BMP280 #2", m_bmp, B.XT(23.5), "above", 7.5)),
    ("U7", ("INA219", m_ina, B.XT(12.0), "above", 11.3)),
    ("RV1", ("speed knob", m_knob, B.XT(50.6), "above", 8.0)),
    ("RT1", ("temperature probe", m_ntc, B.XT(59.5), "above", 4.0)),
    ("U4", ("HX711", m_hx711_r, (RZ + 6, B.Y("f") - 12), "right", 0)),
    ("DS1", ("LCD 16x2", m_lcd_r, (RZ + 4, B.Y("B") + 6), "right", 0)),
    ("U2", ("LM2596 (5.00 V)", m_lm2596_r, (RZ + 14, U2_YC), "right", 0)),
    ("PB", ("12 V perfboard", None, None, "pb", 0)),
])
LEADS = {  # wire: (module, pin)
    "W42": ("U6", "VCC"), "W43": ("U6", "GND"), "W44": ("U6", "SCL"), "W45": ("U6", "SDA"),
    "W32": ("U5", "VCC"), "W33": ("U5", "GND"), "W34": ("U5", "SCL"), "W35": ("U5", "SDA"),
    "W89": ("U10", "VCC"), "W90": ("U10", "GND"), "W91": ("U10", "SCL"), "W92": ("U10", "SDA"),
    "W38": ("U7", "VCC"), "W39": ("U7", "GND"), "W40": ("U7", "SCL"), "W41": ("U7", "SDA"),
    "W68": ("RV1", "1"), "W69": ("RV1", "2"), "W70": ("RV1", "3"), "W72": ("RT1", "1"), "W73": ("RT1", "2"),
    "W53": ("DS1", "GND"), "W54": ("DS1", "VCC"), "W55": ("DS1", "SDA"), "W56": ("DS1", "SCL"),
    "W59": ("U4", "GND"), "W60": ("U4", "DT"), "W61": ("U4", "SCK"), "W62": ("U4", "VCC"),
    "W15": ("U2", "OUT+"), "W16": ("U2", "OUT-"), "W26": ("PB", "PWM"), "W27": ("PB", "TACH"), "W28": ("PB", "GND"),
}
PIN_WORD = {("RV1", "1"): "knob lug 1", ("RV1", "2"): "knob lug 2 (middle)", ("RV1", "3"): "knob lug 3",
            ("RT1", "1"): "probe lead 1", ("RT1", "2"): "probe lead 2", ("PB", "PWM"): "perfboard PWM pin (G24)",
            ("PB", "TACH"): "perfboard TACH pin (H24)", ("PB", "GND"): "perfboard GND pin (R24)"}
CONTEXT = {"U7": [("W05", "T+", "TOP1"), ("W07", "T-", "TOP2")], "U2": [("W06", "IN+", "BOT1"), ("W09", "IN-", "BOT2")]}


def draw_module(c, mid, new, pins_out):
    """draws a module + its name; returns the box round both (for the NEW outline and the badge obstacles)."""
    name, fn, where, side, hw = MODS[mid]
    if side == "pb":
        pins_out[mid] = m_perf(c)
        tx, ty = (PBX0 + PBX1) / 2, PB_Y1 + 6
        bb = (PBX0, PB_Y0, PBX1, PB_Y1)
    elif side == "above":
        pins, ytop = fn(c, where, ABOVE)
        pins_out[mid] = pins
        tx, ty = where + TAG_DX.get(mid, 0), ytop + 4
        bb = (where - mm_(hw) - 2, ABOVE - 0.6 * P, where + mm_(hw) + 2, ytop)
    else:
        pins, bb = fn(c, where[0], where[1])
        pins_out[mid] = pins
        tx, ty = (bb[0] + bb[2]) / 2, bb[3] + 4
    name_tag(c, tx, ty, name, new)
    tw = c.stringWidth(("NEW:  " if new else "") + name, "Black", 7.6)
    return (min(bb[0], tx - tw / 2 - 2), bb[1], max(bb[2], tx + tw / 2 + 2), max(bb[3], ty + 6.5))


# how a lead from a module on the right comes into its hole: from above (rows near the top of a strip / board half)
# or from below (so it does not cover the level converter pins in row g or the rail hole next to it)
FROM_ABOVE = {"T+", "T-", "a", "b", "M+"}


def lead(c, wid, pins, new):
    """a jumper from a module pin to its breadboard hole. Returns the badge point."""
    mid, pin = LEADS[wid]
    side = MODS[mid][3]
    h, _ = bb_end(wid)
    a = pins[mid][pin]
    b = B.H(h)
    col = wcol(wid)
    if wid == "W28":                         # perfboard GND: left above the HX711, then down beside the top board
        c1, c2 = (RZ - 70, a[1] + 14), (b[0] + 12, b[1] - 18)
    elif side in ("right", "pb"):
        k1 = max(18, (a[0] - b[0]) * 0.45)
        up = 1 if parse2(h)[0] in FROM_ABOVE else -1
        c1, c2 = (a[0] - k1, a[1]), (b[0], b[1] + up * 16)
    else:
        k = max(16, (a[1] - b[1]) * 0.5)
        c1, c2 = (a[0], a[1] - k), (b[0], b[1] + k)
    if new:
        glow_path(c, lambda: c.drawPath(bez(c, a, c1, c2, b), stroke=1, fill=0), 2.0)
    stroke_wire(c, lambda: bez(c, a, c1, c2, b), col, 2.0)
    plug(c, b[0], b[1], vertical=True)
    c.setFillColor(HexColor("#1E1E20"))
    if side == "above":
        c.roundRect(a[0] - 0.4 * P, a[1] - 0.9 * P, 0.8 * P, 0.8 * P, 1, fill=1, stroke=0)
    else:
        c.roundRect(a[0] - 1.0 * P, a[1] - 0.4 * P, 0.8 * P, 0.8 * P, 1, fill=1, stroke=0)
    return ("hole", b)


def context_wire(c, wid, a, b):
    """12 V wiring between modules (faded, for context only)."""
    col = wcol(wid)
    if abs(b[0] - a[0]) > abs(b[1] - a[1]) and abs(b[1] - a[1]) < 30:      # side by side: horizontal
        mk = lambda: bez(c, a, (a[0] + 18, a[1]), (b[0] - 18, b[1]), b)
    else:                                                                   # INA219 (above) -> perfboard top
        mk = lambda: bez(c, a, (a[0] + 34, a[1] + 26), (b[0] - 60, b[1] + 6), b)
    stroke_wire(c, mk, col, 1.8)


def usb_cable(c, new):
    ym = (ESP_Y0 + ESP_Y1) / 2
    a = (ESP_X0 - 0.9 * P, ym)
    b = (16, B.bottom - 10)
    c1, c2 = (a[0] - 34, ym), (b[0] + 4, b[1] + 60)
    if new:
        glow_path(c, lambda: c.drawPath(bez(c, a, c1, c2, b), stroke=1, fill=0), 3.2)
    stroke_wire(c, lambda: bez(c, a, c1, c2, b), "usb", 3.2)
    c.setFillColor(INK)
    c.setFont("Bold", 6.6)
    c.drawString(22, B.bottom - 15, "to the laptop")
    return ("body", bez_pt(a, c1, c2, b, 0.62))


def badge(c, x, y, n):
    c.setFillColor(ORANGE)
    c.setStrokeColor(WHITE)
    c.setLineWidth(1.2)
    c.circle(x, y, 7, fill=1, stroke=1)
    c.setFillColor(WHITE)
    c.setFont("Black", 8.2)
    c.drawCentredString(x, y - 2.9, str(n))


# ------------------------------------------------------------------------------------------------ the scene
SEQ = []            # (page kind, data) in order
ORDER = {}          # item -> index of the step that adds it


def item_kind(it):
    if it in PART_DRAW:
        return "part"
    if it in MODS:
        return "mod"
    if it == "W14":
        return "usb"
    if it in LEADS:
        return "lead"
    return "board"


def draw_scene(c, new=(), show_all=False, upto=None):
    """draw the board with every item added before (faded) and the new ones (full colour, glow, badges).
    Returns [(n, item, (x, y))] badge positions in the order of `new`."""
    new = list(new)
    if show_all:
        have = set(ORDER)
    else:
        have = {it for it, k in ORDER.items() if k <= upto}
    old = have - set(new)
    draw_breadboard(c)
    pins = {}
    spots = {}

    def layer(items, fn):
        for it in sorted(items, key=lambda i: ORDER.get(i, 0)):
            with Fade(c, it in old):
                r = fn(it, it in new and not show_all)
            if it in new:
                spots[it] = r
    flats = [i for i in have if i in FLAT_PATH]
    layer(flats, lambda it, nw: board_wire(c, it, nw))
    parts = [i for i in have if item_kind(i) == "part"]
    def dpart(it, nw):
        PART_DRAW[it](c)
        return ("body", part_anchor(it))
    layer(parts, dpart)
    for it in parts:                                      # glow outline round new parts
        if it in new and not show_all:
            pass
    boards = [i for i in have if item_kind(i) == "board" and i not in FLAT_PATH and not WIRE[i]["stock"].startswith("M-M")]
    layer(boards, lambda it, nw: board_wire(c, it, nw))
    mods = [i for i in have if item_kind(i) == "mod"]
    boxes = {}

    def dmod(it, nw):
        boxes[it] = draw_module(c, it, nw, pins)
        return None
    layer(mods, dmod)
    for mid, ws in CONTEXT.items():                     # 12 V leads between modules (context only)
        if mid in pins and "PB" in pins:
            with Fade(c, True):
                for wid, pa, pb in ws:
                    context_wire(c, wid, pins[mid][pa], pins["PB"][pb])
    leads = [i for i in have if item_kind(i) == "lead"]
    layer(leads, lambda it, nw: lead(c, it, pins, nw))
    arcs = [i for i in have if item_kind(i) == "board" and WIRE[i]["stock"].startswith("M-M")]
    layer(arcs, lambda it, nw: board_wire(c, it, nw))
    if "W14" in have:
        layer(["W14"], lambda it, nw: usb_cable(c, nw))
    # glow round new modules
    for it in new:
        if it in boxes and not show_all:
            x0, y0, x1, y1 = boxes[it]
            c.saveState()
            c.setStrokeColor(GLOW)
            c.setLineWidth(2)
            c.setDash(4, 3)
            c.roundRect(x0 - 4, y0 - 4, x1 - x0 + 8, y1 - y0 + 7, 5, fill=0, stroke=1)
            c.restoreState()
    out = []
    if not show_all:
        obst = [box_ for box_ in boxes.values()]
        if "U1" in have:
            obst.append((ESP_X0 - 1.2 * P, ESP_Y0, ESP_X1, ESP_Y1))
        if "U3" in have:
            obst.append((B.XT(17.7), B.Y("g") - 0.75 * P, B.XT(11.3), B.Y("e") + 0.75 * P))
        for x, r1, r2, t in BOARD_NAMES:
            obst.append((x - 0.3 * P, (B.Y(r1) + B.Y(r2)) / 2 - 3, x + 40, (B.Y(r1) + B.Y(r2)) / 2 + 3))
        out = place_badges([(it, spots[it]) for it in new if item_kind(it) != "mod"], obst)
        for n_, it, (bx, by), (kind, (ax, ay)) in out:
            leader(c, bx, by, ax, ay, kind)
        for n_, it, (bx, by), _ in out:
            badge(c, bx, by, n_)
    return [(n_, it, q) for n_, it, q, _ in out]


# badges sit in "lanes" with no holes: above the top board, the middle channel of each board, the bottom board's top
# margin (where its strip was removed) and below the bottom board. A thin leader points at the item.
LANES = [(B.t_t + 9.5, B.t_l + 8, B.t_r - 8), ((B.Y("e") + B.Y("f")) / 2, B.t_l + 10, B.t_r - 10),
         (B.t_b - 0.95 * P, B.b_l + 8, B.b_r - 8), ((B.Y("E") + B.Y("F")) / 2, B.b_l + 10, B.b_r - 10),
         (B.b_b - 9.5, B.b_l + 8, B.b_r - 8)]


def place_badges(items, obst, r=7.0):
    import math
    placed, out = [], []

    def free(x, y):
        if any((x - px) ** 2 + (y - py) ** 2 < (2 * r + 3) ** 2 for px, py in placed):
            return False
        return not any(x0 - r - 2 <= x <= x1 + r + 2 and y0 - r - 2 <= y <= y1 + r + 2 for x0, y0, x1, y1 in obst)
    numbered = list(enumerate(items, 1))
    for n, (it, (kind, (ax, ay))) in sorted(numbered, key=lambda q: q[1][1][1][0]):   # left to right: fewer crossings
        best = None
        for ly, lx0, lx1 in LANES:
            for sgn in (1, -1):
                for k in range(0, 60):
                    x = ax + sgn * k * 4
                    if not lx0 <= x <= lx1:
                        break
                    if free(x, ly):
                        d = math.hypot(x - ax, ly - ay)
                        if best is None or d < best[0]:
                            best = (d, x, ly)
                        break
        if best is None:                             # nothing free: beside the item
            best = (0, ax + 14, ay + 14)
        placed.append((best[1], best[2]))
        out.append((n, it, (best[1], best[2]), (kind, (ax, ay))))
    return sorted(out)


def leader(c, bx, by, ax, ay, kind):
    """thin line from a badge to its item; a ring round the hole when it points at a hole."""
    import math
    d = math.hypot(ax - bx, ay - by)
    if d < 1:
        return
    ux, uy = (ax - bx) / d, (ay - by) / d
    ring = 0.62 * P if kind == "hole" else 1.2
    c.saveState()
    c.setStrokeColor(ORANGE_D)
    c.setLineWidth(0.8)
    if d > 7 + ring:
        c.line(bx + ux * 7, by + uy * 7, ax - ux * ring, ay - uy * ring)
    if kind == "hole":
        c.setLineWidth(1.0)
        c.circle(ax, ay, ring, fill=0, stroke=1)
    else:
        c.setFillColor(ORANGE_D)
        c.circle(ax, ay, 1.4, fill=1, stroke=0)
    c.restoreState()


# ------------------------------------------------------------------------------------------------ words for the cards
RAILW = {"T+": "3V3 rail (+, top strip)", "T-": "GND rail (-, top strip)", "M+": "5V rail (+, middle strip)",
         "M-": "GND rail (-, middle strip)", "B+": "bottom board + rail", "B-": "bottom board - rail"}
RAILN = {"T+": "3V3 rail (top strip)", "T-": "GND rail (top strip)", "M+": "5V rail (middle strip)",
         "M-": "GND rail (middle strip)", "B+": "bottom board + rail", "B-": "bottom board - rail"}
RAIL_BRIDGES = ("W19", "W20", "W21", "W22")


def hole_word(h):
    if "@" in h:
        r, col = h.split("@")
        return RAILW[r] + ", column %s" % col
    return ("top board " if nd.board_of(h) == "top" else "bottom board ") + h


def tick_word(h):
    if "@" in h:
        r, col = h.split("@")
        return {"T+": "3V3 rail", "T-": "top GND rail", "M+": "5V rail", "M-": "middle GND rail", "B+": "bottom + rail",
                "B-": "bottom - rail"}[r] + " col " + col
    return ("top " if nd.board_of(h) == "top" else "bottom ") + h


def card_text(it):
    k = item_kind(it)
    if k == "part":
        return PART_TXT[it]
    if k == "usb":
        return "USB cable: ESP32 -> laptop", "its only power - never 5 V on VIN"
    w = WIRE[it]
    if k == "lead":
        mid, pin = LEADS[it]
        h, _ = bb_end(it)
        who = PIN_WORD.get((mid, pin), "%s  %s" % (MODS[mid][0].split(" (")[0], pin))
        typ = {"silicone red": "red wire, soldered + header pin", "silicone black": "black wire, soldered + header pin"}.get(
            w["stock"], "jumper, female end on the pin")
        if "tape" in w.get("stock_colour", ""):
            typ = "red wire with grey tape, soldered + header pin"
        if it in ("W32", "W33", "W34", "W35", "W89", "W90", "W91", "W92"):
            typ = "thin wire from the pod + jumper"
        if it in ("W68", "W69", "W70"):
            typ = "jumper, one end soldered to the lug"
        return "%s  ->  %s" % (who, hole_word(h)), typ + "  (%s)" % it
    ha, hb = nd.hole2(w["from"], w["from_detail"]), nd.hole2(w["to"], w["to_detail"])
    typ = "jumper, male both ends" if w["stock"].startswith("M-M") else "short stiff wire"
    if it in RAIL_BRIDGES:
        typ = "short wire across the middle gap (any colour)"
    if "@" in ha and "@" in hb and ha.split("@")[0] == hb.split("@")[0]:
        nm = RAILN[ha.split("@")[0]]
        return "%s: column %s -> column %s" % (nm, ha.split("@")[1], hb.split("@")[1]), typ + "  (%s)" % it
    if "@" not in ha and "@" not in hb and nd.board_of(ha) == nd.board_of(hb):
        return "%s board: %s  ->  %s" % (nd.board_of(ha), ha, hb), typ + "  (%s)" % it
    return "%s  ->  %s" % (hole_word(ha), hole_word(hb)), typ + "  (%s)" % it


def fit2(c, t, font, fs, fmin, wmax, keep=""):
    """wrap t into at most 2 lines (shrinking the font down to fmin); the tail `keep` (the wire number) is never cut."""
    while True:
        lines = wrap(c, t, font, fs, wmax)
        if len(lines) <= 2 or fs <= fmin:
            break
        fs -= 0.3
    if len(lines) > 2:
        body = t[:len(t) - len(keep)].rstrip()
        while len(wrap(c, body + "... " + keep, font, fs, wmax)) > 2 and len(body) > 4:
            body = body[:-3]
        lines = wrap(c, body + "... " + keep, font, fs, wmax)
    return lines[:2], fs


def cards(c, spots, y_top=78):
    n = len(spots)
    if not n:
        return
    gap = 6
    h = 42
    w = min(250, (XR - X0 - gap * (n - 1)) / n)
    for i, (num, it, _) in enumerate(spots):
        x = X0 + i * (w + gap)
        t1, t2 = card_text(it)
        c.setLineWidth(0.8)
        box(c, x, y_top - h, w, h, WHITE, LINE)
        badge(c, x + 11, y_top - 13, num)
        k = item_kind(it)
        col = None if k == "part" or it in RAIL_BRIDGES else ("usb" if k == "usb" else wcol(it))
        if col:
            c.setFillColor(WC[col])
            c.setStrokeColor(INK if col in ("white", "yellow") else WC[col])
            c.setLineWidth(0.5)
            c.roundRect(x + 5, y_top - 31, 12, 6, 2, fill=1, stroke=1)
        lines, fs = fit2(c, t1, "Bold", 8.4, 6.6, w - 28)
        c.setFillColor(INK)
        c.setFont("Bold", fs)
        yy = y_top - 11
        for ln in lines:
            c.drawString(x + 22, yy, ln)
            yy -= fs * 1.15
        tag = t2[t2.rfind("("):] if t2.endswith(")") and "(W" in t2 else ""
        lines2, fs2 = fit2(c, t2, "Body", 6.6, 5.6, w - 28, keep=tag)
        c.setFillColor(GREY)
        c.setFont("Body", fs2)
        yy = y_top - 30.5
        for ln in lines2:
            c.drawString(x + 22, yy, ln)
            yy -= fs2 * 1.2


# ------------------------------------------------------------------------------------------------ page types
NSTEP = [0]


def band(c, kind, num, title):
    col = {"step": NAVY, "test": GREEN, "job": ORANGE_D, "info": NAVY, "end": NAVY}[kind]
    h = 36
    c.setFillColor(col)
    c.rect(0, PH - h, PW, h, fill=1, stroke=0)
    c.setFillColor(WHITE)
    lab = {"step": "STEP %s" % num, "test": "TEST", "job": "OFF THE BOARD", "info": "START", "end": "END"}[kind]
    c.setFont("Black", 15)
    c.drawString(X0, PH - 24, lab)
    x = X0 + c.stringWidth(lab, "Black", 15) + 14
    c.setFont("Bold", 13)
    c.drawString(x, PH - 23.5, title)


def newpage(d, kind, num, title, bookmark):
    d._close()
    d.n += 1
    d.open = True
    c = d.c
    band(c, kind, num, title)
    key = "p%d" % d.n
    c.bookmarkPage(key)
    c.addOutlineEntry(bookmark, key, level=0)
    return c


def say(c, t, sub=None):
    fs = 12.5
    while c.stringWidth(t, "Bold", fs) > XR - X0 and fs > 10:
        fs -= 0.25
    c.setFillColor(INK)
    c.setFont("Bold", fs)
    c.drawString(X0, PH - 56, t)
    if sub:
        fs = 9.2
        while c.stringWidth(sub, "Body", fs) > XR - X0 and fs > 7.2:
            fs -= 0.2
        c.setFillColor(GREY)
        c.setFont("Body", fs)
        c.drawString(X0, PH - 69, sub)


def note_card(c, title, lines):
    """a small note in the free space right of the top board (used on one page)."""
    x, yt = B.t_r + 8, B.t_t - 2
    w = PBX0 - 10 - x
    h = 20 + 11 * len(lines)
    box(c, x, yt - h, w, h, PALE_B, NAVY)
    c.setFillColor(NAVY)
    c.setFont("Black", 7.8)
    c.drawString(x + 7, yt - 12, title)
    c.setFillColor(INK)
    c.setFont("Bold", 7.4)
    for k, ln in enumerate(lines):
        c.drawString(x + 7, yt - 24 - 11 * k, ln)


STEP_LIST = []      # filled below: dicts


def S(title, text, new, sub=None, note=None):
    STEP_LIST.append(dict(kind="bb", title=title, text=text, new=new, sub=sub, note=note))


def T(title, lines, serial=(), ok=""):
    STEP_LIST.append(dict(kind="test", title=title, lines=lines, serial=serial, ok=ok))


def J(title, fn):
    STEP_LIST.append(dict(kind="job", title=title, fn=fn))


def page_bb(d, st, num):
    c = newpage(d, "step", num, st["title"], "Step %d  %s" % (num, st["title"]))
    say(c, st["text"], st.get("sub"))
    spots = draw_scene(c, st["new"], upto=st["idx"])
    if st.get("note"):
        note_card(c, *st["note"])
    cards(c, spots)


def page_test(d, st):
    c = newpage(d, "test", "", st["title"], "Test: " + st["title"])
    y = PH - 80
    c.setFillColor(GREEN)
    c.circle(X0 + 34, y - 20, 28, fill=1, stroke=0)
    c.setStrokeColor(WHITE)
    c.setLineWidth(6)
    c.setLineCap(1)
    p = c.beginPath()
    p.moveTo(X0 + 20, y - 20)
    p.lineTo(X0 + 30, y - 32)
    p.lineTo(X0 + 49, y - 6)
    c.drawPath(p, stroke=1, fill=0)
    x = X0 + 84
    yy = y - 4
    for i, t in enumerate(st["lines"]):
        c.setFillColor(GREEN)
        c.circle(x + 9, yy + 4, 9, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 10)
        c.drawCentredString(x + 9, yy + 0.5, str(i + 1))
        c.setFillColor(INK)
        yy = para(c, t, x + 26, yy, 560, "Body", 12.5) - 10
    if st["serial"]:
        sh = len(st["serial"]) * 15 + 18
        c.setFillColor(GREY)
        c.setFont("Bold", 9)
        c.drawString(x, yy - 4, "THE LAPTOP SHOWS (Serial Monitor, 115200 baud):")
        c.setFillColor(HexColor("#1E2430"))
        c.roundRect(x, yy - 12 - sh, 600, sh, 5, fill=1, stroke=0)
        ty = yy - 26
        for ln in st["serial"]:
            c.setFillColor(HexColor("#F4C20D") if ln.startswith(">") else HexColor("#9BE29B"))
            c.setFont("Mono", 10.5)
            c.drawString(x + 12, ty, ln)
            ty -= 15
        yy = yy - 22 - sh
    if st["ok"]:
        c.setLineWidth(1)
        box(c, x, yy - 44, 600, 40, PALE_G, GREEN)
        c.setFillColor(GREEN)
        c.setFont("Black", 12)
        c.drawString(x + 12, yy - 28, "OK if:")
        c.setFillColor(INK)
        c.setFont("Bold", 11.5)
        lines = wrap(c, st["ok"], "Bold", 11.5, 520)
        c.drawString(x + 62, yy - 21 if len(lines) > 1 else yy - 28, lines[0])
        if len(lines) > 1:
            c.drawString(x + 62, yy - 35, lines[1])
        yy -= 56
    c.setFillColor(GREY)
    c.setFont("Body", 10)
    c.drawString(x, yy - 10, "Not OK? Unplug the USB, look at the wires of the last step one by one, then test again.")


# ------------------------------------------------------------------------------------------------ off-the-board jobs
def numbered(c, x, y, w, items, size=11.0, col=NAVY, gap=8):
    for i, t in enumerate(items):
        c.setFillColor(col)
        c.circle(x + 9, y + size * 0.35, 9, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 9.5)
        c.drawCentredString(x + 9, y + size * 0.35 - 3.3, str(i + 1))
        y = para(c, t, x + 26, y, w - 26, "Body", size, color=INK) - gap
    return y


def job_flash(c):
    say(c, "Put the program on the ESP32.", "Once now. Again only if the program changes.")
    y = numbered(c, X0, PH - 100, 560, [
        "Install Arduino IDE 2. Boards Manager: install 'esp32 by Espressif'. Board: ESP32 Dev Module.",
        "Library Manager: install LiquidCrystal I2C (Frank de Brabander), Adafruit BMP280, Adafruit INA219, Adafruit MPU6050.",
        "Open 05_Firmware_and_Logger / ENR206_WindTunnel / ENR206_WindTunnel.ino.",
        "Plug in the USB cable. Tools -> Port: pick the new COM port. Click Upload. Stuck at 'Connecting...'? Hold BOOT.",
        "Tools -> Serial Monitor. Set it to 115200 baud."], 11.5, gap=12)
    para(c, "No COM port appears: install the driver named on the small chip next to the USB socket (CP210x or CH340), "
            "or try another cable - charge-only cables carry no data.", X0 + 26, y - 6, 560, "Body", 9.5, color=GREY)
    ICONS = em.ICONS
    c.saveState()
    c.translate(XR - 120, PH - 230)
    c.scale(2.2, 2.2)
    ICONS["esp32"](c, 0, 0)
    c.restoreState()
    c.saveState()
    c.translate(XR - 120, PH - 330)
    c.scale(2.2, 2.2)
    ICONS["usb"](c, 0, 0)
    c.restoreState()


def bmp_back(c, x, y, title, links):
    """back of a GY-BMP280 (pads mirrored) with its 2 solder links."""
    w, h = 150, 96
    pcb(c, x, y, w, h, "#5A2D8C", 6)
    silk(c, x + w / 2, y + h - 14, title, 8.5)
    order = ["SDO", "CSB", "SDA", "SCL", "GND", "VCC"]
    P2 = {}
    for i, pn in enumerate(order):
        px = x + 17 + i * 23
        c.setFillColor(HexColor("#E2B42D"))
        c.circle(px, y + 22, 4.5, fill=1, stroke=0)
        silk(c, px, y + 8, pn, 6.2)
        P2[pn] = (px, y + 22)
    for k, (a, b, wid) in enumerate(links):
        (ax, ay), (bx, by) = P2[a], P2[b]
        hh = 16 + 13 * k
        stroke_wire(c, lambda ax=ax, ay=ay, bx=bx, by=by, hh=hh: bez(c, (ax, ay + 3), (ax, ay + hh + 8), (bx, by + hh + 8), (bx, by + 3)),
                    wcol(wid), 2.2)


def job_bmp(c):
    say(c, "Prepare both BMP280 sensors: 3 small jobs each.", "Do it now, before they go into their pods for good.")
    cw = (XR - X0 - 28) / 3
    tops = PH - 92
    for i, (t, txt) in enumerate([
        ("1  Solder 2 tiny wires on the back", "#1: CSB to VCC and SDO to GND (address 0x76).  #2: CSB to VCC and SDO to VCC (0x77). "
         "Short bits of bare wire are fine."),
        ("2  Remove 2 tiny resistors", "Meter on 20 kOhm. The resistor that reads about 10 kOhm from VCC to SDA, and the one to SCL: "
         "lift both with the soldering iron. On BOTH boards."),
        ("3  Wires through the pod FIRST", "Push 4 thin wires in through the pod's 4 mm top hole, THEN solder them to VCC, GND, SCL, SDA. "
         "BMP280 #2 needs a new pod: print one more P10.")]):
        x = X0 + i * (cw + 14)
        c.setFillColor(NAVY)
        c.setFont("Black", 11)
        c.drawString(x, tops, t)
        box(c, x, tops - 230, cw, 220, HexColor("#F5F6F8"), LINE)
        if i == 0:
            bmp_back(c, x + 10, tops - 120, "#1  back", [("CSB", "VCC", "W36"), ("SDO", "GND", "W37")])
            bmp_back(c, x + 10, tops - 226, "#2  back", [("CSB", "VCC", "W93"), ("SDO", "VCC", "W94")])
        elif i == 1:
            bx, by = x + cw / 2 - 75, tops - 170
            pcb(c, bx, by, 150, 96, "#5A2D8C", 6)
            silk(c, bx + 75, by + 82, "front", 8.5)
            for k in range(6):
                c.setFillColor(HexColor("#E2B42D"))
                c.circle(bx + 17 + k * 23, by + 12, 4.5, fill=1, stroke=0)
            for k, lab in enumerate(["VCC", "GND", "SCL", "SDA", "CSB", "SDO"]):
                silk(c, bx + 17 + k * 23, by + 22, lab, 6.2)
            for k in range(4):
                c.setFillColor(HexColor("#1E1E20"))
                c.rect(bx + 30 + k * 26, by + 52, 12, 6, fill=1, stroke=0)
            for k in (1, 2):
                c.setStrokeColor(RED)
                c.setLineWidth(1.6)
                c.circle(bx + 36 + k * 26, by + 55, 10, fill=0, stroke=1)
            c.setFillColor(RED)
            c.setFont("Bold", 8)
            c.drawCentredString(bx + 75, by + 104, "these 2 (find them with the meter)")
            em.ICONS["iron"](c, x + cw / 2, tops - 200)
        else:
            px, py = x + cw / 2 - 60, tops - 200
            c.setFillColor(ORANGE)
            c.setStrokeColor(ORANGE_D)
            c.roundRect(px, py, 120, 100, 6, fill=1, stroke=1)
            c.setFillColor(HexColor("#FBE3C8"))
            c.roundRect(px + 10, py + 10, 100, 80, 4, fill=1, stroke=0)
            pcb(c, px + 32, py + 20, 56, 42, "#5A2D8C", 3)
            c.setFillColor(WHITE)
            c.circle(px + 60, py + 100, 6, fill=1, stroke=0)
            for k, col in enumerate(["white", "black", "green", "blue"]):
                xx = px + 52 + k * 5
                stroke_wire(c, lambda xx=xx: bez(c, (xx, py + 58), (xx, py + 80), (px + 60 + (k - 1.5) * 2, py + 92),
                                                  (px + 50 + k * 18, py + 150)), col, 1.4)
            c.setFillColor(INK)
            c.setFont("Bold", 8)
            c.drawCentredString(px + 60, py - 12, "pod P10 (open side down)")
        para(c, txt, x + 8, tops - 248, cw - 16, "Body", 10.2)
    c.setFillColor(GREY)
    c.setFont("Body", 9.5)
    c.drawString(X0, 40, "Check with the meter afterwards: links beep; VCC-SDA and VCC-SCL read far above 10 kOhm. "
                         "Tape a flag on each: '#1' and '#2'.")


def job_box(c):
    say(c, "Your balance box is glued shut, so the HX711 and BMP280 #2 go on its OUTSIDE wall.",
        "Do this after the BMP280 pair test has passed.")
    wl = 430
    pic(c, "n_box", X0, 30, wl, PH - 110,
        labels=[("hole2", "new 2 mm hole (under the pod)", (60, 120), "focus"),
                ("pod", "pod #2 + BMP280 #2", (110, 50), "print"),
                ("hx", "HX711 on foam tape", (120, -40), "focus"),
                ("hole6", "6 mm hole: load-cell wires out", (-60, 95), "note"),
                ("s2", "saddle S2", (40, -110), "part")])
    x = X0 + wl + 20
    y = numbered(c, x, PH - 100, XR - x, [
        "Pull the load cell's 4 wires out through the 6 mm hole. Solder them to the HX711: red E+, black E-, green A+, white A-.",
        "Foam-tape the HX711 on the wall: 4 mm from saddle S2, 9 mm above the base.",
        "Drill the new 2 mm hole: 29 mm from S2, 59 mm above the base. Tape on the drill 5 mm from its tip: behind the wall is only air.",
        "Glue pod #2 (BMP280 #2 inside) over the hole: 4 mm from S2, its bottom 45 mm above the base. Glue all the way round.",
        "Blu-Tack the 6 mm hole round the wires. Hot-glue the pod's wire hole."], 10.2, gap=9)
    para(c, "Load-cell wires stuck inside? Drill a 6 mm hole in the box lid M29 (beside the test section) above the cell's "
            "fixed end and hook them out with a bent paper clip.", x, y - 6, XR - x, "Body", 9, color=GREY)


def job_pod(c):
    say(c, "BMP280 #1 goes in its pod on the settling chamber. Pick A or B.", "Do this after the BMP280 pair test has passed.")
    w2 = (XR - X0 - 20) / 2
    for k, (key, title, labels, items) in enumerate([
        ("n_u5a", "A   the pod is still loose",
         [("pod", "pod P10, +Y wall", (60, 30), "print"), ("tap", "2 mm hole", (-70, -30), "focus")],
         ["Foam tape on the back of BMP280 #1, chip facing the hole.",
          "Glue the pod over the 2 mm hole, 32-66 mm from the inlet face. Glue all round.",
          "Hot-glue its wire hole. Tape over the hole on the other side wall."]),
        ("n_u5b", "B   the pod is already glued on, empty",
         [("pod", "new pod, -Y wall", (60, 30), "print"), ("tap", "-Y hole (tape off)", (-80, -30), "focus")],
         ["Hot-glue the empty pod's wire hole shut and leave it.",
          "Take the tape off the 2 mm hole on the OTHER side wall.",
          "Glue a new pod there as in A. Run its wires under the duct to the board."])]):
        x = X0 + k * (w2 + 20)
        c.setFillColor(ORANGE_D if k else NAVY)
        c.setFont("Black", 12)
        c.drawString(x, PH - 98, title)
        pic(c, key, x, PH - 350, w2, 240, labels=labels)
        numbered(c, x, PH - 372, w2, items, 10.2, gap=8)


def job_perf(c):
    say(c, "Solder the 12 V perfboard. 12 V stays on this board, never on the breadboards.",
        "Coloured bands = solder bridges. Discs = where a wire is soldered (wire number inside).")
    wl = 470
    draw_pb(c, X0, PH - 84, wl, hl=set(["W01", "W03", "W05", "W06", "W07", "W08", "W09", "W26", "W27", "W28"]))
    x = X0 + wl + 22
    y = numbered(c, x, PH - 100, XR - x, [
        "Count the holes: 24 columns x 18 rows needed.",
        "Solder the bridges first (the coloured bands).",
        "Then the fuse holder (fuse in), diode D1 (band at F6), capacitor C1 (+ at H16), fan header J2 (E19-E22).",
        "A header pin on G24, H24 and R24: the fan jumpers plug on there later.",
        "Meter: 12 V band to GND band = no beep."], 10.4, gap=9)
    para(c, "Dashed holes = parts you do not fit now. Leave them empty.", x, y - 4, XR - x, "Body", 9, color=GREY)


def job_12v(c):
    say(c, "Wire the jack, the INA219 and the LM2596 to the perfboard. Then a fan-only test.",
        "Red silicone wire = +12 V, black = GND. Solder and heat-shrink every joint.")
    ic = em.ICONS
    nodes = {"adapter": (X0 + 50, PH - 150, "lab supply 12.0 V"), "jack": (X0 + 170, PH - 150, "DC jack J1"),
             "perfboard": (X0 + 330, PH - 230, "12 V perfboard"),
             "ina219": (X0 + 520, PH - 150, "INA219 (VIN+ / VIN-)"), "lm2596": (X0 + 520, PH - 310, "LM2596 (IN+ / IN-)"),
             "fan": (X0 + 690, PH - 230, "fan on J2")}
    links = [("adapter", "jack", "red", ""), ("jack", "perfboard", "red", "W01 + / W08 -"),
             ("perfboard", "ina219", "red", "W05 / W07"), ("perfboard", "lm2596", "red", "W06 / W09"), ("perfboard", "fan", "black", "fan plug")]
    for a, b, col, lab in links:
        (ax, ay, _), (bx, by, _) = nodes[a], nodes[b]
        stroke_wire(c, lambda ax=ax, ay=ay, bx=bx, by=by: poly(c, [(ax, ay), (bx, by)]), col, 3)
        if lab:
            mx, my = (ax + bx) / 2, (ay + by) / 2
            label_box(c, mx, my, lab, 7.6, WHITE, INK, border=LINE)
    for k, (x, y, t) in nodes.items():
        box(c, x - 52, y - 34, 104, 68, WHITE, NAVY)
        c.saveState()
        c.translate(x, y + 6)
        c.scale(1.1, 1.1)
        ic[k](c, 0, 0)
        c.restoreState()
        c.setFillColor(INK)
        c.setFont("Bold", 8)
        c.drawCentredString(x, y - 28, t)
    box(c, X0, 40, XR - X0, 120, PALE_G, GREEN)
    c.setFillColor(GREEN)
    c.setFont("Black", 12)
    c.drawString(X0 + 12, 142, "FAN-ONLY TEST")
    numbered(c, X0 + 12, 120, XR - X0 - 24, [
        "Fan plug on J2: the small arrow on the plug = pin 1 = GND, on E19. Lab supply 12.0 V, 1.0 A limit, output ON.",
        "The fan runs at FULL speed (nothing controls it yet) and blows out of the back. Meter: J2 pin 3 to GND = 3.3 V or less.",
        "Output OFF. Unplug the fan again until the last breadboard step."], 9.8, col=GREEN, gap=5)


def job_lm(c):
    say(c, "Set the LM2596 to 5.00 V BEFORE it touches the breadboard.", "Too high a voltage here would damage the LCD and the HX711.")
    c.saveState()
    c.translate(X0 + 40, PH - 300)
    c.scale(2.0, 2.0)
    lm2596_set(c, 0, 50, 200)
    c.restoreState()
    numbered(c, X0 + 470, PH - 110, XR - X0 - 470, [
        "Lab supply 12.0 V, 1.0 A limit, output ON. Nothing on the LM2596 output.",
        "Meter (DC V) on OUT+ and OUT-.",
        "Turn the small brass screw on the blue box until the meter reads 5.00 V.",
        "Supply output OFF."], 11.5, gap=12)


# ------------------------------------------------------------------------------------------------ special pages
def pg_cover(d):
    c = newpage(d, "info", "", "", "Cover")
    c.setFillColor(NAVY)
    c.rect(0, PH - 36, PW, 36, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.setFont("Black", 17)
    c.drawString(X0, PH - 25, "ELECTRONICS, STEP BY STEP  (LEGO STYLE)")
    c.setFont("Body", 9.5)
    c.drawRightString(XR, PH - 23, "NEW version  |  design R3.2  |  as built 15 Nov 2026 (2 breadboards, lab supply)")
    say(c, "%d small steps on your 2 breadboards. Each page adds a few wires; earlier ones stay in the picture, faded." % NBB,
        "Green pages = test it before you go on. Orange pages = a job away from the breadboards.")
    draw_scene(c, show_all=True)
    y = 70
    for i, t in enumerate(["The ESP32 runs on the laptop USB only. Its VIN pin stays empty.",
                           "12 V never goes on the breadboards.",
                           "Supply output ON with the USB out = fan at FULL speed. The supply's OUTPUT button is the stop."]):
        c.setFillColor(RED)
        c.setFont("Black", 10)
        c.drawString(X0 + i * 270, y - 18, "!")
        para(c, t, X0 + 10 + i * 270, y - 18, 250, "Bold", 8.6, color=RED)


def pg_board_intro(d):
    c = newpage(d, "info", "", "Your two breadboards", "Your two breadboards")
    say(c, "Every page shows your 2 breadboards like this, from above, with the ESP32 across both.",
        "Small letters (a-j) = TOP board: its numbers start at its RIGHT.  CAPITAL letters (A-J) = BOTTOM board: "
        "its numbers start at its LEFT.")
    draw_boards(c)
    with Fade(c, True):
        draw_esp32(c)

    def hl(x0, y0, x1, y1, col):
        c.setFillColor(Color(col.red, col.green, col.blue, alpha=0.25))
        c.setStrokeColor(col)
        c.setLineWidth(1.6)
        c.roundRect(x0, y0, x1 - x0, y1 - y0, 3, fill=1, stroke=1)
    hl(B.XT(45) - 0.5 * P, B.Y("e") - 0.5 * P, B.XT(45) + 0.5 * P, B.Y("a") + 0.5 * P, WC["blue"])
    hl(B.XB(50) - 0.5 * P, B.Y("J") - 0.5 * P, B.XB(50) + 0.5 * P, B.Y("F") + 0.5 * P, WC["green"])
    hl(B.XT(61) - 0.5 * P, B.Y("T+") - 0.45 * P, B.XT(3) + 0.5 * P, B.Y("T+") + 0.45 * P, WC["red"])
    hl(B.XT(19) - 0.5 * P, B.Y("M+") - 0.45 * P, B.XT(3) + 0.5 * P, B.Y("M+") + 0.45 * P, WC["orange"])
    c.setFillColor(ORANGE)
    for h in ("f30", "C24"):
        c.circle(*B.H(h), 0.5 * P, fill=1, stroke=0)
    tx_r = B.right + 14
    notes = [((B.XT(45), B.Y("a") + 0.5 * P), (B.XT(45), B.yt + 38), "These 5 holes (a-e, one column) are joined inside.", WC["blue"], "c"),
             ((B.XT(16), B.Y("T+") + 0.45 * P), (B.XT(16), B.yt + 68), "Top strip: + = 3.3 V, - = GND. Joined all along.", WC["red"], "c"),
             ((B.XT(3) + 0.5 * P, B.Y("M+")), (tx_r, B.Y("M+") - 3), "Middle strip: + = 5 V, - = GND.", WC["orange"], "l"),
             ((B.XT(30), B.Y("f") + 0.5 * P), (B.XT(30), B.yt + 8), "f30 = top board, row f, column 30", ORANGE, "c"),
             ((B.XB(50) + 0.5 * P, B.Y("H")), (tx_r, B.Y("H") - 3), "F-J of one column: joined too,", WC["green"], "l"),
             ((B.XB(24), B.Y("C") - 0.5 * P), (B.XB(24), B.bottom - 22), "C24 = bottom board, row C, column 24", ORANGE, "c")]
    for (ax, ay), (tx, ty), t, col, anc in notes:
        c.setStrokeColor(col)
        c.setLineWidth(1.3)
        if anc == "c":
            c.line(ax, ay, tx, ty + (-4 if ty > ay else 11))
        else:
            c.line(ax, ay, tx - 3, ty + 3)
        c.setFillColor(col)
        c.circle(ax, ay, 2.0, fill=1, stroke=0)
        c.setFillColor(INK)
        c.setFont("Bold", 9.5)
        (c.drawCentredString if anc == "c" else c.drawString)(tx, ty, t)
    c.setFont("Body", 8.6)
    c.setFillColor(GREY)
    for x, y, t in ((tx_r, B.Y("M+") - 14, "Use only its RIGHT part (columns 3-19):"),
                    (tx_r, B.Y("M+") - 25, "its left half is a separate rail: leave it empty."),
                    (tx_r, B.Y("H") - 14, "but not to A-E (the middle channel splits them)."),
                    (tx_r, B.Y("B+") - 3, "The bottom board's strip is not used."),
                    (tx_r, B.Y("B+") - 14, "Its 2 short joining wires may stay in.")):
        c.drawString(x, y, t)
    para(c, "Wire words: 'jumper' = flexible wire with plug ends (male = pin, female = socket). 'Short stiff wire' = the "
            "solid U-kit pieces that lie flat on the board. Nothing goes under the ESP32.", X0, 50, XR - X0, "Body", 9.5, color=GREY)


def pg_map(d):
    c = newpage(d, "info", "", "Where the parts sit on the tunnel", "Where the parts sit")
    say(c, "The breadboards sit on the base beside the test section. The sensors sit on the tunnel; long jumpers reach them.")
    labels = [("R05 ESP32 DevKit V1 30-pin", "2 breadboards + ESP32", (-40, -100), "part"),
              ("R15 MPU6050 GY-521", "MPU6050", (40, -80), "part"),
              ("pod_u5", "BMP280 #1 in its pod", (0, 70), "focus"),
              ("pod_box", "BMP280 #2 in pod #2", (95, 120), "focus"),
              ("hx_out", "HX711 (outside the box)", (150, 50), "focus"),
              ("R08 Speed knob", "knob", (70, -45), "part"),
              ("R17 NTC probe", "temperature probe", (-30, 75), "part"),
              ("R24 Perfboard 70 x 50", "12 V perfboard", (-40, -45), "part"),
              ("R12 LM2596 buck module", "LM2596", (-10, -60), "part"),
              ("R13 INA219 module", "INA219", (70, -45), "part"),
              ("R07 LCD 1602 + I2C backpack", "LCD", (-60, 40), "part"),
              ("fan_hub", "fan", (-20, 90), "part")]
    pic(c, "n_map", X0, 30, XR - X0, PH - 110, labels=labels)


def pg_done(d):
    c = newpage(d, "end", "", "Finished", "Finished")
    say(c, "These are the finished boards. Compare yours with them, hole by hole.",
        "Power on: supply output OFF -> USB in -> knob to zero -> output ON.   Power off: output OFF, then USB out.")
    draw_scene(c, show_all=True)
    para(c, "Not fitted now (leave their holes empty): heated probe (HOLD), servo (optional), extra 4.7 kOhm resistors (never). "
            "Next: the 3 Test and Calibration Manual. Every wire end: 04_Electronics / NEW_wire_list.csv (same wire numbers, "
            "new holes).",
         X0, 52, XR - X0, "Body", 9.2, color=INK)


def pg_ticklist(d, where):
    c = newpage(d, "end", "", "Tick list: all %d wires" % len(where), "Tick list")
    say(c, "Tick each wire when it is in. 'page' tells you where it is drawn.")
    rows = sorted(where.items(), key=lambda kv: int(kv[0][1:]))
    ncol = 2
    per = (len(rows) + 1) // 2
    cw = (XR - X0 - 14) / 2
    rh = 9.2
    for k in range(ncol):
        x = X0 + k * (cw + 14)
        y = PH - 78
        for i, (wid, pg) in enumerate(rows[k * per:(k + 1) * per]):
            w = WIRE[wid]
            (f, fd), (t, td) = em.ends(w)
            if i % 2 == 0:
                c.setFillColor(Color(0.96, 0.96, 0.97))
                c.rect(x, y - rh, cw, rh, fill=1, stroke=0)
            c.setStrokeColor(GREY)
            c.setLineWidth(0.5)
            c.rect(x + 3, y - rh + 2, 6, 6, fill=0, stroke=1)
            c.setFillColor(WC[wcol(wid)])
            c.rect(x + 13, y - rh + 2, 3, 6, fill=1, stroke=0)
            c.setFillColor(INK)
            c.setFont("Bold", 6.9)
            c.drawString(x + 19, y - rh + 2.5, wid)
            ha_, hb_ = nd.hole2(f, fd), nd.hole2(t, td)
            fa = tick_word(ha_) if ha_ else (fd + " " + f.split(".")[-1] if "." in f else f)
            ta = tick_word(hb_) if hb_ else (td + " " + t.split(".")[-1] if "." in t else t)
            txt = "%s  ->  %s" % (fa, ta)
            txt = txt.replace("PB ", "perfboard ")
            c.setFont("Body", 6.8)
            while c.stringWidth(txt, "Body", 6.8) > cw - 80 and len(txt) > 12:
                txt = txt[:-4] + "..."
            c.drawString(x + 42, y - rh + 2.5, txt)
            c.setFont("Bold", 6.8)
            opt = w["status"] == "OPTIONAL" and pg not in ("HOLD", "OPTIONAL")
            c.setFillColor(AMBER if pg in ("HOLD", "OPTIONAL") else (OPTB if opt else NAVY))
            c.drawRightString(x + cw - 3, y - rh + 2.5, pg if pg in ("HOLD", "OPTIONAL") else
                              ("page %s, optional" % pg if opt else "page %s" % pg))
            y -= rh


# ------------------------------------------------------------------------------------------------ the sequence
try:                                       # lab-supply versions of the 3 off-board 12 V pages (fork B, 15 Nov)
    from elec_new_offboard import job_perf, job_12v, job_lm  # noqa: F811
except Exception as _e:                    # not there / not finished yet: the local versions above are used
    print("NOTE: elec_new_offboard not used (%s) - local 12 V pages" % _e)

S("The rail joining wires", "4 short wires join the 2 halves of each outer rail across the middle gap: column 31 to column 33.",
  ["W19", "W20", "W21", "W22"], "You may have them in already: just check. Top board: its top strip = 3.3 V (+) and GND (-). "
  "Bottom board: that strip is not used - its 2 wires may stay.")
S("The ESP32 (already in)", "Check the ESP32: top row in row h, columns 37 to 23; bottom row in row A (bottom board), columns 24 to 38.",
  ["U1"], "USB end on the left. Nothing goes under it any more.")
S("Ground wires", "2 short stiff wires: ESP32 GND (f36) to the top GND rail, then the top GND rail to the middle GND rail (column 10).",
  ["W18", "W23"], "The middle strip (under the ESP32) is the 5 V rail: use only its right part, columns 3-19.")
S("3.3 V up + USB", "1 jumper takes 3.3 V from the ESP32 (bottom board C24) up to the 3V3 rail. Then the USB cable to the laptop.",
  ["W17", "W14"], "The laptop USB is the ESP32's only power. Nothing ever goes into VIN (top board h37).")
J("Put the program on the ESP32", job_flash)
T("The ESP32 talks to the laptop", ["Press EN on the ESP32 (it restarts).", "Nothing is connected yet, so every sensor says MISSING: correct.",
                                    "Type i2cscan and press Enter."],
  ["# ENR206 wind tunnel firmware - classic ESP32 DevKit V1", "# BMP280 : MISSING - p, T, rho = NA", "# MPU6050: missing (optional)",
   "> i2cscan", "# i2c scan:  (0 devices)"], "text appears after every restart.")
S("I2C wires", "2 jumpers from the ESP32's bottom row up to the top board: SDA (C34) to column 18, SCL (C37) to column 11.",
  ["W30", "W31"], "Holes a-e of column 18 are now SDA, of column 11 SCL. The sensors plug in there.")
S("MPU6050 vibration sensor (optional)", "Put the MPU6050 above the boards and plug in its 4 wires (optional sensor).", ["U6", "W42", "W43", "W44", "W45"],
  "Jumpers: female end on the sensor pin, male end in the breadboard. It moves to the fan saddle later.")
T("MPU6050 found", ["Press EN on the ESP32.", "Type i2cscan and press Enter."],
  ["# MPU6050: ok (0x68)", "> i2cscan", "# i2c scan: 0x68  (1 device)"], "0x68 appears.")
J("Prepare both BMP280 sensors", job_bmp)
S("BMP280 #1", "The 4 wires of BMP280 #1.", ["U5", "W32", "W33", "W34", "W35"],
  "Its 4 thin wires come out of its pod: plug a jumper onto each one (header pin soldered on the end).")
T("BMP280 #1 found", ["Press EN, then type i2cscan.", "Breathe warm air on the sensor: the 8th number (temperature) goes up."],
  ["# BMP280 : ok (0x76)", "> i2cscan", "# i2c scan: 0x68 0x76  (2 devices)"], "0x76 appears; the pressure reads about 100 000 Pa.")
S("BMP280 #2", "First 2 tiny links (a18 -> a17, a11 -> a12), then the 4 wires of BMP280 #2.",
  ["W47", "W48", "U10", "W89", "W90", "W91", "W92"], "The links extend SDA and SCL to columns 17 and 12 (the level converter goes there later).")
T("BMP280 #2 + the pair test", ["Press EN, i2cscan: 3 devices.", "Both pods side by side on the desk, out of any draught.",
                                "Start the logger, wait 10 s, record 5 minutes (3 Test Manual, T6.1)."],
  ["# BMP280b: ok (0x77, balance box) - airspeed from the pressure pair", "> i2cscan", "# i2c scan: 0x68 0x76 0x77  (3 devices)"],
  "dp_Pa stays within about 0.5 Pa. Only then glue the pods on.")
J("Mount BMP280 #2 and the HX711 on the box", job_box)
J("Mount BMP280 #1 on the settling chamber", job_pod)
S("Speed knob", "Capacitor C3, the 3 knob wires, then 1 jumper from the ESP32 (f26).", ["C3", "RV1", "W68", "W69", "W70", "W67"],
  "Knob wires: cut one end off a jumper and solder it to the knob lug.")
S("Temperature probe", "R6 and C4, the 2 probe wires, then 1 jumper from the ESP32 (f27).", ["R6", "C4", "RT1", "W72", "W73", "W71"],
  "The probe goes down through the lid collar P06; seal the gap with Blu-Tack.")
T("Knob and temperature", ["Turn the knob fully left (zero), then slowly right.",
                           "Watch the 2nd number of each line (duty %) and the 9th (air temperature)."],
  ["# knob at zero: fan control enabled", "1234,0.0,...     <- knob at zero", "5678,47.0,...    <- knob half way"],
  "the duty follows the knob 0 to 100; the temperature matches the room.")
J("Solder the 12 V perfboard", job_perf)
J("Wire the 12 V parts + fan test", job_12v)
J("Set the LM2596 to 5.00 V", job_lm)
S("5 V to the middle rail", "LM2596 OUT+ to the 5V rail, OUT- to the middle GND rail (column 3, middle strip).", ["PB", "U2", "W15", "W16"],
  "Only after it reads 5.00 V. Solder a header pin on each output pad and plug the jumper onto it.")
S("INA219 power meter", "4 wires from the INA219 to the top board.", ["U7", "W38", "W39", "W40", "W41"],
  "Its screw terminal (VIN+ / VIN-) is already wired to the perfboard.")
T("INA219 + 12 V", ["Supply output OFF, press EN, type i2cscan.", "Supply output ON. Watch the 11th number (fan voltage)."],
  ["# INA219 : ok (0x40)", "> i2cscan", "# i2c scan: 0x40 0x68 0x76 0x77  (4 devices)"], "0x40 appears; about 12 V with the output ON.")
S("Level converter", "Press the level converter in at columns 17-12 (HV pins in row g), then 4 short wires.",
  ["U3", "W49", "W50", "W51", "W52"],
  "Read its labels: LV and HV in column 15, GND in column 14. If yours has GND and LV/HV the other way round, swap the "
  "wires a15/a14 and j15/j14. Wired wrong, it shorts 3.3 V to 5 V.",
  note=("MEASURE ITS 2 PIN ROWS", ["10 mm apart: LV pins in row e (drawn).", "12.7 mm apart: LV pins in row d.",
                                   "HV pins always in row g.", "Every wire hole stays the same."]))
S("LCD", "4 wires from the LCD: power to the middle strip, SDA and SCL to the level converter (i17, i12).",
  ["DS1", "W53", "W54", "W55", "W56"])
T("LCD on", ["Everything OFF. Meter on beep: 3V3 rail to 5V rail = NO beep. Meter on 20 kOhm: 3V3 rail to column 18, "
             "then 3V3 rail to column 11.",
             "Supply output OFF, USB in, then output ON.", "Blank screen? Turn the small blue screw on the back of the LCD."],
  ["# LCD    : found at 0x27"], "no beep; the meter reads 2.2 to 4.0 kOhm both times; the LCD shows text.")
S("HX711 data lines", "2 jumpers from the ESP32 (f29, f31) to the level converter (c16, c13).", ["W57", "W58"])
S("HX711", "4 wires from the HX711: power to the middle strip, DT and SCK to the level converter (h16, h13).",
  ["U4", "W59", "W60", "W61", "W62"], "Its load-cell wires were soldered on when you mounted it on the box.")
T("HX711 reads the load cell", ["Supply output OFF, USB in, output ON. Wait 3 s.",
                                "Press the model down very gently, then let go. Watch the 5th number (hx_raw)."],
  ["# HX711: valid data - auto-tare will run when the fan has been stopped 2 s"],
  "hx_raw jumps when you press and comes back when you let go.")
S("Fan driver parts", "Q1, R1, R2, R3, and 1 short wire from Q1 to the GND rail (right end of the top board).",
  ["R1", "Q1", "R2", "R3", "W25"],
  "Q1: flat side toward row d. Meter diode test first: the middle leg is B (0.6-0.7 V to both outer legs).")
S("Fan control jumpers", "2 jumpers from the ESP32: f30 (fan speed) to c9 and f32 (fan rpm) to b2.", ["W24", "W29"])
S("Leads from the perfboard", "3 leads from the perfboard: PWM, TACH and GND.", ["W26", "W27", "W28"],
  "Then push the fan plug back onto J2: the small arrow on the plug = pin 1 = GND.")
T("The fan follows the knob", ["Supply output OFF, USB in, knob to zero, output ON.", "Turn the knob up slowly."],
  ["# knob at zero: fan control enabled"], "the fan speeds up with the knob; fan current at most 330 mA.")

JOB_WIRES = {"Prepare both BMP280 sensors": ["W36", "W37", "W93", "W94"],
             "Mount BMP280 #2 and the HX711 on the box": ["W63", "W64", "W65", "W66"],
             "Solder the 12 V perfboard": ["W03"],
             "Wire the 12 V parts + fan test": ["W01", "W05", "W06", "W07", "W08", "W09", "W10", "W11", "W12", "W13"]}
NOT_NOW = {"HOLD": ["W74", "W75", "W76", "W77"], "OPTIONAL": ["W84", "W85", "W86", "W87", "W88"]}
NBB = sum(1 for _st in STEP_LIST if _st["kind"] == "bb")
for _i, _st in enumerate(STEP_LIST):
    _st["idx"] = _i
    if _st["kind"] == "bb":
        for _it in _st["new"]:
            assert _it not in ORDER, _it
            ORDER[_it] = _i


# =================================================================================================== build
def check_data(where):
    used = {w["wire"] for w in em.USED}
    miss = sorted(used - set(where))
    extra = sorted(set(where) - used)
    assert not miss and not extra, (miss, extra)
    for wid, (mid, pin) in LEADS.items():          # every drawn module pin is that wire's real end
        h, (pt, det) = bb_end(wid)
        got = pt[3:] if pt.startswith("PB ") else pt.split(".", 1)[1]
        want = {"1": "1", "2": "2", "3": "3", "PWM": "G24", "TACH": "H24", "GND": "R24"}.get(pin, pin) if mid in ("RT1", "PB") else pin
        if mid == "RV1":
            want = {"1": "CCW", "2": "Wiper", "3": "CW"}[pin]
        assert got.lower().startswith(want.lower()), (wid, mid, pin, pt)
    print("wires: %d in use, every one placed on a page; %d module leads match wire_list.csv" % (len(used), len(LEADS)))


def build():
    d = Doc(OUT, "ENR206 R3.2 - Electronics Manual (NEW, LEGO style)", "Electronics manual NEW (LEGO style)")
    where = {}
    pg_cover(d)
    pg_board_intro(d)
    pg_map(d)
    num = 0
    for st in STEP_LIST:
        if st["kind"] == "bb":
            num += 1
            page_bb(d, st, num)
            for it in st["new"]:
                if it.startswith("W"):
                    where[it] = d.n
        elif st["kind"] == "test":
            page_test(d, st)
        else:
            c = newpage(d, "job", "", st["title"], st["title"])
            st["fn"](c)
            for wid in JOB_WIRES.get(st["title"], []):
                where[wid] = d.n
    pg_done(d)
    for k, ws in NOT_NOW.items():
        for wid in ws:
            where[wid] = k
    check_data(where)
    pg_ticklist(d, where)
    d.save()


def check_png(dpi=80):
    import fitz
    CHECK.mkdir(parents=True, exist_ok=True)
    for f in CHECK.glob("page_*.png"):
        f.unlink()
    doc = fitz.open(str(OUT))
    for i, pg in enumerate(doc, 1):
        pg.get_pixmap(dpi=dpi).save(str(CHECK / ("page_%02d.png" % i)))
    print("rendered %d pages to %s" % (len(doc), CHECK))


if __name__ == "__main__":
    build()
    if "--check" in sys.argv:
        check_png()
