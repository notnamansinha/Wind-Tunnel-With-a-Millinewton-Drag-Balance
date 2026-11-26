"""ENR206 wind tunnel - READY-TO-CUT laser package (R3.2, MDF build + clear acrylic windows).

Takes the generated nests in 02_Laser_Cutting (MDF_3mm/nested, MDF_3mm/acrylic_windows/nested, the MDF kerf coupon) and writes a folder a
laser shop can cut without reading anything else:
  02_Laser_Cutting/READY_TO_CUT_R3.2/
    00_READ_ME_FIRST.pdf / .txt      job sheet: materials, order, colours, checks, sheet-by-sheet part list
    CUT_LIST.csv                     one row per file
    1_MDF_3mm/                       MDF_00_TEST_COUPON_cut_first.dxf + MDF_sheet_01..NN_of_NN.dxf (one per MDF nest)
    2_CLEAR_ACRYLIC_3mm/             ACRYLIC_sheet_01_of_01.dxf
    4_PDF_COPIES_only_if_the_DXF_will_not_open/   the same 11 sheets as 1:1 A3 vector PDFs (cut each sheet ONCE)
    3_PART_MAPS_not_for_cutting/     PART_MAPS_all_sheets.pdf (every piece named, for sorting after cutting)
  02_Laser_Cutting/ENR206_R3.2_LASER_READY_TO_CUT.zip

Cut files hold ONLY two layers: CUT (red, ACI 1) and ENGRAVE (blue, ACI 5); labels and sheet edges are dropped and engraved text is
converted to outlines (no fonts needed). DXF R2000, units mm ($INSUNITS 4). The CUT geometry is copied entity for entity and checked
against the source nest after writing. Needs: ezdxf, reportlab.   Run: python make_cut_package.py
"""
import csv
import re
import shutil
import zipfile
from pathlib import Path

import ezdxf
from ezdxf import path as dxfpath
from ezdxf.addons import text2path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import Image as RLImage, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from shapely.geometry import Point, Polygon
from shapely.ops import polylabel

PKG = Path(__file__).resolve().parents[2]
LAS = PKG / "02_Laser_Cutting"
OUT = LAS / "READY_TO_CUT_R3.2"
ZIP = LAS / "ENR206_R3.2_LASER_READY_TO_CUT.zip"
GUIDE_IMG = PKG / "99_Source_Files" / "build" / "guide_img"
SHEET_W, SHEET_H, USED_W = 420.0, 297.0, 400.0
DATE = "3 Nov 2026"

try:
    pdfmetrics.registerFont(TTFont("Body", r"C:\Windows\Fonts\arial.ttf"))
    pdfmetrics.registerFont(TTFont("Body-Bold", r"C:\Windows\Fonts\arialbd.ttf"))
    F, FB = "Body", "Body-Bold"
except Exception:  # pragma: no cover
    F, FB = "Helvetica", "Helvetica-Bold"

MDF_DIR, ACR_DIR, MAP_DIR = OUT / "1_MDF_3mm", OUT / "2_CLEAR_ACRYLIC_3mm", OUT / "3_PART_MAPS_not_for_cutting"
PDF_DIR = OUT / "4_PDF_COPIES_only_if_the_DXF_will_not_open"   # same sheets again - cut each sheet ONCE, from DXF or PDF
N_MDF = len(list((LAS / "MDF_3mm" / "nested").glob("NEST_A3_sheet_*.dxf")))      # MDF nests made by make_dxf.py
JOBS = ([dict(src=LAS / "MDF_3mm" / "00_KERF_FIT_COUPON_MDF_3mm.dxf", name="MDF_00_TEST_COUPON_cut_first", folder=MDF_DIR,
              material="3 mm MDF", coupon=True)]
        + [dict(src=LAS / "MDF_3mm" / "nested" / ("NEST_A3_sheet_%02d.dxf" % i), name="MDF_sheet_%02d_of_%02d" % (i, N_MDF), folder=MDF_DIR,
                material="3 mm MDF", coupon=False) for i in range(1, N_MDF + 1)]
        + [dict(src=LAS / "MDF_3mm" / "acrylic_windows" / "nested" / "NEST_A3_sheet_01.dxf", name="ACRYLIC_sheet_01_of_01", folder=ACR_DIR,
                material="3 mm CLEAR acrylic", coupon=False)])


