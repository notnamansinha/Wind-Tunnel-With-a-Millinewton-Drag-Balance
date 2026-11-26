"""Every picture of the LEGO-style assembly manual, rendered from design/tunnel_spec.json (R3.2).

    python step_images.py                 -> render all into build/manual_img/
    python step_images.py a02 a05         -> only those
New parts are drawn in full colour, parts already built are faded, printed parts are orange, acrylic is clear blue.
Every dimension label carries its unit (mm).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

import scene as sc
from annot import Ann, inset, NAVY, RED, GREEN, ORANGE, BLUE
from raster import Obj, render, finish
from scene import Scene, screw, nut, washer, insert, box_obj, cyl_obj, rod_obj

OUT = sc.ROOT / "build" / "manual_img"
OUT.mkdir(parents=True, exist_ok=True)
S = Scene()
SP = sc.SPEC["summary"]
ST = SP["stations"]
XM = ST["model"]
ZC = 120.0
T = 3.0

V_MAIN = (-0.62, -1.0, 0.62)
V_HIGH = (-0.5, -1.0, 1.05)
V_PY = (-0.55, 1.0, 0.6)
V_BELOW = (-0.45, -1.0, -0.8)
SIZE = (1500, 900)
TAPE = (0.27, 0.52, 0.88)

# ------------------------------------------------------------------------------------------- instance groups
BASE = ["M01 Base segment A", "M02 Base segment B", "M03 Base segment C"]
SPLICE = ["M04 Splice X200", "M04 Splice X520"]
FEET = S.by_part("R22")
SAD1 = ["M19 Saddle S1", "M21 Saddle S4", "M22 Saddle S5"]
SAD23 = ["M20 Saddle S2", "M20 Saddle S3"]
SET_BOX = ["M07 Settling top", "M07 Settling bottom", "M08 Settling side +Y", "M08 Settling side -Y"]
SET_FL = ["M05 settling inlet", "M05 settling outlet"]
STOPS = S.by_part("M09")
SETTLING = SET_BOX + SET_FL + STOPS
CON = ["M10 top", "M10 bottom", "M11 side +Y", "M11 side -Y", "M05 contraction inlet", "M12 contraction outlet"]
TS = ["M13 Test floor", "M14 Test side +Y (window)", "M14 Test side -Y", "M12 test inlet", "M12 test outlet"]
LID = ["M15 Test lid"]
DIF = ["M16 top", "M16 bottom", "M17 side +Y", "M17 side -Y", "M12 diffuser inlet", "M18 diffuser exit"]
FAN = ["M25 Fan plate", "R01 Fan P12 Pro"]
INLET = ["M06 Inlet retainer"]
SCREENS = ["R20 Inlet screen", "R20 Turbulence screen"]
STRAWS = ["R19 Straw pack"]
BOX = ["M28 Balance box side +Y", "M28 Balance box side -Y (moved)", "M30 Box end plate S2 side", "M30 Box end plate S3 side", "M29 Balance box cover"]
BAL = ["P03 Cell pedestal (fixed end)", "P13 Overload-stop frame", "R03 Load cell", "P08 Sting clamp"]
LIDBLK = S.by_part("P07")
DUCT = INLET + SETTLING + CON + TS + DIF + ["M25 Fan plate"]
STRUCT = BASE + SPLICE + FEET + SAD1 + DUCT + LID + ["R01 Fan P12 Pro"] + STRAWS + SCREENS
PRINTS = [n for n in S.order if S.inst[n]["part"].startswith("P")]
ELEC = [n for n in S.order if S.inst[n]["part"] in ("R06", "R05", "R16", "R04", "R13", "R12", "R24", "R11", "R10", "R14", "R15", "R07", "R08", "R09")
        or S.inst[n]["part"].startswith("B_")]
EVERYTHING = STRUCT + SAD23 + BOX + BAL + ["M24 Sting"] + [p for p in PRINTS if p not in BAL] + ["R17 NTC probe"]


def O(names, **kw):
    return S.objs(names, **kw)


def G(names, **kw):
    kw.setdefault("ghost", True)
    kw.setdefault("fit", False)
    return S.objs(names, **kw)


def X(names, **kw):
    """x-ray ghost: clear, so parts inside show."""
    out = S.objs(names, ghost=True, fit=False, **kw)
    for o in out:
        if o.alpha >= 0.999:
            o.alpha = 0.22
    return out


def mv(objs, d):
    return [o.moved(d) for o in objs]


def R(objs, view=V_MAIN, size=SIZE, **kw):
    im, cam = render(objs, view=view, size=size, **kw)
    return im, cam, Ann(im, cam)


def trim(im, pad=16):
    a = np.asarray(im)[..., 3]
    ys, xs = np.nonzero(a > 6)
    if not len(xs):
        return im
    x0, x1, y0, y1 = max(0, xs.min() - pad), min(im.width, xs.max() + pad + 1), max(0, ys.min() - pad), min(im.height, ys.max() + pad + 1)
    return im.crop((x0, y0, x1, y1))


def save(name, im):
    fin = finish(im) if im.size[0] > 2000 or name.endswith("_ss") else im
    fin = trim(fin)
    fin.save(OUT / (name + ".png"))
    return fin


def centre(names):
    lo, hi = S.bbox(names)
    return (lo + hi) / 2


def pt(name, local):
    return S.local_to_world(name, local)[0]


# ------------------------------------------------------------------------------------------- hardware helpers
def joint_hw(up, down, explode=0.0, heads_up=True, only=None, ghost=False, d=3.0, L=12.0):
    """screws + washers + nuts through the M3 holes of flange `up` (upstream) and `down` (downstream), axis +X.
    explode > 0 pulls screws upstream and nuts downstream by that many mm. returns (objs, dashed pairs)."""
    objs, lines = [], []
    holes = S.holes_world(up, 3.4)
    p_down = S.holes_world(down, 3.4)
    xs_back = max(b[0] for a, b in p_down)
    for k, (a, b) in enumerate(holes):
        if only is not None and k not in only:
            continue
        ax = np.array([1.0, 0, 0])
        head_at = a.copy()
        tail_at = np.array([xs_back, a[1], a[2]])
        hu = heads_up if not callable(heads_up) else heads_up(a)
        if hu:
            w1 = head_at - ax * 0.6
            sc_at = w1 - ax * explode
            objs += [screw(sc_at, ax, d, L, ghost=ghost, fit=False), washer(w1 - ax * explode * 0.6, ax, d, ghost=ghost, fit=False),
                     washer(tail_at + ax * explode * 0.6, ax, d, ghost=ghost, fit=False), nut(tail_at + ax * (0.6 + explode), ax, d, ghost=ghost, fit=False)]
            lines.append((sc_at - ax * 6, tail_at + ax * (explode + 6)))
        else:
            w1 = tail_at + ax * 0.6
            sc_at = w1 + ax * explode
            objs += [screw(sc_at, -ax, d, L, ghost=ghost, fit=False), washer(w1 - ax * 0.6 + ax * explode * 0.6, ax, d, ghost=ghost, fit=False),
                     washer(head_at - ax * (0.6 + explode * 0.6), ax, d, ghost=ghost, fit=False), nut(head_at - ax * (0.6 + 2.4 + explode), ax, d, ghost=ghost, fit=False)]
            lines.append((sc_at + ax * 6, head_at - ax * (explode + 6)))
    return objs, lines


def tape_band(x0, x1, half, z0=ZC, y0=0.0, color=TAPE, ghost=False, w_out=0.5):
    """masking / electrical tape wrapped round a square flange pair (outside seam)."""
    h = half + w_out
    L = x1 - x0
    bits = [box_obj((x0, y0 - h, z0 + half), (L, 2 * h, w_out), color, ghost=ghost, fit=False),
            box_obj((x0, y0 - h, z0 - half - w_out), (L, 2 * h, w_out), color, ghost=ghost, fit=False),
            box_obj((x0, y0 + half, z0 - half), (L, w_out, 2 * half), color, ghost=ghost, fit=False),
            box_obj((x0, y0 - half - w_out, z0 - half), (L, w_out, 2 * half), color, ghost=ghost, fit=False)]
    return bits


def label_box(a, name, text, off, kind="part", size=15, at=None):
    p = centre([name]) if at is None else at
    return a.label(p, text, off, kind, size)


# =========================================================================================== PART A - laser parts
def a02():
    """base: 3 segments + 2 splice plates on top, 8 x M3 x 10."""
    ex = {"M01 Base segment A": (-40, 0, 0), "M02 Base segment B": (0, 0, 0), "M03 Base segment C": (40, 0, 0)}
    objs = [S.obj(n).moved(ex[n]) for n in BASE]
    up = 70.0
    sp = [S.obj(n).moved((-20 if "200" in n else 20, 0, up)) for n in SPLICE]
    hw, lines = [], []
    for n, dx in zip(SPLICE, (-20, 20)):
        for a, b in S.holes_world(n, 3.4):
            top = b + np.array([dx, 0, up])
            hw.append(screw(top + [0, 0, 55], (0, 0, -1), 3.0, 10.0, head="pan", fit=False))
            bot = np.array([a[0] + dx, a[1], 0.0])
            hw.append(nut(bot - [0, 0, 41], (0, 0, -1), fit=False))           # no washers on the splices
            lines.append((top + [0, 0, 55], bot - [0, 0, 44]))
    im, cam, a = R(objs + sp + hw, view=V_HIGH)
    for p, q in lines:
        a.dashed(p, q, width=1.5, dash=7, gap=6)
    for n, dx in zip(SPLICE, (-20, 20)):
        c = centre([n]) + np.array([dx, 0, up])
        a.arrow(c + [0, 0, 35], c + [0, 0, 8], width=10)
    a.label(centre(["M01 Base segment A"]) + [-40, -40, 3], "M01  220 x 240 mm", (-40, 95))
    a.label(centre(["M02 Base segment B"]) + [0, -60, 3], "M02  320 x 240 mm", (60, -150))
    a.label(centre(["M03 Base segment C"]) + [40, -40, 3], "M03  150 x 240 mm", (30, 95))
    a.label(centre(["M04 Splice X200"]) + [-20, 70, up + 3], "M04  splice plate (x2)\nON TOP of each joint", (-70, -95))
    a.label(centre(["M04 Splice X520"]) + [20, 70, up + 3], "M04", (70, -70))
    a.tag((1300, 80), "8x  M3 x 10 mm screw + nut", "buy", 16)
    a.dim((-60, -110, 3), (710, -110, 3), "690 mm when joined", off3=(0, -45, 0), size=14)
    a.dim((-60, -110, 3), (-60, 130, 3), "240 mm", off3=(-40, 0, 0), size=14)
    a.flow((420, 95, 3), (1, 0, 0), 160, "FLOW (engraved)")
    return save("a02", finish(im))


def flip_x(objs):
    """base turned over: 180° about the X axis, (x, y, z) -> (x, -y, -z) (a rotation, so the faces keep their winding)."""
    return [o.copy(V=o.V * np.array([1.0, -1.0, -1.0])) for o in objs]


def a03():
    """rubber feet: the base is TURNED OVER (180° about X) and seen from above, the feet go down onto the underside."""
    lift = 48.0
    base = flip_x(O(BASE + SPLICE))
    feet = [o.moved((0, 0, lift)) for o in flip_x(O(FEET))]
    nuts = []
    for n in SPLICE:                                     # the 8 splice nuts (step A2) sit on the underside, now facing up
        for p, q in S.holes_world(n, 3.4):
            nuts.append(nut((p[0], -p[1], 0.0), (0, 0, 1), ghost=True, fit=False))
            nuts.append(rod_obj((p[0], -p[1], 0.0), (p[0], -p[1], 4.0), 3.0, ghost=True, fit=False))
    im, cam, a = R(base + feet + nuts, view=V_MAIN)
    a.dim((-20, -130, 0), (-20, 110, 0), "240 mm", off3=(-45, 0, 0))
    a.dim((579.9, -100, 0), (579.9, 100, 0), "foot rows 200 mm apart", off3=(120, 0, 0))
    for n in FEET:
        c = centre([n])
        spot = np.array([c[0], -c[1], 0.0])
        a.arrow(spot + [0, 0, lift - 4], spot + [0, 0, 2], width=8, head=18)
    f0 = centre([FEET[1]])
    a.label(np.array([f0[0], -f0[1], lift + 6]), "12x rubber foot Ø15 x 6 mm", (-40, -70), "buy")
    a.label(np.array([212.5, -70.0, 2.4]), "8 splice nuts (step A2):\nkeep the feet clear", (30, 120), "note", 13)
    a.tag((750, 40), "Base turned over - underside up", "note", 17)
    return save("a03", finish(im))


def a04():
    """saddles S1 (M19), S4 (M21), S5 (M22) into the base slots."""
    objs = G(BASE + SPLICE + FEET, fit=True)
    up = 110
    sad = [S.obj(n).moved((0, 0, up)) for n in SAD1]
    im, cam, a = R(objs + sad, view=V_MAIN)
    for n in SAD1:
        c = centre([n])
        a.arrow(c + [0, 0, up - 50], c + [0, 0, 12], width=11)
    a.label(centre(["M19 Saddle S1"]) + [0, -60, up + 20], "M19 = saddle S1\n(settling chamber)", (-60, -90))
    a.label(centre(["M21 Saddle S4"]) + [0, -45, up + 15], "M21 = saddle S4\n(diffuser)", (-40, -110))
    a.label(centre(["M22 Saddle S5"]) + [0, -55, up + 5], "M22 = saddle S5\n(fan)", (40, -80))
    for x in (SP["saddles"]["S23"]["x"]):
        a.label((x, 0, 3), "slot for M20 - LATER\n(step C7)", (-30 if x < 300 else 40, 110), "warn", 13)
    a.tag((1250, 860), "12 x 3 mm tabs  ->  12.2 x 3.2 mm slots", "note", 15)
    return save("a04", finish(im))


def push(a, items, k0=0.85, k1=0.2, **kw):
    """short arrows in the gap: from centre + d*k0 toward centre + d*k1 for each (instance name, explode vector)."""
    for n, d in items:
        c = centre([n])
        d = np.asarray(d, float)
        a.arrow(c + d * k0, c + d * k1, **kw)


def a05():
    """settling chamber box: 4 walls glued on the outlet flange."""
    e = 40
    ex = {"M07 Settling top": (0, 0, e), "M07 Settling bottom": (0, 0, -e), "M08 Settling side +Y": (0, e, 0), "M08 Settling side -Y": (0, -e, 0),
          "M05 settling outlet": (40, 0, 0)}
    objs = [S.obj(n).moved(d) for n, d in ex.items()]
    im, cam, a = R(objs, view=V_MAIN)
    push(a, ex.items(), width=10, head=24)
    a.label(centre(["M07 Settling top"]) + [0, -40, e + 3], "M07  top  70 x 146 mm\n(covers the wall edges)", (295, -70))
    a.label(centre(["M07 Settling bottom"]) + [0, -40, -e], "M07  bottom", (-170, 40))
    a.label(centre(["M08 Settling side -Y"]) + [-20, -e - 3, 40], "M08  side wall  70 x 140 mm\n(both have the Ø2 mm tap)", (-250, -60))
    a.label(centre(["M08 Settling side +Y"]) + [-20, e, 55], "M08  +Y wall\n(sensor pod goes here later)", (-200, -110))
    a.label(centre(["M05 settling outlet"]) + [40, -60, 70], "M05  flange 176 x 176 mm\n= outlet end (joint J1)", (80, -60))
    tap = np.array([57.0, -73 - e - 3, 120.0])
    a.ring(tap, 16, RED, 3)
    a.label(tap, "Ø2 mm tap: 16 mm from the J1 end.\nKeep it sharp - do NOT sand it", (140, 70), "warn", 13)
    a.flow((52, -73 - e - 3, 70), (1, 0, 0), 120, "FLOW arrow (engraved)")
    a.dim((3, -73 - e - 3, 50), (73, -73 - e - 3, 50), "70 mm", off3=(0, 0, -30))
    return save("a05", finish(im))


def a06():
    """inlet flange + 4 corner stops (x-ray view of the box)."""
    box = X(SET_BOX) + G(["M05 settling outlet"])
    fl = [S.obj("M05 settling inlet").moved((-70, 0, 0))]
    stops = O(STOPS)
    im, cam, a = R(box + fl + stops, view=(-0.75, -1.0, 0.55), fit_pts=np.array([[-80, -90, 30], [80, 90, 210], [-80, 90, 210], [80, -90, 30]]))
    a.arrow((-70 - 40, 0, 205), (-70 - 5, 0, 205), width=10)
    a.dim((0, -73, 50), (38, -73, 50), "38 mm", off3=(0, -30, 0), text_off=(0, 18))
    hidden = "M09 Corner stop +B"                                # behind the exploded flange: dashed outline, no ring
    for n in STOPS:
        if n != hidden:
            a.ring(centre([n]), 14, RED, 3)
    tri = S.local_to_world(hidden, [[0, 0, 3], [12, 0, 3], [0, 12, 3]])
    for k in range(3):
        a.dashed(tri[k], tri[(k + 1) % 3], color=RED, width=2, dash=5, gap=4)
    a.label((-70, -80, 200), "M05  inlet flange", (-40, -60))
    a.label(centre(["M09 Corner stop -B"]), "M09  corner stop x4\n(12 x 12 mm triangles,\nin the 4 inside corners)", (130, 160))
    a.label((-70, 79, 110), "inlet face (X = 0)\n= front of M05", (-130, 0), "note", 13)
    return save("a06", finish(im))


def a07():
    """contraction 140 -> 70 mm."""
    e = 55
    p = [S.obj("M10 top").moved((0, 0, e)), S.obj("M10 bottom").moved((0, 0, -e)), S.obj("M11 side +Y").moved((0, e, 0)),
         S.obj("M11 side -Y").moved((0, -e, 0)), S.obj("M05 contraction inlet").moved((-55, 0, 0)), S.obj("M12 contraction outlet").moved((55, 0, 0))]
    im, cam, a = R(p, view=V_MAIN)
    a.label(centre(["M10 top"]) + [0, 0, e + 2], "M10  top / bottom (x2)\n168.3 mm slant, 146 -> 76 mm", (-60, -110))
    a.label(centre(["M11 side -Y"]) + [0, -e, 0], "M11  side (x2)\n140 -> 70 mm", (-120, 80))
    a.label(centre(["M05 contraction inlet"]) + [-55, 0, 85], "M05  wide end", (-80, -60))
    a.label(centre(["M12 contraction outlet"]) + [55, 0, 50], "M12  narrow end\n106 x 106 mm", (60, -80))
    a.arrow((79 - 55 - 30, 0, 215), (79 - 10, 0, 215), width=9)
    a.arrow((243.66 + 55 + 40, 0, 172), (243.66 + 10, 0, 172), width=9)
    a.dim((79, -70 - e - 3, 50), (243.66, -35 - e - 3, 85), "164.7 mm long (along the flow)", off3=(0, -15, -35))
    note, at = "sand ONLY the narrow ends\nto the 12° wall angle", np.array([932.0, 285.0])     # one note box (canvas px), two leaders
    for p3 in (pt("M11 side -Y", (168.34, 0, 3)) + [0, -e, 0], pt("M10 top", (168.34, 0, 3)) + [0, 0, e]):
        a.label(p3, note, tuple(at - np.array(a.P(p3)) / a.s), "note", 13)
    return save("a07", finish(im))


def a08():
    """test section: clear acrylic floor + walls on two M12 flanges; lid put aside."""
    e = 50
    p = [S.obj("M13 Test floor").moved((0, 0, -e)), S.obj("M14 Test side +Y (window)").moved((0, e, 0)), S.obj("M14 Test side -Y").moved((0, -e, 0)),
         S.obj("M12 test inlet").moved((-55, 0, 0)), S.obj("M12 test outlet").moved((55, 0, 0)), S.obj("M15 Test lid").moved((0, 0, 85))]
    for o in p:
        if o.alpha < 1:
            o.alpha = 0.40
    zf = 82 - e                                                    # floor underside after the explode
    fp = np.vstack([o.V for o in p] + [np.array([[249.66, -38, zf - 50], [389.66, -38, zf - 50]])])     # room for the 140 mm dim
    im, cam, a = R(p, view=V_MAIN, margin=0.05, fit_pts=fp)
    a.dim((389.66, 85, 85), (389.66, 85, 155), "70 mm", off3=(22, 0, 0))                     # on the end edge of the +Y wall
    a.dim((249.66, -38, zf), (389.66, -38, zf), "140 mm", off3=(0, 0, -40))                 # from the floor's two end edges
    a.label(centre(["M13 Test floor"]) + [-50, -20, -e], "M13  floor 140 x 76 mm\nCLEAR ACRYLIC", (-150, 60), "acr")
    a.ring((XM, 0, 85 - e), 18, RED, 3)
    a.label((XM, 0, 85 - e), "Ø8 mm sting hole\n(middle of the floor)", (110, 85), "warn", 13)
    a.label(centre(["M14 Test side -Y"]) + [-30, -e, 15], "M14  side wall x2\n140 x 70 mm  ACRYLIC", (-170, -40), "acr")
    a.label(centre(["M12 test inlet"]) + [-55, 0, 45], "M12 flange (MDF)", (-90, -50))
    a.label(centre(["M12 test outlet"]) + [55, 0, -45], "M12 flange (MDF)", (80, 60))
    a.label(centre(["M15 Test lid"]) + [40, 0, 88], "M15  lid - DO NOT GLUE\n(screwed on in step C1)", (90, -60), "acr")
    return save("a08", finish(im))


def a09():
    """diffuser 70 -> 99 mm."""
    e = 50
    p = [S.obj("M16 top").moved((0, 0, e)), S.obj("M16 bottom").moved((0, 0, -e)), S.obj("M17 side +Y").moved((0, e, 0)),
         S.obj("M17 side -Y").moved((0, -e, 0)), S.obj("M12 diffuser inlet").moved((-55, 0, 0)), S.obj("M18 diffuser exit").moved((55, 0, 0))]
    im, cam, a = R(p, view=V_MAIN)
    a.label(centre(["M16 top"]) + [0, 0, e + 2], "M16  top / bottom (x2)\n76 -> 105 mm", (-60, -100))
    a.label(centre(["M17 side -Y"]) + [0, -e, 0], "M17  side (x2)\n70 -> 99 mm", (-130, 70))
    a.label(centre(["M12 diffuser inlet"]) + [-55, 0, 40], "M12  narrow end", (-90, -60))
    a.label(centre(["M18 diffuser exit"]) + [55, 0, 70], "M18  exit flange 147 x 147 mm\n4 round Ø9 mm corner reliefs", (60, -70))
    rel = S.local_to_world("M18 diffuser exit", [[52.5 * np.sqrt(0.5) * 0 + 37.0, -37.0, 0]])[0] + [55, 0, 0]
    a.dim((395.66, -35 - e - 3, 85), (561.37, -49.5 - e - 3, 70.5), "165.7 mm long", off3=(0, -15, -40))
    a.label(centre(["M17 side +Y"]) + [0, e + 30, 0], "sand ONLY the narrow 70 mm ends", (40, 80), "note", 13)
    return save("a09", finish(im))


def fan_screws(explode=0.0, ghost=False):
    """4 x M4 x 35 through M25 + fan: heads on the upstream (duct) face of M25, rubber washer + nyloc on the fan side."""
    objs, lines = [], []
    x_up = ST["J4"]
    for y in (-52.5, 52.5):
        for z in (-52.5, 52.5):
            h = np.array([x_up - explode, y, ZC + z])
            objs.append(screw(h, (1, 0, 0), 4.0, 35.0, head="button", ghost=ghost, fit=False))
            tail = np.array([ST["fan_out"] + explode * 0.6, y, ZC + z])
            objs.append(washer(tail, (1, 0, 0), 4.0, color=sc.RUBBER, ghost=ghost, fit=False))
            objs.append(nut(tail + [0.8, 0, 0], (1, 0, 0), 4.0, ghost=ghost, fit=False))
            lines.append((h - [8, 0, 0], tail + [6, 0, 0]))
    return objs, lines


def a10():
    """fan onto the fan plate M25 with 4 x M4 x 35."""
    plate = [S.obj("M25 Fan plate")]
    fan = [S.obj("R01 Fan P12 Pro").moved((55, 0, 0))]
    hw, lines = fan_screws(explode=0.0)
    hw = [o.moved((0, 0, 0)) for o in hw]
    hs, ls = [], []
    for y in (-52.5, 52.5):
        for z in (-52.5, 52.5):
            h = np.array([ST["J4"] - 45, y, ZC + z])
            hs.append(screw(h, (1, 0, 0), 4.0, 35.0, head="button", fit=False))
            t = np.array([ST["fan_out"] + 55 + 25, y, ZC + z])
            hs.append(washer(t, (1, 0, 0), 4.0, color=sc.RUBBER, fit=False))
            hs.append(nut(t + [8, 0, 0], (1, 0, 0), 4.0, fit=False))
            ls.append((h - [5, 0, 0], t + [12, 0, 0]))
    im, cam, a = R(plate + fan + hs, view=(-0.9, -1.0, 0.55))
    for p, q in ls:
        a.dashed(p, q, width=1.5)
    a.label(centre(["M25 Fan plate"]) + [0, -60, 60], "M25  fan plate 147 x 147 mm\n(Ø117 mm air hole)", (-170, -60))
    a.label(centre(["R01 Fan P12 Pro"]) + [55, 30, -62], "Arctic P12 Pro 120 mm fan", (60, 80), "buy")
    a.tag((240, 820), "4x  M4 x 35 mm button head\n+ rubber washer + M4 nyloc nut", "buy", 15)
    a.flow((ST["fan_out"] + 140, 0, ZC), (1, 0, 0), 110, "AIR OUT - fan arrow")
    a.label((ST["J4"] - 45, -52.5, ZC + 52.5), "heads on the DUCT side\n(they sit in M18's Ø9 mm reliefs)", (-350, 75), "note", 13)
    return save("a10", finish(im))


def a11():
    """balance-box panels: dry-fit only (they are glued after the force balance, step C7)."""
    g = G(BASE + SPLICE + SAD1, fit=False)
    ex = {"M20 Saddle S2": (0, 0, 40), "M20 Saddle S3": (0, 0, 40), "M28 Balance box side +Y": (0, 30, 40), "M28 Balance box side -Y (moved)": (0, -30, 40),
          "M30 Box end plate S2 side": (-25, -15, 40), "M30 Box end plate S3 side": (25, -15, 40), "M29 Balance box cover": (0, -20, 95)}
    p = [S.obj(n).moved(d) for n, d in ex.items()]
    im, cam, a = R(g + p, view=(-0.55, -1.0, 0.8), fit_pts=np.array([[250, -140, 0], [390, 70, 200], [250, 70, 0], [390, -140, 200]]))
    for n, d in ex.items():
        c = centre([n])
        a.dashed(c + d, c, width=1.5)
    a.label((284.7, 10, 60), "M20  saddle S2\n(also the box end)", (-106, -149))                  # low on S2, clear of M28 +Y
    a.label(centre(["M20 Saddle S3"]) + [0, 40, 75], "M20  saddle S3", (40, -120))
    a.label(centre(["M28 Balance box side -Y (moved)"]) + [0, -30, 40], "M28  -Y side (moved out to Y -85 mm)", (209, 87))
    a.label(centre(["M28 Balance box side +Y"]) + [0, 30, 57.5], "M28  +Y side\nØ6 mm cable hole", (-152, -57))   # middle of the panel's visible part (through S2's notch)
    a.label(centre(["M30 Box end plate S2 side"]) + [-25, -15, 40], "M30  end plate x2", (-200, 40))
    a.label(centre(["M29 Balance box cover"]) + [0, -20, 98], "M29  cover: never glued,\ntaped on, lifts off", (60, -120))
    a.label((354.7, 30, 3), "the slots are already cut in M02", (-12, 208), "note", 13)             # the S3 tab slot
    a.tag((750, 40), "DRY-FIT ONLY NOW - glue in step C7, after the force balance", "warn", 18)
    return save("a11", finish(im))


def straw_cut(size=(560, 215)):
    """one 200 mm straw -> 5 cells of 38 mm. Rendered at the inset's final size, so every text stays >= 14 px."""
    seg = []
    for k in range(5):
        seg.append(cyl_obj((k * 40.0, 0, 0), (1, 0, 0), 6.0, 38.0, sc.PAPER, seg=20))
    seg.append(cyl_obj((200.0, 0, 0), (1, 0, 0), 6.0, 8.0, (0.85, 0.85, 0.85), seg=20, ghost=True))
    full = cyl_obj((0, 0, 30.0), (1, 0, 0), 6.0, 200.0, sc.PAPER, seg=20)
    fp = np.array([[0, 0, 62.0], [208, 0, 62.0], [0, 0, -40.0], [208, 0, -40.0]])        # room for the dims + caption
    im, cam, a = R(seg + [full], view=(0, -1, 0.25), size=size, margin=0.03, fit_pts=fp)
    a.dim((0, 0, 33), (200, 0, 33), "one straw 6 x 200 mm", off3=(0, 0, 14), size=15)
    for k in range(5):
        a.dim((k * 40.0, 0, -3), (k * 40.0 + 38, 0, -3), "38 mm", off3=(0, 0, -12), size=14)
    a.text((size[0] * 2 - 16, size[1] * 2 - 12), "5 cells of 38 mm per straw (2 mm saw kerf each)", 14, True, anchor="rd")
    return finish(im)


