"""Laser-cut parts guide (R3.2): identify every cut MDF / acrylic piece, its sheet, where it goes, its drawing, re-cut info.

    python make_laser_parts_guide.py            -> renders pictures + PDF + coverage checklist
    python make_laser_parts_guide.py --pdf      -> PDF + checklist only, reusing the rendered pictures
    python make_laser_parts_guide.py --render M01 M08   -> re-render only those parts (main + where pictures)

Sheet maps are drawn straight from the ready-to-cut DXFs (02_Laser_Cutting/READY_TO_CUT_R3.2); piece IDs come from
the labelled source nests (same coordinates) + a size check. Part outlines for the at-a-glance and 1:1 pages come
from the individual DXFs. 3D pictures are rendered from design/tunnel_spec.json (same geometry as the DXFs).
The dimensioned drawing sheets (99_Source_Files/Drawings_PDF/ENR206_R3.2_Simple_Drawings.pdf) are embedded as vector.
Every dimension carries its unit (mm).
"""
import csv
import re
import sys
import time
from pathlib import Path

import ezdxf
import numpy as np
import pymupdf
from ezdxf import path as dxfpath
from ezdxf.addons import text2path
from PIL import Image
from reportlab.lib.colors import Color
from reportlab.pdfgen.canvas import FILL_EVEN_ODD
from shapely.geometry import Point, Polygon, box as sbox
from shapely.ops import polylabel

sys.path.insert(0, str(Path(__file__).resolve().parent))
import scene as sc  # noqa: E402
import step_images as si  # noqa: E402
from annot import Ann, RED as RED_PX  # noqa: E402
from docstyle import (Doc, para, bullets, img, box, warn, table, wrap, PW, PH, MM, NAVY, ORANGE, ORANGE_D, INK,  # noqa: E402
                      GREY, LINE, PALE, PALE_B, WHITE)
from raster import Obj, render, finish  # noqa: E402

mm = MM
SRC = sc.ROOT                                   # 99_Source_Files
REPO = SRC.parent
LASER = REPO / "02_Laser_Cutting"
RTC = LASER / "READY_TO_CUT_R3.2"
IMG = SRC / "build" / "laser_img"
CHECK = IMG / "check"
OUTDIR = SRC / "build" / "new_docs"
OUT = LASER / "ENR206_R3.2_Laser_Cut_Parts_Guide.pdf"
COVER_MD = OUTDIR / "Laser_Guide_coverage.md"
DWG = SRC / "Drawings_PDF" / "ENR206_R3.2_Simple_Drawings.pdf"
for _d in (IMG, CHECK, OUTDIR):
    _d.mkdir(parents=True, exist_ok=True)
S = si.S

# ------------------------------------------------------------------------------------------------ colours
MDF_F = Color(0.93, 0.83, 0.67)
MDF_S = Color(0.42, 0.30, 0.16)
ACR_F = Color(0.84, 0.93, 0.99)
ACR_S = Color(0.13, 0.40, 0.60)
OFF_F = Color(0.93, 0.93, 0.94)
OFF_S = Color(0.62, 0.62, 0.65)
ENG_C = Color(0.12, 0.38, 0.85)
SHEET_F = Color(0.975, 0.975, 0.98)
HI_RGB = (0.96, 0.52, 0.13)
ACR_RGB = (0.70, 0.86, 0.96)
ACR = {"M13", "M14", "M15"}