# ---------------------------------------------------------------------------------------------------------------- geometry
def read_job(src):
    """CUT circles / closed polylines, ENGRAVE outlines (text -> paths), and the part labels of one source nest."""
    doc = ezdxf.readfile(src)
    cut_c, cut_p, eng, labels = [], [], [], []
    for e in doc.modelspace():
        lay, t = e.dxf.layer, e.dxftype()
        if lay == "CUT":
            if t == "CIRCLE":
                cut_c.append((e.dxf.center.x, e.dxf.center.y, e.dxf.radius))
            elif t == "LWPOLYLINE":
                pts = [(x, y, b) for x, y, b in e.get_points("xyb")]
                assert e.closed and all(abs(b) < 1e-12 for *_, b in pts), "%s: open or arc polyline on CUT" % src.name
                cut_p.append([(x, y) for x, y, _ in pts])
            else:
                raise ValueError("%s: unexpected %s on CUT" % (src.name, t))
        elif lay == "ENGRAVE":
            if t in ("TEXT", "MTEXT"):
                for p in text2path.make_paths_from_entity(e):
                    for sp in p.sub_paths():
                        pts = [(v.x, v.y) for v in sp.flattening(0.03)]
                        if len(pts) > 2:
                            if (abs(pts[0][0] - pts[-1][0]) + abs(pts[0][1] - pts[-1][1])) < 1e-6:
                                pts = pts[:-1]
                            eng.append(pts)
            else:
                eng.append([(v.x, v.y) for v in dxfpath.make_path(e).flattening(0.03)])
        elif lay == "LABEL_DO_NOT_CUT" and t == "TEXT" and re.fullmatch(r"M\d\d", e.dxf.text.strip()):
            labels.append((e.dxf.text.strip(), e.dxf.insert.x, e.dxf.insert.y, e.dxf.height))
    return cut_c, cut_p, eng, labels


def shift(cut_c, cut_p, eng, dx, dy):
    return ([(x + dx, y + dy, r) for x, y, r in cut_c], [[(x + dx, y + dy) for x, y in p] for p in cut_p],
            [[(x + dx, y + dy) for x, y in p] for p in eng])


def cut_order(cut_c, cut_p):
    """File order for software that cuts in file order: every hole / cut-out (circles, outlines inside another outline) before
    the outer outlines that free the pieces."""
    polys = [Polygon(p) for p in cut_p]
    inner = [any(j != i and o.contains(q) for j, o in enumerate(polys)) for i, q in enumerate(polys)]
    outer_polys = [q for q, k in zip(polys, inner) if not k]
    assert all(any(o.contains(Point(x, y)) for o in outer_polys) for x, y, _ in cut_c), "a circle that is not a hole"
    return ([("c", c) for c in cut_c] + [("p", p) for p, k in zip(cut_p, inner) if k] + [("p", p) for p, k in zip(cut_p, inner) if not k])


def write_dxf(dst, cut_c, cut_p, eng):
    doc = ezdxf.new("R2000", setup=False)
    doc.units = ezdxf.units.MM
    doc.header["$INSUNITS"] = 4
    doc.header["$MEASUREMENT"] = 1
    xs = [x for p in cut_p for x, _ in p] + [x + s * r for x, _, r in cut_c for s in (-1, 1)]
    ys = [y for p in cut_p for _, y in p] + [y + s * r for _, y, r in cut_c for s in (-1, 1)]
    doc.layers.add("ENGRAVE", color=5)
    doc.layers.add("CUT", color=1)
    msp = doc.modelspace()
    msp.dxf.extmin = (min(xs), min(ys), 0)          # ezdxf copies the layout extents / limits into $EXTMIN.. on save
    msp.dxf.extmax = (max(xs), max(ys), 0)
    msp.dxf.limmin = (0, 0)
    msp.dxf.limmax = (SHEET_W, SHEET_H)
    for pts in eng:                                   # engrave first, while every piece is still held by the sheet
        msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": "ENGRAVE", "color": 5})
    for kind, g in cut_order(cut_c, cut_p):           # then holes, then outlines
        if kind == "c":
            msp.add_circle((g[0], g[1]), g[2], dxfattribs={"layer": "CUT", "color": 1})
        else:
            msp.add_lwpolyline(g, close=True, dxfattribs={"layer": "CUT", "color": 1})
    doc.saveas(dst)