def a12():
    """straw honeycomb into the settling chamber (x-ray), seated on the 4 corner stops."""
    box = X(SET_BOX) + G(["M05 settling outlet", "M05 settling inlet"]) + G(STOPS)
    straws = [S.obj("R19 Straw pack").moved((-120, 0, 0))]
    tape = [box_obj((-120 + 12, -69.6, 50.4), (14, 139.2, 0.5), (0.93, 0.86, 0.62), fit=False),
            box_obj((-120 + 12, -69.6, 189.1), (14, 139.2, 0.5), (0.93, 0.86, 0.62), fit=False),
            box_obj((-120 + 12, -70.1, 50.4), (14, 0.5, 139.2), (0.93, 0.86, 0.62), fit=False),
            box_obj((-120 + 12, 69.6, 50.4), (14, 0.5, 139.2), (0.93, 0.86, 0.62), fit=False)]
    im, cam, a = R(box + straws + tape, view=(-0.95, -0.85, 0.5), margin=0.08,
                   fit_pts=np.array([[-130, -80, 40], [80, 80, 200], [-130, 80, 200], [80, -80, 40]]))
    a.arrow((-60, 0, 205), (-5, 0, 205), width=12)
    a.label((-120, -70, 190), "23 x 23 = 529 straw cells\n38 mm long, bundle 138 mm square", (-80, -90))
    a.label((-120 + 19, -70, 120), "ONE wrap of masking tape\n(no glue between straws)", (-170, 120), "note", 13)
    a.label(centre(["M09 Corner stop -B"]), "bundle stops on the\n4 corner stops M09", (120, 110))
    fin = finish(im)
    cut = straw_cut()                                              # already at its final size: no down-scaling of the text
    panel = Image.new("RGBA", (cut.width + 20, cut.height + 20), (255, 255, 255, 255))
    panel.alpha_composite(cut, (10, 10))
    from PIL import ImageDraw
    dd = ImageDraw.Draw(panel)
    dd.rounded_rectangle([1, 1, panel.width - 2, panel.height - 2], radius=14, outline=NAVY, width=3)
    fin.alpha_composite(panel, (10, 10))                           # the empty top-left corner
    return save("a12", fin)


