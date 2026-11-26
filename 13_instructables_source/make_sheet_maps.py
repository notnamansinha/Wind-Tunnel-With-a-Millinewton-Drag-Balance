"""Labelled sheet maps of the 9 nested laser sheets (READY_TO_CUT_R3.2) -> ../images/S05_02_sheet_maps.png

Outer CUT contours are matched to the cut list by their bounding-box size (either orientation, 0.8 mm tolerance) and
labelled with the part ID. Run with the user Python (ezdxf lives in the user site-packages): python make_sheet_maps.py
"""
import csv
from pathlib import Path

import ezdxf
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
JOB = ROOT / "02_Laser_Cutting/READY_TO_CUT_R3.2"
SIZES = {"body": {}, "clear": {}}
for kind, f in (("body", ROOT / "02_Laser_Cutting/MDF_3mm/CUTTING_LIST.csv"),
                ("clear", ROOT / "02_Laser_Cutting/MDF_3mm/acrylic_windows/CUTTING_LIST.csv")):
    for r in csv.DictReader(open(f, encoding="utf-8")):
        w, h = (float(v) for v in r["size_mm"].split(" x "))
        SIZES[kind].setdefault((round(w, 1), round(h, 1)), []).append(r["part"])

plt.rcParams.update({"font.family": "Times New Roman", "font.size": 9})
sheets = sorted((JOB / "1_MDF_3mm").glob("MDF_sheet_*.dxf")) + sorted((JOB / "2_CLEAR_ACRYLIC_3mm").glob("*.dxf"))
fig, axes = plt.subplots(3, 3, figsize=(13.5, 10.2))
INK, ENG, LAB = "black", "#8a8a8a", "black"


def match(w, h, kind):
    for (a, b), ids in SIZES[kind].items():
        if (abs(a - w) < 0.8 and abs(b - h) < 0.8) or (abs(a - h) < 0.8 and abs(b - w) < 0.8):
            return "/".join(ids)
    return "?"


for ax, path in zip(axes.flat, sheets):
    m = ezdxf.readfile(path).modelspace()
    polys, xs, ys, circles = [], [], [], []
    kind = "clear" if "ACRYLIC" in path.name else "body"
    for e in m:
        if e.dxftype() == "LWPOLYLINE":
            pts = [(p[0], p[1]) for p in e.get_points("xy")]
            col = INK if e.dxf.layer == "CUT" else ENG
            ax.add_patch(Polygon(pts, closed=True, fill=False, lw=0.7 if col == INK else 0.4, ec=col))
            if e.dxf.layer == "CUT":
                polys.append(pts)
            xs += [p[0] for p in pts]
            ys += [p[1] for p in pts]
        elif e.dxftype() == "CIRCLE" and e.dxf.layer == "CUT":
            c, r = e.dxf.center, e.dxf.radius
            ax.add_patch(Circle((c[0], c[1]), r, fill=False, lw=0.6, ec=INK))
            circles.append((c[0], c[1], r))
    boxes = [(min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q)) for q in polys]
    outer = [b for b in boxes if not any(o != b and o[0] <= b[0] + 0.01 and o[1] <= b[1] + 0.01 and o[2] >= b[2] - 0.01
                                         and o[3] >= b[3] - 0.01 for o in boxes)]
    labels = []
    for x0, y0, x1, y1 in outer:
        pid = match(x1 - x0, y1 - y0, kind)
        if pid == "M18/M25":   # the fan plate has the round Ø117 mm hole, the diffuser flange a square opening
            pid = "M25" if any(x0 < cx < x1 and y0 < cy < y1 and r > 50 for cx, cy, r in circles) else "M18"
        labels.append(pid)
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, pid, ha="center", va="center", color=LAB, fontsize=9 if (x1 - x0) > 30 else 6,
                fontweight="bold")
    ax.set_aspect("equal")
    pad = 8
    ax.set_xlim(min(xs) - pad, max(xs) + pad)
    ax.set_ylim(min(ys) - pad, max(ys) + pad)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#bdbdbd")
    clear = "ACRYLIC" in path.name
    n = path.stem.split("_")[2] if not clear else "9"
    title = ("Sheet %s of 9: CLEAR acrylic" % n) if clear else ("Sheet %s of 9: body" % int(n))
    ax.set_title("%s  (%d pieces)" % (title, len(outer)), fontsize=9.5, loc="left", color=INK, fontweight="bold")
    print(path.name, sorted(labels))
fig.suptitle("Laser sheets as cut: 3 mm sheet, A3 (420 mm × 297 mm). Bold labels = part numbers (not engraved on the parts). "
             "Grey = light engrave (flow arrows, foot marks).", x=0.01, ha="left", fontsize=10.5, color=INK)
fig.tight_layout(rect=(0, 0, 1, 0.965))
out = HERE / "images" / "S05_02_sheet_maps.png"
fig.savefig(out, dpi=150, facecolor="white")
print(out)
