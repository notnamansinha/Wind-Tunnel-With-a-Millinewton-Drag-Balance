"""Shared page style for every ENR206 R3.2 PDF (same look as the printed-parts ID guide).

A4 landscape, navy header band (or orange for a part page), big pictures, very little text.

WRITING RULES (every PDF):
- Picture first. Text only says what the picture cannot.
- A text block is at most ~60 words. A bullet is at most ~15 words. No filler ("Note that", "It is important",
  "Simply", "In order to", "This section describes").
- Numbers always carry units, and every dimension says mm.
- One step / one part / one sensor per page. Its title says what it is in plain words.
- Warnings in a red box, 1-2 lines, only where something can break or give wrong data.

    from docstyle import Doc, para, img, box, ...
    d = Doc(path, "ENR206 Electronics Manual")
    c = d.page("WHERE THE SENSORS GO", "sub-title right")    # new page with navy header, returns canvas
    ...
    d.save()
"""
from pathlib import Path

from PIL import Image
from reportlab.lib.colors import Color, white
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

for _n, _f in (("Body", "arial.ttf"), ("Bold", "arialbd.ttf"), ("Black", "ariblk.ttf"), ("Mono", "consola.ttf")):
    try:
        pdfmetrics.registerFont(TTFont(_n, r"C:\Windows\Fonts\%s" % _f))
    except Exception:
        pass

PW, PH = landscape(A4)
MM = mm
NAVY = Color(24 / 255, 52 / 255, 92 / 255)
ORANGE = Color(0.96, 0.52, 0.13)
ORANGE_D = Color(150 / 255, 60 / 255, 0)
INK = Color(0.1, 0.1, 0.12)
GREY = Color(0.45, 0.45, 0.5)
LINE = Color(0.85, 0.85, 0.88)
PALE = Color(1, 0.96, 0.9)          # warm info box
PALE_B = Color(0.92, 0.95, 1.0)     # cool info box
RED = Color(0.78, 0.16, 0.16)
PALE_R = Color(1, 0.92, 0.92)
GREEN = Color(0.09, 0.51, 0.24)
PALE_G = Color(0.9, 0.97, 0.91)
WHITE = white
# wire colours for diagrams
WIRE = {"red": Color(0.85, 0.1, 0.1), "black": Color(0.1, 0.1, 0.1), "yellow": Color(0.95, 0.75, 0.05),
        "green": Color(0.1, 0.6, 0.2), "blue": Color(0.1, 0.35, 0.85), "white": Color(0.75, 0.75, 0.75),
        "orange": Color(1.0, 0.5, 0.0), "purple": Color(0.5, 0.2, 0.7), "grey": Color(0.5, 0.5, 0.5),
        "brown": Color(0.5, 0.3, 0.1)}


def wrap(c, text, font, size, w):
    lines = []
    for part in str(text).split("\n"):
        words, cur = part.split(), ""
        for wd in words:
            t = (cur + " " + wd).strip()
            if c.stringWidth(t, font, size) > w and cur:
                lines.append(cur)
                cur = wd
            else:
                cur = t
        lines.append(cur)
    return lines


def para(c, text, x, y, w, font="Body", size=9.5, lead=1.3, color=INK, bullet=None):
    """draw wrapped text with its first baseline at y; returns the y below it."""
    c.setFillColor(color)
    c.setFont(font, size)
    ind = 9 if bullet else 0
    for i, ln in enumerate(wrap(c, text, font, size, w - ind)):
        if bullet and i == 0:
            c.drawString(x, y, bullet)
        c.drawString(x + ind, y, ln)
        y -= size * lead
    return y


def bullets(c, items, x, y, w, size=9.3, gap=3, color=INK, font="Body"):
    for t in items:
        y = para(c, t, x, y, w, font, size, color=color, bullet="-") - gap
    return y


def heading(c, text, x, y, color=ORANGE_D, size=11):
    c.setFillColor(color)
    c.setFont("Black", size)
    c.drawString(x, y, text)
    return y - size - 4


def img(c, path, x, y, w, h, anchor="c"):
    """fit an image (path or PIL) in the box (x, y = bottom-left), keeping its aspect. Returns the drawn rect."""
    im = path if isinstance(path, Image.Image) else Image.open(path)
    iw, ih = im.size
    s = min(w / iw, h / ih)
    dw, dh = iw * s, ih * s
    dx = x + (w - dw) / 2 if anchor == "c" else x
    dy = y + (h - dh) / 2
    c.drawImage(ImageReader(im), dx, dy, dw, dh, mask="auto")
    return dx, dy, dw, dh