def a13():
    """join the duct: screens in the inlet and J1 joints, 32 x M3 x 12."""
    gap = 45.0
    order = [INLET, ["R20 Inlet screen"], SETTLING + STRAWS, ["R20 Turbulence screen"], CON, TS, DIF, FAN]
    objs = []
    shifts = {}
    for k, grp in enumerate(order):
        dx = (k - 3) * gap
        for n in grp:
            shifts[n] = dx
            objs.append(S.obj(n).moved((dx, 0, 0)))
    up_j2 = lambda p: p[2] < ZC                              # J2: the 2 UPPER bolts head DOWNSTREAM (toward the test section)
    joints = [("M06 Inlet retainer", "M05 settling inlet", True), ("M05 settling outlet", "M05 contraction inlet", True),
              ("M12 contraction outlet", "M12 test inlet", up_j2), ("M12 test outlet", "M12 diffuser inlet", True),   # J3: all heads upstream
              ("M18 diffuser exit", "M25 Fan plate", True)]
    hw = []
    for up, dn, hu in joints:
        hs, _ = joint_hw(up, dn, explode=0.0, heads_up=hu)
        du, dd = shifts[up], shifts[dn]
        x_split = S.bbox([up])[1][0] + 0.7                     # each piece rides with the flange it sits on
        for o in hs:
            hw.append(o.moved((du if o.V[:, 0].mean() < x_split else dd, 0, 0)))
    im, cam, a = R(objs + hw, view=(-0.55, -1.0, 0.55))
    labels = [("M06 Inlet retainer", "inlet: M06 + screen 1 + M05\n8x M3 x 12", (-30, -120)),
              ("R20 Turbulence screen", "J1: M05 + screen 2 + M05\n8x M3 x 12", (-40, -150)),
              ("M12 test inlet", "J2: M12 + M12\n4x M3 x 12", (-30, -150)),
              ("M12 diffuser inlet", "J3: M12 + M12\n4x M3 x 12", (10, -150)),
              ("M25 Fan plate", "J4: M18 + M25\n8x M3 x 12", (40, -120))]
    for n, t, off in labels:
        c = centre([n]) + np.array([shifts.get(n, 0), 0, 0])
        a.label(c + [0, 0, 60], t, off)
    lab_in = cam.p(centre(INLET) + [shifts[INLET[0]], 0, 60]) / cam.ss + np.array(labels[0][2])
    a.flow(px_to_3d(cam, lab_in + [150, -130]), (1, 0, 0), 150)            # FLOW above the inlet label, clear of the parts
    # J2 / J3 upper bolt heads (both on the test-section flanges once exploded): ring them
    heads = []
    for n, side in (("M12 test inlet", 1), ("M12 test outlet", -1)):
        for p, q in S.holes_world(n, 3.4):
            if p[2] > ZC:
                x = (q[0] + 0.6 + 1.0) if side > 0 else (p[0] - 0.6 - 1.0)
                heads.append(np.array([x + shifts[n], p[1], p[2]]))
    for h in heads:
        a.ring(h, 13, RED, 3)
    hm = [h for h in heads if h[1] < 0]
    a.label(hm[0], "J2 + J3: the 2 UPPER bolts go\nHEAD toward the test section\n(the lid notches clear them)", (90, 175), "warn", 14)
    a.label(centre(["R20 Inlet screen"]) + [shifts["R20 Inlet screen"], -50, -50], "fibreglass screen\n150 x 150 mm (x2)", (-60, 110), "buy", 14)
    a.tag((700, 830), "32x  M3 x 12 mm + 2 washers + nut\nbolted DRY - no gasket", "buy", 15)
    fin = finish(im)
    inset(fin, bolt_stack(), (1290, 655), 200, title="one bolt, exploded")      # zoom: one J1 bolt stack, exploded
    return save("a13", fin)


