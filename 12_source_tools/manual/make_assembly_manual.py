"""ENR206 wind tunnel R3.2 - 1 Assembly Manual (LEGO style, A4 landscape): structure, 3D prints, force balance.

Electronics (sensor placement, every wire) = 2 Electronics Manual; firmware, tests, calibration = 3 Test and
Calibration Manual (make_test_manual.py). This manual stops when the structure and the force balance are built.

Pictures: step_images.py (rendered from design/tunnel_spec.json) -> build/manual_img/ (read only here).
Page style, colours and fonts: docstyle.py (same family as the other R3.2 manuals).

    python step_images.py              (once, or after a spec change)
    python make_assembly_manual.py     -> 01_START_HERE/ENR206_R3.2_1_Assembly_Manual.pdf  (MANUAL_OUT overrides)
"""
import csv
import json
import os
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.platypus import Paragraph, Table, TableStyle

import docstyle as ds
from docstyle import PW, PH, NAVY, ORANGE, ORANGE_D, INK, GREY, RED, GREEN, PALE, PALE_B, PALE_R, PALE_G, WHITE

HERE = Path(__file__).resolve().parent
SRC = HERE.parent
PKG = SRC.parent
IMG = SRC / "build" / "manual_img"
GIMG = SRC / "build" / "guide_img"
WORK = SRC / "build" / "test_img" / "asm"                  # this script's own scratch pictures
WORK.mkdir(parents=True, exist_ok=True)
OUT = Path(os.environ.get("MANUAL_OUT", PKG / "01_START_HERE" / "ENR206_R3.2_1_Assembly_Manual.pdf"))
DATE = "11 Nov 2026"

F, FB, FK = "Body", "Bold", "Black"
registerFontFamily("Body", normal="Body", bold="Bold", italic="Body", boldItalic="Bold")
WOOD = colors.HexColor("#8a5a2b")                         # Part A band: MDF brown (white text readable)
AMBER = colors.HexColor("#8a5a00")
PART_BAND = {"A": WOOD, "B": ORANGE, "C": NAVY}
PART_NAME = {"A": "Part A - laser-cut structure", "B": "Part B - 3D prints", "C": "Part C - prints in + force balance"}
BOXB = colors.HexColor("#9dbbe0")


def st(size, bold=False, color=INK, lead=1.25, **kw):
    return ParagraphStyle("s%g%s" % (size, bold), fontName=FB if bold else F, fontSize=size, leading=size * lead, textColor=color, **kw)


# --------------------------------------------------------------------------------------------- pictures
# The step pictures are re-rendered here (python make_assembly_manual.py --render) with the step_images.py
# functions, but with 1.45x bigger labels and mm added to every screw / Ø size, into build/test_img/asm/.
# step_images.py itself is not changed; without --render the last renders (or build/manual_img/) are used.
PICS = ["a02", "a03", "a04", "a05", "a06", "a07", "a08", "a09", "a10", "a11", "a12", "a13", "a14", "a15", "where_laser", "map_sections",
        "hero", "where_prints", "b03", "c01", "c02", "c03", "c04", "c05", "c06", "c07", "c08", "c09", "c10"]
LABEL_SCALE = 1.45


def fix_units(t):
    """screw sizes and diameters in picture labels get their unit: M3 x 12 -> M3 x 12 mm, Ø2 rod -> Ø2 mm rod."""
    t = re.sub(r"\b(M\d) x (\d+(?:\.\d+)?)(?![\d.])(?! ?mm)", r"\1 x \2 mm", t)
    t = re.sub(r"Ø(\d+(?:\.\d+)?)(?![\d.])(?! ?mm)(?! x)", r"Ø\1 mm", t)
    return t


def patch_labels(scale=LABEL_SCALE):
    """bigger label text (and the unit rule) for every annotation drawn in this process."""
    import annot
    if getattr(annot.Ann, "_patched", False):
        return
    tb, ms = annot.Ann._text_box, annot.Ann.measure

    def _text_box(self, xy, text, size=15, *a, **k):
        return tb(self, xy, fix_units(text), size * scale, *a, **k)

    def measure(self, text, size=15, *a, **k):
        return ms(self, fix_units(text), size * scale, *a, **k)
    annot.Ann._text_box, annot.Ann.measure, annot.Ann._patched = _text_box, measure, True


def a04_big(si):
    """step_images.a04 with the two 'slot for M20' labels pulled apart (they touch with the bigger labels)."""
    objs = si.G(si.BASE + si.SPLICE + si.FEET, fit=True)
    up = 110
    sad = [si.S.obj(n).moved((0, 0, up)) for n in si.SAD1]
    im, cam, a = si.R(objs + sad, view=si.V_MAIN)
    for n in si.SAD1:
        c = si.centre([n])
        a.arrow(c + [0, 0, up - 50], c + [0, 0, 12], width=11)
    a.label(si.centre(["M19 Saddle S1"]) + [0, -60, up + 20], "M19 = saddle S1\n(settling chamber)", (-60, -90))
    a.label(si.centre(["M21 Saddle S4"]) + [0, -45, up + 15], "M21 = saddle S4\n(diffuser)", (-40, -110))
    a.label(si.centre(["M22 Saddle S5"]) + [0, -55, up + 5], "M22 = saddle S5\n(fan)", (40, -80))
    for x in (si.SP["saddles"]["S23"]["x"]):
        a.label((x, 0, 3), "slot for M20 - LATER\n(step C7)", (-150 if x < 300 else 120, 120), "warn", 13)
    a.tag((1250, 860), "12 x 3 mm tabs  ->  12.2 x 3.2 mm slots", "note", 15)
    return si.save("a04", si.finish(im))


def map_sections_big(si):
    """step_images.map_sections with the INLET label moved clear of the SETTLING CHAMBER label."""
    o = si.O(si.EVERYTHING)
    fp = np.array([[-110, -125, 0], [680, 135, 0], [-110, 135, 240], [680, -125, 240], [680, 135, 240], [-110, -125, 240]])
    im, cam, a = si.R(o, view=(-0.55, -1.0, 0.6), size=(1600, 950), fit_pts=fp, margin=0.06)
    a.dim((-20, -110, 0), (670, -110, 0), "690 mm", off3=(0, -40, 0))
    a.dim((670, -110, 0), (670, 130, 0), "240 mm", off3=(30, 0, 0))
    xd, yd, dc = -55.0, 88.0, (30, 30, 35, 255)
    a.line((-22, yd, 0), (xd - 4, yd, 0), color=dc, width=1.3)
    a.line((-5, yd, 208), (xd - 4, yd, 208), color=dc, width=1.3)
    a.dim((xd, yd, 0), (xd, yd, 208), "208 mm high\n(+ 6 mm feet)", ext=False)
    a.flow((-25, -40, 120), (1, 0, 0), 110, "AIR IN")
    a.label((-3, 0, 205), "INLET\nM06 + screen 1", (-150, -60), "blue", 14)
    a.label((38, -73, 160), "SETTLING CHAMBER\n140 x 140 mm, 70 mm long\nstraws + 2 screens", (-10, -200), "blue", 14)
    a.label((160, -55, 150), "CONTRACTION\n140 -> 70 mm, 164.7 mm", (40, -220), "blue", 14)
    a.label((si.XM, -38, 150), "TEST SECTION\n70 x 70 mm, 140 mm long\nclear acrylic", (-20, -210), "blue", 14)
    a.label((478, -45, 150), "DIFFUSER\n70 -> 99 mm, 165.7 mm", (20, -190), "blue", 14)
    a.label((580, -60, 170), "FAN\nArctic P12 Pro", (60, -120), "blue", 14)
    a.label((320, -84, 50), "FORCE BALANCE BOX\n(load cell under the model)", (-150, 120), "blue", 14)
    return si.save("map_sections", si.finish(im))


OWN = {"a04": a04_big, "map_sections": map_sections_big}


def render_pictures(names=PICS):
    import time
    patch_labels()
    import step_images as si
    si.OUT = WORK
    for n in names:
        t = time.time()
        if n in OWN:
            OWN[n](si)
        else:
            getattr(si, n)()
        print("render", n, "%.1f s" % (time.time() - t), flush=True)


def pic(name):
    p = WORK / (name + ".png")
    return p if p.exists() else IMG / (name + ".png")


# --------------------------------------------------------------------------------------------- page furniture
class ADoc(ds.Doc):
    def footer(self):
        c = self.c
        c.setFont("Body", 7.5)
        c.setFillColor(GREY)
        c.drawString(12 * mm, 7 * mm, "ENR206 Wind Tunnel R3.2  -  1 Assembly Manual  -  all sizes in mm  -  pictures rendered from "
                                      "design/tunnel_spec.json (same geometry as the laser and print files)  -  %s" % DATE)
        c.drawRightString(PW - 12 * mm, 7 * mm, "page %d" % self.n)

    def blank(self, bookmark):
        """new page with no header band (cover)."""
        self._close()
        self.n += 1
        self.open = True
        key = "p%d" % self.n
        self.c.bookmarkPage(key)
        self.c.addOutlineEntry(bookmark, key, level=0)
        return self.c

    def step(self, sid, title, sub, part, badge=None):
        c = self.page(title, sub, band=PART_BAND[part], big=sid, bookmark="%s  %s" % (sid, title))
        if badge:
            t, kind = badge
            fg = {"warn": RED, "note": AMBER, "ok": GREEN}[kind]
            w = pdfmetrics.stringWidth(t, FK, 10) + 8 * mm
            c.setFillColor(WHITE)
            c.roundRect(PW - 12 * mm - w, PH - 17 * mm, w, 9 * mm, 2.2 * mm, stroke=0, fill=1)
            c.setFillColor(fg)
            c.setFont(FK, 10)
            c.drawCentredString(PW - 12 * mm - w / 2, PH - 13.9 * mm, t)
        return c


def ev_file(rel):
    """an image kept in 99_Source_Files/evidence_images.zip, unpacked to the build cache (matched below the top folder)."""
    import zipfile
    out = SRC / "build" / "ev_cache" / Path(rel).name
    if not out.exists():
        out.parent.mkdir(parents=True, exist_ok=True)
        key = rel.split("/", 1)[1]
        with zipfile.ZipFile(SRC / "evidence_images.zip") as z:
            name = next(n for n in z.namelist() if n.split("/", 1)[-1] == key)
            out.write_bytes(z.read(name))
    return out


def image_fit(c, path, x, y, w, h, align="c", valign="m"):
    """draw an image inside box (x, y bottom-left, w, h), keeping its aspect; returns the drawn rect."""
    im = Image.open(path)
    iw, ih = im.size
    s = min(w / iw, h / ih)
    dw, dh = iw * s, ih * s
    dx = x + (w - dw) / 2 if align == "c" else x
    dy = {"m": y + (h - dh) / 2, "t": y + h - dh, "b": y}[valign]
    c.drawImage(str(path), dx, dy, dw, dh, mask="auto")
    return dx, dy, dw, dh


