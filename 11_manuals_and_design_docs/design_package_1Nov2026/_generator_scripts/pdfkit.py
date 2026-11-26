"""Shared layout helpers for the ENR206 submission PDFs (reportlab + PyMuPDF for vector drawing sheets)."""
import os
from PIL import Image, ImageChops
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle, Image as RLImage,
                                Flowable, KeepTogether, PageBreak, CondPageBreak)
from reportlab.pdfgen import canvas as rl_canvas

FONT_DIR = r"C:\Windows\Fonts"
pdfmetrics.registerFont(TTFont("SUI", os.path.join(FONT_DIR, "segoeui.ttf")))
pdfmetrics.registerFont(TTFont("SUI-B", os.path.join(FONT_DIR, "segoeuib.ttf")))
pdfmetrics.registerFont(TTFont("SUI-I", os.path.join(FONT_DIR, "segoeuii.ttf")))
pdfmetrics.registerFont(TTFont("SUI-BI", os.path.join(FONT_DIR, "segoeuiz.ttf")))
addMapping("SUI", 0, 0, "SUI")
addMapping("SUI", 1, 0, "SUI-B")
addMapping("SUI", 0, 1, "SUI-I")
addMapping("SUI", 1, 1, "SUI-BI")

INK = colors.HexColor("#1f2933")
MUTED = colors.HexColor("#52606d")
ACCENT = colors.HexColor("#1d4ed8")
LIGHT = colors.HexColor("#eef2ff")
RULE = colors.HexColor("#cbd5e1")
ZEBRA = colors.HexColor("#f8fafc")
GREEN = colors.HexColor("#15803d")
AMBER = colors.HexColor("#b45309")
RED = colors.HexColor("#b91c1c")

PAGE_W, PAGE_H = A4
MARGIN = 17 * mm
CONTENT_W = PAGE_W - 2 * MARGIN

ST = {
    "title": ParagraphStyle("title", fontName="SUI-B", fontSize=19, leading=23, textColor=INK, spaceAfter=3),
    "subtitle": ParagraphStyle("subtitle", fontName="SUI", fontSize=9.5, leading=13, textColor=MUTED, spaceAfter=8),
    "h1": ParagraphStyle("h1", fontName="SUI-B", fontSize=12.5, leading=16, textColor=ACCENT, spaceBefore=9, spaceAfter=4),
    "h2": ParagraphStyle("h2", fontName="SUI-B", fontSize=10, leading=13, textColor=INK, spaceBefore=6, spaceAfter=2),
    "body": ParagraphStyle("body", fontName="SUI", fontSize=8.9, leading=12.6, textColor=INK, spaceAfter=4),
    "bullet": ParagraphStyle("bullet", fontName="SUI", fontSize=8.9, leading=12.4, textColor=INK, leftIndent=12,
                             bulletIndent=1, spaceAfter=1.5, bulletFontName="SUI", bulletFontSize=8.9),
    "small": ParagraphStyle("small", fontName="SUI", fontSize=7.8, leading=10.4, textColor=MUTED, spaceAfter=3),
    "caption": ParagraphStyle("caption", fontName="SUI-I", fontSize=7.6, leading=10, textColor=MUTED, spaceBefore=2,
                              spaceAfter=7),
    "cell": ParagraphStyle("cell", fontName="SUI", fontSize=7.6, leading=9.6, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="SUI-B", fontSize=7.6, leading=9.6, textColor=INK),
    "head": ParagraphStyle("head", fontName="SUI-B", fontSize=7.6, leading=9.6, textColor=colors.white),
    "box": ParagraphStyle("box", fontName="SUI", fontSize=8.6, leading=12, textColor=INK),
    "num": ParagraphStyle("num", fontName="SUI-B", fontSize=26, leading=28, textColor=ACCENT),
}

PROJECT = "ENR206 Desktop Laminar-Flow Wind Tunnel"
FOOTER = "Ahmedabad University · ENR206 · final design R3.2 · 1 Nov 2026"


def P(text, style="body"):
    return Paragraph(text, ST[style])