# ------------------------------------------------------------------------------------------------ cut lists
def read_csv(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


CUT_LIST = read_csv(RTC / "CUT_LIST.csv")
CL = {r["part"]: r for r in read_csv(LASER / "MDF_3mm" / "CUTTING_LIST.csv")}
CL.update({r["part"]: dict(r, acr=True) for r in read_csv(LASER / "MDF_3mm" / "acrylic_windows" / "CUTTING_LIST.csv")})


def indiv_path(pid):
    r = CL[pid]
    base = LASER / "MDF_3mm" / ("acrylic_windows" if pid in ACR else "")
    return base / r["file"]


def indiv_rel(pid):
    return "02_Laser_Cutting/MDF_3mm/" + ("acrylic_windows/" if pid in ACR else "") + CL[pid]["file"]


def fmt(v):
    return ("%.2f" % v).rstrip("0").rstrip(".")


def size_str(pid):
    a, b = [float(x) for x in CL[pid]["size_mm"].split("x")]
    return "%s x %s mm" % (fmt(a), fmt(b))


# ------------------------------------------------------------------------------------------------ DXF reading
def ent_pts(e, tol=0.15):
    return np.array([(v.x, v.y) for v in dxfpath.make_path(e).flattening(tol)], float)


def text_paths(e):
    out = []
    for p in text2path.make_paths_from_entity(e):
        for sp in p.sub_paths():
            q = np.array([(v.x, v.y) for v in sp.flattening(0.08)], float)
            if len(q) > 1:
                out.append(q)
    return out


def split_rings(rings):
    """closed rings -> list of (outer, [holes]) (holes = rings inside an outer)."""
    polys = [Polygon(r) for r in rings]
    outer_i = [i for i, p in enumerate(polys) if not any(j != i and polys[j].contains(p) for j in range(len(polys)))]
    groups = []
    for i in outer_i:
        hs = [rings[j] for j in range(len(rings)) if j not in outer_i and polys[i].contains(polys[j])]
        groups.append((rings[i], hs))
    return groups


SPEC = sc.PARTS


def spec_sig(pid):
    o = np.asarray(SPEC[pid]["outline"], float)
    w, h = o.max(0) - o.min(0)
    n = sum(1 for hh in SPEC[pid]["holes"] if hh.get("layer", "CUT") == "CUT")
    return (round(max(w, h), 1), round(min(w, h), 1), n)


def ring_sig(outer, holes):
    w, h = outer.max(0) - outer.min(0)
    return (round(max(w, h), 1), round(min(w, h), 1), len(holes))


class Sheet:
    def __init__(self, key, title, short, rtc, src, mat, row):
        self.key, self.title, self.short, self.rtc, self.src, self.mat, self.row = key, title, short, rtc, src, mat, row
        doc = ezdxf.readfile(RTC / rtc)
        rings, self.engrave = [], []
        for e in doc.modelspace():
            if e.dxf.layer == "CUT":
                rings.append(ent_pts(e))
            elif e.dxf.layer == "ENGRAVE":
                self.engrave.append(ent_pts(e))
        allowed = {}
        for tok in row["parts"].split():
            m = re.match(r"(M\d\d)x(\d+)", tok)
            allowed[m.group(1)] = int(m.group(2))
        labs = []
        if src is not None:
            for e in ezdxf.readfile(src).modelspace():
                if e.dxftype() == "TEXT" and e.dxf.layer == "LABEL_DO_NOT_CUT":
                    m = re.match(r"(M\d\d)", e.dxf.text)
                    if m:
                        labs.append((m.group(1), Point(e.dxf.insert[0], e.dxf.insert[1])))
        self.pieces = []
        for outer, holes in split_rings(rings):
            sig = ring_sig(outer, holes)
            cands = [p for p in allowed if spec_sig(p) == sig]
            if len(cands) > 1:                       # identical geometry (M05 / M06): use the source-nest label
                mat_poly = Polygon(outer, [h for h in holes])
                hit = [i for i, pt in labs if mat_poly.buffer(0.01).contains(pt) and i in cands]
                cands = hit[:1] or cands
            assert len(cands) >= 1, (key, sig)
            pid = cands[0]
            poly = Polygon(outer)
            lo, hi = outer.min(0), outer.max(0)
            c = (lo + hi) / 2
            lb = sbox(c[0] - 12, c[1] - 9, c[0] + 12, c[1] + 7)             # rough label box (mm) at 1:2
            eng = [sbox(*np.r_[q.min(0) - 2, q.max(0) + 2]) for q in self.engrave if poly.contains(Point(*q.mean(0)))]
            hit = any(lb.intersects(Polygon(h)) and not Polygon(h).contains(lb) for h in holes) or any(lb.intersects(e) for e in eng)
            if not poly.contains(Point(*c)) or hit:
                free = Polygon(outer, holes)
                for e in eng:
                    free = free.difference(e)
                if free.geom_type != "Polygon":
                    free = max(free.geoms, key=lambda g: g.area)
                lp = polylabel(free, 0.3)
                c = np.array([lp.x, lp.y])
            self.pieces.append(dict(pid=pid, outer=outer, holes=holes, lo=lo, hi=hi, lab=c, poly=poly))
        got = {}
        for p in self.pieces:
            got[p["pid"]] = got.get(p["pid"], 0) + 1
        assert got == allowed, (key, got, allowed)       # pieces on this sheet = CUT_LIST.csv
        self.parts = allowed


SHEETS = []
for _r in CUT_LIST:
    _f = _r["file"]
    m = re.search(r"MDF_sheet_(\d\d)_of_08", _f)
    if m:
        n = int(m.group(1))
        SHEETS.append(Sheet("MDF%d" % n, "MDF sheet %d of 8" % n, "MDF %d" % n, _f,
                            LASER / "MDF_3mm" / "nested" / ("NEST_A3_sheet_%02d.dxf" % n), "MDF", _r))
    elif "ACRYLIC" in _f:
        SHEETS.append(Sheet("ACR", "Clear acrylic sheet 1 of 1", "acrylic", _f,
                            LASER / "MDF_3mm" / "acrylic_windows" / "nested" / "NEST_A3_sheet_01.dxf", "ACRYLIC", _r))
COUPON_ROW = [r for r in CUT_LIST if "COUPON" in r["file"]][0]
SHEET_OF = {}
for _s in SHEETS:
    for _p in _s.parts:
        SHEET_OF.setdefault(_p, []).append(_s)


def load_coupon():
    doc = ezdxf.readfile(RTC / COUPON_ROW["file"])
    cut, eng = [], []
    for e in doc.modelspace():
        (cut if e.dxf.layer == "CUT" else eng).append(ent_pts(e))
    return cut, eng


def load_indiv(pid):
    """(outer, holes, engrave strokes) of the individual DXF (CUT + ENGRAVE text as strokes)."""
    doc = ezdxf.readfile(indiv_path(pid))
    rings, eng = [], []
    for e in doc.modelspace():
        if e.dxf.layer == "CUT":
            rings.append(ent_pts(e))
        elif e.dxf.layer == "ENGRAVE" and e.dxftype() == "TEXT":
            eng += text_paths(e)
    (outer, holes), = split_rings(rings)
    return outer, holes, eng


# ------------------------------------------------------------------------------------------------ part data
# feats: (local point (x, y, z), label, offset px) on the 3D view (part lying flat, seen from the front-left, above).
# dims: extra / replacement dimensions (p1, p2, text, offset direction) in local mm.
T = 3.0
PARTS = {
    "M01": dict(name="Base segment A", look4="2 slots + 2 holes, FLOW arrow", step="A2 (feet: A3)",
                feats=[((58, 170, T), "2 slots 3.2 x 12.2 mm\n(saddle S1 stands here)", (-170, -90)),
                       ((207.5, 180, T), "2 holes Ø3.4 mm\n(splice M04 to M02)", (150, -70))],
                look=["Middle-size base board: 220 x 240 mm.",
                      "2 slots near one edge, 2 holes Ø3.4 mm near the other.",
                      "Not M03 (150 mm wide): measure the 220 mm side.",
                      "Not M02: M02 is the biggest (320 mm), 6 slots, 10 holes."],
                where="Inlet end of the base. Saddle S1 (M19) stands in its slots. Rubber feet: the engraved + marks are on top, "
                      "so mark them through to the underside first."),
    "M02": dict(name="Base segment B", look4="biggest piece, 6 slots, 10 holes", step="A2 (P03 / P13 holes: C4)",
                feats=[((84.66, 140, T), "6 slots 3.2 x 12.2 mm\n(saddles S2, S3, S4)", (-150, -150)),
                       ((119.66, 70, T), "6 holes Ø3.4 mm in the middle:\npedestal P03 (4) + stop frame P13 (2)", (40, 150)),
                       ((307.5, 180, T), "2 holes Ø3.4 mm at each end\n(splices M04)", (140, -60))],
                look=["The biggest piece: 320 x 240 mm.",
                      "6 slots and 10 holes Ø3.4 mm.",
                      "6-hole group in the middle holds P03 and P13 (load-cell balance)."],
                where="Middle of the base, under the test section and the balance box. Joined to M01 and M03 by the M04 splices. "
                      "8 engraved + marks = rubber feet (mark them through to the underside)."),
    "M03": dict(name="Base segment C", look4="smallest base board, 2 slots + 2 holes", step="A2 (feet: A3)",
                feats=[((59.87, 155, T), "2 slots 3.2 x 12.2 mm\n(saddle S5 stands here)", (130, -110)),
                       ((12.5, 180, T), "2 holes Ø3.4 mm\n(splice M04 to M02)", (-160, -60))],
                look=["Narrowest base board: 150 x 240 mm.",
                      "2 slots in the middle, 2 holes Ø3.4 mm near one edge.",
                      "Not M01 (220 mm wide): measure the short side."],
                where="Fan end of the base. Saddle S5 (M22) stands in its slots. Rubber feet under the 2 engraved + marks "
                      "(mark them through to the underside)."),
    "M04": dict(name="Base splice plate", look4="long strip, 4 holes", step="A2",
                feats=[((37.5, 160, T), "2 holes Ø3.4 mm\nat each end", (150, -40))],
                look=["Long narrow strip 50 x 180 mm.",
                      "4 holes Ø3.4 mm: a pair at each end, 140 mm apart.",
                      "The only long strip with holes. M30 (33 x 79 mm) has none."],
                where="Glued and bolted ON TOP of each base joint (M01-M02 and M02-M03), across the seam."),
    "M05": dict(name="Flange 140 (settling / contraction)", look4="big square frame, 140 mm window", step="A5, A6, A7 (bolted: A13)",
                feats=[((0, 70, T), "window 140 x 140 mm", (60, -110)),
                       ((-80.5, 80.5, T), "8 holes Ø3.4 mm\n(161 mm apart)", (-40, -110))],
                look=["Square frame 176 x 176 mm with a 140 x 140 mm window.",
                      "8 holes Ø3.4 mm: 4 corners + 4 mid-sides.",
                      "M05 and M06 are identical: any of the 4 big frames can be M06.",
                      "Not M18 / M25: those are smaller (147 mm)."],
                where="Glued to both ends of the settling chamber and to the wide end of the contraction (joint J1)."),
    "M06": dict(name="Inlet retainer frame", look4="same as M05 (176 mm frame)", step="A13",
                feats=[((0, 70, T), "window 140 x 140 mm", (60, -110)),
                       ((-80.5, 80.5, T), "8 holes Ø3.4 mm\n(161 mm apart)", (-40, -110))],
                look=["Identical to M05: 176 x 176 mm frame, 140 mm window, 8 holes.",
                      "Take any one of the four big frames and write M06 on it.",
                      "It is NOT glued: it clamps the inlet screen."],
                where="Front of the inlet: clamps the inlet mesh screen against flange M05 (8 x M3 x 12, dry)."),
    "M07": dict(name="Settling chamber top / bottom", look4="70 x 146 mm, no hole", step="A5",
                feats=[((35, 110, T), "no holes", (150, -60))],
                look=["Plain 70 x 146 mm rectangle, no holes, FLOW arrow engraved.",
                      "Not M08: M08 is 70 x 140 mm and has a Ø2 mm hole.",
                      "Measure the long side: 146 mm = M07, 140 mm = M08."],
                where="Top and bottom of the settling chamber box; they cover the edges of the M08 sides."),
    "M08": dict(name="Settling chamber side", look4="70 x 140 mm, one Ø2 mm hole", step="A5 (pod P10: C2)",
                feats=[((54, 70, T), "ONE tiny Ø2 mm hole\n(pressure tap)", (150, -80), "ring")],
                look=["70 x 140 mm with ONE tiny Ø2 mm hole + FLOW arrow.",
                      "Not M07: M07 is 146 mm long and has no hole.",
                      "Do not sand or file the Ø2 mm hole."],
                where="Sides of the settling chamber. The FLOW arrow points downstream, so the hole is 16 mm from the J1 end "
                      "(letters may end up upside down: only the arrow counts). +Y side: pod P10 covers the hole; -Y side: tape over it."),
    "M09": dict(name="Straw corner stop", look4="tiny triangle", step="A6",
                feats=[((4, 4, T), "right-angle triangle,\n12 mm legs", (150, -120))], thk=((9, 3, 1.5), (170, -30)),
                look=["The smallest piece: a triangle with two 12 mm legs.",
                      "4 identical pieces. Easy to lose: bag them at once."],
                where="Glued in the 4 inside corners of the settling chamber, 38 mm from the inlet face. The straw pack sits on them."),
    "M10": dict(name="Contraction top / bottom", look4="trapezoid 146 -> 76 mm", step="A7",
                dims=[((0, -73, T), (168.34, -73, T), "168.34 mm long", (0, -1, 0)),
                      ((0, -73, T), (0, 73, T), "146 mm", (-1, 0, 0)),
                      ((168.34, -38, T), (168.34, 38, T), "76 mm", (1, 0, 0))],
                feats=[((60, 30, T), "no holes,\nFLOW arrow engraved", (60, -170))],
                look=["Trapezoid: wide end 146 mm, narrow end 76 mm, 168.34 mm long.",
                      "Not M11: M11 ends are 140 / 70 mm (6 mm less). Measure.",
                      "Not M16 / M17: their wide end is only about 100 mm."],
                where="Top and bottom of the contraction (140 -> 70 mm); they cover the edges of the M11 sides."),
    "M11": dict(name="Contraction side", look4="trapezoid 140 -> 70 mm", step="A7",
                dims=[((0, -70, T), (168.34, -70, T), "168.34 mm long", (0, -1, 0)),
                      ((0, -70, T), (0, 70, T), "140 mm", (-1, 0, 0)),
                      ((168.34, -35, T), (168.34, 35, T), "70 mm", (1, 0, 0))],
                feats=[((60, 30, T), "no holes,\nno engraving", (60, -170))],
                look=["Trapezoid: wide end 140 mm, narrow end 70 mm, 168.34 mm long.",
                      "Not M10: M10 ends are 146 / 76 mm and it has a FLOW arrow.",
                      "Not M17: M17 is 98.99 mm at the wide end."],
                where="The two sides of the contraction, between the M10 top and bottom."),
    "M12": dict(name="Flange 70 (test section joints)", look4="small square frame, 70 mm window", step="A7, A8, A9 (bolted: A13)",
                feats=[((0, 35, T), "window 70 x 70 mm", (40, -110)),
                       ((-45.5, 45.5, T), "4 corner holes Ø3.4 mm\n(91 mm apart)", (-60, -110))],
                look=["Square frame 106 x 106 mm, 70 x 70 mm window.",
                      "Only 4 holes Ø3.4 mm, one in each corner.",
                      "Not M20 (104 x 104 mm): M20 is a U, open at the top."],
                where="4 pieces: contraction outlet, both ends of the test section, diffuser inlet (joints J2, J3)."),
    "M13": dict(name="Test section floor", look4="clear, 140 x 76 mm, Ø8 mm hole", step="A8",
                feats=[((70, 38, T), "Ø8 mm hole in the middle\n(the sting passes here)", (160, -80))],
                look=["Clear acrylic 140 x 76 mm with one Ø8 mm hole in the middle.",
                      "Not M14: M14 is 140 x 70 mm with no hole.",
                      "Keep the protective film on until it is glued."],
                where="Floor of the test section. The Ø2 mm sting passes the Ø8 mm hole without touching."),
    "M14": dict(name="Test section side wall", look4="clear, 140 x 70 mm, no hole", step="A8 (lid blocks: C1)",
                feats=[((70, 35, T), "no holes", (150, -80))],
                look=["Clear acrylic 140 x 70 mm, no holes. 2 identical pieces.",
                      "Not M13: M13 is 6 mm wider (76 mm) with a Ø8 mm hole."],
                where="The two side walls of the test section. The P07 lid blocks are glued on their outside corners."),
    "M15": dict(name="Test section removable lid (window)", look4="clear, notched corners, 7 holes", step="A8, C1",
                feats=[((1.75, 98, T), "4 corner notches\n3.5 x 11.5 mm", (-80, -110)),
                       ((69.5, 52, T), "Ø12 mm port", (110, -150)),
                       ((24.5, 34, T), "2 holes Ø6 mm\n(probe ports)", (-110, 100)),
                       ((129.5, 7, T), "4 holes Ø3.4 mm\n(lid screws)", (90, 110))],
                thk=((139, 70, 1.5), (90, -60)),
                look=["Clear acrylic 139 x 104 mm, the only piece with notched corners.",
                      "7 holes: Ø12 mm, 2 x Ø6 mm, 4 x Ø3.4 mm.",
                      "Engraved \"LID FLOW ->\"."],
                where="Removable lid on top of the test section: 4 x M3 x 8 into the P07 blocks. Never glued."),
    "M16": dict(name="Diffuser top / bottom", look4="trapezoid 76 -> 104.99 mm", step="A9",
                dims=[((0, -52.5, T), (166.34, -52.5, T), "166.34 mm long", (0, -1, 0)),
                      ((0, -38, T), (0, 38, T), "76 mm", (-1, 0, 0)),
                      ((166.34, -52.5, T), (166.34, 52.5, T), "104.99 mm", (1, 0, 0))],
                feats=[((100, 30, T), "no holes,\nFLOW arrow engraved", (60, -170))],
                look=["Trapezoid: narrow end 76 mm, wide end 104.99 mm, 166.34 mm long.",
                      "Not M17: M17 ends are 70 / 98.99 mm (6 mm less). Measure.",
                      "Not M10: M10 wide end is 146 mm."],
                where="Top and bottom of the diffuser (70 -> 99 mm); they cover the edges of the M17 sides."),
    "M17": dict(name="Diffuser side", look4="trapezoid 70 -> 98.99 mm", step="A9",
                dims=[((0, -49.5, T), (166.34, -49.5, T), "166.34 mm long", (0, -1, 0)),
                      ((0, -35, T), (0, 35, T), "70 mm", (-1, 0, 0)),
                      ((166.34, -49.5, T), (166.34, 49.5, T), "98.99 mm", (1, 0, 0))],
                feats=[((100, 30, T), "no holes,\nno engraving", (60, -170))],
                look=["Trapezoid: narrow end 70 mm, wide end 98.99 mm, 166.34 mm long.",
                      "Not M16: M16 ends are 76 / 104.99 mm and it has a FLOW arrow.",
                      "Not M11: M11 wide end is 140 mm."],
                where="The two sides of the diffuser, between the M16 top and bottom."),
    "M18": dict(name="Flange 98.99 (diffuser exit)", look4="147 mm frame, square window", step="A9 (bolted: A10, A13)",
                feats=[((49.5, 49.5, T), "98.99 mm square window,\n4 round corner reliefs Ø9 mm", (150, -100)),
                       ((-66, 66, T), "8 holes Ø3.4 mm\n(132 mm apart)", (-60, -110))],
                look=["Square frame 147 x 147 mm, square 98.99 mm window.",
                      "Window corners have round Ø9 mm reliefs (fan screw heads).",
                      "Not M25: same size, but M25 has a ROUND Ø117 mm hole.",
                      "Not M05 / M06: those are 176 mm."],
                where="Glued to the wide (exit) end of the diffuser; bolted dry to the fan plate M25."),
    "M19": dict(name="Saddle - settling chamber (S1)", look4="widest U, cradle 147 mm", step="A4",
                feats=[((0, 47, T), "cradle 147 mm wide,\n30 mm deep", (40, -150)),
                       ((60, 1.5, T), "2 tabs 12 x 3 mm", (150, 60))],
                look=["Wide, low U: 173 x 77 mm. The widest saddle.",
                      "Cradle widths: S1 147, S2/S3 77, S4 91.5, S5 121 mm.",
                      "2 tabs 12 x 3 mm on the bottom edge, no holes."],
                where="Saddle S1: stands in the 2 slots of base M01 and holds the settling chamber."),
    "M20": dict(name="Saddle - test section (S2 / S3)", look4="tall U, narrow cradle, Ø6 mm hole", step="A11 (dry fit), C7",
                feats=[((0, 82, T), "cradle 77 mm wide,\n22 mm deep", (60, -140)),
                       ((0, 53.3, T), "Ø6 mm hole\n(stop-screw access)", (-160, 30), "ring"),
                       ((30, 1.5, T), "2 tabs 12 x 3 mm", (150, 60))],
                look=["Tall U, 104 x 104 mm, narrow 77 mm cradle.",
                      "The only saddle with a hole (Ø6 mm).",
                      "Not M12 (106 x 106 mm): M12 is a closed frame."],
                where="Saddles S2 and S3 under the test section. They are also the end walls of the balance box. "
                      "Fitted late (after the balance), not in A4."),
    "M21": dict(name="Saddle - diffuser (S4)", look4="U, cradle 91.5 mm", step="A4",
                feats=[((0, 74.75, T), "cradle 91.5 mm wide,\n24 mm deep", (40, -150)),
                       ((38, 1.5, T), "2 tabs 12 x 3 mm", (150, 60))],
                look=["U shape 118.5 x 98.75 mm, cradle 91.5 mm wide.",
                      "No hole. Not M20: M20 cradle is 77 mm and it has a hole."],
                where="Saddle S4: stands in the M02 slots near the fan end and holds the diffuser."),
    "M22": dict(name="Saddle - fan (S5)", look4="U, cradle 121 mm", step="A4 (MPU plate P09: C9)",
                feats=[((0, 60, T), "cradle 121 mm wide,\n25 mm deep", (40, -150)),
                       ((45, 1.5, T), "2 tabs 12 x 3 mm", (150, 60))],
                look=["U shape 144 x 85 mm, cradle 121 mm wide.",
                      "No hole. Not M19: M19 is wider (173 mm, cradle 147 mm)."],
                where="Saddle S5: stands in the 2 slots of base M03 under the fan end."),
    "M25": dict(name="Fan mounting plate", look4="147 mm square, big round hole", step="A10 (bolted: A13)",
                feats=[((-41.4, -41.4, T), "round hole Ø117 mm", (-150, 40)),
                       ((52.5, 52.5, T), "4 holes Ø4.3 mm\n(fan screws, 105 mm apart)", (150, -50)),
                       ((-66, 66, T), "8 holes Ø3.4 mm\n(132 mm apart)", (-60, -110))],
                look=["147 x 147 mm square with a big ROUND Ø117 mm hole.",
                      "4 holes Ø4.3 mm (fan) + 8 holes Ø3.4 mm (flange).",
                      "Not M18: M18 has a square window."],
                where="The fan is screwed to it (4 x M4 x 35), then it bolts to flange M18 at the diffuser exit."),
    "M28": dict(name="Balance box side", look4="67 x 79 mm, Ø6 mm hole", step="A11 (dry fit), C7",
                feats=[((55, 39.5, T), "Ø6 mm cable hole,\n12 mm from the edge", (150, -80), "ring")],
                look=["67 x 79 mm with one Ø6 mm hole near one edge. 2 pieces.",
                      "Not M30: M30 is the same height but 33 mm wide, no hole."],
                where="The two side walls of the balance box under the test section. +Y: cable hole used. -Y: tape over the hole."),
    "M29": dict(name="Balance box cover (-Y extension)", look4="small stepped piece", step="A11 (dry fit), C8",
                feats=[((36.5, 40, T), "step: narrow part 66.4 mm wide,\nwide part 73 x 33 mm", (60, -130))],
                thk=((73, 25, 1.5), (140, -60)),
                look=["Small 73 x 46.7 mm piece with a step: the only stepped shape.",
                      "No holes."],
                where="Removable cover on top of the balance box extension (-Y side). Held with tape, never glued."),
    "M30": dict(name="Balance box end plate", look4="33 x 79 mm, no hole", step="A11 (dry fit), C7",
                feats=[((16.5, 50, T), "plain: no holes", (150, -80))],
                look=["Plain 33 x 79 mm strip, no holes. 2 pieces.",
                      "Not M28: M28 is 67 mm wide and has a hole.",
                      "Not M04: M04 is 180 mm long with 4 holes."],
                where="The two end plates of the balance box extension, in line with saddles S2 and S3."),
    "M23": dict(name="Control panel - NOT CUT YET (HOLD)", look4="not cut yet", step="C10 (HOLD)", layers=("CUT", "HOLD_DO_NOT_CUT"),
                feats=[((130, 70, T), "LCD window 71 x 24 mm", (100, -140)),
                       ((60, 47, T), "Ø7.5 mm knob hole", (-60, 140)),
                       ((20, 47, T), "switch cut-out", (-160, -70))],
                look=["180 x 90 mm panel. Its cut-outs wait for the real LCD, knob and switch.",
                      "Cut later from the spare MDF, after measuring those parts."],
                where="Stands on the +Y edge of the base on two P11 brackets: power switch, speed knob, LCD."),
}
ORDER = ["M01", "M02", "M03", "M04", "M05", "M06", "M07", "M08", "M09", "M10", "M11", "M12", "M13", "M14", "M15",
         "M16", "M17", "M18", "M19", "M20", "M21", "M22", "M25", "M28", "M29", "M30"]
SHORT = {"M01": "base A", "M02": "base B", "M03": "base C", "M04": "base splice", "M05": "flange 140", "M06": "inlet frame",
         "M07": "settling top/bottom", "M08": "settling side", "M09": "straw stop", "M10": "contraction top/bot.",
         "M11": "contraction side", "M12": "flange 70", "M13": "test floor", "M14": "test side wall", "M15": "test lid",
         "M16": "diffuser top/bottom", "M17": "diffuser side", "M18": "flange 99 (exit)", "M19": "saddle S1",
         "M20": "saddle S2 / S3", "M21": "saddle S4", "M22": "saddle S5", "M25": "fan plate", "M28": "box side",
         "M29": "box cover", "M30": "box end plate"}
WVIEW = {"M23": (-0.55, 1.0, 0.7), "M08": (-0.55, -1.0, 0.75)}
FS = 21                     # label text size (px) on the 3D part views
VFLAT = (-0.5, -0.95, 1.25)


def qty(pid):
    return int(CL[pid]["qty"]) if pid in CL else 1


def is_acr(pid):
    return pid in ACR


# ------------------------------------------------------------------------------------------------ 3D pictures
def part_obj(pid):
    lay = PARTS[pid].get("layers", ("CUT",))
    V, F = sc.sheet_mesh(SPEC[pid], lay) if lay != ("CUT",) else sc.part_mesh(pid)
    return Obj(np.asarray(V, float).copy(), F, ACR_RGB if is_acr(pid) else sc.MDF, 1.0)


def engrave_strokes(pid):
    """ENGRAVE text of the individual DXF as strokes in part-local mm (z on the top face)."""
    if pid not in CL:
        return []
    o, _, e = load_indiv(pid)
    shift = np.asarray(SPEC[pid]["outline"], float).min(0) - o.min(0)       # DXF origin = outline corner
    return [q + shift for q in e]


def main_view(pid):
    d = PARTS[pid]
    o = part_obj(pid)
    lo, hi = o.V.min(0), o.V.max(0)
    ext = hi - lo
    k = 0.12 * max(ext[0], ext[1]) + 5
    fit = np.vstack([o.V, lo - [k * 1.9, k * 1.9, 0], hi + [k * 1.9, k * 0.4, 0]])
    im, cam = render([o], view=d.get("view", VFLAT), size=(1100, 820), margin=0.15, fit_pts=fit)
    a = Ann(im, cam)
    for q in engrave_strokes(pid):                                  # engraved marks, thin blue
        P = cam.p(np.column_stack([q, np.full(len(q), hi[2] + 0.05)]))
        a.d.line([tuple(p) for p in P], fill=(30, 90, 210, 255), width=3)
    dims = d.get("dims") or [((lo[0], lo[1], hi[2]), (hi[0], lo[1], hi[2]), "%s mm" % fmt(ext[0]), (0, -1, 0)),
                             ((lo[0], lo[1], hi[2]), (lo[0], hi[1], hi[2]), "%s mm" % fmt(ext[1]), (-1, 0, 0))]
    for p1, p2, t, dr in dims:
        a.dim(p1, p2, t, off3=tuple(np.asarray(dr, float) * k), size=22)
    tp, toff = d.get("thk", ((hi[0], lo[1] + 0.25 * ext[1], hi[2] / 2), (150, 70)))
    if lo[1] >= -0.01 and pid in ("M19", "M20", "M21", "M22"):        # saddles: keep clear of the tab label
        tp, toff = (hi[0], 0.75 * hi[1], hi[2] / 2), (130, -50)
    a.label(tp, "3 mm thick", toff, "part", 18)
    for f in d["feats"]:
        p, t, off = f[:3]
        ring = len(f) > 3 and f[3] == "ring"
        if ring:                                                    # small hole: red ring + leader from the ring edge
            r = 15
            a.ring(p, r, RED_PX, 3)
            pc = np.array(a.P(p))
            b = a.clamp(pc + np.array(off, float) * a.s, t, FS)
            dv = (b - pc) / max(np.linalg.norm(b - pc), 1e-6)
            a.d.line([tuple(pc + dv * (r + 2) * a.s), tuple(b)], fill=(24, 52, 92, 255), width=int(2 * a.s))
            a._text_box(tuple(b), t, size=FS, fg=(25, 25, 30, 255), bg=(255, 255, 255, 255), border=(24, 52, 92, 255))
            continue
        a.label(p, t, off, "part", FS)
    im = si.trim(finish(im), 10)
    im.save(IMG / ("%s_main.png" % pid))


def xray(im, cam, objs, view, size, fit_pts, alpha=0.75):
    from scipy import ndimage
    im2, cam2 = render(objs, view=view, size=size, fit_pts=fit_pts)
    d1, d2 = cam.extra["depth"], cam2.extra["depth"]
    sil = np.isfinite(d2)
    hid = sil & (d1 < d2 - 0.3)
    A = np.asarray(im).astype(np.float32)
    B = np.asarray(im2).astype(np.float32)
    A[hid, :3] = A[hid, :3] * (1 - alpha) + B[hid, :3] * alpha
    edge = sil & ~ndimage.binary_erosion(sil, iterations=3)
    A[edge, :3] = (150, 60, 0)
    A[edge | hid, 3] = 255
    return Image.fromarray(A.astype(np.uint8), "RGBA")


CTX_ALL = si.STRUCT + si.SAD23 + si.BOX


def where(pid):
    mine = S.by_part(pid)
    ctx = [n for n in CTX_ALL if n not in mine]
    g = si.G(ctx, fit=True)
    p = si.O(mine)
    for o in p:
        o.color, o.alpha = HI_RGB, 1.0
    view, size = WVIEW.get(pid, (-0.55, -1.0, 0.75)), (1200, 760)
    fp = np.concatenate([o.V for o in g] + [o.V for o in p])
    im, cam = render(g + p, view=view, size=size, fit_pts=fp, margin=0.03)
    im = xray(im, cam, p, view, size, fp)
    a = Ann(im, cam)
    for o in p:
        c = (o.V.min(0) + o.V.max(0)) / 2
        pts = cam.p(o.V) / cam.ss
        r = float(np.clip(0.5 * max(np.ptp(pts[:, 0]), np.ptp(pts[:, 1])) + 10, 28, 70))
        a.ring(c, r, RED_PX, 5)
    im = si.trim(finish(im))
    im.save(IMG / ("%s_where.png" % pid))


def where_laser():
    """exploded map of every laser part, each labelled with its ID (copy of step_images.where_laser + M09 x-ray)."""
    ex = {"Base and supports": (0, 0, -150), "Settling chamber": (-60, 0, 0), "Contraction": (-20, 0, 0), "Test section": (20, 0, 0),
          "Diffuser": (60, 0, 0), "Fan stack": (100, 0, 0), "Force balance": (0, -90, -75)}
    names = [n for n in si.STRUCT + si.SAD23 + si.BOX if S.inst[n]["part"].startswith("M") or n in ("R01 Fan P12 Pro",)]
    objs, sh = [], {}
    for n in names:
        g = S.inst[n]["group"]
        d = np.array(ex.get(g, (0, 0, 0)), float)
        if n in si.SAD1 + si.SAD23 + si.BASE + si.SPLICE:
            d = np.array(ex["Base and supports"], float)
        if n in si.BOX:
            d = np.array(ex["Base and supports"], float) + [0, -20, 0]
        if n == "M15 Test lid":
            d = d + [0, 0, 90]
        if n == "M06 Inlet retainer":
            d = d + [-45, 0, 0]
        sh[n] = d
        objs.append(S.obj(n).moved(d))
    view, size = (-0.55, -1.0, 0.7), (1600, 1000)
    fp = np.concatenate([o.V for o in objs])
    im, cam = render(objs, view=view, size=size, fit_pts=fp)
    stops = [o.copy(color=HI_RGB, alpha=1.0) for o in objs if o.name in si.STOPS]
    im = xray(im, cam, stops, view, size, fp, alpha=0.9)
    a = Ann(im, cam)
    lab = [("M06 Inlet retainer", (-70, 0)), ("M05 settling inlet", (-20, -70)), ("M07 Settling top", (-40, -110)),
           ("M08 Settling side -Y", (-140, 40)), ("M05 contraction inlet", (20, -170)), ("M10 top", (-10, -120)), ("M11 side -Y", (-80, 90)),
           ("M12 contraction outlet", (-30, -150)), ("M13 Test floor", (40, 140)), ("M14 Test side -Y", (-50, 100)),
           ("M15 Test lid", (-60, -60)), ("M12 test outlet", (30, -130)), ("M16 top", (-20, -110)), ("M17 side -Y", (-30, 110)),
           ("M18 diffuser exit", (20, -130)), ("M25 Fan plate", (50, -90)), ("M19 Saddle S1", (-60, -60)), ("M20 Saddle S2", (-90, -40)),
           ("M21 Saddle S4", (40, -60)), ("M22 Saddle S5", (60, -40)), ("M01 Base segment A", (40, 60)), ("M02 Base segment B", (0, 75)),
           ("M03 Base segment C", (30, 60)), ("M04 Splice X200", (-30, 70)), ("M28 Balance box side -Y (moved)", (-60, 90)),
           ("M30 Box end plate S2 side", (-110, 50)), ("M29 Balance box cover", (-60, 60))]
    at = {"M06 Inlet retainer": si.pt("M06 Inlet retainer", (79, 30, 0)), "M05 settling inlet": si.pt("M05 settling inlet", (60, 79, 0)),
          "M01 Base segment A": np.array([100.0, -50, 3]), "M02 Base segment B": np.array([430.0, -60, 3]),
          "M03 Base segment C": np.array([630.0, -95, 3])}
    for n, off in lab:
        pid = S.inst[n]["part"]
        a.label(at.get(n, si.centre([n])) + sh[n], pid, off, "acr" if pid in ACR else "part", 20)
    st = si.centre(["M09 Corner stop +T"]) + sh["M09 Corner stop +T"]
    a.label(st, "M09 x4 (inside the corners)", (-120, -160), "print", 19)
    a.flow((-150, -120, 55), (1, 0, 0), 140)
    im = si.trim(finish(im))
    im.save(IMG / "where_laser.png")


def hero():
    o = si.O(CTX_ALL)
    im, cam = render(o, view=si.V_MAIN, size=(1500, 860))
    si.trim(finish(im)).save(IMG / "hero.png")


def render_parts(pids):
    for pid in pids:
        t = time.time()
        main_view(pid)
        where(pid)
        print(pid, "%.1f s" % (time.time() - t), flush=True)


# ------------------------------------------------------------------------------------------------ vector drawing helpers
def draw_rings(c, rings, X, Y, s, fill, stroke, lw=0.5, rot=False):
    """rings in mm (first = outline, rest = holes), drawn even-odd at X, Y (pt) with s pt / mm."""
    p = c.beginPath()
    for r in rings:
        q = r[:, ::-1] * [1, -1] if rot else r
        p.moveTo(X + q[0, 0] * s, Y + q[0, 1] * s)
        for x, y in q[1:]:
            p.lineTo(X + x * s, Y + y * s)
        p.close()
    c.setFillColor(fill)
    c.setStrokeColor(stroke)
    c.setLineWidth(lw)
    c.drawPath(p, fill=1, stroke=1, fillMode=FILL_EVEN_ODD)


def draw_strokes(c, strokes, X, Y, s, color=ENG_C, lw=0.35, closed=True):
    c.setStrokeColor(color)
    c.setLineWidth(lw)
    for q in strokes:
        p = c.beginPath()
        p.moveTo(X + q[0, 0] * s, Y + q[0, 1] * s)
        for x, y in q[1:]:
            p.lineTo(X + x * s, Y + y * s)
        if closed:
            p.close()
        c.drawPath(p, fill=0, stroke=1)


def idtag(c, text, x, y, size=10, fill=ORANGE, fg=WHITE, center=False):
    w = c.stringWidth(text, "Black", size) + 8
    if center:
        x -= w / 2
    c.setFillColor(fill)
    c.roundRect(x, y - 3, w, size + 5, 3, fill=1, stroke=0)
    c.setFillColor(fg)
    c.setFont("Black", size)
    c.drawString(x + 4, y + 0.5, text)
    return w


def fit_string(c, text, x, y, w, font="Body", size=8.0, min_size=5.5):
    while size > min_size and c.stringWidth(text, font, size) > w:
        size -= 0.2
    c.setFont(font, size)
    c.drawString(x, y, text)


def tickbox(c, x, y, s=8):
    c.setStrokeColor(NAVY)
    c.setLineWidth(0.8)
    c.rect(x, y, s, s, fill=0, stroke=1)


def draw_sheet(c, sh, X, Y, s, hi=None, labels=True, fs=12, show_size=True, engrave=True, frame=True, pg=None):
    """one sheet (DXF mm, origin bottom-left of the A3 sheet) at X, Y (pt), s pt per mm.
    hi = part ID to highlight (others greyed, no labels)."""
    if frame:
        c.setFillColor(SHEET_F)
        c.setStrokeColor(Color(0.7, 0.7, 0.74))
        c.setLineWidth(0.6)
        w_sheet = 420 if sh is not None and sh.mat == "MDF" else 420
        c.rect(X, Y, w_sheet * s, 297 * s, fill=1, stroke=1)
        c.setDash(3, 2)
        c.line(X + 400 * s, Y, X + 400 * s, Y + 297 * s)
        c.setDash()
    for p in sh.pieces:
        if hi is None:
            f, st = (ACR_F, ACR_S) if sh.mat == "ACRYLIC" else (MDF_F, MDF_S)
        elif p["pid"] == hi:
            f, st = ORANGE, ORANGE_D
        else:
            f, st = OFF_F, OFF_S
        draw_rings(c, [p["outer"]] + p["holes"], X, Y, s, f, st, 0.45 if s < 1.5 else 0.6)
    if engrave and hi is None:
        draw_strokes(c, sh.engrave, X, Y, s, lw=0.3 if s < 1.5 else 0.4)
    if labels and hi is None:
        label_pieces(c, sh, X, Y, s, fs, show_size, pg)


def label_pieces(c, sh, X, Y, s, fs, show_size, pg=None):
    obst = [p["poly"].buffer(1.0) for p in sh.pieces]
    small, placed = [], []
    for p in sh.pieces:
        tw = c.stringWidth(p["pid"], "Black", fs) / s
        w, h = p["hi"] - p["lo"]
        if w < tw + 2 or h < fs / s * 1.4:
            small.append(p)
            continue
        cx, cy = X + p["lab"][0] * s, Y + p["lab"][1] * s
        sz = size_str(p["pid"]) if show_size else ""
        sub = show_size and h * s > fs * 2.6 and c.stringWidth(sz, "Body", fs * 0.55) < w * s - 4
        yy = cy - fs * 0.35 + (fs * 0.42 if sub else 0)
        c.setFillColor(INK)
        c.setFont("Black", fs)
        c.drawCentredString(cx, yy, p["pid"])
        if sub:
            c.setFont("Body", fs * 0.55)
            c.setFillColor(GREY)
            c.drawCentredString(cx, yy - fs * 0.85, sz)
    # small pieces: cluster by part, one leader label per cluster
    clusters = []
    for p in small:
        for cl in clusters:
            if cl[0]["pid"] == p["pid"] and min(np.linalg.norm((q["lo"] + q["hi"]) / 2 - (p["lo"] + p["hi"]) / 2) for q in cl) < 25:
                cl.append(p)
                break
        else:
            clusters.append([p])
    for cl in clusters:
        lo = np.min([q["lo"] for q in cl], 0)
        hi = np.max([q["hi"] for q in cl], 0)
        cen = (lo + hi) / 2
        txt = cl[0]["pid"] + (" x%d" % len(cl) if len(cl) > 1 else "")
        tw = (c.stringWidth(txt, "Black", fs * 0.85) + 6) / s
        th = (fs * 0.85 + 5) / s
        best = None
        for dist in (6, 12, 20, 30):
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1), (1, -1), (-1, -1)):
                bx = (hi[0] + dist + tw / 2) if dx > 0 else (lo[0] - dist - tw / 2) if dx < 0 else cen[0]
                by = (hi[1] + dist + th / 2) if dy > 0 else (lo[1] - dist - th / 2) if dy < 0 else cen[1]
                bb = sbox(bx - tw / 2, by - th / 2, bx + tw / 2, by + th / 2)
                if bb.bounds[0] < 0 or bb.bounds[2] > 420 or bb.bounds[1] < 0 or bb.bounds[3] > 297:
                    continue
                if any(bb.intersects(o) for o in obst) or any(bb.intersects(q) for q in placed):
                    continue
                best = (bx, by, bb)
                break
            if best:
                break
        if best is None:
            best = (cen[0], hi[1] + th, sbox(0, 0, 0, 0))
        bx, by, bb = best
        placed.append(bb)
        c.setStrokeColor(INK)
        c.setLineWidth(0.5)
        for q in cl:
            qc = (q["lo"] + q["hi"]) / 2
            c.line(X + bx * s, Y + by * s, X + qc[0] * s, Y + qc[1] * s)
        c.setFillColor(WHITE)
        c.setStrokeColor(INK)
        c.roundRect(X + (bx - tw / 2) * s, Y + (by - th / 2) * s, tw * s, th * s, 2, fill=1, stroke=1)
        c.setFillColor(INK)
        c.setFont("Black", fs * 0.85)
        c.drawCentredString(X + bx * s, Y + by * s - fs * 0.3, txt)