def paras(items, w, sz, numbered=False, color=INK, gap=None):
    """build Paragraphs for a list; returns [(p, h)], total height."""
    gap = sz * 0.42 if gap is None else gap
    out, tot = [], 0
    for k, t in enumerate(items):
        if numbered:
            t = '<para leftIndent="%g" firstLineIndent="-%g"><b>%d</b>&nbsp;&nbsp;%s</para>' % (sz * 1.35, sz * 1.35, k + 1, t)
        elif not t.startswith("<para"):
            t = '<para leftIndent="%g" firstLineIndent="-%g">&bull;&nbsp;%s</para>' % (sz * 0.95, sz * 0.95, t)
        p = Paragraph(t, st(sz, color=color))
        _, h = p.wrap(w, 1000)
        out.append((p, h))
        tot += h + gap
    return out, tot - (gap if out else 0)


def draw_paras(c, built, x, y_top, gap):
    y = y_top
    for p, h in built:
        y -= h
        p.drawOn(c, x, y)
        y -= gap
    return y


def para_block(c, items, x, y_top, w, h, sizes=(9.4, 9.0, 8.6, 8.2, 7.8), numbered=False, color=INK):
    """paragraphs from y_top down inside w x h; the largest size that fits. returns the used height."""
    for sz in sizes:
        built, tot = paras(items, w, sz, numbered, color)
        if tot <= h or sz == sizes[-1]:
            draw_paras(c, built, x, y_top, sz * 0.42)
            return tot
    return 0


def icon(c, kind, x, y, r=3.2 * mm):
    if kind == "do":
        c.setFillColor(NAVY)
        c.circle(x, y, r, stroke=0, fill=1)
        c.setStrokeColor(WHITE)
        c.setLineWidth(1.6)
        c.line(x - r * 0.45, y, x + r * 0.45, y)
        c.line(x + r * 0.1, y + r * 0.35, x + r * 0.45, y)
        c.line(x + r * 0.1, y - r * 0.35, x + r * 0.45, y)
    elif kind == "warn":
        c.setFillColor(RED)
        p = c.beginPath()
        p.moveTo(x, y + r)
        p.lineTo(x + r * 1.1, y - r * 0.85)
        p.lineTo(x - r * 1.1, y - r * 0.85)
        p.close()
        c.drawPath(p, stroke=0, fill=1)
        c.setFillColor(WHITE)
        c.setFont(FK, r * 1.25)
        c.drawCentredString(x, y - r * 0.62, "!")
    elif kind == "check":
        c.setFillColor(GREEN)
        c.circle(x, y, r, stroke=0, fill=1)
        c.setStrokeColor(WHITE)
        c.setLineWidth(1.8)
        c.line(x - r * 0.5, y, x - r * 0.1, y - r * 0.42)
        c.line(x - r * 0.1, y - r * 0.42, x + r * 0.55, y + r * 0.45)


def chip(c, x, y, text, fill=colors.HexColor("#3c4048"), fg=WHITE, size=7.8):
    w = pdfmetrics.stringWidth(text, FB, size) + 3.6 * mm
    c.setFillColor(fill)
    c.roundRect(x, y, w, 5.2 * mm, 1.4 * mm, stroke=0, fill=1)
    c.setFillColor(fg)
    c.setFont(FB, size)
    c.drawString(x + 1.8 * mm, y + 1.65 * mm, text)
    return w


# --------------------------------------------------------------------------------------------- parts call-out box
def thumb_path(key):
    for p in (IMG / ("thumb_%s.png" % key), IMG / ("hw_%s.png" % key)):
        if p.exists():
            return p
    return None


def parts_box(c, items, chips, x, y_top, w, h_max):
    """LEGO parts call-out: items = [(thumb key, '2x', 'M19 saddle')]; chips = tools / glue. Returns the box bottom."""
    cols = 2
    cw = w / cols
    rows = (len(items) + cols - 1) // cols
    chip_rows = 0
    if chips:
        xx, chip_rows = 0, 1
        for t in chips:
            cwid = pdfmetrics.stringWidth(t, FB, 7.8) + 3.6 * mm + 1.6 * mm
            if xx + cwid > w - 5 * mm:
                chip_rows += 1
                xx = 0
            xx += cwid
    chip_h = chip_rows * 6.6 * mm + (2 * mm if chips else 0)
    ch = min(26 * mm, (h_max - 10 * mm - chip_h) / max(rows, 1)) if rows else 0
    h = 8 * mm + rows * ch + chip_h + 2 * mm
    y0 = y_top - h
    c.setFillColor(PALE_B)
    c.setStrokeColor(BOXB)
    c.setLineWidth(1.2)
    c.roundRect(x, y0, w, h, 3 * mm, stroke=1, fill=1)
    c.setFillColor(NAVY)
    c.setFont(FK, 9)
    c.drawString(x + 3 * mm, y_top - 5.6 * mm, "YOU NEED")
    for k, (key, qty, lab) in enumerate(items):
        r, q = divmod(k, cols)
        cx = x + q * cw
        cy = y_top - 8 * mm - (r + 1) * ch
        p = thumb_path(key) if key else None
        if p:
            image_fit(c, p, cx + 1.5 * mm, cy + 7.4 * mm, cw - 3 * mm, ch - 8.2 * mm)
        c.setFillColor(INK)
        c.setFont(FK, 11)
        c.drawString(cx + 2 * mm, cy + 2.4 * mm, qty)
        qw = pdfmetrics.stringWidth(qty, FK, 11)
        lab_lines = lab.split("\n")
        fs = 7.4
        while fs > 6.2 and max(pdfmetrics.stringWidth(ln, FB, fs) for ln in lab_lines) > cw - 5 * mm - qw:
            fs -= 0.2
        c.setFont(FB, fs)
        for i, ln in enumerate(lab_lines[:2]):
            c.drawString(cx + 3.3 * mm + qw, cy + 2.4 * mm - i * 2.9 * mm + (2.9 * mm if len(lab_lines) > 1 else 0), ln)
    if chips:
        xx = x + 3 * mm
        yy = y0 + chip_h - 6.4 * mm
        for t in chips:
            cwid = pdfmetrics.stringWidth(t, FB, 7.8) + 3.6 * mm
            if xx + cwid > x + w - 2 * mm:
                xx = x + 3 * mm
                yy -= 6.6 * mm
            fill = RED if t.startswith("!") else colors.HexColor("#3c4048")
            chip(c, xx, yy, t.lstrip("!"), fill=fill)
            xx += cwid + 1.6 * mm
    return y0


# --------------------------------------------------------------------------------------------- step page
TEXT_BOT = 12 * mm
TOP = PH - 27.5 * mm


def text_strip(c, s):
    """DO THIS (numbered) | WATCH OUT (red box) | CHECK (green box) along the bottom; returns the strip top."""
    chk = list(s.get("check", [])) + ['<font color="#8a5a00"><b>Note:</b> %s</font>' % n for n in s.get("note", [])]
    cols = [("DO THIS", "do", s.get("do", []), True, 0.48), ("WATCH OUT", "warn", s.get("warn", []), False, 0.26),
            ("CHECK", "check", chk, False, 0.26)]
    W = PW - 20 * mm
    gap = 4 * mm
    usable = W - 2 * gap
    pad = 2.6 * mm
    for sz in (9.6, 9.3, 9.0, 8.7, 8.4, 8.1, 7.8):
        built = []
        for _, _, items, num, fr in cols:
            w = usable * fr - (2 * pad if not num else 0)
            built.append(paras(items, w, sz, num) if items else ([], 0))
        need = max(t for _, t in built) + 10 * mm
        if need <= 70 * mm:
            break
    need = max(need, 36 * mm)
    top = TEXT_BOT + need
    x = 10 * mm
    for (title, ic, items, num, fr), (bl, _) in zip(cols, built):
        w = usable * fr
        if items:
            if ic != "do":
                c.setFillColor(PALE_R if ic == "warn" else PALE_G)
                c.roundRect(x, TEXT_BOT, w, need, 2.5 * mm, stroke=0, fill=1)
            ix = x + (pad if ic != "do" else 0)
            icon(c, ic, ix + 3.2 * mm, top - 4.6 * mm)
            c.setFillColor({"do": NAVY, "warn": RED, "check": GREEN}[ic])
            c.setFont(FK, 9.5)
            c.drawString(ix + 8 * mm, top - 6 * mm, title)
            draw_paras(c, bl, ix, top - 10 * mm, sz * 0.42)
        x += w + gap
    return top


def step_page(d, s):
    c = d.step(s["id"], s["title"], s.get("sub", ""), s["part"], s.get("badge"))
    text_top = text_strip(c, s)
    has_box = bool(s.get("parts") or s.get("chips"))
    box_w = 64 * mm
    if has_box:
        parts_box(c, s.get("parts", []), s.get("chips", []), 10 * mm, TOP, box_w, TOP - text_top - 3 * mm)
    ix = 10 * mm + (box_w + 4 * mm if has_box else 0)
    image_fit(c, s.get("img_path") or pic(s["img"]), ix, text_top + 3 * mm, PW - 10 * mm - ix, TOP - text_top - 3 * mm)
    c.setStrokeColor(ds.LINE)
    c.setLineWidth(0.8)
    c.line(10 * mm, text_top + 1.5 * mm, PW - 10 * mm, text_top + 1.5 * mm)


# --------------------------------------------------------------------------------------------- simple info pages
def sub_head(c, text, x, y, color=NAVY, size=11.5):
    c.setFillColor(color)
    c.setFont(FK, size)
    c.drawString(x, y, text)


def table(c, rows, widths, x, y_top, fs=8.2, header=True, zebra=True):
    data = [[Paragraph(str(v), st(fs, bold=(header and r == 0), color=WHITE if (header and r == 0) else INK)) for v in row]
            for r, row in enumerate(rows)]
    t = Table(data, colWidths=widths)
    sty = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#c9ced6")),
           ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3), ("TOPPADDING", (0, 0), (-1, -1), 1.8),
           ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    if header:
        sty.append(("BACKGROUND", (0, 0), (-1, 0), NAVY))
    if zebra:
        for r in range(1, len(rows)):
            if r % 2 == 0:
                sty.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#f3f5f8")))
    t.setStyle(TableStyle(sty))
    w, h = t.wrap(sum(widths), PH)
    t.drawOn(c, x, y_top - h)
    return h