def bullets(items, style="bullet"):
    return [Paragraph(t, ST[style], bulletText="•") for t in items]


def numbered(items):
    return [Paragraph(t, ST["bullet"], bulletText="%d." % (i + 1)) for i, t in enumerate(items)]


def table(rows, widths, header=True, font=None, zebra=True, align_right_cols=(), bold_last=False, head_bg=ACCENT):
    data = []
    for r_i, row in enumerate(rows):
        out = []
        for c_i, cell in enumerate(row):
            if isinstance(cell, Flowable):
                out.append(cell)
                continue
            st = "head" if (header and r_i == 0) else ("cellb" if (bold_last and r_i == len(rows) - 1) else "cell")
            ps = ST[st]
            if c_i in align_right_cols and not (header and r_i == 0):
                ps = ParagraphStyle("r", parent=ps, alignment=2)
            out.append(Paragraph(str(cell), ps))
        data.append(out)
    t = Table(data, colWidths=[w * CONTENT_W for w in widths], repeatRows=1 if header else 0)
    style = [("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
             ("TOPPADDING", (0, 0), (-1, -1), 2.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6),
             ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), head_bg)]
    if zebra:
        for i in range(1 if header else 0, len(rows)):
            if (i % 2 == 0):
                style.append(("BACKGROUND", (0, i), (-1, i), ZEBRA))
    t.setStyle(TableStyle(style))
    return t


def callout(paras, bg=LIGHT, border=ACCENT):
    inner = [p if isinstance(p, Flowable) else P(p, "box") for p in paras]
    t = Table([[inner]], colWidths=[CONTENT_W])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), bg), ("LINEBEFORE", (0, 0), (0, -1), 3, border),
                           ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return t


def prep_image(src, tmpdir, crop=None, dark_bg=False, max_px=2400, jpeg=False, pad=12):
    """Crop (auto or box), downscale, return a path reportlab can embed."""
    im = Image.open(src).convert("RGB")
    if crop == "auto":
        bg = Image.new("RGB", im.size, (0, 0, 0) if dark_bg else (255, 255, 255))
        diff = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > (28 if dark_bg else 12) else 0)
        box = diff.getbbox()
        if box:
            box = (max(0, box[0] - pad), max(0, box[1] - pad), min(im.width, box[2] + pad), min(im.height, box[3] + pad))
            im = im.crop(box)
    elif crop:
        im = im.crop(crop)
    if im.width > max_px:
        im = im.resize((max_px, int(im.height * max_px / im.width)), Image.LANCZOS)
    base = os.path.splitext(os.path.basename(src))[0]
    out = os.path.join(tmpdir, base + ("_c.jpg" if jpeg else "_c.png"))
    if jpeg:
        im.save(out, quality=86, optimize=True)
    else:
        im.save(out, optimize=True)
    return out


def img(path, width=1.0, max_h=None):
    w0, h0 = Image.open(path).size
    w = width * CONTENT_W
    h = w * h0 / w0
    if max_h and h > max_h:
        h = max_h
        w = h * w0 / h0
    im = RLImage(path, width=w, height=h)
    im.hAlign = "CENTER"
    return im


def figure(path, caption, width=1.0, max_h=None):
    return KeepTogether([img(path, width, max_h), P(caption, "caption")])


def side_by_side(paths, caption, gap=0.02, max_h=None):
    n = len(paths)
    cw = (1.0 - gap * (n - 1)) / n
    cells = [img(p, cw, max_h) for p in paths]
    t = Table([cells], colWidths=[cw * CONTENT_W + (gap * CONTENT_W if i < n - 1 else 0) for i in range(n)])
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    return KeepTogether([t, P(caption, "caption")])


# ------------------------------------------------------------- vector drawing sheets (placed after the build)
SHEET_SLOTS = []