def check_dxf(dst, cut_c, cut_p, n_eng):
    """Re-open the written file: same CUT geometry as the source nest, only CUT / ENGRAVE, mm, inside the sheet."""
    doc = ezdxf.readfile(dst)
    assert doc.header["$INSUNITS"] == 4, dst.name
    ents = list(doc.modelspace())
    assert {e.dxf.layer for e in ents} <= {"CUT", "ENGRAVE"}, dst.name
    assert {e.dxftype() for e in ents} <= {"CIRCLE", "LWPOLYLINE"}, dst.name
    rc = sorted((round(e.dxf.center.x, 4), round(e.dxf.center.y, 4), round(e.dxf.radius, 4)) for e in ents if e.dxftype() == "CIRCLE")
    assert rc == sorted((round(x, 4), round(y, 4), round(r, 4)) for x, y, r in cut_c), dst.name + " circles differ"
    rp = sorted(tuple((round(x, 4), round(y, 4)) for x, y in e.get_points("xy")) for e in ents
                if e.dxftype() == "LWPOLYLINE" and e.dxf.layer == "CUT")
    assert rp == sorted(tuple((round(x, 4), round(y, 4)) for x, y in p) for p in cut_p), dst.name + " outlines differ"
    assert all(e.closed for e in ents if e.dxftype() == "LWPOLYLINE"), dst.name
    assert sum(1 for e in ents if e.dxf.layer == "ENGRAVE") == n_eng, dst.name
    xs = [x for p in cut_p for x, _ in p] + [x + s * r for x, _, r in cut_c for s in (-1, 1)]
    ys = [y for p in cut_p for _, y in p] + [y + s * r for _, y, r in cut_c for s in (-1, 1)]
    assert min(xs) >= 0 and min(ys) >= 0 and max(xs) <= USED_W and max(ys) <= SHEET_H, dst.name + " outside 400 x 297"
    return max(xs), max(ys)


def write_pdf(dst, cut_c, cut_p, eng):
    """1:1 vector copy on an A3 landscape page (red = cut, blue = engrave, hairlines), origin = bottom-left of the sheet."""
    c = rl_canvas.Canvas(str(dst), pagesize=(SHEET_W * mm, SHEET_H * mm))
    c.setTitle(dst.stem)
    c.setLineWidth(0.01 * mm)

    def poly(pts):
        p = c.beginPath()
        p.moveTo(pts[0][0] * mm, pts[0][1] * mm)
        for x, y in pts[1:]:
            p.lineTo(x * mm, y * mm)
        p.close()
        c.drawPath(p, stroke=1, fill=0)

    c.setStrokeColorRGB(0, 0, 1)                      # same order as the DXF: engrave, holes, outlines
    for pts in eng:
        poly(pts)
    c.setStrokeColorRGB(1, 0, 0)
    for kind, g in cut_order(cut_c, cut_p):
        if kind == "c":
            c.circle(g[0] * mm, g[1] * mm, g[2] * mm, stroke=1, fill=0)
        else:
            poly(g)
    c.showPage()
    c.save()


# ---------------------------------------------------------------------------------------------------------------- part maps
def pieces_on(labels):
    """{part: pieces} from the small (2.5 mm) nest ID labels - one per piece."""
    out = {}
    for pid, _, _, h in labels:
        if h < 3:
            out[pid] = out.get(pid, 0) + 1
    return dict(sorted(out.items()))