def cover(d):
    c = d.blank("Cover")
    c.setFillColor(colors.HexColor("#eef3f9"))
    c.rect(0, 0, PW, PH, stroke=0, fill=1)
    c.setFillColor(NAVY)
    c.rect(0, PH - 36 * mm, PW, 36 * mm, stroke=0, fill=1)
    c.setFillColor(WHITE)
    c.setFont(FK, 30)
    c.drawString(12 * mm, PH - 17 * mm, "ENR206 DESKTOP WIND TUNNEL")
    c.setFont(FK, 17)
    c.drawString(12 * mm, PH - 28 * mm, "1  ASSEMBLY MANUAL")
    c.setFont(FB, 12)
    c.drawString(12 * mm + pdfmetrics.stringWidth("1  ASSEMBLY MANUAL", FK, 17) + 6 * mm, PH - 28 * mm,
                 "structure, 3D prints, force balance  -  design R3.2")
    image_fit(c, pic("hero"), 10 * mm, 40 * mm, PW - 20 * mm, PH - 80 * mm)
    boxes = [("A", WOOD, "Laser-cut structure", "no prints needed"), ("B", ORANGE, "3D prints", "2 PLA plates"),
             ("C", NAVY, "Prints + balance", "after printing")]
    bw = 62 * mm
    for k, (p, col, t, s) in enumerate(boxes):
        x = 10 * mm + k * (bw + 4 * mm)
        c.setFillColor(col)
        c.roundRect(x, 13 * mm, bw, 22 * mm, 3 * mm, stroke=0, fill=1)
        c.setFillColor(WHITE)
        c.setFont(FK, 24)
        c.drawString(x + 4 * mm, 20 * mm, p)
        c.setFont(FK, 11)
        c.drawString(x + 15 * mm, 25 * mm, t)
        c.setFont(FB, 9)
        c.drawString(x + 15 * mm, 18.5 * mm, s)
    x = 10 * mm + 3 * (bw + 4 * mm)
    w = PW - 10 * mm - x
    c.setFillColor(WHITE)
    c.setStrokeColor(NAVY)
    c.setLineWidth(1.4)
    c.roundRect(x, 13 * mm, w, 22 * mm, 3 * mm, stroke=1, fill=1)
    c.setFillColor(NAVY)
    c.setFont(FK, 10.5)
    c.drawString(x + 4 * mm, 28.5 * mm, "THEN")
    c.setFont(FB, 10)
    c.drawString(x + 4 * mm, 22.5 * mm, "2  Electronics Manual")
    c.drawString(x + 4 * mm, 16.5 * mm, "3  Test and Calibration Manual")


LEGEND = [("swatch", "#cca066", "FULL COLOUR", "parts you add in THIS step"),
          ("swatch", "#e8e2d8", "FADED", "parts built in earlier steps"),
          ("swatch", "#f58521", "ORANGE", "3D-printed part (PLA) - Part B"),
          ("swatch", "#bfe0f4", "CLEAR BLUE", "clear acrylic (M13, M14, M15)"),
          ("swatch", "#4688e0", "BLUE BAND", "tape round the outside of a seam"),
          ("arrow", "#1f5fbe", "BLUE ARROW", "move the part this way"),
          ("arrow", "#c62828", "RED ARROW", "press in with the hot iron (inserts)"),
          ("dash", "#3c3c46", "DASHED LINE", "screw path, or where a part slides in"),
          ("ring", "#c62828", "RED RING", "look here - a hole or detail that matters"),
          ("label", "#18345c", "M19", "laser part ID (pencil it on the piece)"),
          ("label", "#e2700c", "P07", "printed part"),
          ("label", "#3c4048", "M3 x 12 mm", "bought part, screw, nut, module"),
          ("flow", "#1478d2", "FLOW", "air direction, inlet to fan (+X)")]


def how_to_read(d):
    c = d.page("HOW TO READ THIS MANUAL", "one step per page, like a LEGO manual")
    y = TOP - 6 * mm
    x = 14 * mm
    sub_head(c, "What the pictures mean", x, y + 1 * mm)
    y -= 9 * mm
    for k, (kind, col, name, text) in enumerate(LEGEND):
        cc = colors.HexColor(col)
        yy = y - k * 8.4 * mm
        if kind == "swatch":
            c.setFillColor(cc)
            c.setStrokeColor(INK)
            c.setLineWidth(0.8)
            c.rect(x, yy - 2 * mm, 15 * mm, 6 * mm, stroke=1, fill=1)
        elif kind in ("arrow", "flow"):
            c.setFillColor(cc)
            p = c.beginPath()
            for px, py in ((0, 0), (9, 0), (9, -1.5), (15, 1), (9, 3.5), (9, 2), (0, 2)):
                (p.moveTo if px == 0 and py == 0 else p.lineTo)(x + px * mm, yy + py * mm)
            p.close()
            c.drawPath(p, stroke=0, fill=1)
        elif kind == "dash":
            c.setStrokeColor(cc)
            c.setDash(3, 2)
            c.setLineWidth(1.2)
            c.line(x, yy + 1 * mm, x + 15 * mm, yy + 1 * mm)
            c.setDash()
        elif kind == "ring":
            c.setStrokeColor(cc)
            c.setLineWidth(1.8)
            c.circle(x + 7.5 * mm, yy + 1 * mm, 3 * mm, stroke=1, fill=0)
        elif kind == "label":
            fill = WHITE if col == "#18345c" else cc
            c.setFillColor(fill)
            c.setStrokeColor(cc)
            c.setLineWidth(1)
            c.roundRect(x, yy - 1.8 * mm, 17 * mm, 5.8 * mm, 1.4 * mm, stroke=1, fill=1)
            c.setFillColor(INK if col == "#18345c" else WHITE)
            c.setFont(FB, 8)
            c.drawCentredString(x + 8.5 * mm, yy, name)
            name = ""
        c.setFillColor(INK)
        c.setFont(FB, 9.5)
        c.drawString(x + 21 * mm, yy, name)
        c.setFont(F, 9.5)
        c.drawString(x + 21 * mm + (pdfmetrics.stringWidth(name, FB, 9.5) + 2 * mm if name else 0), yy, text)
    # page anatomy
    yy = y - len(LEGEND) * 8.4 * mm - 2 * mm
    for k, (ic, t, u) in enumerate([("do", "DO THIS", "numbered actions, in order"), ("warn", "WATCH OUT", "mistakes that are hard to undo"),
                                    ("check", "CHECK", "test it before the next step")]):
        icon(c, ic, x + 7.5 * mm, yy - k * 7.6 * mm + 1 * mm)
        c.setFillColor(INK)
        c.setFont(FB, 9.5)
        c.drawString(x + 21 * mm, yy - k * 7.6 * mm, t)
        c.setFont(F, 9.5)
        c.drawString(x + 21 * mm + pdfmetrics.stringWidth(t, FB, 9.5) + 2 * mm, yy - k * 7.6 * mm, u)
    # golden rules (box sized to its text)
    rx, rw = 152 * mm, PW - 152 * mm - 12 * mm
    rules = ["<b>Dry-fit first.</b> Every joint is a butt joint: hold it, check square, then glue.",
             "<b>Pencil the part ID</b> on each piece (hidden face) as it leaves the sheet.",
             "<b>FLOW arrows</b> engraved on M01-M03, M07, M08, M10, M13, M15, M16 all point from the inlet to the fan.",
             "<b>Never sand</b> the Ø2 mm tap hole in M08; keep glue out of it.",
             "<b>No prints yet?</b> Part A needs none. The 7 balance-box pieces wait (A11; glued in C7, M29 taped in C8).",
             "<b>MDF crushes:</b> finger-tight + a quarter turn on every M3 nut.",
             "<b>No finger guard</b> on the fan (R3.2): keep fingers out of the exhaust when it is powered.",
             "<b>Every size is in mm.</b> Pictures are rendered from the design spec, so they match the cut and print files."]
    built, tot = paras(rules, rw, 9.6)
    bh = tot + 16 * mm
    c.setFillColor(PALE)
    c.roundRect(rx - 4 * mm, TOP - bh, rw + 6 * mm, bh, 4 * mm, stroke=0, fill=1)
    sub_head(c, "Golden rules", rx, TOP - 6.5 * mm, ORANGE_D, 13)
    draw_paras(c, built, rx, TOP - 11 * mm, 9.6 * 0.42)
    anatomy(c, rx - 4 * mm, TEXT_BOT + 2 * mm, rw + 6 * mm, TOP - bh - 8 * mm - TEXT_BOT - 2 * mm)


def anatomy(c, x, y, w, h):
    """small sketch of a step page with numbered zones."""
    sub_head(c, "A step page", x, y + h + 2.5 * mm, NAVY, 11)
    pw = min(w * 0.58, h * 1.414)
    ph = pw / 1.414
    px, py = x, y + (h - ph) / 2
    c.setStrokeColor(GREY)
    c.setLineWidth(0.8)
    c.setFillColor(WHITE)
    c.rect(px, py, pw, ph, stroke=1, fill=1)
    band = ph * 0.13
    c.setFillColor(WOOD)
    c.rect(px, py + ph - band, pw, band, stroke=0, fill=1)
    c.setFillColor(WHITE)
    c.setFont(FK, band * 0.62)
    c.drawString(px + 2 * mm, py + ph - band * 0.78, "A2")
    zones = []
    strip = ph * 0.27
    gx = pw * 0.015
    bx, by, bw_, bh_ = px + gx, py + strip + gx * 2, pw * 0.24, ph - band - strip - gx * 4
    c.setFillColor(PALE_B)
    c.roundRect(bx, by + bh_ * 0.35, bw_, bh_ * 0.65, 1.2 * mm, stroke=0, fill=1)
    zones.append((bx + bw_ / 2, by + bh_ * 0.67))
    c.setFillColor(colors.HexColor("#e9e2d6"))
    c.rect(bx + bw_ + gx, by, pw - bw_ - 3 * gx, bh_, stroke=0, fill=1)
    zones.append((bx + bw_ + gx + (pw - bw_ - 3 * gx) / 2, by + bh_ / 2))
    sw = (pw - 4 * gx) / 3
    for k, col in enumerate((colors.HexColor("#f3f5f8"), PALE_R, PALE_G)):
        c.setFillColor(col)
        c.rect(px + gx + k * (sw + gx), py + gx, sw, strip, stroke=0, fill=1)
        zones.append((px + gx + k * (sw + gx) + sw / 2, py + gx + strip / 2))
    zones.insert(0, (px + pw * 0.4, py + ph - band / 2))
    names = ["step number + what you build", "YOU NEED: parts and tools", "the picture: where it goes",
             "DO THIS: actions in order", "WATCH OUT: hard to undo", "CHECK: before the next step"]
    for k, (zx, zy) in enumerate(zones):
        c.setFillColor(ORANGE)
        c.circle(zx, zy, 2.6 * mm, stroke=0, fill=1)
        c.setFillColor(WHITE)
        c.setFont(FK, 8.5)
        c.drawCentredString(zx, zy - 1.1 * mm, str(k + 1))
    lx = px + pw + 4 * mm
    ly = py + ph - 4 * mm
    step = ph / 6.2
    for k, t in enumerate(names):
        c.setFillColor(ORANGE)
        c.circle(lx + 2.4 * mm, ly - k * step + 1.1 * mm, 2.4 * mm, stroke=0, fill=1)
        c.setFillColor(WHITE)
        c.setFont(FK, 8)
        c.drawCentredString(lx + 2.4 * mm, ly - k * step, str(k + 1))
        c.setFillColor(INK)
        c.setFont(F, 8.8)
        c.drawString(lx + 6.5 * mm, ly - k * step, t)