class SheetSlot(Flowable):
    """Reserves space for a page of another PDF; PyMuPDF draws it there after the build (stays vector)."""

    def __init__(self, src_pdf, page_index, width=1.0, aspect=841.89 / 1190.55):
        super().__init__()
        self.src, self.idx = src_pdf, page_index
        self.w = width * CONTENT_W
        self.h = self.w * aspect

    def wrap(self, aw, ah):
        return self.w, self.h

    def draw(self):
        c = self.canv
        c.setStrokeColor(RULE)
        c.setLineWidth(0.5)
        c.rect(0, 0, self.w, self.h)
        x, y = c.absolutePosition(0, 0)
        SHEET_SLOTS.append({"doc": self._doc_path, "page": c.getPageNumber(), "x": x, "y": y, "w": self.w, "h": self.h,
                            "src": self.src, "idx": self.idx})


def sheet(src_pdf, idx, caption, doc_path, width=1.0, heading=None):
    s = SheetSlot(src_pdf, idx, width)
    s._doc_path = doc_path
    return KeepTogether(([P(heading, "h1")] if heading else []) + [s, P(caption, "caption")])


def place_sheets(doc_path):
    import pymupdf
    slots = [s for s in SHEET_SLOTS if s["doc"] == doc_path]
    if not slots:
        return
    doc = pymupdf.open(doc_path)
    cache = {}
    for s in slots:
        src = cache.setdefault(s["src"], pymupdf.open(s["src"]))
        page = doc[s["page"] - 1]
        H = page.rect.height
        r = pymupdf.Rect(s["x"], H - s["y"] - s["h"], s["x"] + s["w"], H - s["y"])
        page.show_pdf_page(r + (1, 1, -1, -1), src, s["idx"], keep_proportion=True)
    tmp = doc_path + ".tmp"
    doc.save(tmp, garbage=3, deflate=True)
    doc.close()
    for d in cache.values():
        d.close()
    os.replace(tmp, doc_path)


# ------------------------------------------------------------- page furniture
class NumberedCanvas(rl_canvas.Canvas):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._saved = []

    def showPage(self):
        self._saved.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        n = len(self._saved)
        for st in self._saved:
            self.__dict__.update(st)
            self.setFont("SUI", 7.4)
            self.setFillColor(MUTED)
            self.drawRightString(PAGE_W - MARGIN, 10 * mm, "page %d of %d" % (self._pageNumber, n))
            super().showPage()
        super().save()


def build(path, story, short_title, doc_title):
    def deco(c, d):
        c.saveState()
        c.setStrokeColor(RULE)
        c.setLineWidth(0.5)
        c.line(MARGIN, PAGE_H - 11.5 * mm, PAGE_W - MARGIN, PAGE_H - 11.5 * mm)
        c.line(MARGIN, 13.5 * mm, PAGE_W - MARGIN, 13.5 * mm)
        c.setFont("SUI-B", 7.4)
        c.setFillColor(INK)
        c.drawString(MARGIN, PAGE_H - 10 * mm, PROJECT)
        c.setFont("SUI", 7.4)
        c.setFillColor(MUTED)
        c.drawRightString(PAGE_W - MARGIN, PAGE_H - 10 * mm, short_title)
        c.drawString(MARGIN, 10 * mm, FOOTER)
        c.restoreState()

    doc = BaseDocTemplate(path, pagesize=A4, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=16 * mm,
                          bottomMargin=17 * mm, title=doc_title, author="Naman Sinha - ENR206 wind tunnel team",
                          subject=PROJECT, creator="ENR206 submission builder")
    frame = Frame(MARGIN, 17 * mm, CONTENT_W, PAGE_H - 33 * mm, id="f", leftPadding=0, rightPadding=0, topPadding=0,
                  bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="p", frames=[frame], onPage=deco)])
    doc.build(story, canvasmaker=NumberedCanvas)
    place_sheets(path)


def cover(num, title, subtitle, inside):
    head = Table([[P(num, "num"), [P(title, "title"), P(subtitle, "subtitle")]]],
                 colWidths=[18 * mm, CONTENT_W - 18 * mm])
    head.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                              ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0)]))
    box = callout([P("<b>In this PDF</b>", "box")] + bullets(inside))
    return [head, Spacer(1, 2), box, Spacer(1, 6)]