def map_page(c, job, cut_c, cut_p, eng, labels, names):
    pw, ph = landscape(A4)
    c.setFont(FB, 13)
    c.drawString(12 * mm, ph - 13 * mm, "%s   (%s)" % (job["name"], job["material"]))
    c.setFont(F, 8)
    c.drawString(12 * mm, ph - 18.5 * mm, "PART MAP - NOT FOR CUTTING. Write each ID on its piece in pencil after cutting. Cut file: %s/%s.dxf"
                 % (job["folder"].name, job["name"]))
    s = min(185 * mm / USED_W, 175 * mm / SHEET_H)
    ox, oy = 12 * mm, 12 * mm
    c.setLineWidth(0.4)
    c.setStrokeColor(colors.HexColor("#9aa3ad"))
    c.setDash(3, 2)
    c.rect(ox, oy, SHEET_W * s, SHEET_H * s)
    c.setDash()
    c.setStrokeColor(colors.HexColor("#222222"))
    c.setLineWidth(0.6)
    for x, y, r in cut_c:
        c.circle(ox + x * s, oy + y * s, r * s)
    for group, col in ((cut_p, "#222222"), (eng, "#1f6fd1")):
        c.setStrokeColor(colors.HexColor(col))
        c.setLineWidth(0.6 if col == "#222222" else 0.3)
        for pts in group:
            p = c.beginPath()
            p.moveTo(ox + pts[0][0] * s, oy + pts[0][1] * s)
            for x, y in pts[1:]:
                p.lineTo(ox + x * s, oy + y * s)
            p.close()
            c.drawPath(p)
    # one ID per piece, written in the middle of its piece: make_dxf.py puts the 2.5 mm nest label 4.5 mm below the piece's
    # bounding-box corner, so the piece is the outline whose lower-left box corner is at (x, y + 4.5)
    polys = [Polygon(p) for p in cut_p]
    outer = [q for i, q in enumerate(polys) if not any(j != i and o.contains(q) for j, o in enumerate(polys))]
    c.setFillColor(colors.HexColor("#c0392b"))
    taken = []
    for pid, x, y, h in labels:
        if h >= 3 or not outer:
            continue
        q = min(outer, key=lambda o: abs(o.bounds[0] - x) + abs(o.bounds[1] - (y + 4.5)))
        assert abs(q.bounds[0] - x) + abs(q.bounds[1] - (y + 4.5)) < 0.01, "%s: no piece for label %s" % (job["name"], pid)
        taken.append(id(q))
        free = q
        for o in polys:                  # keep the ID on material: off window cut-outs, holes and engraved text
            if o is not q and q.contains(o):
                free = free.difference(o.buffer(2))
        for g in eng:
            gp = Polygon(g)
            if q.intersects(gp):
                free = free.difference(gp.envelope.buffer(4))
        for hx, hy, hr in cut_c:
            free = free.difference(Point(hx, hy).buffer(hr + 3))
        free = max(getattr(free, "geoms", [free]), key=lambda g: g.area) if not free.is_empty else q
        rp = polylabel(free, tolerance=0.5) if free.geom_type == "Polygon" else free.representative_point()
        c.setFont(FB, 10 if q.area > 2000 else 7)
        c.drawCentredString(ox + rp.x * s, oy + rp.y * s - 3, pid)
    if taken:
        assert len(set(taken)) == len(taken) == len(outer), "%s: piece labels do not map one-to-one onto pieces" % job["name"]
    c.setFillColor(colors.black)
    if job["coupon"]:
        rows = [("-", "kerf / fit test coupon 90 x 45 mm", 1)]
    else:
        rows = [(p, names.get(p, ""), n) for p, n in pieces_on(labels).items()]
    tx, ty = ox + SHEET_W * s + 8 * mm, ph - 30 * mm
    c.setFont(FB, 9)
    c.drawString(tx, ty, "Part    Name")
    c.drawRightString(pw - 12 * mm, ty, "Pieces")
    c.setFont(F, 8.5)
    for p, n, k in rows:
        ty -= 5 * mm
        c.drawString(tx, ty, "%-5s" % p)
        c.drawString(tx + 11 * mm, ty, n[:44])
        c.drawRightString(pw - 12 * mm, ty, str(k))
    ty -= 6 * mm
    c.setFont(FB, 9)
    c.drawString(tx, ty, "Total pieces: %d" % sum(r[2] for r in rows))
    c.setFont(F, 7.5)
    c.drawString(12 * mm, 6 * mm, "ENR206 wind tunnel R3.2 - %s - ALL DIMENSIONS IN MILLIMETRES (mm)" % DATE)
    c.showPage()