def box(c, x, y, w, h, fill=PALE, stroke=None, r=5):
    c.setFillColor(fill)
    if stroke is not None:
        c.setStrokeColor(stroke)
    c.roundRect(x, y, w, h, r, fill=1, stroke=1 if stroke is not None else 0)


def warn(c, text, x, y_top, w, size=9.2):
    """red warning box under y_top; returns the y below it."""
    lines = wrap(c, text, "Bold", size, w - 26)
    h = len(lines) * size * 1.3 + 10
    box(c, x, y_top - h, w, h, PALE_R, RED)
    c.setFillColor(RED)
    c.setFont("Black", 13)
    c.drawString(x + 6, y_top - 6 - size * 1.1, "!")
    yy = y_top - 5 - size
    c.setFont("Bold", size)
    for ln in lines:
        c.drawString(x + 20, yy, ln)
        yy -= size * 1.3
    return y_top - h - 4


def tag(c, text, x, y, fill=ORANGE, fg=WHITE, size=10, pad=4):
    """small rounded label with its baseline-left at (x, y); returns its width."""
    w = c.stringWidth(text, "Black", size) + 2 * pad
    c.setFillColor(fill)
    c.roundRect(x, y - pad + 1, w, size + 2 * pad - 2, 3, fill=1, stroke=0)
    c.setFillColor(fg)
    c.setFont("Black", size)
    c.drawString(x + pad, y + 1, text)
    return w


def table(c, rows, x, y_top, widths, size=8.6, head=True, lead=1.25, zebra=True, font="Body"):
    """simple table; rows = list of lists of str. Returns the y below it."""
    y = y_top
    for i, r in enumerate(rows):
        cells = [wrap(c, str(t), "Bold" if (head and i == 0) else font, size, widths[k] - 6) for k, t in enumerate(r)]
        h = max(len(cl) for cl in cells) * size * lead + 5
        if head and i == 0:
            c.setFillColor(NAVY)
            c.rect(x, y - h, sum(widths), h, fill=1, stroke=0)
        elif zebra and i % 2 == 0:
            c.setFillColor(Color(0.96, 0.96, 0.97))
            c.rect(x, y - h, sum(widths), h, fill=1, stroke=0)
        xx = x
        for k, cl in enumerate(cells):
            c.setFillColor(WHITE if (head and i == 0) else INK)
            c.setFont("Bold" if (head and i == 0) else font, size)
            yy = y - size - 2
            for ln in cl:
                c.drawString(xx + 3, yy, ln)
                yy -= size * lead
            xx += widths[k]
        y -= h
    return y


class Doc:
    def __init__(self, path, title, short=None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.c = canvas.Canvas(str(self.path), pagesize=landscape(A4))
        self.c.setTitle(title)
        self.title = title
        self.short = short or title
        self.n = 0
        self.open = False
        self.toc = []

    def _close(self):
        if self.open:
            self.footer()
            self.c.showPage()
            self.open = False

    def footer(self):
        c = self.c
        c.setFont("Body", 7.5)
        c.setFillColor(GREY)
        c.drawString(12 * mm, 7 * mm, "ENR206 Wind Tunnel R3.2  -  %s  -  all sizes in mm" % self.short)
        c.drawRightString(PW - 12 * mm, 7 * mm, "page %d" % self.n)

    def page(self, title, sub="", band=NAVY, big=None, bookmark=None):
        """new page with a header band; big = optional big ID on the left (e.g. 'P03', 'D4'). Returns the canvas."""
        self._close()
        self.n += 1
        self.open = True
        c = self.c
        h = 24 * mm if big else 20 * mm
        c.setFillColor(band)
        c.rect(0, PH - h, PW, h, fill=1, stroke=0)
        c.setFillColor(WHITE)
        if big:
            c.setFont("Black", 34)
            c.drawString(12 * mm, PH - 17 * mm, big)
            x = 12 * mm + c.stringWidth(big, "Black", 34) + 8 * mm
            c.setFont("Black", 17)
            c.drawString(x, PH - 11.5 * mm, title)
            c.setFont("Bold", 10.5)
            c.drawString(x, PH - 19 * mm, sub)
        else:
            c.setFont("Black", 20)
            c.drawString(12 * mm, PH - 13 * mm, title)
            c.setFont("Body", 10)
            c.drawRightString(PW - 12 * mm, PH - 12.5 * mm, sub)
        key = "p%d" % self.n
        c.bookmarkPage(key)
        c.addOutlineEntry(bookmark or ((big + "  " if big else "") + title), key, level=0)
        self.toc.append((self.n, big, title))
        return c

    def top(self):
        """y just under the header band of the current page."""
        return PH - 28 * mm

    def save(self):
        self._close()
        self.c.save()
        print("wrote", self.path, self.n, "pages")