def tools_page(d):
    c = d.page("TOOLS, GLUE AND THE FLANGE BOLT", "have these on the table before step A1")
    x, w = 12 * mm, 132 * mm
    sub_head(c, "Tools", x, TOP - 5 * mm)
    para_block(c, ["Calipers, steel ruler, set square, pencil",
                   "Sandpaper 120 + 240 grit on a flat block; craft knife + cutting mat",
                   "Phillips screwdriver; 5.5 mm + 7 mm spanners (or pliers) for M3 / M4 nuts; 2.5 mm hex key",
                   "Soldering iron (heat-set inserts at 190-200 °C)",
                   "Hot-glue gun; small clamps (or masking tape as clamps); a flat table"],
               x, TOP - 9 * mm, w, 45 * mm, sizes=(10, 9.6, 9.2))
    sub_head(c, "Which glue where", x, TOP - 60 * mm)
    table(c, [["Joint", "Glue", "How"],
              ["MDF to MDF", "wood glue (PVA)", "thin film; hold / tape 30-60 min; full strength next day"],
              ["acrylic to acrylic", "CA (super glue) or acrylic solvent cement", "thin bead OUTSIDE the joint; CA fumes fog acrylic: little glue, air flow"],
              ["acrylic to MDF", "CA only (acrylic cement does not bond MDF)", "thin bead outside the joint, hold 1 min"],
              ["printed PLA to MDF / acrylic", "CA or epoxy; hot glue where the step says", "PLA softens above ~55 °C: no hot car, no sun"],
              ["P10 pod, cable holes", "hot glue / Blu-Tack", "must be AIRTIGHT: half of the airspeed sensor"],
              ["flange joints", "NO glue: bolted dry", "M3 x 12 mm, then tape round the outside seam"]],
          [34 * mm, 46 * mm, 52 * mm], x, TOP - 64 * mm, fs=8.6)
    rx = 152 * mm
    sub_head(c, "One flange bolt, every time", rx, TOP - 5 * mm)
    image_fit(c, GIMG / "flange_joint.png", rx, 70 * mm, PW - 12 * mm - rx, TOP - 12 * mm - 70 * mm)
    para_block(c, ["Screw - washer - flange - (net: inlet and J1 only) - flange - washer - nut.",
                   "About 2 mm (2.3-2.6 mm) of thread sticks out of the nut: that is right.",
                   "Corner bolts first, then the middle ones; finger-tight + a quarter turn.",
                   "No foam gasket (R3.2): after bolting, tape round the OUTSIDE of the seam."],
               rx, 66 * mm, PW - 12 * mm - rx, 52 * mm, sizes=(10, 9.6, 9.2))


def overview(d):
    c = d.page("WHAT YOU ARE BUILDING", "air is PULLED through by the fan at the back end")
    image_fit(c, pic("map_sections"), 10 * mm, 62 * mm, 168 * mm, TOP - 62 * mm)
    rows = [["Section", "Laser parts (3 mm MDF unless ACRYLIC)", "Printed", "Bought / other"],
            ["Base 690 x 240 mm", "M01, M02, M03, splices M04 x2", "-", "12 rubber feet, 8x M3 x 10 mm"],
            ["Saddles", "M19 (S1), M20 x2 (S2, S3), M21 (S4), M22 (S5)", "P09 on S5", "-"],
            ["Inlet + settling chamber", "M06, M05 x2, M07 x2, M08 x2, M09 x4", "P10 pod", "529 straw cells, 2 screens"],
            ["Contraction", "M05, M10 x2, M11 x2, M12", "-", "-"],
            ["Test section", "M12 x2; M13, M14 x2, M15 = ACRYLIC", "P06 x2, P07 x4, P12, P04 / P05", "4x M3 x 8 mm, inserts, NTC probe"],
            ["Diffuser", "M12, M16 x2, M17 x2, M18", "-", "-"],
            ["Fan", "M25", "-", "Arctic P12 Pro, 4x M4 x 35 mm"],
            ["Force balance box", "M28 x2, M29, M30 x2 (+ S2 / S3)", "P03, P08, P13 (+ P14 / P15 to calibrate)", "1 kg load cell, Ø2 mm rod"],
            ["Control panel (HOLD)", "M23 - not cut yet", "P11 x2", "-"]]
    table(c, rows, [24 * mm, 36 * mm, 21 * mm, 24 * mm], 180 * mm, TOP, fs=7.6)
    para_block(c, ["<b>Air path:</b> inlet -> straws -> settling chamber -> contraction -> clear test section -> diffuser -> fan.",
                   "<b>Order:</b> A laser parts (no prints) -> B print the 18 PLA parts -> C fit the prints, build and set the force balance, "
                   "close the box. Then the Electronics Manual, then the Test and Calibration Manual.",
                   "<b>Sizes:</b> test section 70 x 70 mm inside, 140 mm long; settling chamber 140 x 140 mm, 70 mm long; contraction 164.7 mm "
                   "(140 -> 70 mm); diffuser 165.7 mm (70 -> 99 mm); fan 120 x 120 x 25 mm; centreline 120 mm above the base underside.",
                   "<b>Sides:</b> +Y = electronics side (breadboard, control panel, pod P10). -Y = balance-box side (M28 moved out to Y -85 mm). "
                   "Pictures are mostly seen from -Y, inlet on the left."],
               10 * mm, 58 * mm, PW - 20 * mm, 44 * mm, sizes=(9.6, 9.2, 8.8, 8.4))


def where_laser_page(d):
    c = d.page("WHERE EVERY LASER-CUT PART GOES", "exploded: base lowered, balance box pulled to the front; M23 not cut yet", band=WOOD)
    image_fit(c, pic("where_laser"), 10 * mm, TEXT_BOT, PW - 20 * mm, TOP - TEXT_BOT)


def add_mm(t):
    """put the unit on every size inside a part name (Flange 140 -> Flange 140 mm, Ø2 x 48 -> Ø2 x 48 mm, 6 x 38 -> 6 x 38 mm)."""
    t = re.sub(r"(Flange \d+(?:\.\d+)?)(?![\d.])(?! mm)", r"\1 mm", t)
    t = re.sub(r"(Ø\d+(?:\.\d+)?(?: x \d+(?:\.\d+)?)*)(?![\d.])(?! mm)", r"\1 mm", t)
    t = re.sub(r"(\d+(?:\.\d+)? x \d+(?:\.\d+)?(?: x \d+(?:\.\d+)?)*)(?![\d.])(?! mm)", r"\1 mm", t)
    return t