def px_to_3d(cam, xy):
    """a 3-D point that projects to final-px xy (orthographic camera): for placing flow arrows etc. in empty canvas space."""
    s = cam.ss
    xm = (xy[0] * s - cam.W / 2) / cam.scale + cam.cx
    ym = (cam.H / 2 - xy[1] * s) / cam.scale + cam.cy
    return cam.right * xm + cam.up * ym


def bolt_stack(size=400):
    """exploded flange bolt: screw + washer, flange, screen, flange, washer + nut. Rendered at the inset's own size
    (2 x radius) so the labels are not scaled down."""
    y, z = -80.5, ZC + 80.5
    x0 = 73.0
    gap = 9.0
    fa = box_obj((x0, y - 14, z - 14), (3, 28, 28), sc.MDF)
    net = box_obj((x0 + 3 + gap * 0.5, y - 14, z - 14), (0.3, 28, 28), sc.NET, alpha=0.6)
    fb = box_obj((x0 + 3 + gap, y - 14, z - 14), (3, 28, 28), sc.MDF)
    sw = screw((x0 - 0.6 - gap * 1.6, y, z), (1, 0, 0), 3.0, 12.0)
    w1 = washer((x0 - 0.6 - gap * 0.8, y, z), (1, 0, 0))
    w2 = washer((x0 + 6 + gap * 1.8, y, z), (1, 0, 0))
    nt = nut((x0 + 6 + 0.6 + gap * 2.6, y, z), (1, 0, 0))
    im, cam, a = R([fa, net, fb, sw, w1, w2, nt], view=(-0.2, -1.0, 0.35), size=(size, size), margin=0.2)
    a.label((x0 - gap * 1.6 - 1.5, y, z + 2.5), "M3 x 12\n+ washer", (-20, -62), "buy", 14)
    a.label((x0 + 1.5, y, z + 14), "flange", (10, -48), "part", 14)
    a.label((x0 + 3 + gap * 0.5, y, z - 14), "screen\n(inlet + J1)", (-30, 58), "buy", 14)
    a.label((x0 + 6 + 0.6 + gap * 2.6 + 1, y, z - 3), "washer\n+ nut", (10, 62), "buy", 14)
    return finish(im)


def a14():
    """lay the duct in the saddles S1 / S4 / S5 (dry), tape every seam."""
    base = G(BASE + SPLICE + FEET + SAD1, fit=True)
    lift = 60
    duct = [o.moved((0, 0, lift)) for o in O(DUCT + ["R01 Fan P12 Pro"])]
    tapes = []
    for x0, x1, half in ((-3, 3, 88), (73, 79, 88), (243.66, 249.66, 53), (389.66, 395.66, 53), (561.37, 567.37, 73.5)):
        tapes += [t.moved((0, 0, lift)) for t in tape_band(x0 - 4, x1 + 4, half)]
    im, cam, a = R(base + duct + tapes, view=V_MAIN)
    for x in (38, 478.5, 579.9):
        a.arrow((x, -95, 120 + lift + 10), (x, -95, 120 + 5), width=10)
    for p3, t, off in (((0, 0, 208.5 + lift), "tape: inlet", (-25, -90)), ((76, 0, 208.5 + lift), "J1", (7, -90)),
                       ((246.66, 0, 173.5 + lift), "J2", (0, -85)), ((392.66, 0, 173.5 + lift), "J3", (0, -85)),
                       ((564.37, -74, 120 + lift), "J4", (133, -48))):                  # name each taped seam (the page says how)
        a.label(p3, t, off, "blue", 14)
    a.tag((1170, 840), "Do NOT hot-glue the duct yet:\nit comes off again for steps C4-C7", "warn", 15)
    return save("a14", finish(im))


def a15():
    """laser structure complete."""
    o = O([n for n in STRUCT if n not in LID])
    im, cam, a = R(o, view=V_MAIN)
    return save("a15", finish(im))


def where_laser():
    """exploded map: where every laser part goes, each labelled with its ID."""
    ex = {"Base and supports": (0, 0, -150), "Settling chamber": (-60, 0, 0), "Contraction": (-20, 0, 0), "Test section": (20, 0, 0),
          "Diffuser": (60, 0, 0), "Fan stack": (100, 0, 0), "Force balance": (0, -90, -75)}
    names = [n for n in STRUCT + SAD23 + BOX if S.inst[n]["part"].startswith("M") or n in ("R01 Fan P12 Pro",)]
    objs = []
    sh = {}
    for n in names:
        g = S.inst[n]["group"]
        d = np.array(ex.get(g, (0, 0, 0)), float)
        if n in SAD1 + SAD23 + BASE + SPLICE:
            d = np.array(ex["Base and supports"], float)
        if n in BOX:
            d = np.array(ex["Base and supports"], float) + [0, -20, 0]
        if n == "M15 Test lid":
            d = d + [0, 0, 90]
        if n == "M06 Inlet retainer":                            # pulled off M05 so both inlet frames show
            d = d + [-45, 0, 0]
        sh[n] = d
        objs.append(S.obj(n).moved(d))
    im, cam, a = R(objs, view=(-0.55, -1.0, 0.7), size=(1600, 1000))
    lab = [("M06 Inlet retainer", (-70, 0)), ("M05 settling inlet", (-20, -70)), ("M07 Settling top", (-40, -110)),
           ("M08 Settling side -Y", (-140, 40)), ("M05 contraction inlet", (20, -170)), ("M10 top", (-10, -120)), ("M11 side -Y", (-80, 90)),
           ("M12 contraction outlet", (-30, -150)), ("M13 Test floor", (40, 140)), ("M14 Test side -Y", (-50, 100)),
           ("M15 Test lid", (-60, -60)), ("M12 test outlet", (30, -130)), ("M16 top", (-20, -110)), ("M17 side -Y", (-30, 110)),
           ("M18 diffuser exit", (20, -130)), ("M25 Fan plate", (50, -90)), ("M19 Saddle S1", (-60, -60)), ("M20 Saddle S2", (-90, -40)),
           ("M21 Saddle S4", (40, -60)), ("M22 Saddle S5", (60, -40)), ("M01 Base segment A", (40, 60)), ("M02 Base segment B", (0, 75)),
           ("M03 Base segment C", (30, 60)), ("M04 Splice X200", (-30, 70)), ("M28 Balance box side -Y (moved)", (-60, 90)),
           ("M30 Box end plate S2 side", (-110, 50)), ("M29 Balance box cover", (-60, 60))]
    at = {"M06 Inlet retainer": pt("M06 Inlet retainer", (79, 30, 0)),            # on each inlet frame's rim (front face land), not in the hole
          "M05 settling inlet": pt("M05 settling inlet", (60, 79, 0)),
          "M01 Base segment A": np.array([100.0, -50, 3]), "M02 Base segment B": np.array([430.0, -60, 3]),   # open base surface
          "M03 Base segment C": np.array([630.0, -95, 3])}
    acr = {"M13", "M14", "M15"}
    for n, off in lab:
        pid = S.inst[n]["part"]
        a.label(at.get(n, centre([n])) + sh[n], pid, off, "acr" if pid in acr else "part", 15)
    a.flow((-150, -120, 55), (1, 0, 0), 140)                     # under the inlet frame, above the base
    return save("where_laser", finish(im))


def hero(view=V_MAIN, size=(1600, 1000), name="hero"):
    o = O(EVERYTHING)
    im, cam, a = R(o, view=view, size=size)
    return save(name, finish(im))


def map_sections():
    """finished tunnel with the sections named + overall sizes (mm)."""
    o = O(EVERYTHING)
    fp = np.array([[-110, -125, 0], [680, 135, 0], [-110, 135, 240], [680, -125, 240], [680, 135, 240], [-110, -125, 240]])
    im, cam, a = R(o, view=(-0.55, -1.0, 0.6), size=(1600, 950), fit_pts=fp, margin=0.06)
    a.dim((-20, -110, 0), (670, -110, 0), "690 mm", off3=(0, -40, 0))
    a.dim((670, -110, 0), (670, 130, 0), "240 mm", off3=(30, 0, 0))
    # 208 mm: base underside (Z 0) -> top of the inlet flange (Z 208), measured on the inlet's left (+Y) edge so the
    # extension lines stay off the inlet screen; dimension line left of the inlet
    xd, yd, dc = -55.0, 88.0, (30, 30, 35, 255)
    a.line((-22, yd, 0), (xd - 4, yd, 0), color=dc, width=1.3)
    a.line((-5, yd, 208), (xd - 4, yd, 208), color=dc, width=1.3)
    a.dim((xd, yd, 0), (xd, yd, 208), "208 mm high\n(+ 6 mm feet)", ext=False)
    a.flow((-25, -40, 120), (1, 0, 0), 110, "AIR IN")
    a.label((-3, 0, 205), "INLET\nM06 + screen 1", (-80, -115), "blue", 14)              # labels after the dims: on top
    a.label((38, -73, 160), "SETTLING CHAMBER\n140 x 140 mm, 70 mm long\nstraws + 2 screens", (-10, -200), "blue", 14)
    a.label((160, -55, 150), "CONTRACTION\n140 -> 70 mm, 164.7 mm", (40, -220), "blue", 14)
    a.label((XM, -38, 150), "TEST SECTION\n70 x 70 mm, 140 mm long\nclear acrylic", (-20, -210), "blue", 14)
    a.label((478, -45, 150), "DIFFUSER\n70 -> 99 mm, 165.7 mm", (20, -190), "blue", 14)
    a.label((580, -60, 170), "FAN\nArctic P12 Pro", (60, -120), "blue", 14)
    a.label((320, -84, 50), "FORCE BALANCE BOX\n(load cell under the model)", (-150, 120), "blue", 14)
    return save("map_sections", finish(im))