# ---------------------------------------------------------------------------------------------------------------- read-me
README_TXT = """ENR206 WIND TUNNEL R3.2 - LASER CUTTING JOB (ready to cut)          {date}
=====================================================================================
ALL DIMENSIONS IN MILLIMETRES (mm). Files are 1:1, units mm. Do not scale.
CUT EACH SHEET ONCE. Cut from the DXF files in folders 1 and 2. Folder 4 holds the SAME sheets as PDF, only for
software that cannot open the DXF - never cut both. Folder 3 is a printout for sorting, not for cutting.

MATERIAL
  1_MDF_3mm/            3 mm MDF: {n_sheets} sheets A3 (420 x 297 mm) + the test coupon (needs an offcut of {cpn_w} x {cpn_h} mm).
{small_txt}  2_CLEAR_ACRYLIC_3mm/  3 mm clear acrylic: 1 sheet A3, or an offcut of {acr_w} x {acr_h} mm (the {n_acr} pieces sit in the corner):
                        the whole test section is clear - floor M13, both side walls M14, lid M15.
  Total: {n_mdf} MDF pieces + {n_acr} acrylic pieces (+ 1 test coupon).

COLOURS / LAYERS (the only two in the files)
  RED  = layer CUT      -> cut through
  BLUE = layer ENGRAVE  -> light vector engrave / score at low power (FLOW arrows, "+" foot marks, coupon numbers).
                           Please DO it on the MDF: the arrows show which way M08, the base plates and the lid face.
                           If it is skipped, pencil "FLOW ->" on those pieces (copy it from the part map) before removing them.
  Order inside every file: blue engrave first, then red holes / cut-outs, then red outlines (cut in file order, or "inner first").

ORDER
  1. Cut MDF_00_TEST_COUPON_cut_first.dxf (90 x 45 mm, 5 mm in from the corner). Check with calipers:
       - a strip of the same 3 mm MDF slides into the 3.2 slot (snug, no force)
       - an M3 screw passes the 3.4 hole, an M4 screw the 4.3 hole
     Too tight / too loose -> change the KERF OFFSET in the laser software (never edit the files) and cut the coupon again.
  2. Cut {first_sheet} ... {last_sheet}.
  3. Cut ACRYLIC_sheet_01_of_01 on clear acrylic (keep the protective film on).

CHECK AFTER IMPORT
  - coupon outline = 90 x 45 mm
  - {m02_sheet}: the big plate (M02) = 320 x 240 mm
  - every sheet: all parts inside x 0-400, y 0-297 (the left 400 mm of the A3 sheet; fits a 400 x 300 bed)

AFTER CUTTING
  Use 3_PART_MAPS_not_for_cutting/PART_MAPS_all_sheets.pdf: write the part ID on every piece in pencil and count them.
  Look-alikes: M07 (70 x 146) vs M08 (70 x 140) - M08 has the 2 mm hole and the FLOW arrow; M10 vs M11 and M16 vs M17
  differ by 6 mm in width - measure. M05 and M06 are identical, so any one of those four squares can be the inlet frame M06.
  Acrylic: M14 side walls 140 x 70 (2, no holes), M13 floor 140 x 76 (Ø8 hole in the middle), M15 lid 139 x 104.

SHEET BY SHEET  (an offcut size is measured from the bottom-left corner, in mm)
{rows}
NOT IN THIS JOB: M23 control panel (cut later, after the LCD / knob / switch are measured).
Straws, fibreglass net and 3D-printed parts are not laser cut.
"""