def read_cutlists():
    rows = []
    for f, mat in ((PKG / "02_Laser_Cutting" / "MDF_3mm" / "CUTTING_LIST.csv", "MDF"),
                   (PKG / "02_Laser_Cutting" / "MDF_3mm" / "acrylic_windows" / "CUTTING_LIST.csv", "ACRYLIC")):
        with open(f, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                r["mat"] = mat
                rows.append(r)
    return rows


WHERE = {"M01": "base, inlet end", "M02": "base, middle (balance holes)", "M03": "base, fan end", "M04": "splice ON TOP of each base joint",
         "M05": "settling in / out + contraction in", "M06": "inlet frame (clamps screen 1)", "M07": "settling top / bottom",
         "M08": "settling sides (Ø2 mm tap)", "M09": "straw stops, inside corners", "M10": "contraction top / bottom", "M11": "contraction sides",
         "M12": "test-section ends + mating flanges", "M13": "test-section floor (Ø8 mm hole)", "M14": "test-section side walls",
         "M15": "removable lid", "M16": "diffuser top / bottom", "M17": "diffuser sides", "M18": "diffuser exit flange", "M19": "saddle S1",
         "M20": "saddles S2 / S3 (= box ends)", "M21": "saddle S4", "M22": "saddle S5", "M25": "fan plate", "M28": "balance box sides",
         "M29": "balance box cover (taped)", "M30": "balance box end plates"}


def inventory_pages(d):
    rows = read_cutlists()
    rows.sort(key=lambda r: r["part"])
    per = 16
    npg = (len(rows) + per - 1) // per
    for pg in range(0, len(rows), per):
        c = d.page("LASER PARTS INVENTORY  %d / %d" % (pg // per + 1, npg),
                   "41 MDF + 4 clear acrylic pieces, all 3 mm thick", band=WOOD)
        cw, chh = (PW - 20 * mm) / 4, (TOP - TEXT_BOT) / 4
        for k, r in enumerate(rows[pg:pg + per]):
            q, rr = k % 4, k // 4
            x = 10 * mm + q * cw
            y = TOP - (rr + 1) * chh
            acr = r["mat"] == "ACRYLIC"
            c.setFillColor(colors.HexColor("#eaf5fc") if acr else colors.HexColor("#faf6ef"))
            c.setStrokeColor(colors.HexColor("#9cc7e2") if acr else colors.HexColor("#d9c7a8"))
            c.roundRect(x + 1 * mm, y + 1 * mm, cw - 2 * mm, chh - 2 * mm, 2.5 * mm, stroke=1, fill=1)
            p = thumb_path(r["part"])
            if p:
                image_fit(c, p, x + 2 * mm, y + 14 * mm, cw - 4 * mm, chh - 22 * mm)
            c.setFillColor(WOOD if not acr else colors.HexColor("#2a7cb0"))
            c.setFont(FK, 13)
            c.drawString(x + 3 * mm, y + chh - 7.5 * mm, r["part"])
            c.setFillColor(INK)
            c.setFont(FK, 12)
            c.drawRightString(x + cw - 3 * mm, y + chh - 7.5 * mm, "%sx" % r["qty"])
            sx, sy = [float(v) for v in r["size_mm"].split(" x ")]
            nm = add_mm(r["name"])
            fs = 8.2
            while fs > 6.6 and pdfmetrics.stringWidth(nm, FB, fs) > cw - 6 * mm:
                fs -= 0.2
            c.setFont(FB, fs)
            c.drawString(x + 3 * mm, y + 9.6 * mm, nm)
            c.setFont(F, 7.6)
            sheets = ("acrylic sheet 1" if acr else "sheet " + ", ".join(r["nest_sheets"].split()))
            c.drawString(x + 3 * mm, y + 6 * mm, "%g x %g mm  |  %s  |  %s" % (sx, sy, "ACRYLIC" if acr else "MDF", sheets))
            c.setFillColor(GREY)
            c.drawString(x + 3 * mm, y + 2.6 * mm, "goes: " + WHERE.get(r["part"], ""))


HW = [("m3x12", "40x", "M3 x 12 mm", "32 flange joints (inlet 8, J1 8, J2 4, J3 4, J4 8) + 6 P03 / P13 to the base + 2 stop screws (socket head, 2.5 mm hex)"),
      ("m3x10", "8x", "M3 x 10 mm", "base splice plates M04 (4 each)"),
      ("m3x8", "4x", "M3 x 8 mm", "lid M15 into the 4 lid blocks P07"),
      ("m4x35", "4x", "M4 x 35 mm button head", "fan to the fan plate M25 (M4 x 40 mm + 2 washers also fits)"),
      ("m4x12", "4x", "M4 x 12 mm + M4 washer", "load cell into P03 / P08 (Ø5.5 mm slots); standard Ø9 mm washer only: a bigger one or an M5 head can touch P13"),
      ("nut3", "46x", "M3 nut", "every M3 joint: 32 flange + 8 splice + 6 P03 / P13"),
      ("washer3", "70x", "M3 washer", "2 per flange bolt (64) + 1 per P03 / P13 bolt (6)"),
      ("nut4", "4x", "M4 nyloc nut", "fan screws"),
      ("rwasher4", "4x", "M4 rubber washer", "fan screws, fan side (damps vibration)"),
      ("insert", "6x", "M3 x 6 mm heat-set insert", "4 in the P07 lid blocks, 2 in the P13 posts"),
      ("foot", "12x", "rubber foot Ø15 x 6 mm", "under the base, on the engraved + marks"),
      ("rod", "1x", "Ø2 mm steel / brass rod", "sting 48 mm + calibration pulley axle 20 mm")]


def hardware_page(d):
    c = d.page("HARDWARE BAG AND CONSUMABLES", "your own stock: count each step's screws into a cup first")
    cw, chh = (PW - 20 * mm) / 4, 26 * mm
    for k, (key, q, name, use) in enumerate(HW):
        col, row = k % 4, k // 4
        x = 10 * mm + col * cw
        y = TOP - (row + 1) * chh
        c.setFillColor(PALE_B)
        c.setStrokeColor(BOXB)
        c.roundRect(x + 1 * mm, y + 1 * mm, cw - 2 * mm, chh - 2 * mm, 2.5 * mm, stroke=1, fill=1)
        image_fit(c, thumb_path(key), x + 2 * mm, y + 3 * mm, 22 * mm, chh - 6 * mm)
        c.setFillColor(INK)
        c.setFont(FK, 12)
        c.drawString(x + 25 * mm, y + chh - 7.5 * mm, q)
        nx = x + 25 * mm + pdfmetrics.stringWidth(q, FK, 12) + 2 * mm
        fs = 8.6
        while fs > 6 and nx + pdfmetrics.stringWidth(name, FB, fs) > x + cw - 3 * mm:
            fs -= 0.2
        c.setFont(FB, fs)
        c.drawString(nx, y + chh - 7.5 * mm, name)
        para_block(c, [use], x + 25 * mm, y + chh - 9.5 * mm, cw - 28 * mm, 14 * mm, sizes=(7.6, 7.2, 6.8))
    y0 = TOP - 3 * chh - 7 * mm
    sub_head(c, "Consumables", 12 * mm, y0)
    para_block(c, ["<b>Paper straws 6 x 200 mm:</b> 106 straws -> 529 cells of 38 mm (pack of 200 bought).",
                   "<b>Fibreglass net, 120 GSM:</b> 2 squares 150 x 150 mm (inlet screen + J1 turbulence screen).",
                   "<b>Glue:</b> wood glue (PVA), CA super glue, hot-glue gun + sticks, acrylic cement (optional).",
                   "<b>Tape:</b> masking + electrical (every flange seam, lid seams, M29 cover); double-sided foam tape (sensor boards).",
                   "<b>Blu-Tack:</b> cable holes, fan-screw reliefs in M18, NTC probe port.",
                   "<b>Nail varnish or threadlocker</b> (2 stop screws); <b>80 gsm paper strip</b> = 0.1 mm feeler gauge.",
                   "<b>For calibration later:</b> sewing thread + 0.1-5 g masses (or washers weighed on a 0.01 g scale)."],
               12 * mm, y0 - 4 * mm, 165 * mm, y0 - 4 * mm - TEXT_BOT, sizes=(9.6, 9.2, 8.8, 8.4))
    rx = 186 * mm
    built, tot = paras(["4x M3 x 12 mm + 12 more M3 nuts for the perfboard standoffs, and every wire, board and module: "
                        "2 Electronics Manual.",
                        "Masses, thread, scale: 3 Test and Calibration Manual."], PW - 13 * mm - rx, 9.4)
    c.setFillColor(PALE)
    c.roundRect(rx - 3 * mm, y0 - 9 * mm - tot, PW - 10 * mm - rx + 3 * mm, tot + 15 * mm, 3 * mm, stroke=0, fill=1)
    sub_head(c, "Not in this bag", rx, y0 - 1 * mm, ORANGE_D, 10.5)
    draw_paras(c, built, rx, y0 - 5 * mm, 9.4 * 0.42)


def done_page(d, img, head, lines, sub=""):
    c = d.page(head, sub, band=GREEN)
    image_fit(c, pic(img), 10 * mm, 56 * mm, PW - 20 * mm, TOP - 56 * mm)
    para_block(c, lines, 14 * mm, 52 * mm, PW - 28 * mm, 40 * mm, sizes=(10.4, 10, 9.6, 9.2))
    return c


# ============================================================================================= STEPS
P = lambda key, q, lab: (key, q, lab)  # noqa: E731

A_STEPS = [
    dict(id="A1", part="A", title="Check, name and sort every laser piece", img_path=WORK / "_sheets_grid.png",
         sub="41 MDF pieces from 8 sheets + 4 clear acrylic pieces (sizes: inventory pages)",
         parts=[], chips=["pencil", "calipers", "6 bags / boxes"],
         do=["Lay the pieces out by sheet. Pencil each part ID on its hidden face (inside or underneath); sheet maps "
             "with every ID: <b>Laser-Cut Parts Guide</b> (02_Laser_Cutting).",
             "Count <b>41 MDF + 4 acrylic</b> (M13 floor, M14 x2 walls, M15 lid). Re-cut a broken piece from 02_Laser_Cutting/MDF_3mm/individual/ "
             "(acrylic: MDF_3mm/acrylic_windows/individual/); cut the kerf coupon first.",
             "Sort into 6 bags: <b>BASE</b> M01-M04 | <b>SETTLING</b> M05 x3, M06, M07 x2, M08 x2, M09 x4 | <b>CONTRACTION</b> M10 x2, M11 x2 | "
             "<b>TEST SECTION</b> M12 x4, M13, M14 x2, M15 | <b>DIFFUSER + FAN</b> M16 x2, M17 x2, M18, M25 | "
             "<b>SADDLES + BOX</b> M19, M20 x2, M21, M22, M28 x2, M29, M30 x2.",
             "Caliper the sheet thickness (design 3.0 mm). Write it down."],
         warn=["Look-alikes: <b>M07</b> 70 x 146 mm vs <b>M08</b> 70 x 140 mm (Ø2 mm hole + FLOW arrow). M10 / M11 and M16 / M17 differ by 6 mm in width: measure.",
               "M05 and M06 are the same 176 mm square: any one can be M06.",
               "Keep the film on the acrylic until it is glued."],
         check=["Every piece has its ID in pencil.", "Totals: 41 MDF + 4 acrylic."],
         note=["M23 control panel is NOT cut yet (HOLD until the LCD, knob and switch are measured)."]),
    dict(id="A2", part="A", title="Base plate: 3 segments + 2 splice plates", img="a02",
         parts=[P("M01", "1x", "M01"), P("M02", "1x", "M02"), P("M03", "1x", "M03"), P("M04", "2x", "M04 splice"), P("m3x10", "8x", "M3 x 10 mm"),
                P("nut3", "8x", "M3 nut")],
         chips=["wood glue", "weights"],
         do=["Lay M01 (220 x 240 mm), M02 (320 x 240 mm), M03 (150 x 240 mm) in a row, <b>engraved side UP</b>, all FLOW arrows one way "
             "(M01 = inlet end, M03 = fan end).",
             "Push the joints tight (220 mm and 540 mm from the M01 end). Wood glue under each <b>M04</b> splice (50 x 180 mm); lay it "
             "<b>ON TOP</b> across the joint, holes over holes.",
             "Per splice: 4x M3 x 10 mm from the top, nut underneath. Finger-tight + a quarter turn.",
             "Weigh the joints flat while the glue sets (30-60 min)."],
         warn=["Splices go ON TOP: the feet and the nuts are underneath.", "M02 has the saddle slots and the balance holes: do not swap it."],
         check=["Base flat (no rocking) and straight (string or long ruler on the edge): 690 x 240 mm.", "FLOW arrows near the +Y (electronics) long edge."]),
    dict(id="A3", part="A", title="Rubber feet underneath", img="a03",
         parts=[P("foot", "12x", "rubber foot\nØ15 x 6 mm")], chips=["pencil", "ruler", "cloth"],
         do=["Turn the base over onto a cloth (protects the splices).",
             "Mark 12 foot centres: copy the engraved <b>+</b> marks through, or measure. Rows <b>10 mm</b> in from the front (-Y) edge and "
             "<b>30 mm</b> in from the back (+Y) edge; at <b>58, 305, 340, 375, 499, 600 mm</b> from the M01 end.",
             "Peel and press a foot on each mark."],
         warn=["Stay clear of the splice nuts: 208 / 233 mm and 528 / 553 mm from the M01 end."],
         check=["The base stands on all 12 feet without rocking."]),
    dict(id="A4", part="A", title="Saddles S1, S4, S5", img="a04",
         parts=[P("M19", "1x", "M19 = S1"), P("M21", "1x", "M21 = S4"), P("M22", "1x", "M22 = S5")], chips=["wood glue", "set square", "tape"],
         do=["Each saddle's two 12 x 3 mm tabs fit only its own 12.2 x 3.2 mm slots (tab spacing 120 / 76 / 90 mm).",
             "<b>S1 = M19</b> (widest, settling chamber) at the inlet end; <b>S4 = M21</b> (diffuser); <b>S5 = M22</b> (fan) at the fan end.",
             "Glue in the slots, set each exactly 90° to the base with a set square, tape it while the glue sets."],
         warn=["Leave <b>M20 (S2 / S3)</b> out: their slots stay empty until C7 (they are also the balance-box ends)."],
         check=["Sight along the base: the 3 cradles line up.",
                "Saddle centres 38 mm (S1), 478.5 mm (S4), 579.9 mm (S5) from the inlet face (+20 mm from the M01 end)."]),
    dict(id="A5", part="A", title="Settling chamber box", img="a05", sub="built on one M05 flange: the OUTLET end (joint J1)",
         parts=[P("M08", "2x", "M08 side"), P("M07", "2x", "M07 top /\nbottom"), P("M05", "1x", "M05 flange")], chips=["wood glue", "set square"],
         do=["Lay one <b>M05</b> flat: the outlet end (joint J1). Build the box standing on it (shown on its side).",
             "Glue both <b>M08</b> walls (70 x 140 mm) upright, inside faces flush with the 140 mm opening. FLOW arrows point DOWN to "
             "this flange: the Ø2 mm tap hole is then <b>16 mm</b> from it (54 mm from the inlet end).",
             "Glue <b>M07</b> top and bottom (70 x 146 mm) across the wall edges: they cover the 3 mm M08 edges.",
             "Square it: inside 140 x 140 mm."],
         warn=["Never sand or file the Ø2 mm tap holes; pin out any glue before it sets.",
               "Letters may face inside or be upside down: only the arrow direction matters."],
         check=["Inside 140 x 140 mm, walls square to the flange.", "Both tap holes near the flange you built on."],
         note=["The +Y wall (electronics side) gets the pod P10 in C2."]),
    dict(id="A6", part="A", title="Inlet flange + 4 straw corner stops", img="a06", sub="see-through view: the stops sit in the 4 inside corners",
         parts=[P("M05", "1x", "M05 inlet"), P("M09", "4x", "M09 stop")], chips=["wood glue", "38 mm spacer"],
         do=["Glue the second <b>M05</b> on the open end: the <b>INLET</b> (X = 0 mm), opening flush with the inside walls.",
             "Cut a 38 mm spacer (offcut strip or a straw cell).",
             "Glue the 4 <b>M09</b> stops (12 x 12 mm triangles) into the inside corners, front face <b>38 mm</b> from the inlet face. "
             "They stop the straw bundle."],
         warn=["Stops right in the corners: no more than their 12 mm legs in the air path."],
         check=["A 38 mm piece held against the inlet face ends exactly at each stop."]),
    dict(id="A7", part="A", title="Contraction 140 -> 70 mm", img="a07",
         parts=[P("M10", "2x", "M10 top /\nbottom"), P("M11", "2x", "M11 side"), P("M05", "1x", "M05 (last)"), P("M12", "1x", "M12 flange")],
         chips=["wood glue", "sandpaper 120"],
         do=["Sand ONLY the narrow (70 mm) end of each of the 4 panels to the 12° wall angle, so it sits flat on M12.",
             "Stand the <b>M05</b> flat (wide end). Glue the <b>M11</b> sides (140 -> 70 mm), then <b>M10</b> top / bottom (146 -> 76 mm) over "
             "the side edges. M10 arrows point to the narrow end.",
             "Glue <b>M12</b> (106 x 106 mm) on the narrow end, opening flush with the 70 x 70 mm duct.",
             "Fill the wedge gaps at the wide end with glue; wipe the inside smooth."],
         warn=["No steps inside: sand / fill until a finger runs smoothly from flange to flange."],
         check=["Narrow end 70 x 70 mm inside.", "164.7 mm long along the flow (168.3 mm along a panel)."]),
    dict(id="A8", part="A", title="Test section - clear acrylic", img="a08", badge=("CA GLUE - VERY LITTLE", "note"),
         parts=[P("M13", "1x", "M13 floor"), P("M14", "2x", "M14 wall"), P("M12", "2x", "M12 flange"), P("M15", "1x", "M15 lid\n(put aside)")],
         chips=["CA glue", "acrylic cement (opt.)", "masking tape"],
         do=["Keep the film on; peel back ~5 mm only where you glue.",
             "<b>M13</b> floor (140 x 76 mm, Ø8 mm hole) flat. Stand both <b>M14</b> walls (140 x 70 mm) ON it, flush with its long edges. "
             "Thin CA bead OUTSIDE each joint; hold square 1 min.",
             "CA the two MDF <b>M12</b> flanges to the ends, the 70 x 70 mm opening flush with the inside faces.",
             "<b>M15 lid: do NOT glue.</b> Put it aside for C1."],
         warn=["CA fumes leave a white bloom on acrylic: tiny amounts, good air flow, never inside the duct.",
               "The Ø8 mm floor hole is the sting hole, 70 mm from each end: keep it clean."],
         check=["Inside 70 x 70 mm, 140 mm long.", "All four sides clear; peel the film only at the very end."]),
    dict(id="A9", part="A", title="Diffuser 70 -> 99 mm", img="a09",
         parts=[P("M16", "2x", "M16 top /\nbottom"), P("M17", "2x", "M17 side"), P("M12", "1x", "M12 flange"), P("M18", "1x", "M18 exit\nflange")],
         chips=["wood glue", "sandpaper 120"],
         do=["Sand only the narrow (70 mm) ends of the 4 panels.",
             "Glue the <b>M17</b> sides, then <b>M16</b> top / bottom over the side edges, between <b>M12</b> (narrow end) and <b>M18</b> "
             "(147 x 147 mm, 4 round Ø9 mm reliefs in the opening corners).",
             "Smooth the inside, as for the contraction."],
         warn=["Keep glue out of M18's 4 Ø9 mm reliefs: they take the fan-screw heads."],
         check=["Exit 99 x 99 mm inside.", "165.7 mm long along the flow."]),
    dict(id="A10", part="A", title="Fan onto the fan plate", img="a10", sub="Arctic P12 Pro 120 mm fan (bought)",
         parts=[P("M25", "1x", "M25 plate"), P("R01", "1x", "fan"), P("m4x35", "4x", "M4 x 35 mm"), P("rwasher4", "4x", "rubber\nwasher"),
                P("nut4", "4x", "M4 nyloc")],
         chips=["screwdriver", "7 mm spanner"],
         do=["Find the 2 arrows on the fan frame: the <b>AIR</b> arrow points AWAY from the tunnel (out of the back).",
             "4x <b>M4 x 35 mm</b> button heads through <b>M25</b> from its UPSTREAM face (the face against M18), then through the fan corners.",
             "Rubber washer + M4 nyloc on the fan side; tighten until the rubber just squeezes."],
         warn=["Screw heads on the duct side: they sit in M18's Ø9 mm reliefs.", "No finger guard (R3.2): fingers out of the exhaust when powered."],
         check=["Air arrow points away from the duct.", "Plate and fan square."]),
    dict(id="A11", part="A", title="Balance-box panels: dry-fit only", img="a11", badge=("NO GLUE YET", "warn"),
         parts=[P("M20", "2x", "M20 = S2 / S3"), P("M28", "2x", "M28 side"), P("M30", "2x", "M30 end"), P("M29", "1x", "M29 cover")],
         do=["Push the <b>M20</b> saddles S2 and S3 into their slots (no glue). Hold the <b>M28</b> sides and <b>M30</b> ends in place: see how the box closes.",
             "Take them out again; keep them in the SADDLES + BOX bag.",
             "M20, M28, M30 are glued in <b>C7</b>, after the load cell, P03, P08, P13 and the stops: no room once the box is closed. "
             "M29 is never glued: taped on in C8."],
         warn=["M28 +Y: its Ø6 mm cable hole is used.", "M28 -Y: tape over its hole later."],
         check=["Each tab slides into its 3.2 mm slot."]),
    dict(id="A12", part="A", title="Straw honeycomb", img="a12", sub="106 straws -> 529 cells of 38 mm",
         parts=[P("straw", "106x", "paper straw\n6 x 200 mm")], chips=["sharp blade", "38 mm jig", "masking tape", "calipers"],
         do=["Caliper one straw wall: up to 0.5 mm is fine (design 0.3 mm); over 0.5 mm use 8 mm straws.",
             "Jig: a stop 38 mm from a cutting line. Cut each straw into <b>5 cells of 38 mm</b>, rolling it under a sharp blade (no crushing).",
             "Stand the cells in a <b>23 x 23</b> square inside a 138 mm square (a box corner helps). <b>ONE</b> wrap of masking tape: no glue between straws.",
             "Push the bundle in from the inlet onto the 4 corner stops: its front face is then flush with the inlet face."],
         warn=["Throw away crushed or oval cells: they disturb the flow (200 straws bought)."],
         check=["Snug fit, no gaps at the walls.", "Light shows through every cell."]),
    dict(id="A13", part="A", title="Screens + bolt the duct together", img="a13", sub="bolted DRY: no glue, no gasket (exploded along the flow)",
         parts=[P("M06", "1x", "M06 inlet\nframe"), P("net", "2x", "fibreglass net\n150 x 150 mm"), P("m3x12", "32x", "M3 x 12 mm"),
                P("washer3", "64x", "M3 washer"), P("nut3", "32x", "M3 nut")],
         chips=["screwdriver", "5.5 mm spanner", "scissors", "Blu-Tack"],
         do=["<b>Inlet:</b> M06 + net + inlet M05, 8 bolts. Pull the net taut as you tighten, corners first.",
             "<b>J1</b> (settling -> contraction): M05 + net + M05, 8 bolts. The +Y MIDDLE bolt: head UPSTREAM, 3.5 mm clear of the pod P10 later "
             "(nut on that side: only 1.8 mm).",
             "<b>J2</b>, <b>J3</b> (test-section ends): M12 + M12, 4 bolts each. The 2 UPPER bolts: head toward the test section (lid notches go round them).",
             "<b>J4:</b> M18 + M25 (with the fan), 8 bolts. Blu-Tack in M18's Ø9 mm reliefs round the fan-screw heads.",
             "Every bolt: washer under the head, washer + nut behind. Each 150 x 150 mm net lies inside the bolt holes: nothing to trim."],
         warn=["Finger-tight + a quarter turn: MDF crushes.", "Flanges flat on each other: no step inside the duct."],
         check=["A finger through the duct feels no lip at any joint.", "Both screens taut, no wrinkles."]),
    dict(id="A14", part="A", title="Duct onto the saddles + tape the seams", img="a14",
         parts=[], chips=["masking / electrical tape"],
         do=["Lower the bolted duct into <b>S1</b> (settling chamber), <b>S4</b> (diffuser) and <b>S5</b> (fan plate + fan), FLOW toward the fan.",
             "Tape round the OUTSIDE of every seam: inlet, J1, J2, J3, J4. No gasket in R3.2: the tape seals them.",
             "The test section hangs between S1 and S4 for now; S2 / S3 come in C7."],
         warn=["Do NOT hot-glue the duct to the saddles yet: it comes off again for Part C."],
         check=["The duct sits straight in the cradles (0.5 mm clear per side, no liner).", "Every seam taped all round."]),
]

C_STEPS = [
    dict(id="C1", part="C", title="Lid blocks + lid", img="c01",
         parts=[P("P07", "4x", "P07 block"), P("M15", "1x", "M15 lid"), P("m3x8", "4x", "M3 x 8 mm")], chips=["CA glue", "inserts in (B3)"],
         do=["Lid <b>M15</b> on the test section; screw the 4 <b>P07</b> blocks to it loosely (M3 x 8 mm into the inserts): the lid places them.",
             "CA each block to the OUTSIDE of the M14 walls, flush with the wall top, touching the wall.",
             "When set, unscrew and lift the lid: it must come straight up between the flanges."],
         warn=["Glue the blocks to the walls only, never to the lid.", "J2 / J3 upper bolt heads face the lid: its corner notches fit round them."],
         check=["Lid on / off without forcing; 4 screws bite.", "Before every run: tape the 2 long lid seams and the 0.5 mm end gaps."]),
    dict(id="C2", part="C", title="Pressure pod P10 + BMP280 #1 (U5)", img="c02", sub="seen from the +Y side - half of the airspeed sensor",
         parts=[P("P10", "1x", "P10 pod"), P("bmp280", "1x", "BMP280 #1\n(U5, 0x76)")], chips=["hot glue", "foam tape", "soldering iron",
                                                                                              "4 thin wires, 1.66 mm OD max"],
         do=["<b>First:</b> both BMP280s prepared (2 Electronics Manual: address links, SDA / SCL pull-ups lifted) and <b>T6 step 1</b> passed "
             "(3 Test and Calibration Manual). U5 cannot be reached once sealed.",
             "Thread 4 thin wires in through the pod's Ø4 mm top hole FIRST, then solder them to U5 (Dupont housings do not pass).",
             "Foam tape on the bare BACK of U5, centred in the pod: chip facing the tap, vent hole free.",
             "J1 +Y middle bolt in, head upstream (A13): no room later. Glue the pod on the +Y M08 over the Ø2 mm tap: upstream end <b>32 mm</b>, "
             "downstream end <b>66 mm</b> from the inlet face, centred on the tap height. Continuous bead all round = AIRTIGHT.",
             "Hot-glue the wire hole shut. -Y wall: tape over the other tap from outside."],
         warn=["Off-centre on purpose: 7 mm clear of the J1 flange, 3.5 mm clear of the J1 +Y middle bolt head.", "Any leak here = wrong airspeed."],
         check=["Tap (X 57 mm) inside the pod cavity (X 35-63 mm).", "Blow gently near the rim: no whistle, no leak."]),
    dict(id="C3", part="C", title="Probe collars, port plug, NTC probe", img="c03",
         parts=[P("P06", "2x", "P06 collar"), P("P12", "1x", "P12 plug"), P("ntc", "1x", "NTC 10 kΩ\nprobe")], chips=["CA glue", "Blu-Tack", "tape",
                                                                                                                     "Ø6 mm drill shank"],
         do=["CA a <b>P06</b> collar (20 x 20 x 5 mm, Ø6.4 mm bore) over each Ø6 mm lid port; a Ø6 mm drill shank through collar + lid centres it.",
             "Ambient NTC: push it through the upstream collar until the bead is <b>22 mm</b> below the lid; seal with Blu-Tack.",
             "The heated-probe port is HOLD: tape it shut.",
             "Push <b>P12</b> into the Ø12 mm port above the model, flush with the lid inside. Lid under 3.0 mm: sand the stem to match. "
             "Stem loose: one turn of tape."],
         warn=["Probe and plug must not stick into the air beyond these positions."],
         check=["The lid still lifts off with the probe in (or unplug it first)."]),
    dict(id="C4", part="C", title="Balance: pedestal P03 + stop frame P13", img="c04", sub="lift the duct off the saddles for C4-C7",
         parts=[P("P03", "1x", "P03 pedestal"), P("P13", "1x", "P13 frame"), P("m3x12", "6x", "M3 x 12 mm"), P("washer3", "6x", "M3 washer"),
                P("nut3", "6x", "M3 nut")],
         chips=["screwdriver", "5.5 mm spanner"],
         do=["Lift the duct out of the saddles; set it aside.",
             "Bolt <b>P03</b> to M02 through its 4 holes: M3 x 12 mm from the top, washer + nut underneath. Its U-cradle opens up, toward the middle of the base.",
             "Bolt <b>P13</b> (2 inserts in, B3) to M02 through its 2 holes, between the S2 / S3 slots.",
             "The holes are already cut in M02: nothing to measure."],
         warn=["P03 / P13 must sit flat: remove any brim or elephant's foot first."],
         check=["P03 and P13 do not wobble."]),
    dict(id="C5", part="C", title="Load cell + sting clamp P08", img="c05", sub="P03 / P08 are UNIVERSAL: Ø5.5 mm slots fit any cell hole 4.5-20.5 mm from its end",
         parts=[P("R03", "1x", "1 kg load cell"), P("P08", "1x", "P08 clamp"), P("m4x12", "4x", "M4 x 12 mm\n+ Ø9 mm washer")],
         chips=["tape shims", "CA (only if loose)"],
         do=["Cell <b>ON ITS SIDE along Y</b>: tapped holes along the flow, label arrow toward +X (the fan). Cable end = fixed end.",
             "Fixed end into the <b>P03</b> cradle, flush with its outer end; 2 screws + washers through either cheek slot.",
             "<b>P08</b> over the free end (bridge on top, flush with the clamp end); 2 screws + washers through its -X cheek slot.",
             "Loose in the 13.5 mm U: shim with tape. Tight: sand. A drop of CA only if needed."],
         warn=["Grip only the end blocks: the middle (strain gauges / potting) touches nothing.",
               "M4 + standard Ø9 mm washer: a big washer or an M5 head can foul the P13 post."],
         check=["Push P08 gently along X: it moves a hair and springs back; nothing rubs.",
                "Each M4 screw goes at least 6 mm into the cell's tapped hole (12.7 mm deep)."]),
    dict(id="C6", part="C", title="Set the overload stops to 0.1 mm", img="c06",
         parts=[P("m3x12s", "2x", "M3 x 12 mm\nsocket"), P("paper", "1x", "80 gsm paper\nstrip")], chips=["2.5 mm hex key", "nail varnish"],
         do=["Screw an M3 x 12 mm socket screw into each P13 post insert from the outside (head out).",
             "Slip 80 gsm paper (= 0.1 mm) between the screw tip and the P08 cheek. Turn in until the paper just drags; back off until it slides.",
             "Both sides. Lock each screw with a drop of nail varnish / threadlocker."],
         warn=["Too tight: the cell is clamped and reads nothing.", "Too loose: no overload protection."],
         check=["Paper slides freely on BOTH sides, nothing touching.",
                "Re-check before every run: 2.5 mm hex key through the Ø6 mm hole in S2 / S3."],
         note=["Drag (under 4 mN) moves the free end only micrometres: far from the stops."]),
    dict(id="C7", part="C", title="Close the balance box", img="c07", sub="now the A11 pieces are glued",
         parts=[P("M20", "2x", "M20 S2 / S3"), P("M28", "2x", "M28 side"), P("M30", "2x", "M30 end"), P("hx711", "1x", "HX711"),
                P("bmp280", "1x", "BMP280 #2\n(U10, 0x77)")],
         chips=["wood glue", "foam tape", "Blu-Tack", "tape"],
         do=["U10 prepared in C2 (0x77, pull-ups lifted)? The +Y <b>M28</b>: Ø6 mm cable hole at the DOWNSTREAM (S3) end, 12 mm from S3.",
             "Foam-tape the HX711 and U10 INSIDE the +Y M28 (U10 6.5 mm above the cable hole, 2.2 mm from the S3 end). Connect the cell "
             "to the HX711 now (2 Electronics Manual): no access later.",
             "Glue <b>M20</b> S2 and S3 in their slots, then the +Y M28, the two <b>M30</b> end plates and the -Y M28 (moved out to Y -85 mm).",
             "Lead the 8 wires (4 HX711 + 4 U10) out through the Ø6 mm hole; seal it with Blu-Tack. <b>M29</b> goes on in C8."],
         warn=["The box is half of the airspeed sensor and keeps draughts off the cell: seal it.", "Tape the Ø6 mm hex-key holes in S2 / S3 shut for runs."],
         check=["Before closing: paper test, both stops still free."]),
    dict(id="C8", part="C", title="Duct back on + sting + model", img="c08",
         parts=[P("rod", "1x", "Ø2 mm rod\n48 mm"), P("P04", "1x", "P04 cube"), P("P05", "1x", "P05 sphere\n(stored)"), P("M29", "1x", "M29 cover")],
         chips=["hot glue", "CA glue", "file", "tape"],
         do=["Lay the duct on ALL 5 saddles (S1-S5); tack each cradle with a few hot-glue dots. Re-tape any seam you disturbed.",
             "Cut the Ø2 mm rod to <b>48 mm</b> (sting), deburr both ends. Push it down through the Ø8 mm floor hole into the P08 socket: CA on its bottom 5 mm only.",
             "Push the cube <b>P04</b> (12 mm, Ø2.2 x 5 mm socket) on the sting top. Store the sphere P05 on the base.",
             "Paper test at both stops. Lay <b>M29</b> on (rests on M30 / M28, butts the floor edge); tape every box seam: floor to S2 / S3, +Y M28, M29. Never glue it."],
         warn=["The sting must NOT touch the floor hole: 3 mm clear all round, or the balance reads nothing."],
         check=["Model centred in the test section: cube centre on the 120 mm axis.", "P08 top sits 6.0 mm under the floor."]),
    dict(id="C9", part="C", title="MPU6050 vibration sensor plate", img="c09",
         parts=[P("P09", "1x", "P09 plate"), P("gy521", "1x", "GY-521\nMPU6050")], chips=["CA / hot glue"],
         do=["Glue <b>P09</b> (26 x 22 x 4 mm) to the downstream face of saddle S5 (fan side), centred on the tunnel axis, lower edge "
             "<b>22 mm</b> above the base top.",
             "Hot-glue the GY-521 flat on it, pins free (4 jumper wires: 2 Electronics Manual)."],
         warn=["Keep the board off the fan frame: it measures the vibration through the saddle."],
         check=["Board firmly stuck; pins clear."]),
    dict(id="C10", part="C", title="Control panel (HOLD) + brackets", img="c10", badge=("HOLD - CUT LATER", "warn"),
         parts=[P("P11", "2x", "P11 bracket"), P("M23", "1x", "M23 panel\n180 x 90 mm")], chips=["calipers", "CA glue"],
         do=["With the LCD (JHD162A + I2C backpack), 10 kΩ knob and KCD1-101 switch in hand: measure them, check "
             "M23_Control_panel_HOLD.dxf (02_Laser_Cutting / HOLD_not_cut_yet), then cut M23 from the spare MDF.",
             "CA the 2 <b>P11</b> L-brackets to the base and the panel: panel on the +Y edge, engraved face toward the operator."],
         warn=["Until M23 exists the LCD, knob and switch can sit loose on the base: the tunnel works the same."],
         check=["Panel upright and firm."]),
]

B3 = dict(id="B3", part="B", title="Heat-set inserts (before fitting the prints)", img="b03",
          parts=[P("insert", "6x", "M3 x 6 mm\ninsert"), P("P07", "4x", "P07 block"), P("P13", "1x", "P13 frame")],
          chips=["soldering iron 190-200 °C", "flat metal plate"],
          do=["Iron at <b>190-200 °C</b> for PLA. Insert on the hole, small end down.",
              "<b>P07</b> (x4): press straight DOWN into the top hole until flush; while warm, press flat with a cool metal plate.",
              "<b>P13</b> (2 inserts): press each in from the OUTSIDE of its post, along the hole (they take the stop screws, C6).",
              "Let them cool 1 min before loading."],
          warn=["Slow and square: a tilted insert makes the screw bind.", "P13 has only 2.9 mm of wall above each hole: press gently.",
                "Do not push the iron tip into the plastic."],
          check=["An M3 screw runs in smoothly by hand."])


def part_b(d):
    rows = [["Part", "What", "Qty", "Plate", "Notes"],
            ["P03", "load-cell pedestal (fixed end), UNIVERSAL slots", "1", "2", "flange down; 67 mm tall"],
            ["P04", "model A: cube 12 mm", "1", "2", "socket Ø2.2 mm down"],
            ["P05", "model B: sphere Ø13.54 mm", "1", "2", "tree supports; clear the socket with a 2.2 mm drill"],
            ["P06", "probe-port collar", "2", "1", "Ø6.4 mm bore"],
            ["P07", "lid screw block (+ M3 insert)", "4", "1", "insert hole up"],
            ["P08", "sting clamp (cell free end), UNIVERSAL", "1", "2", "best at 100 % infill (3MF per-object)"],
            ["P09", "MPU6050 plate (plain)", "1", "2", "flat"],
            ["P10", "BMP280 pod (sealed)", "1", "1", "4 walls fill it solid: must be airtight"],
            ["P11", "control-panel bracket", "2", "1", "L on its side"],
            ["P12", "lid port plug Ø11.8 mm", "1", "1", "cap down"],
            ["P13", "overload-stop frame (+ 2 inserts)", "1", "1", "plate down"],
            ["P14", "calibration pulley bracket", "1", "1", "5 mm brim, min layer time 8 s"],
            ["P15", "calibration pulley Ø24 mm", "1", "2", "spins on the Ø2 mm rod"]]
    c = d.step("B1", "Print the parts: 2 PLA plates (Kobra 2 Neo)", "print whenever you get printer time - Part A needs none", "B")
    h = table(c, rows, [11 * mm, 60 * mm, 9 * mm, 11 * mm, 62 * mm], 10 * mm, TOP, fs=8.2)
    para_block(c, ["<b>Files:</b> 03_3D_Printing/Print_Plates_Kobra_Neo_2/: PLATE_1_PLA_12_parts and PLATE_2_PLA_6_parts (.stl / .3mf). "
                   "1:1 in mm: do not scale or rotate.",
                   "<b>Plate 1</b> (P06 x2, P07 x4, P10, P11 x2, P12, P13, P14): 0.2 mm layers, 4 walls, top / bottom 6 / 5, 60 % infill, "
                   "supports OFF, 5 mm brim, 205 °C nozzle / 60 °C bed, fan 100 % from layer 3.",
                   "<b>Plate 2</b> (P03, P08, P09, P04, P05, P15): 0.16 mm layers, 4 walls, top / bottom 7 / 6, 60 % infill, tree supports from "
                   "the build plate only (sphere), 5 mm brim, 205 / 60 °C, fan 100 % from layer 3.",
                   "<b>Per-part infill:</b> open the .3mf and set P08 / P15 to 100 %, P04 / P05 to 20 %.",
                   "<b>After printing:</b> remove brims; check fits. P14 lips tight: sand. P12 stem ~0.3 mm loose: one turn of tape. "
                   "P03 / P08 cell U is 13.5 mm wide: shim the cell with tape.",
                   "<b>PLA</b> softens at ~55 °C: no hot car, no sun. Glue it with CA or epoxy."],
               10 * mm, TOP - h - 5 * mm, 153 * mm, TOP - h - 5 * mm - TEXT_BOT, sizes=(9.4, 9.0, 8.6, 8.2))
    hh = (TOP - TEXT_BOT - 4 * mm) / 2
    image_fit(c, ev_file("03_3D_Printing/Print_Plates_Kobra_Neo_2/PLATE_1_PLA_12_parts_layout.png"), 168 * mm, TOP - hh, PW - 178 * mm, hh)
    image_fit(c, ev_file("03_3D_Printing/Print_Plates_Kobra_Neo_2/PLATE_2_PLA_6_parts_layout.png"), 168 * mm, TEXT_BOT, PW - 178 * mm, hh)
    c = d.step("B2", "Where every printed part goes", "orange = printed, everything else faded", "B")
    image_fit(c, pic("where_prints"), 10 * mm, TEXT_BOT, PW - 20 * mm, TOP - TEXT_BOT)
    step_page(d, B3)


STEP_OF = {"M01": "A2", "M02": "A2", "M03": "A2", "M04": "A2", "M05": "A5-A7", "M06": "A13", "M07": "A5", "M08": "A5", "M09": "A6",
           "M10": "A7", "M11": "A7", "M12": "A7-A9", "M13": "A8", "M14": "A8", "M15": "C1", "M16": "A9", "M17": "A9", "M18": "A9",
           "M19": "A4", "M20": "C7", "M21": "A4", "M22": "A4", "M25": "A10", "M28": "C7", "M29": "C8", "M30": "C7", "M23": "C10 (HOLD)",
           "P03": "C4", "P04": "C8", "P05": "C8", "P06": "C3", "P07": "C1", "P08": "C5", "P09": "C9", "P10": "C2", "P11": "C10", "P12": "C3",
           "P13": "C4", "P14": "Test manual T2", "P15": "Test manual T2", "M24": "C8", "R01": "A10", "R03": "C5", "R19": "A12", "R20": "A13",
           "R22": "A3"}


def index_page(d):
    rows = [["ID", "Name", "Qty", "Made by", "Step"]]
    spec = json.loads((SRC / "design" / "tunnel_spec.json").read_text(encoding="utf-8"))
    for pid in sorted(STEP_OF):
        p = spec["parts"][pid]
        made = "laser, ACRYLIC" if pid in ("M13", "M14", "M15") else "laser, MDF" if pid.startswith("M") and p["kind"] == "sheet" else \
            "3D print, PLA" if pid.startswith("P") else "bought / owned"
        nm = "Port plug for the Ø12 mm lid port" if pid == "P12" else add_mm(p["name"])
        rows.append([pid, nm, str(spec["qty"].get(pid, 1)), made, STEP_OF[pid]])
    half = (len(rows) + 1) // 2
    c = d.page("PARTS INDEX", "every designed part, how many, how it is made, the step that fits it")
    wd = [12 * mm, 64 * mm, 9 * mm, 27 * mm, 25 * mm]
    table(c, rows[:half], wd, 10 * mm, TOP, fs=7.8)
    table(c, [rows[0]] + rows[half:], wd, 150 * mm, TOP, fs=7.8)


def next_page(d):
    c = d.page("STRUCTURE DONE - NEXT: ELECTRONICS, THEN TESTS", "this manual ends here", band=GREEN)
    image_fit(c, pic("hero"), 10 * mm, 62 * mm, 168 * mm, TOP - 62 * mm)
    para_block(c, ["<b>Built:</b> the duct on 5 saddles, the force balance (load cell, P03, P08, P13, stops at 0.1 mm), the sealed balance box, "
                   "the pod P10 with U5, the sting with the cube, the lid with collars, NTC probe and plug, the MPU6050 plate.",
                   "<b>Stored on the base:</b> sphere P05, pulley bracket P14, pulley P15 (positions on page B2).",
                   "<b>Still open:</b> M23 control panel (HOLD, C10)."],
               12 * mm, 57 * mm, 166 * mm, 45 * mm, sizes=(10, 9.6, 9.2))
    x, w = 186 * mm, PW - 196 * mm
    cards = [("2", "ELECTRONICS MANUAL", NAVY, ["Where each sensor and board sits", "Every wire, pin by pin", "Power and switch-on rules",
                                                "Bring-up checks before power"]),
             ("3", "TEST AND CALIBRATION MANUAL", GREEN, ["Firmware + live logger", "Tissue leak test, air test", "Bench tests T1-T6, force calibration",
                                                          "Test runs, drag and Cd"])]
    y = TOP
    hc = (TOP - TEXT_BOT - 6 * mm) / 2
    for num, title, col, items in cards:
        c.setFillColor(col)
        c.roundRect(x, y - hc, w, hc, 4 * mm, stroke=0, fill=1)
        c.setFillColor(WHITE)
        c.setFont(FK, 40)
        c.drawString(x + 6 * mm, y - 20 * mm, num)
        c.setFont(FK, 11.5)
        c.drawString(x + 22 * mm, y - 10 * mm, "NEXT" if num == "2" else "THEN")
        c.setFont(FK, 12.5 if len(title) < 22 else 10.5)
        c.drawString(x + 22 * mm, y - 17 * mm, title)
        yy = y - 31 * mm
        c.setFont(FB, 11.5)
        for t in items:
            c.drawString(x + 8 * mm, yy, "-  " + t)
            yy -= 8.5 * mm
        y -= hc + 6 * mm


def sheets_grid():
    """composite picture of the 9 nests (A1)."""
    tiles = [GIMG / ("nest_mdf_%02d.png" % i) for i in range(1, 9)] + [GIMG / "nest_acr_01.png"]
    ims = []
    for t in tiles:
        im = Image.open(t).convert("RGB")
        bb = Image.eval(im.convert("L"), lambda v: 255 if v < 245 else 0).getbbox()
        ims.append(im.crop((max(0, bb[0] - 8), max(0, bb[1] - 8), bb[2] + 8, bb[3] + 8)))
    tw, th = 500, 360
    grid = Image.new("RGB", (tw * 3, th * 3), "white")
    dr = ImageDraw.Draw(grid)
    fnt = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 24)
    for k, im in enumerate(ims):
        im.thumbnail((tw - 16, th - 44))
        x, y = (k % 3) * tw, (k // 3) * th
        grid.paste(im, (x + (tw - im.width) // 2, y + 8))
        dr.text((x + tw // 2, y + th - 20), ("MDF sheet %d of 8" % (k + 1)) if k < 8 else "CLEAR ACRYLIC sheet 1", font=fnt,
                fill=(24, 52, 92), anchor="mm")
    grid.save(WORK / "_sheets_grid.png")


def build():
    sheets_grid()
    d = ADoc(OUT, "ENR206 Wind Tunnel R3.2 - 1 Assembly Manual", short="1 Assembly Manual")
    d.c.setAuthor("ENR206 team")
    d.c.setSubject("LEGO-style assembly: laser-cut structure, 3D prints, force balance")
    cover(d)
    how_to_read(d)
    tools_page(d)
    overview(d)
    hardware_page(d)
    where_laser_page(d)
    inventory_pages(d)
    for s in A_STEPS:
        step_page(d, s)
    done_page(d, "a15", "PART A DONE - THE LASER-CUT STRUCTURE IS COMPLETE",
              ["<b>Built:</b> base on 12 feet, saddles S1 / S4 / S5, the whole duct (inlet, straws, 2 screens, settling chamber, contraction, "
               "clear test section, diffuser, fan plate + fan), bolted with 32x M3 x 12 mm and taped.",
               "<b>Waiting for prints:</b> the 7 balance-box pieces (M20 x2, M28 x2, M30 x2, M29) and the lid M15 (needs the P07 blocks).",
               "<b>Fan check now?</b> Wire only the 12 V side (2 Electronics Manual). With no ESP32 the fan runs at full speed: check it spins "
               "and blows out of the back. The tissue leak test comes after C8 (3 Test and Calibration Manual)."])
    part_b(d)
    for s in C_STEPS:
        step_page(d, s)
    index_page(d)
    next_page(d)
    d.save()
    print("->", OUT, d.n, "pages")


if __name__ == "__main__":
    import sys
    if "--render" in sys.argv:
        render_pictures([a for a in sys.argv[1:] if not a.startswith("--")] or PICS)
    build()