# =========================================================================================== PART B - printed parts
def where_prints():
    from scipy import ndimage

    def xray(im, cam, objs, view, size, fit_pts, alpha=0.62):
        """paint the parts of objs hidden behind other parts: see-through orange + dashed orange silhouette."""
        im2, cam2 = render(objs, view=view, size=size, fit_pts=fit_pts)        # same view + fit -> same camera
        d1, d2 = cam.extra["depth"], cam2.extra["depth"]
        sil = np.isfinite(d2)
        hid = sil & (d1 < d2 - 0.3)
        A = np.asarray(im).astype(np.float32)
        B = np.asarray(im2).astype(np.float32)
        A[hid, :3] = A[hid, :3] * (1 - alpha) + B[hid, :3] * alpha
        edge = sil & ~ndimage.binary_erosion(sil, iterations=3) & ndimage.binary_dilation(hid, iterations=4)
        yy, xx = np.mgrid[0:edge.shape[0], 0:edge.shape[1]]
        k = 9 * cam.ss
        edge &= ((xx // k + yy // k) % 2) == 0
        A[edge, :3] = (150, 60, 0)
        A[edge | hid, 3] = 255
        return Image.fromarray(A.astype(np.uint8), "RGBA")

    g = G(STRUCT + SAD23 + BOX, fit=True)
    p = O(PRINTS) + G(["R03 Load cell", "M24 Sting"])
    view, size = (-0.55, -1.0, 0.75), (1600, 1000)
    fp = np.concatenate([o.V for o in g + p if o.fit])
    im, cam = render(g + p, view=view, size=size, fit_pts=fp)
    im = xray(im, cam, O(PRINTS), view, size, fp)                          # prints behind the duct / box still show
    a = Ann(im, cam)
    lab = [("P10 BMP280 tap pod", "P10 pressure pod\n(+Y side, behind)", (-40, -150)),
           ("P07 Lid block +Y X251", "P07 lid block x4", (-100, -110)),
           ("P06 Collar ambient NTC", "P06 probe collar x2", (-10, -150)), ("P12 Anemometer port plug", "P12 port plug", (70, -175)),
           ("P04 Model A cube (installed)", "P04 cube model", (140, -120)),
           ("P03 Cell pedestal (fixed end)", "P03 cell pedestal", (-60, 175)), ("P13 Overload-stop frame", "P13 stop frame", (-170, 150)),
           ("P08 Sting clamp", "P08 sting clamp", (165, 30)), ("P05 Model B sphere (stored)", "P05 sphere (stored)", (40, 150)),
           ("P15 Calibration pulley (stored)", "P15 pulley (stored)", (110, 120)), ("P14 Calibration pulley bracket (stored)", "P14 pulley bracket (stored)", (120, 60)),
           ("P09 MPU mount", "P09 MPU plate on S5\n(+Y side, behind)", (90, 90)), ("P11 Panel bracket X285", "P11 panel bracket x2\n(+Y side, behind)", (-120, -60))]
    for n, t, off in lab:
        a.label(centre([n]), t, off, "print", 14)
    return save("where_prints", finish(im))


def part_thumb(pid, size=(420, 300), view=(-0.55, -1.0, 0.9), name=None):
    V, F = sc.part_mesh(pid)
    col, al = sc.color_of(pid)
    o = Obj(V.copy(), F, (0.70, 0.86, 0.96) if al < 1 else col, 1.0)
    im, cam = render([o], view=view, size=size, margin=0.08)
    fin = finish(im)
    fin.save(OUT / ("thumb_%s.png" % (name or pid)))
    return fin


def hw_thumb(kind, size=(300, 200)):
    if kind == "m3x12":
        o = [screw((0, 0, 0), (1, 0, 0), 3.0, 12.0)]
    elif kind == "m3x10":
        o = [screw((0, 0, 0), (1, 0, 0), 3.0, 10.0)]
    elif kind == "m3x8":
        o = [screw((0, 0, 0), (1, 0, 0), 3.0, 8.0)]
    elif kind == "m3x12s":
        o = [screw((0, 0, 0), (1, 0, 0), 3.0, 12.0, head="socket")]
    elif kind == "m4x35":
        o = [screw((0, 0, 0), (1, 0, 0), 4.0, 35.0, head="button")]
    elif kind == "m4x12":
        o = [screw((0, 0, 0), (1, 0, 0), 4.0, 12.0)]
    elif kind == "nut3":
        o = [nut((0, 0, 0), (0, -1, 0.4))]
    elif kind == "nut4":
        o = [nut((0, 0, 0), (0, -1, 0.4), 4.0)]
    elif kind == "washer3":
        o = [washer((0, 0, 0), (0, -1, 0.4))]
    elif kind == "rwasher4":
        o = [washer((0, 0, 0), (0, -1, 0.4), 4.0, color=sc.RUBBER)]
    elif kind == "insert":
        o = [insert((0, 0, 0), (0, 0, 1))]
    elif kind == "foot":
        o = [cyl_obj((0, 0, 0), (0, 0, 1), 15, 6, sc.RUBBER)]
    elif kind == "rod":
        o = [rod_obj((0, 0, 0), (48, 0, 0), 2.0)]
    elif kind == "straw":
        o = [cyl_obj((0, k * 9.0, 0), (1, 0, 0), 6.0, 80.0, sc.PAPER, seg=20) for k in range(3)]
    elif kind == "net":
        o = [box_obj((0, 0, 0), (60, 60, 0.6), sc.NET)] + [box_obj((x, 0, 0.6), (0.8, 60, 0.3), (0.25, 0.27, 0.3)) for x in range(3, 60, 6)] +             [box_obj((0, y, 0.6), (60, 0.8, 0.3), (0.25, 0.27, 0.3)) for y in range(3, 60, 6)]
    elif kind == "bmp280":
        o = [box_obj((0, 0, 0), (15, 11.5, 1.6), sc.PURPLE), box_obj((5.5, 4, 1.6), (2.5, 2.5, 1.0), (0.8, 0.8, 0.82)),
             box_obj((0, 0, 1.6), (15, 2.0, 2.5), (0.12, 0.12, 0.13))]
    elif kind == "hx711":
        o = [box_obj((0, 0, 0), (34, 21, 1.6), sc.PCB), box_obj((12, 7, 1.6), (8, 6, 1.5), (0.12, 0.12, 0.13)),
             box_obj((0, 0, 1.6), (2.5, 21, 2.5), (0.12, 0.12, 0.13))]
    elif kind == "gy521":
        o = [box_obj((0, 0, 0), (21, 16, 1.6), sc.BLUEPCB), box_obj((8, 5, 1.6), (4, 4, 1.0), (0.12, 0.12, 0.13)),
             box_obj((0, 0, 1.6), (21, 2.5, 2.5), (0.12, 0.12, 0.13))]
    elif kind == "ntc":
        o = [rod_obj((0, 0, 0), (40, 0, 0), 2.0, sc.YELLOW), cyl_obj((40, 0, 0), (1, 0, 0), 3.0, 3.0, (0.55, 0.35, 0.2))]
    elif kind == "paper":
        o = [box_obj((0, 0, 0), (60, 12, 0.3), (0.98, 0.98, 0.98))]
    else:
        raise ValueError(kind)
    im, cam = render(o, view=(-0.3, -1.0, 0.5), size=size, margin=0.12)
    fin = finish(im)
    fin.save(OUT / ("hw_%s.png" % kind))
    return fin


def b03():
    """heat-set inserts: 4 in the P07 lid blocks (pressed down), 2 in the P13 posts (pressed in from outside along X)."""
    blk = sc.part_mesh("P07")
    o1 = Obj(blk[0].copy(), blk[1], sc.PRINT)
    ins1 = insert((8, 7, 30), (0, 0, -1))
    iron = rod_obj((8, 7, 75), (8, 7, 40), 6.0, (0.25, 0.25, 0.28)), rod_obj((8, 7, 40), (8, 7, 37), 2.2, (0.6, 0.62, 0.66))
    pm = sc.part_mesh("P13")
    X2 = 100.0
    o2 = Obj(pm[0].copy() + [X2, 0, 0], pm[1], sc.PRINT)
    zst = SP["cell"]["z_stop"] - T
    post_out = 14.5 + 7
    ins2 = [insert((X2 - post_out - 16, 0, zst), (1, 0, 0)), insert((X2 + post_out + 16, 0, zst), (-1, 0, 0))]
    objs = [o1, ins1, *iron, o2, *ins2]
    fp = np.concatenate([o.V for o in objs] + [np.array([[-32, 7, 20], [X2 + post_out + 52, 0, zst + 6], [X2 + post_out + 52, 0, zst - 6]])])
    im, cam, a = R(objs, view=(-0.5, -1.0, 0.6), size=(1300, 760), fit_pts=fp)     # room for the P07 label + the right arrow
    a.arrow((8, 7, 52), (8, 7, 37), RED, 8, 20)
    a.label((8, 0, 20), "P07 lid block (x4):\ninsert pressed DOWN\ninto the top hole", (-230, 40), "print", 14)
    a.label((8, 7, 70), "soldering iron\n190-200 °C (PLA)", (-170, -20), "warn", 13)
    a.label((X2 - post_out, 0, zst), "P13 stop frame:\n1 insert in each post,\npressed in from OUTSIDE", (-60, -150), "print", 14)
    a.arrow((X2 - post_out - 40, 0, zst), (X2 - post_out - 20, 0, zst), RED, 8, 20)
    a.arrow((X2 + post_out + 40, 0, zst), (X2 + post_out + 20, 0, zst), RED, 8, 20)
    a.label((X2 + post_out + 16, 0, zst), "M3 x 6 brass insert", (60, 80), "buy", 13)
    return save("b03", finish(im))


# =========================================================================================== PART C - printed parts in + balance
TS_FIT = np.array([[230, -70, 70], [410, 70, 175], [230, 70, 175], [410, -70, 70]])


def c01():
    """lid blocks P07 x4 on the walls, lid M15 with 4 x M3 x 8."""
    g = G(["M12 contraction outlet", "M12 diffuser inlet"]) + G(TS, fit=True)
    for o in g:
        if o.alpha < 1:
            o.alpha = 0.3
    blocks = O(LIDBLK)
    eb = []
    for o, n in zip(blocks, LIDBLK):
        dy = 30 if "+Y" in n else -30
        eb.append(o.moved((0, dy, 0)))
    lift = 60
    lid = [S.obj("M15 Test lid").moved((0, 0, lift))]
    lid[0].alpha = 0.45
    screws = []
    paths = []
    for a_, b_ in S.holes_world("M15 Test lid", 3.4):
        screws.append(screw(b_ + [0, 0, lift + 28], (0, 0, -1), 3.0, 8.0, fit=False))
        paths.append((b_ + [0, 0, lift + 28 - 8 - 2], np.array([b_[0], b_[1], 155.0])))   # screw tip -> insert in the P07 top
    up_bolts, _ = joint_hw("M12 contraction outlet", "M12 test inlet", heads_up=lambda p: p[2] < ZC, ghost=True)
    up_bolts2, _ = joint_hw("M12 test outlet", "M12 diffuser inlet", heads_up=lambda p: p[2] > ZC, ghost=True)
    im, cam, a = R(g + eb + lid + screws + up_bolts + up_bolts2, view=(-0.6, -1.0, 0.75), fit_pts=TS_FIT + [[0, 0, 0], [0, 0, 60], [0, 0, 60], [0, 0, 0]])
    for p0, p1 in paths:
        a.dashed(p0, p1, width=2)
    for o, n in zip(blocks, LIDBLK):
        c = centre([n])
        dy = 30 if "+Y" in n else -30
        a.arrow(c + [0, dy * 1.9, 0], c + [0, dy * 0.4, 0], width=8, head=20)
    a.label(centre(["P07 Lid block -Y X251"]) + [0, -30, 0], "P07 lid block x4\nglued to the OUTSIDE of the walls,\nflush with the top", (-190, 40), "print", 13)
    a.label(centre(["M15 Test lid"]) + [-40, 30, lift + 3], "M15 lid (acrylic)\nNOT glued", (-150, -60), "acr", 14)
    a.tag((1150, 70), "4x  M3 x 8 mm  into the heat-set inserts", "buy", 15)
    a.label((392.66, 45.5, ZC + 45.5), "J2 / J3 upper bolts: HEAD toward\nthe lid - the lid's corner notches clear them", (60, -150), "note", 13)
    return save("c01", finish(im))


def c02_section(size=380):
    """inset for c02: section through the +Y wall at the tap (cut at X 57, seen from downstream): wall, Ø2 tap, pod, module."""
    xc, zt = 57.0, 120.0
    L = xc - 30.0
    o = [box_obj((30, 70, 80), (L, 3, zt - 1 - 80), sc.MDF), box_obj((30, 70, zt + 1), (L, 3, 160 - zt - 1), sc.MDF),
         box_obj((32, 82, 106), (xc - 32, 3, 28), sc.PRINT), box_obj((32, 73, 131), (xc - 32, 9, 3), sc.PRINT),
         box_obj((32, 73, 106), (xc - 32, 9, 3), sc.PRINT), box_obj((32, 73, 109), (3, 9, 22), sc.PRINT),
         box_obj((44, 81, 116), (10, 1, 8), (0.93, 0.93, 0.90)),
         box_obj((41.5, 78, 114.25), (15, 3, 11.5), sc.PURPLE)]
    im, cam, a = R(o, view=(1, 0, 0), size=(size, size), fit_pts=np.array([[xc, 47, 84], [xc, 103, 156]]), margin=0.08)
    a.arrow((xc, 54, zt), (xc, 75.5, zt), BLUE, 6, 14)
    a.label((xc, 71.5, 142), "M08 wall\n3 mm", (-62, -12), "part", 13)
    a.label((xc, 71.5, zt + 0.5), "Ø2 mm tap", (-60, -40), "warn", 13)
    a.label((xc, 84.5, 133), "P10 pod", (48, -30), "print", 13)
    a.label((xc, 80.5, 117), "BMP280 #1", (40, 62), "buy", 13)
    p = cam.p((xc, 60, zt - 5))
    a.text((p[0], p[1]), "chamber air", 12, True, fill=BLUE, anchor="mt")
    return finish(im)


def c02():
    """P10 sealed pod with BMP280 #1 (U5) over the Ø2 mm tap on the +Y settling wall."""
    from raster import make_cam
    ref = O(SET_BOX + SET_FL + INLET + SCREENS + STRAWS)     # settling chamber as built = the reference, full colour
    nxt = G(["M05 contraction inlet"])
    j1, _ = joint_hw("M05 settling outlet", "M05 contraction inlet")
    e, em = 100.0, 45.0
    pod = S.obj("P10 BMP280 tap pod").moved((0, e, 0))
    mod = S.obj("R14 BMP280 module").moved((0, em, 0))
    view = (0.12, 1.0, 0.58)
    r, u, _ = make_cam(view)
    fp = np.array([-185 * r - 30 * u, 130 * r + 230 * u])     # screen window (mm): room for the inset + labels left and right
    im, cam, a = R(ref + nxt + j1 + [pod, mod], view=view, size=(1400, 1000), fit_pts=fp, margin=0.0)
    W = 73.0
    tap = np.array([57.0, W, 120.0])
    c4 = [(32, W, 106), (66, W, 106), (66, W, 134), (32, W, 134)]           # where the pod goes: dashed outline on the wall
    for p, q in zip(c4, c4[1:] + c4[:1]):
        a.dashed(p, q, color=(150, 60, 0, 255), width=2, dash=7, gap=5)
    a.ring(tap, 11, RED, 3)
    a.arrow((63.5, W + e - 12, 109), (63.5, W + 6, 109), width=10, head=24)    # one arrow, beside the module, so no leader crosses it
    a.dim((0, W, 134), (32, W, 134), "32 mm", off3=(0, 0, 12))
    a.dim((32, W, 134), (66, W, 134), "34 mm", off3=(0, 0, 12))
    a.dim((0, W, 120), (57, W, 120), "57 mm", off3=(0, 0, 45))
    a.label(tap, "Ø2 mm tap", (200, -20), "warn", 14)
    a.label(pt("P10 BMP280 tap pod", [34, 12, 6]) + [0, e, 0], "P10 pod 34 x 12 x 28 mm\nglue the rim AIRTIGHT all round", (-230, 20), "print", 14)
    a.label(pt("R14 BMP280 module", [0, 3, 6]) + [0, em, 0], "BMP280 #1 (U5, 0x76): foam tape on its\nbare BACK, chip facing the tap\n(4 thin wires soldered, Ø4 mm hole)", (240, 0), "buy", 13)
    a.label(pt("P10 BMP280 tap pod", [17, 4.5, 28]) + [0, e, 0], "4 wires out of the Ø4 mm top hole,\nthen seal the hole with hot glue", (210, 85), "note", 13)
    a.label((0, 88, 175), "inlet face (X = 0)", (110, -20), "note", 13)
    a.label((70, W, 172), "+Y wall M08 (outside face)", (-200, -30), "part", 13)
    a.flow((25, 0, 193), (1, 0, 0), 110)
    fin = finish(im)
    inset(fin, c02_section(), (215, 215), 190, title="section at the tap")
    return save("c02", fin)


def c03():
    """probe collars P06 x2, port plug P12, ambient NTC probe."""
    g = G(TS + LID + LIDBLK, fit=True)
    for o in g:
        if o.alpha < 1:
            o.alpha = 0.3
    ups = {"P06 Collar ambient NTC": 35, "P06 Collar heated probe": 58, "P12 Anemometer port plug": 35}
    p = [S.obj(n).moved((0, 0, u)) for n, u in ups.items()]
    ch = centre(["P06 Collar heated probe"])
    tape = box_obj((ch[0] - 10, ch[1] - 5, 163 + ups["P06 Collar heated probe"]), (20, 10, 0.6), TAPE, fit=False)   # HOLD port taped
    uN = 163 + ups["P06 Collar ambient NTC"] + 28 - 131.5                  # probe tip 28 mm above its own (ambient) collar
    ntc = S.obj("R17 NTC probe").moved((0, 0, uN))
    im, cam, a = R(g + p + [tape, ntc], view=(0.45, -1.0, 0.95), margin=0.1)   # seen from downstream: the 3 ports stand apart
    s = cam.ss

    def col(o_list, top3):
        """vertical arrow in the clear gap: from just under the raised part to just above its target."""
        P2 = cam.p(np.concatenate([o.V for o in o_list]))
        x = cam.p(top3)[0]
        a.arrow2((x, P2[:, 1].max() + 8 * s), (x, cam.p(top3)[1] - 3 * s), BLUE, 8, 20)
    for o, n in zip(p, ups):
        c = centre([n])
        col([o] + ([tape] if "heated" in n else []), (c[0], c[1], 158.0))
    ca = centre(["P06 Collar ambient NTC"])
    x = cam.p(ca)[0]
    a.arrow2((x, cam.p(ntc.V)[:, 1].max() + 7 * s), (x, cam.p(p[0].V)[:, 1].min() - 5 * s), BLUE, 7, 18)
    a.label(ca + [-10, 0, ups["P06 Collar ambient NTC"] + 2.5], "P06 collar - AMBIENT NTC port\n(upstream, -Y side)", (-210, 20), "print", 14)
    a.label(ch + [0, 0, ups["P06 Collar heated probe"] + 6], "P06 collar - heated-probe port\nHOLD: taped shut (no probe yet)", (150, -90), "print", 13)
    a.label(centre(["P12 Anemometer port plug"]) + [9, 0, ups["P12 Anemometer port plug"]], "P12 plug in the Ø12 mm port\n(flush inside)", (170, 10), "print", 14)
    a.label(centre(["R17 NTC probe"]) + [0, 0, uN + 8], "NTC 10 kΩ probe (ambient port only):\nbead 22 mm below the lid,\nseal with Blu-Tack", (-230, -20), "buy", 13)
    a.flow((352, -42, 68), (1, 0, 0), 110)
    return save("c03", finish(im))


BAL_FIT = np.array([[270, -100, 0], [370, 60, 100], [270, 60, 100], [370, -100, 0]])


def c04():
    """P03 pedestal + P13 stop frame bolted to base M02."""
    g = G(BASE + SPLICE + ["M19 Saddle S1", "M21 Saddle S4"], fit=False)
    up = 55
    p03 = S.obj("P03 Cell pedestal (fixed end)").moved((0, 0, up))
    p13 = S.obj("P13 Overload-stop frame").moved((0, 0, up))
    hw, ln = [], []
    c3 = SP["cell"]
    holes = [(XM + sx * 16.5, -55 + sy * 10.0, 8.0) for sx in (-1, 1) for sy in (-1, 1)] + [(XM, sy * 10.0, 7.0) for sy in (-1, 1)]
    for x, y, top in holes:
        hw.append(screw((x, y, top + up + 30), (0, 0, -1), 3.0, 12.0, fit=False))
        hw.append(washer((x, y, -25), (0, 0, -1), fit=False))
        hw.append(nut((x, y, -26), (0, 0, -1), fit=False))
        ln.append(((x, y, top + up + 35), (x, y, -4)))
    zst = c3["z_stop"]
    ins = [insert((XM - 21.5, 0, zst), (1, 0, 0)).moved((0, 0, up)), insert((XM + 21.5, 0, zst), (-1, 0, 0)).moved((0, 0, up))]
    im, cam, a = R(g + [p03, p13] + hw + ins, view=(-0.6, -1.0, 0.85), size=(1300, 900), margin=0.0,     # tight: parts ~2x bigger
                   fit_pts=np.array([[XM - 62, -80, -8], [XM + 62, 22, 142], [XM - 62, 22, 142], [XM + 62, -80, -8]]))
    for p, q in ln:
        a.dashed(p, q, width=1.5)
    a.label(centre(["P03 Cell pedestal (fixed end)"]) + [8, -15, up + 20], "P03 cell pedestal\n4x M3 x 12 + washer + nut", (230, 20), "print", 14)
    a.label(np.array([XM + 18, -6, 58.3 + up - 8]), "P13 overload-stop frame\n2x M3 x 12 + washer + nut\n(inserts already pressed in)", (120, -90), "print", 14)
    a.label((XM, 0, 3), "holes already cut in M02", (230, 90), "note", 13)
    a.tag((650, 30), "Do this BEFORE saddles S2 / S3 go in (room to work)", "note", 16)
    return save("c04", finish(im))


def c05():
    """load cell on its side along Y: fixed end in P03, free end under P08."""
    g = G(BASE + ["P03 Cell pedestal (fixed end)", "P13 Overload-stop frame"], fit=False)
    g[-1].ghost = False
    g[-2].ghost = False
    up = 45
    cell = S.obj("R03 Load cell").moved((0, 0, up))
    p08 = S.obj("P08 Sting clamp").moved((0, 0, up * 2.3))
    c = SP["cell"]
    hw = []
    for y in (-55 - 5, -55 + 5):
        hw.append(screw((XM - 11.5 - 0.6 - 30, y, c["z_axis"] + up), (1, 0, 0), 4.0, 12.0, fit=False))
        hw.append(washer((XM - 11.5 - 0.6 - 18, y, c["z_axis"] + up), (1, 0, 0), 4.0, fit=False))
    for y in (-7.5 + 2.5, 7.5 - 2.5):
        hw.append(screw((XM - 11.5 - 0.6 - 30, y, c["z_axis"] + up * 2.3), (1, 0, 0), 4.0, 12.0, fit=False))
        hw.append(washer((XM - 11.5 - 0.6 - 18, y, c["z_axis"] + up * 2.3), (1, 0, 0), 4.0, fit=False))
    im, cam, a = R(g + [cell, p08] + hw, view=(-0.7, -1.0, 0.7),
                   fit_pts=np.array([[XM - 50, -85, 0], [XM + 40, 25, 212], [XM - 50, 25, 212], [XM + 40, -85, 0]]))
    from annot import INK, WHITE
    zt = c["z_bottom"] + c["H"] + up                                       # top face of the lifted cell
    ya = -42.0                                                              # the printed label arrow on the cell, pointing +X
    arr = [(XM - 5.8, ya - 1.8), (XM + 0.8, ya - 1.8), (XM + 0.8, ya - 5.0), (XM + 6.0, ya), (XM + 0.8, ya + 5.0), (XM + 0.8, ya + 1.8), (XM - 5.8, ya + 1.8)]
    poly = [a.P((x, y, zt + 0.05)) for x, y in arr]
    a.d.polygon(poly, fill=INK)
    a.d.line(poly + poly[:1], fill=WHITE, width=2 * cam.ss)
    a.label((XM + 7.5, ya, zt), "label arrow on the cell -> +X\n(points to the fan)", (140, -60), "note", 12, dot=False)
    dy = 40.0 / (abs(cam.dir2d((0, 1, 0))[0]) * cam.scale / cam.ss)      # ~40 px further left along the cell
    a.arrow((XM, -30 + dy, c["z_axis"] + up + 40), (XM, -30 + dy, c["z_axis"] + up + 12), width=9)
    a.arrow((XM, 0, c["z_axis"] + up * 2.3 + 35), (XM, 0, c["z_axis"] + up * 2.3 + 12), width=9)
    a.label((XM, -30, c["z_axis"] + up + 6), "1 kg load cell, ON ITS SIDE along Y\n(80 x 12.7 x 12.7 mm)", (-260, -60), "buy", 14)
    a.label((XM, -67, c["z_axis"] + up), "cable end -> P03\nflush with the cradle end", (130, 60), "note", 13)
    a.label(centre(["P08 Sting clamp"]) + [6, 0, up * 2.3 + 8], "P08 sting clamp over the FREE end\n(flush with the clamp end)", (190, -20), "print", 14)
    a.label((XM - 42, -55, c["z_axis"] + up), "2x M4 x 12 + washer\nthrough the Ø5.5 mm slot", (-210, 140), "buy", 13)
    a.label((XM - 42, 0, c["z_axis"] + up * 2.3), "2x M4 x 12 + washer\n(-X cheek slot)", (-180, -40), "buy", 13)
    return save("c05", finish(im))


def c06():
    """overload stop screws set 0.1 mm from P08 with a strip of 80 gsm paper."""
    names = ["P13 Overload-stop frame", "P08 Sting clamp", "R03 Load cell"]
    o = O(names)
    c = SP["cell"]
    zst = c["z_stop"]
    sc1 = screw((XM - 21.5 - 0.6 - 25, 0, zst), (1, 0, 0), 3.0, 12.0, head="socket", fit=False)
    sc2 = screw((XM + 21.5 + 0.6 + 25, 0, zst), (-1, 0, 0), 3.0, 12.0, head="socket", fit=False)
    paper = box_obj((XM - 11.5 - 0.15 - 5, -6, zst - 12), (0.15, 12, 24), (0.98, 0.98, 0.98), fit=False)
    paper2 = box_obj((XM + 11.5 + 5, -6, zst - 12), (0.15, 12, 24), (0.98, 0.98, 0.98), fit=False)
    base = G(["M02 Base segment B"])
    im, cam, a = R(o + [sc1, sc2, paper, paper2] + base, view=(-0.25, -1.0, 0.35),
                   fit_pts=np.array([[XM - 60, -20, 0], [XM + 60, 20, 88], [XM - 60, 20, 88], [XM + 60, -20, 0]]))
    a.arrow((XM - 85, 0, zst), (XM - 55, 0, zst), BLUE, 8, 20)               # on the screw axes, behind the heads
    a.arrow((XM + 85, 0, zst), (XM + 55, 0, zst), BLUE, 8, 20)
    a.label((XM - 52, 0, zst - 3), "M3 x 12 socket stop screw\n(2.5 mm hex key)", (-120, 120), "buy", 14)
    a.label((XM - 16.6, -6, zst + 12), "80 gsm paper = 0.1 mm gap", (-160, -120), "note", 14)
    a.label((XM - 11.5, 0, zst), "P08 cheek (-X face):\nthe screw tip stops here", (-250, -50), "print", 13)
    a.tag((750, 820), "Turn in until the paper just drags, back off until it slides. Lock with nail varnish.", "note", 15)
    return save("c06", finish(im))


def c07():
    """balance box: HX711 + BMP280 #2 inside the +Y wall, then S2 / S3, M28 x2, M30 x2 (the M29 cover comes in C8)."""
    g = G(BASE + SPLICE + ["M19 Saddle S1", "M21 Saddle S4"] + BAL, fit=False)
    e = 50
    parts = {"M20 Saddle S2": (-e, 0, 0), "M20 Saddle S3": (e, 0, 0), "M28 Balance box side +Y": (0, e, 0),
             "M28 Balance box side -Y (moved)": (0, -e, 0), "M30 Box end plate S2 side": (-e, -e * 0.5, 0),
             "M30 Box end plate S3 side": (e, -e * 0.5, 0)}
    p = [S.obj(n).moved(d) for n, d in parts.items()]
    mods = [S.obj("R04 HX711 module").moved((0, e, 0)), S.obj("R14 BMP280 #2 (U10, 0x77) in the balance box").moved((0, e, 0))]
    im, cam, a = R(g + p + mods, view=(-0.55, -1.0, 0.8), fit_pts=BAL_FIT + [[-60, -60, 0], [60, 60, 70], [-60, 60, 70], [60, -60, 0]])
    for n, d in parts.items():
        cc = centre([n])
        dd = np.array(d, float)
        if "+Y" in n:                                                       # over the top-left corner, clear of the two modules
            cc = np.array([300.0, 36.5, 74.0])
        a.arrow(cc + dd * 1.0 + dd / np.linalg.norm(dd) * 25, cc + dd * 0.25, width=8, head=20)
    hole = np.array([341.16, 35.0 + e, 42.5])                                # Ø6 mm cable hole of the +Y M28 (S3 end)
    a.ring(hole, 14, RED, 3)
    a.label(centre(["M20 Saddle S2"]) + [-e, 0, 20], "M20 saddle S2", (-120, -80))
    a.label(np.array([353.16 + e, -30.0, 50.0]), "M20 saddle S3", (110, -60))
    a.label(centre(["M28 Balance box side -Y (moved)"]) + [-18, -e, -22], "M28 -Y side", (-110, 60))
    a.label(centre(["M30 Box end plate S2 side"]) + [-e, -e * 0.5, 0], "M30 end plate x2", (-150, 30))
    a.label(hole, "M28 +Y side: Ø6 mm cable hole\nat the S3 (downstream) end", (40, -200), "part", 13)
    a.label(centre(["R04 HX711 module"]) + [0, e, 0], "HX711: foam-taped\nINSIDE the +Y wall", (-230, -100), "buy", 13)
    a.label(centre(["R14 BMP280 #2 (U10, 0x77) in the balance box"]) + [0, e, 0], "BMP280 #2 (U10, 0x77)\nabove the cable hole", (-120, -120), "buy", 13)
    return save("c07", finish(im))


def c08():
    """duct back on all five saddles (hot-glue dots), sting into P08, cube on the sting, M29 cover taped on last."""
    g = G(BASE + SAD1 + SAD23 + [n for n in BOX if not n.startswith("M29")] + BAL + DUCT + LIDBLK + ["R01 Fan P12 Pro"], fit=False)
    for o in g:
        if S.inst.get(o.name, {}).get("part") in ("M13", "M14"):
            o.alpha = 0.25
    sting = S.obj("M24 Sting").moved((0, 0, 70))
    cube = S.obj("P04 Model A cube (installed)").moved((0, 0, 110))
    ec = 40.0
    cover = S.obj("M29 Balance box cover").moved((0, -ec, 0))              # new in C8 (was C7)
    im, cam, a = R(g + [sting, cube, cover], view=(-0.55, -1.0, 0.55), size=(1300, 1000), margin=0.0,      # tight: parts ~2x bigger
                   fit_pts=np.array([[XM - 70, -95, 55], [XM + 70, 30, 268], [XM - 70, 30, 268], [XM + 70, -95, 55]]))
    a.arrow((XM, 0, 119 + 70 + 25), (XM, 0, 119 + 70 + 2), width=8, head=20)
    a.arrow((XM, 0, 126 + 110 + 30), (XM, 0, 126 + 110 + 5), width=8, head=20)
    a.arrow((366, -61.6 - ec - 18, 84), (366, -61.6 - 6, 84), width=8, head=20)
    a.label((XM, 0, 71 + 70 + 20), "M24 sting: Ø2 mm rod cut to 48 mm\ndown through the Ø8 mm floor hole\ninto P08 (CA on the bottom 5 mm)", (-290, 20), "buy", 13)
    a.label((XM + 6, -6, 120 + 110), "P04 cube 12 mm: push 5 mm onto the sting top", (220, 10), "print", 13)
    a.label((XM, 0, 85), "3 mm clear all round\n(must NOT touch the floor)", (220, -25), "warn", 13)
    a.label(pt("M29 Balance box cover", [10, 10, 3]) + [0, -ec, 0], "M29 cover LAST (after the paper test):\nlay it on, tape every seam - never glue", (-170, 90), "part", 13)
    return save("c08", finish(im))


def c09():
    """MPU6050 plate P09 on saddle S5; GY-521 hot-glued on."""
    g = G(BASE[2:] + ["M22 Saddle S5", "M25 Fan plate", "R01 Fan P12 Pro", "M18 diffuser exit"], fit=False)
    g[1].ghost = False
    e, em = 45.0, 85.0                                                      # P09 / module pulled out downstream (+X)
    p = S.obj("P09 MPU mount").moved((e, 0, 0))
    m = S.obj("R15 MPU6050 GY-521").moved((em, 0, 0))
    im, cam, a = R(g + [p, m], view=(0.9, -1.0, 0.45), fit_pts=np.array([[560, -80, 0], [680, 80, 150], [560, 80, 150], [680, -80, 0]]))
    xs = 581.37                                                             # downstream face of S5
    q = [(xs, -13, 25), (xs, 13, 25), (xs, 13, 47), (xs, -13, 47)]          # where P09 goes: dashed outline on the face
    for p0, p1 in zip(q, q[1:] + q[:1]):
        a.dashed(p0, p1, color=(150, 60, 0, 255), width=2, dash=7, gap=5)
    a.arrow((xs + e - 14, 0, 36), (xs + 3, 0, 36), width=8, head=20)                       # P09 -> S5, in the gap
    a.arrow((xs + 4 + em - 12, 0, 36), (xs + 4 + e + 3, 0, 36), width=8, head=20)          # GY-521 -> P09, in the gap
    a.dim((xs, -13, 3), (xs, -13, 25), "22 mm", off3=(0, -10, 0), text_off=(-36, 0))      # base top -> P09 lower edge
    a.label((xs + e + 4, -6, 44), "P09 plate 26 x 22 x 4 mm\nglue (CA / hot glue) to the\ndownstream face of S5", (-40, -150), "print", 13)
    a.label((xs + em + 3, 4, 40), "GY-521 (MPU6050)\nhot-glued flat on P09, pins free", (110, -60), "buy", 13)
    a.label(centre(["M22 Saddle S5"]) + [0, -40, 0], "saddle S5 (M22)", (-120, 60))
    return save("c09", finish(im))


def c10():
    """control panel M23 (HOLD) + P11 brackets."""
    g = G(BASE + SPLICE + SAD1 + SAD23 + BOX + DUCT + ["R01 Fan P12 Pro"], fit=False)
    up = 45.0                                                               # panel lifted so the brackets behind it show
    panel = S.obj("M23 Control panel", ghost=False).moved((0, 0, up))
    panel.alpha = 1.0
    br = O(["P11 Panel bracket X285", "P11 Panel bracket X440"])
    knob = [S.obj("R08 Speed knob").moved((0, 0, up)), S.obj("R09 Power switch").moved((0, 0, up))]
    im, cam, a = R(g + [panel] + br + knob, view=(-0.4, 1.0, 0.5),
                   fit_pts=np.array([[262, 60, -22], [478, 140, 150], [262, 140, 150], [478, 60, -22]]))
    yf = 130.0                                                              # operator face of the panel
    lcd = [(290, yf, 55 + up), (370, yf, 55 + up), (370, yf, 91 + up), (290, yf, 91 + up)]          # R07 board behind the panel
    win = [(294.5, yf, 61 + up), (365.5, yf, 61 + up), (365.5, yf, 85 + up), (294.5, yf, 85 + up)]  # its window (HOLD cut-out)
    a.d.polygon([a.P(q) for q in win], fill=(150, 200, 170, 110))
    for q4, col in ((lcd, (40, 40, 45, 200)), (win, (40, 90, 60, 220))):
        for p0, p1 in zip(q4, q4[1:] + q4[:1]):
            a.dashed(p0, p1, color=col, width=2, dash=8, gap=6)
    for x in (292.5, 447.5):
        a.arrow((x, 128.5, 3 + up - 6), (x, 128.5, 26), width=8, head=18)
    a.label((448, yf, 84 + up), "M23 control panel 180 x 90 mm - HOLD:\ncut it after you measure the LCD,\nknob and switch (cut-outs drawn from datasheets)", (90, -130), "warn", 13)
    a.label((330, yf, 88 + up), "R07 LCD 1602 + I2C backpack\n(behind the panel): measure it", (120, -70), "buy", 13)
    a.label((450, 122, 18), "P11 L-bracket x2: CA to the base\nand the panel back", (-150, 70), "print", 13)
    a.label((400, 150, 50 + up), "speed knob (10 kΩ pot)", (-40, 150), "buy", 13)
    a.label((440, 132, 56 + up), "power switch KCD1-101", (-120, 120), "buy", 13)
    return save("c10", finish(im))


def c11():
    """force calibration in place: lid off, P14 bracket across the walls, P15 pulley, thread from the model."""
    g = G(TS + ["M12 contraction outlet", "M12 diffuser inlet"] + LIDBLK + ["M24 Sting", "P08 Sting clamp"], fit=False)
    for o in g:
        if o.alpha < 1:
            o.alpha = 0.3
    cube = S.obj("P04 Model A cube (installed)")
    xp = SP["cell"]["pulley_x"]
    p14m = sc.part_mesh("P14")
    p14 = Obj(sc.to_world(p14m[0], (xp, 0, 155.0), (0, 1, 0), (-1, 0, 0)) if False else sc.to_world(p14m[0], (xp, 0, 155.0), (0, 1, 0), (-1, 0, 0)), p14m[1], sc.PRINT)
    p15m = sc.part_mesh("P15")
    p15 = Obj(sc.to_world(p15m[0], (xp, -2.5, ZC - 10 + 10 - 10), (1, 0, 0), (0, 0, 1)), p15m[1], sc.PRINT)
    p15 = Obj(sc.to_world(p15m[0], (xp, -2.5, 110.0), (0, 0, 1), (1, 0, 0)), p15m[1], sc.PRINT)
    thread = rod_obj((XM + 6, 0, ZC), (xp, 0, ZC), 0.6, (0.1, 0.1, 0.1))
    thread2 = rod_obj((xp + 10, 0, 110), (xp + 10, 0, 92), 0.6, (0.1, 0.1, 0.1))
    mass = cyl_obj((xp + 10, 0, 86), (0, 0, 1), 8, 6, (0.75, 0.6, 0.2))
    axle = rod_obj((xp, -9, 110), (xp, 9, 110), 2.0)
    im, cam, a = R(g + [cube, p14, p15, thread, thread2, mass, axle], view=(-0.35, -1.0, 0.55),
                   fit_pts=np.array([[290, -60, 80], [380, 60, 175], [290, 60, 175], [380, -60, 80]]))
    a.label((xp, 0, 158), "P14 bracket across the wall tops (lid OFF)", (-60, -110), "print", 13)
    a.label((xp, -2.5, 110), "P15 pulley on a 20 mm piece of Ø2 rod", (170, -40), "print", 13)
    a.label((xp + 10, 0, 86), "0.1-5 g mass on thread", (110, 60), "buy", 13)
    a.label((XM, -6, ZC), "thread tied to the model", (-160, 60), "note", 13)
    return save("c11", finish(im))


# =========================================================================================== PART D - electronics
D01_FONT = 14


def d01_row(a, cam, items, y_final, x_lo=20, x_hi=1580, gap=14, size=D01_FONT):
    """one row of labels at final-px height y_final, kept in the same left-right order as their anchor points
    (so the leaders never cross) and pushed apart just enough not to overlap. items: (3-D anchor, text, kind)."""
    s = cam.ss
    it = sorted(((cam.p(p) / s)[0], np.asarray(p, float), t, k) for p, t, k in items)
    ws = [a.measure(t, size)[0] / s for _, _, t, _ in it]
    xs = [x for x, _, _, _ in it]
    for _ in range(200):                                        # relax: overlaps pushed apart, row kept inside [x_lo, x_hi]
        moved = False
        for i in range(len(xs) - 1):
            need = ws[i] / 2 + ws[i + 1] / 2 + gap - (xs[i + 1] - xs[i])
            if need > 0.01:
                xs[i] -= need / 2
                xs[i + 1] += need / 2
                moved = True
        xs[0] = max(xs[0], x_lo + ws[0] / 2)
        xs[-1] = min(xs[-1], x_hi - ws[-1] / 2)
        if not moved:
            break
    for (x0, p, t, k), x in zip(it, xs):
        anc = cam.p(p) / s
        a.label(p, t, (x - anc[0], y_final - anc[1]), k, size)


def d01():
    """layout map: every electronics module where it sits, 3/4 view from the +Y (electronics) side, tunnel see-through."""
    base = G(BASE + SPLICE + FEET)
    rest = [n for n in STRUCT + SAD23 + BOX + BAL + PRINTS + ["M24 Sting"] if n not in BASE + SPLICE + FEET]
    xr = X(rest)
    for o in xr:
        o.alpha = 0.13
    el = O([n for n in ELEC if n in S.inst])
    for o in el:
        if o.name.startswith("R07"):
            o.alpha = 0.3                                     # LCD see-through: the ESP32 sits under it
    panel = S.obj("M23 Control panel", ghost=True, fit=False)
    panel.alpha = 0.22
    view = (0.12, 1.0, 1.3)
    fp = np.array([[-20, -110, 0], [670, 130, 0], [-20, 130, 0], [670, -110, 0], [-3, -88, 208], [592, -73, 194], [-20, 135, -75], [670, 135, -75]])
    im, cam, a = R(base + xr + el + [panel], view=view, size=(1600, 1000), fit_pts=fp, margin=0.0)

    def c(n, d=(0, 0, 0)):
        return centre([n]) + np.asarray(d, float)
    front = [(c("R10 DC jack screw-terminal adapter"), "12 V DC jack (J1)", "buy"),
             (c("R24 Perfboard 70 x 50", (0, 12, 0)), "12 V perfboard: fuse F1,\ndiode D1, C1 100 µF,\nfan header J2", "buy"),
             (c("R12 LM2596 buck module"), "LM2596 buck (U2)\nset to 5.00 V", "buy"),
             (c("R13 INA219 module"), "INA219 fan\nmeter (U7)", "buy"),
             (c("R06 Breadboard 830-pt", (-40, 20, 0)), "breadboard 830", "buy"),
             (c("R16 Logic level converter BSS138 4-ch"), "level\nconverter (U3)", "buy"),
             (c("R09 Power switch"), "power switch\n(on panel M23)", "buy"),
             (c("R08 Speed knob", (0, 10, 0)), "speed knob\n(on panel M23)", "buy")]
    d01_row(a, cam, front, 900)

    def at(p, t, xy, kind="buy"):                             # label box centred at final-px xy (canvas before the trim)
        anc = cam.p(p) / cam.ss
        a.label(p, t, (xy[0] - anc[0], xy[1] - anc[1]), kind, D01_FONT)
    at(np.array([348.0, 116.0, 86.0]), "LCD 16x2 + I2C (DS1)\non panel M23 (HOLD)", (1120, 625), "warn")     # top of the LCD
    at(np.array([318.0, 99.0, 25.5]), "ESP32 DevKit (U1)\n(under the LCD)", (1120, 760))                     # its visible front edge
    at(c("R15 MPU6050 GY-521"), "MPU6050 (U6)\non saddle S5", (110, 420))
    at(c("R12 LM2596 buck #2 (U9, optional SG90 supply 5.0 V)"), "LM2596 #2 (U9)\noptional", (525, 610))
    at(c("R14 BMP280 #2 (U10, 0x77) in the balance box"), "BMP280 #2 (U10, 0x77)\ninside the balance box", (670, 465))
    at(c("R04 HX711 module"), "HX711 (U4)\ninside the balance box", (975, 520))
    at(c("R14 BMP280 module"), "BMP280 #1 (U5, 0x76)\nin pod P10 on the +Y wall", (1460, 330))
    a.flow((120, 118, 3), (1, 0, 0), 130)
    a.tag((250, 75), "Seen from the +Y (electronics) side.\nTunnel drawn see-through.", "note", 15)
    return save("d01", finish(im))


ALL = [a02, a03, a04, a05, a06, a07, a08, a09, a10, a11, a12, a13, a14, a15, where_laser, map_sections, hero, where_prints, b03,
       c01, c02, c03, c04, c05, c06, c07, c08, c09, c10, c11, d01]


def thumbs():
    for pid in sorted(sc.PARTS):
        if pid[0] in "MP" or pid in ("R03", "R01", "M24"):
            part_thumb(pid)
    for k in ("m3x12", "m3x10", "m3x8", "m3x12s", "m4x35", "m4x12", "nut3", "nut4", "washer3", "rwasher4", "insert", "foot", "rod",
              "straw", "net", "bmp280", "hx711", "gy521", "ntc", "paper"):
        hw_thumb(k)


if __name__ == "__main__":
    want = sys.argv[1:]
    if not want or "thumbs" in want:
        thumbs()
    for f in ALL:
        if not want or f.__name__ in want:
            import time
            t = time.time()
            f()
            print(f.__name__, "%.1f s" % (time.time() - t), flush=True)