def build_readme(jobs, n_mdf, n_acr, acr_ext):
    rows = "".join("  %-28s %-19s %-16s %s\n" % (j["name"] + ".dxf", j["material"], j["needs"], ", ".join(
        "%s x%d" % (p, n) if n > 1 else p for p, n in j["pieces"].items()) if not j["coupon"] else "test coupon") for j in jobs)
    cpn = jobs[0]["offcut"]
    mdf = [j for j in jobs if j["folder"] == MDF_DIR and not j["coupon"]]
    small = [j for j in mdf if j["needs"] != "full A3 sheet"]
    small_txt = "".join("                        %s holds only %s: an offcut of %d x %d mm is enough.\n"
                        % (j["name"], ", ".join(j["pieces"]), *j["offcut"]) for j in small)
    m02 = next(j["name"] for j in mdf if "M02" in j["pieces"])
    txt = README_TXT.format(date=DATE, n_mdf=n_mdf, n_acr=n_acr, acr_w=acr_ext[0], acr_h=acr_ext[1], cpn_w=cpn[0], cpn_h=cpn[1],
                            n_sheets=len(mdf), small_txt=small_txt, first_sheet=mdf[0]["name"], last_sheet=mdf[-1]["name"],
                            m02_sheet=m02, rows=rows)
    (OUT / "00_READ_ME_FIRST.txt").write_text(txt, encoding="utf-8")

    H1 = ParagraphStyle("h1", fontName=FB, fontSize=15, leading=19)
    H2 = ParagraphStyle("h2", fontName=FB, fontSize=11, leading=14, spaceBefore=6, spaceAfter=3)
    B = ParagraphStyle("b", fontName=F, fontSize=9, leading=12)
    C = ParagraphStyle("c", fontName=F, fontSize=8, leading=10)
    CB = ParagraphStyle("cb", fontName=FB, fontSize=8, leading=10)

    def tbl(data, widths):
        t = Table([[Paragraph(str(v), CB if r == 0 else C) for v in row] for r, row in enumerate(data)], colWidths=widths, repeatRows=1)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#c9ced6")),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e8eef6")), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
        return t

    def foot(cv, doc):
        cv.setFont(F, 7.5)
        cv.drawString(12 * mm, 7 * mm, "ENR206 wind tunnel R3.2 - laser job - %s" % DATE)
        cv.drawCentredString(landscape(A4)[0] / 2, 7 * mm, "ALL DIMENSIONS IN MILLIMETRES (mm)")
        cv.drawRightString(landscape(A4)[0] - 12 * mm, 7 * mm, "page %d" % doc.page)

    story = [Paragraph("ENR206 wind tunnel R3.2 - laser cutting job (ready to cut)", H1),
             Paragraph("Files are 1:1, units mm - do not scale. Only two colours: <font color='#d00000'><b>RED = CUT</b></font> "
                       "(cut through) and <font color='#0000d0'><b>BLUE = ENGRAVE</b></font> (light score at low power). Please do the "
                       "engrave on the MDF: the FLOW arrows show which way M08, the base plates and the lid face. If it is skipped, pencil "
                       "the arrows on those pieces from the part map before removing them from the sheet.", B),
             Paragraph("<b>Cut each sheet ONCE</b>, from the DXF files in folders 1 and 2. Folder 4 holds the <b>same sheets as PDF</b>, "
                       "only for software that cannot open the DXF - never cut both. Folder 3 is a printout for sorting, not for cutting.", B),
             Paragraph("Material", H2),
             tbl([["Folder", "Material", "Sheets", "Pieces"],
                  ["1_MDF_3mm", "3 mm MDF", "%d x A3 (420 x 297 mm) + the test coupon on an offcut of %d x %d mm%s"
                   % ((len(mdf),) + cpn + ("".join("; %s needs only an offcut of %d x %d mm" % ((j["name"],) + j["offcut"]) for j in small),)),
                   "%d + coupon" % n_mdf],
                  ["2_CLEAR_ACRYLIC_3mm", "3 mm clear acrylic", "1 x A3 - or an offcut of %d x %d mm (parts sit in the corner). The whole "
                   "test section is clear: floor M13, both side walls M14, lid M15" % acr_ext, str(n_acr)],
                  ["3_PART_MAPS_not_for_cutting", "-", "printout to name and count the pieces - NOT for cutting", "-"],
                  ["4_PDF_COPIES_only_if_the_DXF_will_not_open", "-", "the same %d sheets as 1:1 A3 vector PDFs - NOT extra parts" % len(jobs), "-"]],
                 [64 * mm, 30 * mm, 134 * mm, 45 * mm]),
             Paragraph("Order and checks", H2)]
    for i, s in enumerate(["<b>Test coupon first</b> (MDF_00_TEST_COUPON_cut_first.dxf, 90 x 45 mm, 5 mm in from the corner): a strip of the same 3 mm MDF must slide "
                           "into the 3.2 mm slot (snug), an M3 screw must pass the 3.4 mm hole, an M4 screw the 4.3 mm hole. Too tight / too "
                           "loose: change the kerf offset in the laser software, never the files, and cut the coupon again.",
                           "<b>MDF sheets %s to %s</b>: blue engrave first, then red holes, then red outlines (the files are already in that order). "
                           "After import: the big plate M02 on %s measures 320 x 240 mm. Every sheet uses only x 0-400, y 0-297 mm (fits a 400 x 300 bed)."
                           % (mdf[0]["name"][10:12], mdf[-1]["name"][10:12], m02),
                           "<b>Acrylic sheet</b> on 3 mm clear acrylic, protective film left on: floor M13, both side walls M14, lid M15.",
                           "<b>Sort:</b> print 3_PART_MAPS_not_for_cutting/PART_MAPS_all_sheets.pdf, write each ID on its piece in pencil, count "
                           "%d MDF + %d acrylic pieces. Look-alikes: M07 (70 x 146 mm) vs M08 (70 x 140 mm) - M08 has "
                           "the Ø2 mm hole and the FLOW arrow; "
                           "M10 / M11 and M16 / M17 also differ by 6 mm in width - measure. M05 and M06 are identical, so any of those four "
                           "squares can be the inlet frame M06." % (n_mdf, n_acr)], 1):
        story.append(Paragraph('<para leftIndent="12" firstLineIndent="-12">%d.&nbsp;%s</para>' % (i, s), B))
    story += [Paragraph("Sheet by sheet", H2)]
    data = [["File", "Material", "Material needed (mm)", "Parts on it", "Pieces"]]
    for j in jobs:
        parts = "test coupon (slots 3.0-3.4 mm, holes 3.2-8.0 mm)" if j["coupon"] else ", ".join(
            "%s x%d" % (p, n) if n > 1 else p for p, n in j["pieces"].items())
        data.append(["%s/%s.dxf" % (j["folder"].name, j["name"]), j["material"], j["needs"], parts,
                     str(sum(j["pieces"].values())) if not j["coupon"] else "1"])
    story.append(tbl(data, [78 * mm, 32 * mm, 34 * mm, 111 * mm, 18 * mm]))
    story += [Spacer(1, 4), Paragraph("Not in this job: M23 control panel (cut later, after the LCD / knob / switch are measured). Straws, "
                                      "fibreglass net and 3D-printed parts are not laser cut.", B), PageBreak(),
              Paragraph("What each sheet looks like (red IDs are labels only - they are NOT in the cut files)", H2)]
    cells, row = [], []
    for j in jobs:
        key = "coupon_mdf" if j["coupon"] else ("nest_acr_01" if j["folder"] == ACR_DIR else "nest_mdf_%s" % j["name"][10:12])
        png = GUIDE_IMG / (key + ".png")
        if png.exists():
            row.append([RLImage(str(png), width=52 * mm, height=52 * mm * 0.75, kind="proportional"), Paragraph(j["name"], C)])
        if len(row) == 5:
            cells.append(row)
            row = []
    if row:
        cells.append(row + [""] * (5 - len(row)))
    story.append(Table(cells, colWidths=[55 * mm] * 5, style=[("VALIGN", (0, 0), (-1, -1), "TOP")]))
    SimpleDocTemplate(str(OUT / "00_READ_ME_FIRST.pdf"), pagesize=landscape(A4), leftMargin=12 * mm, rightMargin=12 * mm, topMargin=11 * mm,
                      bottomMargin=13 * mm, title="ENR206 R3.2 laser job").build(story, onFirstPage=foot, onLaterPages=foot)