# ------------------------------------------------------------------------------------------------ document
DPLAN = []                  # (page_no, sheet_no) of embedded drawing pages
OUTLINE = []                # (page_no, title, level)
CLIP = pymupdf.Rect(25, 25, 1165.5, 816.9)


def page(d, title, sub="", band=NAVY, big=None, level=1, bm=None, section=None):
    c = d.page(title, sub, band, big)
    if section:
        OUTLINE.append((d.n, section, 1))
    OUTLINE.append((d.n, bm or ((big + "  " if big else "") + title), level))
    return c


def slim(d, title, sub, band=NAVY, bm=None, section=None, level=2):
    d._close()
    d.n += 1
    d.open = True
    c = d.c
    h = 12 * mm
    c.setFillColor(band)
    c.rect(0, PH - h, PW, h, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.setFont("Bold", 8.6)
    c.drawRightString(PW - 12 * mm, PH - 7.9 * mm, sub)
    room = PW - 24 * mm - c.stringWidth(sub, "Bold", 8.6) - 8 * mm
    fit_string(c, title, 12 * mm, PH - 8.4 * mm, room, "Black", 14, 9)
    c.bookmarkPage("p%d" % d.n)
    if section:
        OUTLINE.append((d.n, section, 1))
    OUTLINE.append((d.n, bm or title, level))
    d.toc.append((d.n, None, title))
    return c


def dwg_page(d, sheet_no, title, sub, band=NAVY, bm=None, section=None, level=2, note=None):
    c = slim(d, title, sub, band, bm, section, level)
    top, bot = PH - 13.5 * mm, 10.5 * mm
    if note:
        c.setFillColor(GREY)
        c.setFont("Body", 7.4)
        c.drawString(12 * mm, PH - 16.3 * mm, note)
        top -= 4.2 * mm
    aw, ah = PW - 12 * mm, top - bot
    s = min(aw / CLIP.width, ah / CLIP.height)
    w, h = CLIP.width * s, CLIP.height * s
    x0 = (PW - w) / 2
    y0 = bot + (ah - h) / 2
    DPLAN.append((d.n, sheet_no, (x0, y0, x0 + w, y0 + h)))
    return s


# ------------------------------------------------------------------------------------------------ drawing set index
DSRC = pymupdf.open(DWG)
DINFO = {}
for _i, _p in enumerate(DSRC):
    _t = _p.get_text()
    _m = re.search(r"PART / DWG\s*\n\s*(.+)", _t)
    _ti = re.search(r"TITLE\s*\n\s*(.+)", _t)
    _sc = re.search(r"SCALE\s+(.+?)\s+UNITS", _t)
    DINFO[_i + 1] = dict(dwg=_m.group(1).strip(), title=_ti.group(1).strip(), scale=_sc.group(1).strip() if _sc else "")
SHEET_NO = {v["dwg"]: k for k, v in DINFO.items() if re.match(r"^[MPR]\d\d$", v["dwg"])}
GENERAL = [k for k, v in DINFO.items() if v["dwg"].startswith("ENR206")]
OTHER = [SHEET_NO[x] for x in ("M24", "R01", "R03", "R07") if x in SHEET_NO]
P_SHEETS = [k for k, v in DINFO.items() if v["dwg"].startswith("P")]
GEN_TITLE = {1: "Drawing set cover + sheet index", 2: "Whole tunnel - side and top views", 3: "Exploded view + item list",
             4: "Where the sensors go", 5: "Close-ups: balance, lid, inlet, fan, pod", 6: "Parts list (1 of 2)",
             7: "Parts list (2 of 2)", 8: "Build order"}

# ------------------------------------------------------------------------------------------------ page plan
PLAN = (["cover", "glance", "actual", "overview"] + ["sheet:" + s.key for s in SHEETS] + ["where"]
        + ["gen:%d" % k for k in GENERAL]
        + sum([["part:" + p, "pdwg:" + p] for p in ORDER + ["M23"]], []) + ["recut"] + ["oth:%d" % k for k in OTHER])
PNO = {k: i + 1 for i, k in enumerate(PLAN)}


def pg_of(pid):
    return PNO["part:" + pid]


# ------------------------------------------------------------------------------------------------ pages
def p_cover(d):
    c = page(d, "LASER-CUT PARTS GUIDE", "ENR206 wind tunnel R3.2  -  all 45 laser pieces are already cut", bm="Cover + count check")
    top = d.top()
    # left: picture + contents
    img(c, IMG / "hero.png", 10 * mm, 80 * mm, 140 * mm, top - 80 * mm + 4 * mm)
    y = 76 * mm
    c.setFillColor(ORANGE_D)
    c.setFont("Black", 11)
    c.drawString(12 * mm, y, "IN THIS GUIDE")
    y -= 15
    toc = [("All parts at a glance (one scale)", "glance", None), ("Small parts at actual size (1:1)", "actual", None),
           ("Sheet maps: which sheet, which spot", "overview", "sheet:ACR"), ("Where every part goes", "where", None),
           ("Whole-tunnel drawings (drawing sheets 1-8)", "gen:%d" % GENERAL[0], "gen:%d" % GENERAL[-1]),
           ("One page per part + its drawing (M01-M30)", "part:M01", "pdwg:M23"), ("Re-cut a part: job info", "recut", None),
           ("Other drawing sheets: M24, R01, R03, R07", "oth:%d" % OTHER[0], "oth:%d" % OTHER[-1])]
    for t, a, b in toc:
        pr = "page %d" % PNO[a] + ("-%d" % PNO[b] if b else "")
        c.setFillColor(INK)
        c.setFont("Body", 9.5)
        c.drawString(12 * mm, y, t)
        c.setFont("Bold", 9.5)
        c.drawRightString(146 * mm, y, pr)
        c.setStrokeColor(LINE)
        c.setLineWidth(0.5)
        c.line(12 * mm, y - 3.5, 146 * mm, y - 3.5)
        y -= 14.2
    warn(c, "The IDs are NOT engraved. As soon as you know a piece, write its ID in pencil on the hidden face "
            "(inside or underneath).", 12 * mm, 24 * mm, 134 * mm, 9.2)
    # right: numbers, sheets, count check
    rx, rw = 158 * mm, PW - 170 * mm
    y = top - 2
    c.setFillColor(NAVY)
    c.setFont("Black", 26)
    c.drawString(rx, y - 22, "45")
    c.setFont("Black", 12)
    c.drawString(rx + 40, y - 11, "pieces, 26 different parts")
    c.setFont("Body", 9.5)
    c.setFillColor(INK)
    c.drawString(rx + 40, y - 23, "41 x 3 mm MDF (8 sheets) + 4 x 3 mm clear acrylic (1 sheet)")
    y -= 36
    rows = [["Sheet", "Pieces", "Parts on it", "Page"]]
    for s in SHEETS:
        parts = ", ".join(p + (" x%d" % n if n > 1 else "") for p, n in s.parts.items())
        rows.append([s.short, str(sum(s.parts.values())), parts, str(PNO["sheet:" + s.key])])
    y = table(c, rows, rx, y, [20 * mm, 13 * mm, rw - 46 * mm, 13 * mm], size=8.2)
    y -= 12
    c.setFillColor(ORANGE_D)
    c.setFont("Black", 11)
    c.drawString(rx, y, "COUNT CHECK - tick when found and named")
    y -= 15
    cols = 6
    cw = rw / cols
    for j, pid in enumerate(ORDER):
        x = rx + (j % cols) * cw
        yy = y - (j // cols) * 15
        tickbox(c, x, yy - 1.5, 8)
        c.setFillColor(ACR_S if is_acr(pid) else INK)
        c.setFont("Bold", 8.6)
        c.drawString(x + 12, yy, "%s x%d" % (pid, qty(pid)))
    y -= (len(ORDER) + cols - 1) // cols * 15 + 2
    y = para(c, "Blue IDs = clear acrylic. Not laser cut yet: M23 control panel (HOLD, page %d)." % PNO["part:M23"],
             rx, y, rw, "Body", 8.4, color=GREY) - 8
    # how to identify a piece
    steps = ["Find its shape on page %d (all parts, one scale) or on its sheet map (pages %d-%d)."
             % (PNO["glance"], PNO["sheet:MDF1"], PNO["sheet:ACR"]),
             "Look-alikes differ by 6 mm (M07 / M08, M10 / M11, M16 / M17): measure with a ruler or calipers.",
             "Check it on its part page, pencil the ID on it, tick it above, bag it by section (page %d)." % PNO["where"]]
    bh = 31 + sum(len(wrap(c, t, "Body", 9.0, rw - 20)) * 9.0 * 1.3 + 5 for t in steps) + 4
    box(c, rx - 3 * mm, y - bh, rw + 3 * mm, bh, PALE)
    c.setFillColor(ORANGE_D)
    c.setFont("Black", 11)
    c.drawString(rx, y - 15, "HOW TO NAME A PIECE")
    yy = y - 31
    for i, t in enumerate(steps):
        c.setFillColor(NAVY)
        c.circle(rx + 6, yy + 3, 6.5, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 8.5)
        c.drawCentredString(rx + 6, yy, str(i + 1))
        yy = para(c, t, rx + 17, yy, rw - 20, "Body", 9.0) - 5


def glance_layout():
    rows = [[("M02", 0), ("M01", 0), ("M03", 0), ("M05", 0), ("M06", 0)],
            [("M25", 0), ("M18", 0), ("M10", 0), ("M11", 0), ("M16", 0), ("M17", 0)],
            [("M04", 1), ("M19", 0), ("M22", 0), ("M21", 0), ("M20", 0), ("M12", 0), ("M15", 0)],
            [("M13", 0), ("M14", 0), ("M07", 1), ("M08", 1), ("M28", 0), ("M30", 0), ("M29", 0), ("M09", 0)]]
    return rows


INDIV = {}


def indiv(pid):
    if pid not in INDIV:
        o, h, e = load_indiv(pid)
        lo = o.min(0)
        INDIV[pid] = ([o - lo] + [q - lo for q in h], [q - lo for q in e])
    return INDIV[pid]


def piece_wh(pid, rot):
    r = indiv(pid)[0][0]
    w, h = r.max(0) - r.min(0)
    return (h, w) if rot else (w, h)


def p_glance(d):
    c = page(d, "ALL LASER PARTS - at a glance", "26 parts, 45 pieces, all drawn to ONE scale (1:6)", bm="All parts at a glance", level=2,
             section="Find a piece")
    c.setFillColor(INK)
    c.setFont("Body", 9.5)
    c.drawString(12 * mm, PH - 26.5 * mm, "Seen from the top, all to the same scale. Brown = 3 mm MDF, blue = clear acrylic. "
                                         "Look-alikes sit side by side: measure them.")
    s = MM / 6.0
    bx = PW - 12 * mm - 50 * s
    c.setFillColor(INK)
    c.rect(bx, PH - 27.6 * mm, 50 * s, 1.6 * mm, fill=1, stroke=0)
    c.setFont("Bold", 7.5)
    c.drawRightString(bx - 3, PH - 27.4 * mm, "50 mm at 1:6")
    rows = glance_layout()
    tx = 33                       # text block height (pt) under each drawing
    ytop = PH - 30.5 * mm
    gap_y = 2.6 * mm
    for row in rows:
        hmax = max(piece_wh(p, r)[1] for p, r in row) * s
        cws = [max(piece_wh(p, r)[0] * s + 8, 30 * mm) for p, r in row]
        gx = (PW - 24 * mm - sum(cws)) / (len(row) - 1) if len(row) > 1 else 0
        x = 12 * mm
        ch = hmax + tx + 8
        for (pid, rot), cw in zip(row, cws):
            c.setStrokeColor(LINE)
            c.setFillColor(WHITE)
            c.setLineWidth(0.8)
            c.roundRect(x, ytop - ch, cw, ch, 5, fill=1, stroke=1)
            w, h = piece_wh(pid, rot)
            rings, eng = indiv(pid)
            px = x + (cw - w * s) / 2
            py = ytop - 5 - hmax + (hmax - h * s) / 2
            if rot:
                rr = [np.column_stack([q[:, 1], -q[:, 0]]) for q in rings]
                lo = rr[0].min(0)
                rr = [q - lo for q in rr]
                ee = [np.column_stack([q[:, 1], -q[:, 0]]) - lo for q in eng]
            else:
                rr, ee = rings, eng
            f, st = (ACR_F, ACR_S) if is_acr(pid) else (MDF_F, MDF_S)
            draw_rings(c, rr, px, py, s, f, st, 0.5)
            draw_strokes(c, ee, px, py, s, lw=0.25, closed=False)
            yb = ytop - ch
            idtag(c, pid, x + 5, yb + 25, 9.5, fill=ACR_S if is_acr(pid) else ORANGE)
            c.setFillColor(NAVY)
            c.setFont("Black", 10)
            c.drawRightString(x + cw - 5, yb + 25.5, "x%d" % qty(pid))
            c.setFillColor(INK)
            fit_string(c, SHORT[pid], x + 5, yb + 14, cw - 10, "Bold", 7.4)
            c.setFillColor(GREY)
            fit_string(c, "%s  -  page %d" % (size_str(pid), pg_of(pid)), x + 5, yb + 5, cw - 10, "Body", 6.8)
            x += cw + gx
        ytop -= ch + gap_y
    assert ytop + gap_y > 11 * mm, "glance page overflow %.1f mm" % ((ytop + gap_y) / mm)


def p_actual(d):
    c = page(d, "SMALL PARTS AT ACTUAL SIZE (1:1)", "print at 100 % (Actual size), NOT 'fit to page'", bm="Small parts at actual size", level=2)
    para(c, "Lay each piece on its outline. Check the print first: the black bar must measure exactly 50 mm. "
            "Bigger parts: use the sizes on the glance page or measure.", 12 * mm, PH - 27 * mm, PW - 24 * mm, "Body", 9.5)
    s = MM
    rows = [[("M04", 1), ("M29", 0)], [("M28", 0), ("M30", 0), ("M09", 0)]]
    y = PH - 33 * mm
    for row in rows:
        hmax = max(piece_wh(p, r)[1] for p, r in row) * s
        x = 16 * mm
        for pid, rot in row:
            w, h = piece_wh(pid, rot)
            rings, eng = indiv(pid)
            if rot:
                rr = [np.column_stack([q[:, 1], -q[:, 0]]) for q in rings]
                lo = rr[0].min(0)
                rr = [q - lo for q in rr]
                ee = [np.column_stack([q[:, 1], -q[:, 0]]) - lo for q in eng]
            else:
                rr, ee = rings, eng
            f, st = (ACR_F, ACR_S) if is_acr(pid) else (MDF_F, MDF_S)
            draw_rings(c, rr, x, y - h * s, s, f, st, 0.8)
            draw_strokes(c, ee, x, y - h * s, s, lw=0.3, closed=False)
            tw = idtag(c, pid, x, y - hmax - 14, 10)
            c.setFillColor(NAVY)
            c.setFont("Black", 10)
            c.drawString(x + tw + 5, y - hmax - 13.5, "x%d" % qty(pid))
            c.setFillColor(INK)
            c.setFont("Bold", 8.5)
            c.drawString(x, y - hmax - 26, PARTS[pid]["name"])
            c.setFillColor(GREY)
            c.setFont("Body", 8.5)
            c.drawString(x, y - hmax - 37, size_str(pid) + ", 3 mm thick")
            lw = max(c.stringWidth(PARTS[pid]["name"], "Bold", 8.5), c.stringWidth(size_str(pid) + ", 3 mm thick", "Body", 8.5))
            x += max(w * s, lw) + 12 * mm
        y -= hmax + 17 * mm
    # 50 mm check bar in the free space at the bottom right
    bx, by = PW - 16 * mm - 50 * mm, 26 * mm
    c.setFillColor(INK)
    c.rect(bx, by, 50 * mm, 2.4 * mm, fill=1, stroke=0)
    for t in range(0, 51, 10):
        c.rect(bx + t * mm - 0.3, by - 1.6 * mm, 0.6, 1.6 * mm, fill=1, stroke=0)
    c.setFont("Bold", 8.5)
    c.drawString(bx, by + 4 * mm, "this bar = 50 mm")


def p_overview(d):
    c = page(d, "ALL 9 SHEETS ON ONE PAGE", "find the shape, then turn to that sheet's page", bm="All 9 sheets on one page", level=2)
    s = MM / 7.0
    cw, ch = 420 * s, 297 * s
    cols = 4
    gx = (PW - 24 * mm - cols * cw) / (cols - 1)
    items = SHEETS + ["coupon", "legend"]
    ytop = PH - 27 * mm
    for i, it in enumerate(items):
        col, row = i % cols, i // cols
        x = 12 * mm + col * (cw + gx)
        yt = ytop - row * (ch + 13 * mm)
        if it == "legend":
            box(c, x, yt - ch - 10, cw, ch + 10, PALE)
            yy = para(c, "HOW TO USE", x + 8, yt - 14, cw - 16, "Black", 10, color=ORANGE_D)
            bullets(c, ["Lay the pieces out by shape.", "Match each shape to a sheet on this page.",
                        "Turn to that sheet's page: every piece has its ID.", "Pencil the ID on the hidden face."],
                    x + 8, yy - 2, cw - 16, 8.3, 2)
            continue
        if it == "coupon":
            cut, eng = load_coupon()
            c.setFillColor(INK)
            c.setFont("Black", 9)
            c.drawString(x, yt - 8, "Test coupon (cut first)")
            c.setFont("Body", 7.5)
            c.setFillColor(GREY)
            c.drawString(x, yt - 17, "offcut 100 x 60 mm  -  page %d" % PNO["recut"])
            s2 = MM / 2.0
            draw_rings(c, [np.array([[0, 0], [100, 0], [100, 60], [0, 60]], float)], x + 4, yt - ch, s2, SHEET_F, Color(0.7, 0.7, 0.74), 0.6)
            for g in split_rings(cut):
                draw_rings(c, [g[0]] + g[1], x + 4, yt - ch, s2, MDF_F, MDF_S, 0.5)
            draw_strokes(c, eng, x + 4, yt - ch, s2, lw=0.25)
            c.setFont("Body", 6.8)
            c.drawString(x + 4, yt - ch - 9, "drawn at 1:2")
            continue
        sh = it
        c.setFillColor(INK)
        c.setFont("Black", 9)
        c.drawString(x, yt - 8, sh.title)
        c.setFont("Bold", 9)
        c.setFillColor(NAVY)
        c.drawRightString(x + cw, yt - 8, "page %d" % PNO["sheet:" + sh.key])
        draw_sheet(c, sh, x, yt - 11 - ch, s, labels=True, fs=7.2, show_size=False, engrave=False)


def p_sheet(d, sh):
    n = sum(sh.parts.values())
    c = page(d, sh.title.upper(), "%s  -  %d pieces  -  drawn at 1:2" % ("3 mm MDF" if sh.mat == "MDF" else "3 mm CLEAR acrylic", n),
             bm=sh.title, section="Sheet maps (one page per sheet)" if sh is SHEETS[0] else None, level=2)
    s = MM / 2.0
    X, Y = 12 * mm, PH - 26 * mm - 297 * s
    draw_sheet(c, sh, X, Y, s, labels=True, fs=14, show_size=True)
    c.setFont("Body", 7.4)
    c.setFillColor(GREY)
    c.drawString(X, Y - 10, "A3 sheet 420 x 297 mm, parts inside the left 400 x 297 mm (dashed line). Blue = engraved marks. "
                            "Same layout as the cut file.")
    c.drawString(X, Y - 19, "File: 02_Laser_Cutting/READY_TO_CUT_R3.2/%s" % sh.rtc)
    # right column
    rx = X + 420 * s + 7 * mm
    rw = PW - 12 * mm - rx
    y = PH - 28 * mm
    rows = [["", "ID", "Name", "Qty", "Page"]]
    for pid, k in sh.parts.items():
        rows.append(["", pid, PARTS[pid]["name"], "%d" % k, "%d" % pg_of(pid)])
    y0 = y
    y = table(c, rows, rx, y, [5 * mm, 10 * mm, rw - 31 * mm, 7 * mm, 9 * mm], size=7.8)
    # tick boxes in the first column
    yy = y0
    for i, r in enumerate(rows):
        h = max(len(wrap(c, str(t), "Body", 7.8, w - 6)) for t, w in zip(r, [5 * mm, 10 * mm, rw - 31 * mm, 7 * mm, 9 * mm])) * 7.8 * 1.25 + 5
        if i > 0:
            tickbox(c, rx + 3, yy - h / 2 - 3.2, 7)
        yy -= h
    y -= 14
    for t in ("sheet cut", "all %d pieces counted" % n, "ID pencilled on every piece"):
        tickbox(c, rx, y - 1.5, 8)
        c.setFillColor(INK)
        c.setFont("Body", 8.6)
        c.drawString(rx + 12, y, t)
        y -= 13
    notes = SHEET_NOTES.get(sh.key, [])
    if notes:
        y -= 6
        c.setFillColor(ORANGE_D)
        c.setFont("Black", 9.5)
        c.drawString(rx, y, "WATCH OUT")
        y = bullets(c, notes, rx, y - 12, rw, 8.2, 2)
    y -= 8
    c.setFillColor(NAVY)
    c.setFont("Black", 9.5)
    c.drawString(rx, y, "CUT JOB")
    y -= 12
    r = sh.row
    need = r["material_needed_mm"] + (" mm" if re.search(r"\d$", r["material_needed_mm"]) else "")
    for t in ("material: %s, %s" % (r["material"], need),
              "%s cut shapes, %s engrave shapes" % (r["cut_shapes"], r["engrave_shapes"])):
        y = para(c, t, rx, y, rw, "Body", 8.0, color=GREY) - 1


SHEET_NOTES = {
    "MDF1": ["M02 is the biggest piece on any sheet."],
    "MDF2": ["M01 (220 mm) and M03 (150 mm): measure the width."],
    "MDF3": ["Both big frames here are M05."],
    "MDF4": ["M05 and M06 are identical: either frame can be M06."],
    "MDF5": ["M10 (146 / 76 mm ends) vs M16 (104.99 / 76 mm ends)."],
    "MDF6": ["4 tiny M09 triangles: 1 left of M12, 3 above M20. Bag them now.",
             "M11 (140 / 70 mm ends) vs M17 (98.99 / 70 mm ends)."],
    "MDF7": ["M18 (square window) vs M25 (round Ø117 mm hole).", "M16 vs M17: the ends differ by 6 mm."],
    "MDF8": ["M07 (70 x 146 mm, no hole): do not mix with M08 (sheets 4 and 7)."],
    "ACR": ["Keep the film on.", "M13 has the Ø8 mm hole; the 2 x M14 have none."],
}


def p_where(d):
    c = page(d, "WHERE EVERY LASER PART GOES", "exploded view, sections pulled apart; FLOW = air direction",
             bm="Where every part goes")
    top = d.top()
    img(c, IMG / "where_laser.png", 10 * mm, 40 * mm, PW - 20 * mm, top - 40 * mm + 6 * mm)
    bags = [("BASE", "M01, M02, M03, M04 x2"), ("SETTLING", "M05 x3, M06, M07 x2, M08 x2, M09 x4"),
            ("CONTRACTION", "M10 x2, M11 x2"), ("TEST SECTION", "M12 x4, M13, M14 x2, M15"),
            ("DIFFUSER + FAN", "M16 x2, M17 x2, M18, M25"), ("SADDLES + BOX", "M19, M20 x2, M21, M22, M28 x2, M29, M30 x2")]
    c.setFillColor(ORANGE_D)
    c.setFont("Black", 10)
    c.drawString(12 * mm, 35 * mm, "SORT INTO 6 BAGS (assembly manual step A1)")
    bw = (PW - 24 * mm - 5 * 3 * mm) / 6
    for i, (t, items) in enumerate(bags):
        x = 12 * mm + i * (bw + 3 * mm)
        box(c, x, 12 * mm, bw, 19 * mm, PALE)
        c.setFillColor(NAVY)
        c.setFont("Black", 9)
        c.drawString(x + 6, 12 * mm + 19 * mm - 12, "%d  %s" % (i + 1, t))
        para(c, items, x + 6, 12 * mm + 19 * mm - 24, bw - 12, "Body", 8.2)


def p_gen(d, k):
    first = k == GENERAL[0]
    note = ("Drawing sheets fold into this guide: sheets 1-8 here, each M-part sheet after its part page, "
            "M24 / R01 / R03 / R07 at the end; P-part sheets are in the Printed Parts ID Guide.") if first else None
    dwg_page(d, k, "DRAWING SHEET %d - %s" % (k, GEN_TITLE.get(k, DINFO[k]["title"])),
             "reduced from A3: read the mm values", NAVY,
             bm="Sheet %d  %s" % (k, GEN_TITLE.get(k, DINFO[k]["title"])), section="Whole-tunnel drawings" if first else None,
             note=note)


def p_part(d, pid):
    dd = PARTS[pid]
    hold = pid == "M23"
    q = qty(pid)
    shs = SHEET_OF.get(pid, [])
    mat = "3 mm CLEAR acrylic" if is_acr(pid) else "3 mm MDF"
    if shs and shs[0].mat == "ACRYLIC":
        where_sh = "acrylic sheet"
    elif shs:
        where_sh = ("MDF sheet " if len(shs) == 1 else "MDF sheets ") + " + ".join(s.short.replace("MDF ", "") for s in shs)
    else:
        where_sh = "not cut yet"
    size = size_str(pid) if pid in CL else "180 x 90 mm"
    band = ACR_S if is_acr(pid) else (Color(0.45, 0.45, 0.5) if hold else ORANGE)
    sub = "%s x 3 mm  |  %s  |  %s  |  look for: %s" % (size.replace(" mm", ""), mat, "cut on " + where_sh, dd["look4"])
    if hold:
        sub = "180 x 90 x 3 mm  |  3 mm MDF  |  NOT in the cut job: cut later from the spare MDF"
    c = page(d, dd["name"], sub, band=band, big=pid, bm="%s  %s" % (pid, dd["name"]),
             section="Parts M01-M30 (one page each + drawing)" if pid == ORDER[0] else None, level=2)
    c.setFillColor(WHITE)
    c.roundRect(PW - 44 * mm, PH - 20 * mm, 32 * mm, 16 * mm, 5, fill=1, stroke=0)
    c.setFillColor(band)
    c.setFont("Black", 22)
    c.drawCentredString(PW - 28 * mm, PH - 15 * mm, "x%d" % q if not hold else "x1")
    c.setFont("Bold", 7)
    c.drawCentredString(PW - 28 * mm, PH - 18.6 * mm, "pieces to find" if not hold else "to cut later")
    top = PH - 28 * mm
    img(c, IMG / ("%s_main.png" % pid), 8 * mm, 60 * mm, 150 * mm, top - 60 * mm + 2 * mm)
    c.setStrokeColor(LINE)
    c.setLineWidth(0.8)
    c.line(12 * mm, 57 * mm, 154 * mm, 57 * mm)
    # where on the sheet
    c.setFillColor(NAVY)
    c.setFont("Bold", 9)
    if shs:
        s = 38 * mm / 297
        x = 12 * mm
        for sh in shs:
            k = sh.parts[pid]
            draw_sheet(c, sh, x, 10 * mm, s, hi=pid, labels=False, engrave=False)
            c.setFillColor(NAVY)
            c.setFont("Bold", 8.6)
            c.drawString(x, 10 * mm + 38 * mm + 13, "CUT FROM %s" % sh.title.upper())
            c.setFont("Body", 7.5)
            c.setFillColor(GREY)
            c.drawString(x, 10 * mm + 38 * mm + 3, "x%d here (orange)  -  sheet map: page %d" % (k, PNO["sheet:" + sh.key]))
            x += 420 * s + 6 * mm
        if len(shs) == 1:
            para(c, "Re-cut file:\n" + indiv_rel(pid).replace("02_Laser_Cutting/", "02_Laser_Cutting/ ").replace("individual/", "individual/ "),
                 x + 2 * mm, 40 * mm, 154 * mm - x - 2 * mm, "Body", 7.6, color=GREY)
    else:
        c.drawString(12 * mm, 52 * mm, "NOT IN THE CUT JOB")
        para(c, "File (do not cut yet): 02_Laser_Cutting/HOLD_not_cut_yet/M23_Control_panel_HOLD.dxf. "
                "Cut it from the spare MDF once the LCD, knob (pot) and switch are in hand and measured with calipers.",
             12 * mm, 46 * mm, 140 * mm, "Body", 8.6)
    # right column
    rx, rw = 162 * mm, PW - 162 * mm - 12 * mm
    c.setFillColor(NAVY)
    c.setFont("Bold", 9)
    c.drawString(rx, top - 4, "WHERE IT GOES ON THE TUNNEL (orange, red ring)")
    img(c, IMG / ("%s_where.png" % pid), rx, top - 72 * mm, rw, 66 * mm)
    y = top - 76 * mm
    box(c, rx - 3 * mm, 12 * mm, rw + 5 * mm, y - 12 * mm + 3 * mm, PALE)
    c.setFillColor(ORANGE_D)
    c.setFont("Black", 11)
    c.drawString(rx, y - 6, "HOW TO RECOGNISE IT")
    y -= 19
    y = bullets(c, dd["look"], rx, y, rw, 9.0, 2.5)
    y -= 5
    c.setFillColor(ORANGE_D)
    c.setFont("Black", 11)
    c.drawString(rx, y, "WHERE IT GOES")
    y -= 13
    y = para(c, dd["where"], rx, y, rw, "Body", 9.0) - 4
    y = para(c, "Assembly manual step %s (01_START_HERE)." % dd["step"], rx, y, rw, "Bold", 8.6, color=NAVY) - 2
    if len(shs) != 1 and shs:
        y = para(c, "Re-cut file: " + indiv_rel(pid), rx, y, rw, "Body", 7.6, color=GREY) - 2
    para(c, "Drawing with every size: next page (drawing sheet %d)." % SHEET_NO[pid], rx, y, rw, "Body", 8.4, color=GREY)


def p_pdwg(d, pid):
    k = SHEET_NO[pid]
    band = ACR_S if is_acr(pid) else (Color(0.45, 0.45, 0.5) if pid == "M23" else ORANGE)
    mat = ("Title block says acrylic (that is the all-acrylic build): this build cuts %s from 3 mm MDF." % pid) \
        if not is_acr(pid) else ""
    note = "Reduced from A3, so the title-block SCALE no longer applies: read the mm values. " + mat
    dwg_page(d, k, "%s  %s - DRAWING" % (pid, PARTS[pid]["name"].split(" - NOT")[0]), "drawing sheet %d / 52  -  all sizes in mm" % k,
             band, bm="%s drawing (sheet %d)" % (pid, k), level=3, note=note)


def p_oth(d, k):
    v = DINFO[k]
    what = {"M24": "cut from Ø2 mm rod stock (not laser cut)", "R01": "bought part, reference only - do not make",
            "R03": "owned load cell, reference only", "R07": "owned LCD module, reference only"}.get(v["dwg"], "")
    dwg_page(d, k, "%s  %s" % (v["dwg"], v["title"]), "drawing sheet %d / 52  -  %s" % (k, what), Color(0.35, 0.37, 0.42),
             bm="%s  %s (sheet %d)" % (v["dwg"], v["title"], k), section="Other drawing sheets" if k == OTHER[0] else None,
             note="Not laser cut. Kept here so the whole drawing set stays in one place. Reduced from A3: read the mm values.")


def p_recut(d):
    c = page(d, "RE-CUT A PART - job info for the laser", "files in 02_Laser_Cutting  -  any CO2 laser, bed at least 400 x 300 mm",
             bm="Re-cut a part: job info")
    top = d.top()
    # 1 coupon at 1:1
    x0 = 12 * mm
    c.setFillColor(ORANGE_D)
    c.setFont("Black", 11)
    c.drawString(x0, top, "1  CUT THE TEST COUPON FIRST")
    para(c, "File 02_Laser_Cutting/READY_TO_CUT_R3.2/1_MDF_3mm/MDF_00_TEST_COUPON_cut_first.dxf: 90 x 45 mm, "
            "needs an offcut of 100 x 60 mm. Shown here at 1:1.", x0, top - 13, 128 * mm, "Body", 8.6)
    cut, eng = load_coupon()
    s = MM
    cx, cy = x0 - 5 * mm + 4 * mm, top - 19 * mm - 45 * mm
    for g in split_rings(cut):
        draw_rings(c, [g[0] - [5, 5]] + [h - [5, 5] for h in g[1]], cx, cy, s, MDF_F, MDF_S, 0.7)
    draw_strokes(c, [q - [5, 5] for q in eng], cx, cy, s, lw=0.35)
    c.setFont("Body", 7.2)
    c.setFillColor(GREY)
    c.drawString(cx + 92 * mm, cy + 40 * mm, "slots 3.0 / 3.1 / 3.2 / 3.3 / 3.4 mm")
    c.drawString(cx + 92 * mm, cy + 6 * mm, "holes Ø3.2 / 3.4 / 4.3 / 6 / 6.4 / 8 mm")
    c.drawString(cx + 92 * mm, cy + 30 * mm, "test tab (right)")
    y = cy - 10
    y = bullets(c, ["Measure the sheet thickness with calipers (design 3.0 mm). Write it down.",
                    "A strip of the same 3 mm sheet slides into the 3.2 mm slot: snug, no force.",
                    "An M3 screw passes the 3.4 mm hole, an M4 screw the 4.3 mm hole.",
                    "Too tight or too loose: change the KERF OFFSET in the laser software, never the DXF. Cut the coupon again.",
                    "Acrylic re-cut: coupon 99_Source_Files/Laser_Cutting/Acrylic_3mm/00_KERF_FIT_COUPON_Acrylic_3mm.dxf."],
                x0, y, 128 * mm, 8.9, 2.4)
    y -= 8
    c.setFillColor(ORANGE_D)
    c.setFont("Black", 11)
    c.drawString(x0, y, "WHAT IS IN 02_Laser_Cutting")
    rows = [["Folder / file", "What it is"],
            ["READY_TO_CUT_R3.2/", "The shop job: 1_MDF_3mm (coupon + 8 sheets), 2_CLEAR_ACRYLIC_3mm, "
                                   "CUT_LIST.csv"],
            ["MDF_3mm/", "Labelled sources: individual/ (1 DXF per part), nested/, acrylic_windows/, CUTTING_LIST.csv, coupon"],
            ["HOLD_not_cut_yet/", "M23 control panel: do NOT cut until the LCD, knob and switch are measured"],
            ["this PDF", "Every part, where it goes, its drawing (all DXFs re-checked: OK)"]]
    table(c, rows, x0, y - 6, [36 * mm, 92 * mm], size=7.8)
    # 2 files / 3 settings
    rx, rw = 150 * mm, PW - 162 * mm
    y = top
    c.setFillColor(ORANGE_D)
    c.setFont("Black", 11)
    c.drawString(rx, y, "2  SEND THE RIGHT FILE (DXF, 1:1, mm)")
    y = bullets(c, ["One part: 02_Laser_Cutting/MDF_3mm/individual/<ID>_....dxf (file name on each part page).",
                    "Acrylic part (M13, M14, M15): .../MDF_3mm/acrylic_windows/individual/.",
                    "A whole sheet: READY_TO_CUT_R3.2/1_MDF_3mm/MDF_sheet_NN_of_08.dxf (or 2_CLEAR_ACRYLIC_3mm/).",
                    "To the shop give only READY_TO_CUT_R3.2 (zipped: ENR206_R3.2_LASER_READY_TO_CUT.zip).",
                    "DXF will not open: PDF copies of every sheet are in _Archive_old_versions.zip (4_PDF_COPIES...). Cut each sheet ONCE.",
                    "The all-acrylic alternative build (not used) is in 99_Source_Files/Laser_Cutting/Acrylic_3mm."],
                rx, y - 14, rw, 8.9, 2.4)
    y -= 6
    c.setFillColor(ORANGE_D)
    c.setFont("Black", 11)
    c.drawString(rx, y, "3  LASER SETTINGS")
    y = bullets(c, ["Import 1:1, units mm. Parts sit in the left 400 x 297 mm of the A3 sheet.",
                    "RED = layer CUT: cut through. BLUE = layer ENGRAVE: light engrave, low power.",
                    "Never cut LABEL_DO_NOT_CUT or SHEET_EDGE_DO_NOT_CUT (individual / source files only).",
                    "Do the engrave on MDF: FLOW arrows show which way M08, base plates and lid face. "
                    "Skipped? Pencil 'FLOW ->' before removing the pieces.",
                    "Cut order is in the file: engrave, then holes, then outlines (inner first).",
                    "Acrylic: keep the protective film on until gluing.",
                    "After import check: coupon 90 x 45 mm; MDF sheet 1: M02 = 320 x 240 mm."],
                rx, y - 14, rw, 8.9, 2.4)
    y -= 6
    c.setFillColor(ORANGE_D)
    c.setFont("Black", 11)
    c.drawString(rx, y, "4  MATERIAL")
    y = bullets(c, ["3 mm MDF: 8 x A3 (420 x 297 mm) + 1 spare A3 for the coupon and re-cuts.",
                    "3 mm clear acrylic: 1 x A3 or an offcut of at least 340 x 240 mm (+ a spare if the lab has one)."],
                rx, y - 14, rw, 8.9, 2.4)
    # bottom strip: not laser cut + checks
    box(c, 12 * mm, 12 * mm, PW - 24 * mm, 19 * mm, PALE_B)
    c.setFillColor(NAVY)
    c.setFont("Black", 9.5)
    c.drawString(15 * mm, 12 * mm + 19 * mm - 12, "NOT LASER CUT")
    para(c, "M23 control panel (HOLD, page %d)  |  M24 sting rod: Ø2 mm rod cut to 48 mm (page %d)  |  straws: 529 paper straws "
            "6 x 200 mm, cut to 38 mm with a sharp blade (5 per straw, 106 straws), bundled 23 x 23 with one wrap of masking tape  |  "
            "fibreglass mesh screens  |  3D-printed parts." % (PNO["part:M23"], PNO["oth:%d" % SHEET_NO["M24"]]),
         15 * mm, 12 * mm + 19 * mm - 24, PW - 30 * mm, "Body", 8.6)


# ------------------------------------------------------------------------------------------------ build
def build_pdf():
    DPLAN.clear()
    OUTLINE.clear()
    d = Doc(OUT, "ENR206 R3.2 - Laser-cut parts guide", short="Laser-cut parts guide")   # bookmarks rewritten as a tree below
    for key in PLAN:
        n_before = d.n
        if key == "cover":
            p_cover(d)
        elif key == "glance":
            p_glance(d)
        elif key == "actual":
            p_actual(d)
        elif key == "overview":
            p_overview(d)
        elif key.startswith("sheet:"):
            p_sheet(d, [s for s in SHEETS if s.key == key[6:]][0])
        elif key == "where":
            p_where(d)
        elif key.startswith("gen:"):
            p_gen(d, int(key[4:]))
        elif key.startswith("part:"):
            p_part(d, key[5:])
        elif key.startswith("pdwg:"):
            p_pdwg(d, key[5:])
        elif key == "recut":
            p_recut(d)
        elif key.startswith("oth:"):
            p_oth(d, int(key[4:]))
        assert d.n == n_before + 1 and d.n == PNO[key], (key, d.n, PNO[key])
    d.save()
    # embed the drawing sheets (vector) + rewrite the bookmarks as a tree
    doc = pymupdf.open(OUT)
    for pno, k, (x0, y0, x1, y1) in DPLAN:
        doc[pno - 1].show_pdf_page(pymupdf.Rect(x0, PH - y1, x1, PH - y0), DSRC, k - 1, clip=CLIP)
    toc, last = [], 0
    for p, t, lvl in OUTLINE:
        lvl = min(lvl, last + 1)
        toc.append([lvl, t, p])
        last = lvl
    doc.set_toc(toc)
    doc.set_metadata({"title": "ENR206 R3.2 - Laser-cut parts guide", "author": "ENR206 team",
                      "subject": "identify every laser-cut piece, its sheet, where it goes, its drawing and re-cut info"})
    tmp = OUT.with_suffix(".tmp.pdf")
    doc.save(tmp, garbage=3, deflate=True)
    doc.close()
    tmp.replace(OUT)
    print("wrote", OUT, len(PLAN), "pages")


def check_pngs(pages=None, dpi=80):
    doc = pymupdf.open(OUT)
    for i, p in enumerate(doc):
        if pages and (i + 1) not in pages:
            continue
        p.get_pixmap(dpi=dpi).save(CHECK / ("page_%02d.png" % (i + 1)))
    print("check pngs ->", CHECK)


# ------------------------------------------------------------------------------------------------ coverage checklist
def write_coverage():
    L = ["# Laser-Cut Parts Guide - coverage checklist", "",
         "PDF: `02_Laser_Cutting/ENR206_R3.2_Laser_Cut_Parts_Guide.pdf` (%d pages). "
         "Made by `99_Source_Files/manual/make_laser_parts_guide.py`." % len(PLAN), ""]
    L += ["## 1. Sheets in READY_TO_CUT_R3.2/CUT_LIST.csv", "", "| File | Pieces | Parts | Page |", "|---|---|---|---|"]
    for r in CUT_LIST:
        if "COUPON" in r["file"]:
            L.append("| %s | %s | test coupon | %d (re-cut), %d (overview) |" % (r["file"], r["pieces"], PNO["recut"], PNO["overview"]))
        else:
            s = [s for s in SHEETS if s.rtc == r["file"]][0]
            L.append("| %s | %s | %s | %d |" % (r["file"], r["pieces"], r["parts"], PNO["sheet:" + s.key]))
    L += ["", "Every sheet map is drawn from its DXF; the script asserts that the pieces found on each sheet equal CUT_LIST.csv.", ""]
    L += ["## 2. Parts (CUTTING_LIST.csv, MDF + acrylic windows) and their instances (tunnel_spec.json)", "",
          "| ID | Name | Qty | Sheets | Part page | Drawing page | Instances (red rings on the where-picture) |", "|---|---|---|---|---|---|---|"]
    for pid in ORDER + ["M23"]:
        L.append("| %s | %s | %d | %s | %d | %d | %s |" % (pid, PARTS[pid]["name"], qty(pid),
                 ", ".join(s.short for s in SHEET_OF.get(pid, [])) or "HOLD (not in the job)", PNO["part:" + pid], PNO["pdwg:" + pid],
                 "; ".join(S.by_part(pid))))
    L += ["", "## 3. Drawing set `99_Source_Files/Drawings_PDF/ENR206_R3.2_Simple_Drawings.pdf` (52 sheets)", "",
          "| Sheet | DWG | Title | Page in this guide |", "|---|---|---|---|"]
    for k in sorted(DINFO):
        v = DINFO[k]
        if k in GENERAL:
            pg = str(PNO["gen:%d" % k])
        elif k in OTHER:
            pg = str(PNO["oth:%d" % k])
        elif v["dwg"] in PARTS:
            pg = str(PNO["pdwg:" + v["dwg"]])
        else:
            pg = "not here: P-part sheet, folded into the Printed Parts ID Guide by the other agent"
        L.append("| %d | %s | %s | %s |" % (k, v["dwg"], v["title"], pg))
    L += ["", "All embedded sheets are vector (pymupdf show_pdf_page, clipped to the drawing frame, about 67 % of A3)."]

    def P(k):
        return "p. %d" % PNO[k]
    rows = [
        ("README / READ_ME: give the shop only READY_TO_CUT_R3.2 (zip)", P("recut")),
        ("README: build choice table (all-acrylic 26 parts / 45 pieces / 9 sheets vs MDF 23 / 41 + 3 / 4 acrylic)", P("cover") + " (counts), " + P("recut") + " (Acrylic_3mm = alternative build)"),
        ("README / READ_ME: nests use 400 x 297 of A3, fit a 400 x 300 bed", P("recut") + ", every sheet page"),
        ("README step 1 / READ_ME ORDER 1 / Build Guide 2.1: kerf coupon, 3.2 slot, 3.4 hole (M3), 4.3 hole (M4), change kerf offset not DXF", P("recut")),
        ("README step 2 / READ_ME layers: CUT red, ENGRAVE blue, never LABEL_DO_NOT_CUT / SHEET_EDGE_DO_NOT_CUT", P("recut")),
        ("README: ENGRAVE text may be ignored by laser software -> mark by hand; foot + marks transferred to the underside", P("recut") + ", " + P("part:M01")),
        ("README step 3: individual/ = 1:1 DXF per part for re-cuts; CUTTING_LIST says qty + nest sheet", P("recut") + ", each part page (file + sheet)"),
        ("README step 4 / DXF_REOPEN_CHECK.txt: all DXFs re-opened and OK", P("recut")),
        ("README step 5 (R3.1): M02 carries 4 + 2 holes for P03 / P13; M29 / M30 new; M23 HOLD not in nests", P("part:M02") + ", " + P("part:M29") + ", " + P("part:M30") + ", " + P("part:M23")),
        ("README: straws not laser cut (529 straws 6 x 200, cut to 38 mm, 5 per straw, 106 straws, 23 x 23, tape)", P("recut")),
        ("READ_ME: all dimensions mm, files 1:1, do not scale; cut each sheet once; PDF copies only if the DXF fails; part maps not for cutting", P("recut") + ", " + P("overview")),
        ("READ_ME MATERIAL: 8 MDF A3 + coupon offcut 100 x 60; acrylic A3 or offcut 340 x 240; 41 + 4 (+1 coupon)", P("cover") + ", " + P("recut") + ", sheet pages"),
        ("READ_ME: do the engrave on MDF (arrows for M08, base plates, lid), else pencil FLOW ->", P("recut")),
        ("READ_ME: order inside every file engrave -> holes -> outlines", P("recut")),
        ("READ_ME ORDER 2-3: MDF sheets 1-8, acrylic sheet (film on)", P("recut") + ", sheet pages"),
        ("READ_ME CHECK AFTER IMPORT: coupon 90 x 45, sheet 1 M02 320 x 240, parts inside x 0-400 / y 0-297", P("recut") + ", sheet pages"),
        ("READ_ME AFTER CUTTING: write ID in pencil + count (part maps)", P("cover") + ", sheet pages (tick boxes)"),
        ("READ_ME look-alikes: M07 vs M08, M10 vs M11, M16 vs M17, M05 = M06; acrylic M14 / M13 / M15", P("glance") + ", part pages M05-M17, sheet notes"),
        ("READ_ME SHEET BY SHEET table (file, material, offcut, parts)", P("cover") + " (parts per sheet), each sheet page (CUT JOB: material, shapes)"),
        ("READ_ME: NOT IN THIS JOB M23; straws, net, prints not laser cut", P("part:M23") + ", " + P("recut")),
        ("READ_ME page 2: what each sheet looks like", P("overview")),
        ("PART_MAPS_all_sheets.pdf (10 pages: coupon + 9 sheets with IDs)", P("overview") + " + sheet pages %d-%d" % (PNO["sheet:MDF1"], PNO["sheet:ACR"])),
        ("Build Guide p3: build choice MDF + all-acrylic test section (4 Nov); 41 MDF on 8 sheets + 4 acrylic on 1", P("cover")),
        ("Build Guide p3: what to take to the lab (zip only, MDF files, acrylic file, read-me, part maps, PDF copies, re-cut from MDF_3mm/individual)", P("recut")),
        ("Build Guide p3: sheets from the lab (8 MDF A3 + 1 spare; 1 acrylic A3 + spare)", P("recut")),
        ("Build Guide p3: tools (calipers, pencil, bag per section)", P("recut") + " (calipers), " + P("cover") + " (pencil), " + P("where") + " (bags)"),
        ("Build Guide p3: laser settings (1:1 mm, left 400 x 297, CUT / ENGRAVE, IDs not in cut files, order, film on acrylic)", P("recut") + ", " + P("cover")),
        ("Build Guide p4 (step 2.1): coupon, slots 3.0-3.4, holes 3.2-8.0, thickness, kerf offset", P("recut")),
        ("Build Guide p5-13 (steps 2.2-2.10): one page per sheet with parts table + 3 tick boxes", "sheet pages %d-%d" % (PNO["sheet:MDF1"], PNO["sheet:ACR"])),
        ("Build Guide p14-16 (step 2.11): every laser part, size, qty, material", P("glance") + ", part pages"),
        ("Build Guide p16 (step 2.12): count 41 + 4; ID in pencil on hidden face; sort into bags", P("cover") + ", " + P("where")),
        ("Build Guide p16: M08 hole + FLOW arrow downstream, hole 16 mm from J1 end, do not sand", P("part:M08")),
        ("Build Guide p16: M28 cable hole: +Y used, tape the -Y one", P("part:M28")),
        ("Build Guide p16: M23 not cut yet, HOLD file path, cut from spare MDF later", P("part:M23")),
        ("Assembly manual parts index (step per part) + A1 six bags", "each part page (step), " + P("where")),
    ]
    L += ["", "## 4. READ_ME_FIRST, 04 README, DXF check, part maps, Build Guide laser sections, assembly manual", "",
          "| Source item | Where in this guide |", "|---|---|"]
    L += ["| %s | %s |" % r for r in rows]
    L += ["", "## 5. Dropped or changed (with reason)", "",
          "- Build Guide p13 'an A4 sheet ... is enough' for the acrylic: dropped, it is wrong (the acrylic nest spans 7-334 x 12-231 mm, "
          "A4 is 297 x 210 mm). The guide says: A3 or an offcut of at least 340 x 240 mm (READ_ME_FIRST value).",
          "- Build Guide 'sort into 8 bags' replaced by the assembly manual's 6 bags (A1, 5 Nov, newer); same pieces.",
          "- Drawing title-block 'SCALE' values no longer apply (sheets reduced from A3 to about 67 %): stated on every drawing page.",
          "- Laser power / speed values: none in any source (they depend on the lab's laser), so none given.",
          "- Acrylic_3mm/ (all-acrylic alternative build) nests and cutting list: not drawn (not the chosen build); one line on the re-cut page.",
          "- P-part drawing sheets 37-49: not here by design (other agent's printed-parts guide).",
          ""]
    L += ["## 6. Conflicts found between sources", "",
          "- Acrylic material: Build Guide p13 says an A4 sheet is enough; READ_ME_FIRST says A3 or an offcut 340 x 240 mm; the DXF needs 334 x 231 mm. A4 is too small.",
          "- Drawing sheets 9-36 title blocks give MATERIAL '3 mm clear cast acrylic' for every M part (acrylic build); the chosen build cuts "
          "all but M13-M15 from 3 mm MDF (CUTTING_LIST.csv). Flagged on every M-part drawing page.",
          "- ENGRAVE layer: 04 README says 'ENGRAVE is optional'; READ_ME_FIRST says 'Please DO it on the MDF'. Guide follows READ_ME_FIRST "
          "(engrave, or pencil FLOW -> before removing the pieces).",
          "- M29 narrow tongue: drawing sheet 35 dimension says 67 mm (spec simple_dims label), the outline / DXF is 66.4 mm (x 3.3 to 69.7). Guide uses 66.4 mm.",
          "- Printed parts: drawing sheets 37-48 say PETG; the team has only PLA (assembly manual says PLA). Not a laser item; noted for the other agent.",
          "- M20 step: assembly-manual parts index says C7, the Part A pages also fit it dry in A11; guide gives 'A11 (dry fit), C7'.",
          ""]
    COVER_MD.write_text("\n".join(L), encoding="utf-8")
    print("wrote", COVER_MD)


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--main" in args:                                   # only the 3D part views (fast)
        for pid in [a for a in args if re.match(r"^M\d\d$", a)] or ORDER + ["M23"]:
            main_view(pid)
        sys.exit()
    if "--render" in args:
        render_parts([a for a in args if re.match(r"^M\d\d$", a)])
        if "where_laser" in args:
            where_laser()
        if "hero" in args:
            hero()
        sys.exit()
    if "--pdf" not in args:
        t0 = time.time()
        hero()
        where_laser()
        render_parts(ORDER + ["M23"])
        print("renders %.0f s" % (time.time() - t0))
    build_pdf()
    write_coverage()
    if "--check" in args or "--pdf" not in args:
        check_pngs()