# ---------------------------------------------------------------------------------------------------------------- main
def main():
    shutil.rmtree(OUT, ignore_errors=True)          # generated output only
    for d in (MDF_DIR, ACR_DIR, PDF_DIR, MAP_DIR):
        d.mkdir(parents=True, exist_ok=True)
    names = {}
    for cl in (LAS / "MDF_3mm" / "CUTTING_LIST.csv", LAS / "MDF_3mm" / "acrylic_windows" / "CUTTING_LIST.csv"):
        with open(cl, encoding="utf-8") as f:
            names.update({r["part"]: r["name"] for r in csv.DictReader(f)})

    maps = rl_canvas.Canvas(str(MAP_DIR / "PART_MAPS_all_sheets.pdf"), pagesize=landscape(A4))
    maps.setTitle("ENR206 R3.2 part maps - not for cutting")
    manifest, acr_ext = [], (0, 0)
    for job in JOBS:
        cut_c, cut_p, eng, labels = read_job(job["src"])
        if job["coupon"]:                 # the coupon file starts at 0,0: give it a 5 mm margin from the offcut corner
            cut_c, cut_p, eng = shift(cut_c, cut_p, eng, 5.0, 5.0)
        dxf = job["folder"] / (job["name"] + ".dxf")
        write_dxf(dxf, cut_c, cut_p, eng)
        ext = check_dxf(dxf, cut_c, cut_p, len(eng))
        write_pdf(PDF_DIR / (job["name"] + ".pdf"), cut_c, cut_p, eng)
        map_page(maps, job, cut_c, cut_p, eng, labels, names)
        job["pieces"] = {} if job["coupon"] else pieces_on(labels)
        job["offcut"] = tuple(int(-(-(v + 5) // 10) * 10) for v in ext)   # material needed from the sheet corner, mm
        job["needs"] = "full A3 sheet" if job["offcut"][0] > 380 or job["offcut"][1] > 280 else "offcut %d x %d" % job["offcut"]
        if job["folder"] == ACR_DIR:
            acr_ext = job["offcut"]
        manifest.append(dict(file="%s/%s.dxf" % (job["folder"].name, job["name"]), material=job["material"],
                             parts=" ".join("%sx%d" % (p, n) for p, n in job["pieces"].items()) or "test coupon",
                             pieces=sum(job["pieces"].values()) or 1, cut_shapes=len(cut_c) + len(cut_p), engrave_shapes=len(eng),
                             material_needed_mm=job["needs"]))
        print("%-32s cut %3d  engrave %3d  extent %.1f x %.1f  %s" % (job["name"], len(cut_c) + len(cut_p), len(eng), *ext, manifest[-1]["parts"]))
    maps.save()
    with open(OUT / "CUT_LIST.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(manifest[0]))
        w.writeheader()
        w.writerows(manifest)

    n_mdf = sum(sum(j["pieces"].values()) for j in JOBS if j["folder"] == MDF_DIR)
    n_acr = sum(sum(j["pieces"].values()) for j in JOBS if j["folder"] == ACR_DIR)
    build_readme(JOBS, n_mdf, n_acr, acr_ext)

    if ZIP.exists():
        ZIP.unlink()
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.rglob("*")):
            if p.is_file():
                z.write(p, Path(OUT.name) / p.relative_to(OUT))
    print("MDF pieces %d, acrylic pieces %d ->" % (n_mdf, n_acr), OUT, "and", ZIP.name)


if __name__ == "__main__":
    main()
