"""A3 drawing-sheet primitives (mm paper coordinates) on matplotlib.

R3.2: every dimension label carries "mm" (professor's rule) and every sheet carries the note
"ALL DIMENSIONS IN MILLIMETRES (mm)" above the title block."""
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Circle

plt.rcParams["font.family"] = ["Arial", "DejaVu Sans"]
plt.rcParams["pdf.fonttype"] = 42

A3 = (420.0, 297.0)
INK = "#111111"
GREY = "#8a8a8a"
HOLDC = "#b0102b"
PT = 72 / 25.4   # points per mm
TXT = 2.6        # default text height mm


REV = "R3.2  3-Nov-2026"
MM_NOTE = "ALL DIMENSIONS IN MILLIMETRES (mm)"


def mm(s):
    """Dimension label with its unit: '140' -> '140 mm' (labels that already say mm are kept)."""
    s = str(s)
    return s if "mm" in s else s + " mm"


def fmt(v):
    v = round(v, 2)
    if abs(v - round(v)) < 0.005:
        return "%d" % round(v)
    return ("%.2f" % v).rstrip("0").rstrip(".")


class Sheet:
    def __init__(self, size=A3):
        self.W, self.H = size
        self.fig = plt.figure(figsize=(self.W / 25.4, self.H / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, self.W)
        self.ax.set_ylim(0, self.H)
        self.ax.axis("off")

    # ---------------------------------------------------------------- basics
    def line(self, p, q, lw=0.35, color=INK, ls="-", z=3):
        self.ax.plot([p[0], q[0]], [p[1], q[1]], ls, lw=lw * PT, color=color, zorder=z, solid_capstyle="butt")

    def lines(self, segs, lw=0.35, color=INK, dashed=False, z=3, clip=None):
        from matplotlib.collections import LineCollection
        if not len(segs):
            return
        lc = LineCollection(segs, linewidths=lw * PT, colors=color, zorder=z,
                            linestyles=(0, (4, 2.2)) if dashed else "solid", capstyle="butt")
        self.ax.add_collection(lc)
        if clip is not None:            # (x0, y0, x1, y1) paper mm
            r = Rectangle((clip[0], clip[1]), clip[2] - clip[0], clip[3] - clip[1], transform=self.ax.transData)
            lc.set_clip_path(r)

    def text(self, x, y, s, h=TXT, ha="left", va="baseline", color=INK, weight="normal", rot=0, z=6, bg=False):
        t = self.ax.text(x, y, s, fontsize=h * PT / 0.72, ha=ha, va=va, color=color, fontweight=weight, rotation=rot, zorder=z)
        if bg:
            t.set_bbox(dict(facecolor="white", edgecolor="none", pad=0.6))
        return t

    def rect(self, x, y, w, h, lw=0.25, fc="none", ec=INK, z=2):
        self.ax.add_patch(Rectangle((x, y), w, h, lw=lw * PT, fc=fc, ec=ec, zorder=z))

    def image(self, img, x, y, w=None, h=None, z=1):
        ih, iw = img.shape[:2] if hasattr(img, "shape") else (img.height, img.width)
        if w is None:
            w = h * iw / ih
        if h is None:
            h = w * ih / iw
        self.ax.imshow(img, extent=(x, x + w, y, y + h), zorder=z, interpolation="lanczos")
        self.ax.set_xlim(0, self.W)
        self.ax.set_ylim(0, self.H)
        return w, h

    # ---------------------------------------------------------------- dimensions
    def arrow(self, tip, direction, size=2.2, color=INK):
        dx, dy = direction
        n = math.hypot(dx, dy) or 1
        dx, dy = dx / n, dy / n
        px, py = -dy, dx
        pts = [tip, (tip[0] - dx * size + px * size * 0.28, tip[1] - dy * size + py * size * 0.28),
               (tip[0] - dx * size - px * size * 0.28, tip[1] - dy * size - py * size * 0.28)]
        self.ax.add_patch(Polygon(pts, closed=True, fc=color, ec="none", zorder=5))

    def dim(self, p, q, off, label=None, value=None, h=TXT, color=INK, kind="aligned"):
        """Linear dimension between paper points p and q, dimension line offset by `off` mm."""
        p, q = list(p), list(q)
        if kind == "h":
            d = (1.0, 0.0)
        elif kind == "v":
            d = (0.0, 1.0)
        else:
            L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
            d = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
        n = (-d[1], d[0])
        # project both points onto the measuring direction, place line at offset from p
        base = (p[0] + n[0] * off, p[1] + n[1] * off)
        tq = (q[0] - p[0]) * d[0] + (q[1] - p[1]) * d[1]
        a = base
        b = (base[0] + d[0] * tq, base[1] + d[1] * tq)
        # extension lines
        for src, dst in ((p, a), (q, b)):
            ext = (dst[0] - src[0], dst[1] - src[1])
            L = math.hypot(*ext)
            if L > 0.5:
                u = (ext[0] / L, ext[1] / L)
                self.line((src[0] + u[0] * 1.0, src[1] + u[1] * 1.0), (dst[0] + u[0] * 1.8, dst[1] + u[1] * 1.8), lw=0.18, color=color)
        self.line(a, b, lw=0.18, color=color)
        span = abs(tq)
        if span > 7:
            self.arrow(a, (a[0] - b[0], a[1] - b[1]), color=color)
            self.arrow(b, (b[0] - a[0], b[1] - a[1]), color=color)
        else:  # arrows outside
            self.arrow(a, (b[0] - a[0], b[1] - a[1]), color=color)
            self.arrow(b, (a[0] - b[0], a[1] - b[1]), color=color)
        s = mm(label if label is not None else fmt(value if value is not None else span))
        ang = math.degrees(math.atan2(d[1], d[0]))
        if ang > 90.1 or ang < -89.9:
            ang += 180
        mid = ((a[0] + b[0]) / 2 + n[0] * 0.9 * (1 if off >= 0 else 1), (a[1] + b[1]) / 2 + n[1] * 0.9)
        if kind == "v" or abs(d[0]) < 1e-6:
            self.text(mid[0] - 0.9, mid[1], s, h=h, ha="center", va="bottom", rot=90, color=color, bg=True)
        else:
            self.text(mid[0], mid[1], s, h=h, ha="center", va="bottom", rot=ang, color=color, bg=True)

    def leader(self, p, q, s, h=TXT, color=INK, ha=None):
        self.line(p, q, lw=0.18, color=color)
        self.ax.add_patch(Circle(p, 0.5, fc=color, ec="none", zorder=5))
        ha = ha or ("left" if q[0] >= p[0] else "right")
        self.line(q, (q[0] + (6 if ha == "left" else -6), q[1]), lw=0.18, color=color)
        self.text(q[0] + (7 if ha == "left" else -7), q[1], s, h=h, ha=ha, va="center", color=color)

    def balloon(self, p, c, s, r=4.0, color=INK):
        self.line(p, c, lw=0.18, color=color)
        self.ax.add_patch(Circle(p, 0.5, fc=color, ec="none", zorder=5))
        self.ax.add_patch(Circle(c, r, fc="white", ec=color, lw=0.25 * PT, zorder=6))
        self.text(c[0], c[1], s, h=2.3 if len(s) <= 3 else 1.9, ha="center", va="center", z=7, color=color)

    def centre_mark(self, c, r, color=GREY):
        e = r + 1.5
        self.line((c[0] - e, c[1]), (c[0] + e, c[1]), lw=0.13, color=color, ls="-.")
        self.line((c[0], c[1] - e), (c[0], c[1] + e), lw=0.13, color=color, ls="-.")

    # ---------------------------------------------------------------- tables / frames
    def table(self, x, y_top, cols, rows, widths, h=2.2, row_h=4.2, header_fill="#ececec", max_rows=None, color_rows=None):
        cw = [sum(widths[:i]) for i in range(len(widths) + 1)]
        rows = rows[:max_rows] if max_rows else rows
        self.rect(x, y_top - row_h, cw[-1], row_h, lw=0.2, fc=header_fill)
        for i, c in enumerate(cols):
            self.text(x + cw[i] + 1.0, y_top - row_h + 1.25, c, h=h, weight="bold")
        for r, row in enumerate(rows):
            yy = y_top - row_h * (r + 2)
            if r % 2 == 1:
                self.rect(x, yy, cw[-1], row_h, lw=0, fc="#f6f6f6", ec="none", z=1)
            col = (color_rows or {}).get(r, INK)
            for i, c in enumerate(row):
                self.text(x + cw[i] + 1.0, yy + 1.25, str(c), h=h, color=col)
        bottom = y_top - row_h * (len(rows) + 1)
        self.line((x, bottom), (x + cw[-1], bottom), lw=0.2)
        self.line((x, y_top), (x + cw[-1], y_top), lw=0.2)
        return bottom

    def frame(self, margin=10):
        self.rect(margin, margin, self.W - 2 * margin, self.H - 2 * margin, lw=0.5)
        # zone ticks
        for i in range(1, 8):
            x = margin + i * (self.W - 2 * margin) / 8
            self.line((x, margin), (x, margin - 3), lw=0.2)
            self.line((x, self.H - margin), (x, self.H - margin + 3), lw=0.2)

    def projection_symbol(self, x, y, s=1.0):
        # third-angle symbol: truncated cone side view (left) + end view circles (right)
        self.ax.add_patch(Polygon([(x, y + 1.5 * s), (x + 8 * s, y), (x + 8 * s, y + 6 * s), (x, y + 4.5 * s)], closed=True,
                                  fc="none", ec=INK, lw=0.2 * PT, zorder=5))
        self.ax.add_patch(Circle((x + 14 * s, y + 3 * s), 3 * s, fc="none", ec=INK, lw=0.2 * PT, zorder=5))
        self.ax.add_patch(Circle((x + 14 * s, y + 3 * s), 1.5 * s, fc="none", ec=INK, lw=0.2 * PT, zorder=5))
        self.line((x - 1 * s, y + 3 * s), (x + 18.5 * s, y + 3 * s), lw=0.13, ls="-.")

    def title_block(self, f, x=250, y=10, w=160):
        rows = [("PROJECT", "ENR206 Desktop Suction Wind Tunnel - Ahmedabad University"),
                ("TITLE", f.get("title", "")),
                ("PART / DWG", f.get("id", "")),
                ("MATERIAL", f.get("material", "")),
                ("QTY / PROCESS", f.get("qty", "")),
                ("STATUS", f.get("status", ""))]
        rh = 5.4
        H = rh * len(rows) + 9
        self.rect(x, y, w, H, lw=0.5, fc="white", z=4)
        for i, (k, v) in enumerate(rows):
            yy = y + H - rh * (i + 1)
            self.line((x, yy), (x + w, yy), lw=0.15)
            self.text(x + 1.5, yy + 1.6, k, h=1.8, color="#555555", z=7)
            col = HOLDC if (k == "STATUS" and "HOLD" in v) else INK
            self.text(x + 27, yy + 1.5, v, h=2.4 if k != "TITLE" else 2.8, weight="bold" if k in ("TITLE", "PART / DWG") else "normal", color=col, z=7)
        self.line((x + 25.5, y + 9), (x + 25.5, y + H), lw=0.15)
        # bottom strip
        self.text(x + 1.5, y + 5.2, "SCALE  %s" % f.get("scale", "-"), h=2.2, z=7)
        self.text(x + 34, y + 5.2, "UNITS  mm", h=2.2, z=7)
        self.text(x + 60, y + 5.2, "REV  " + REV, h=2.2, z=7)
        self.text(x + 1.5, y + 1.6, "Drawn from design/tunnel_spec.json (R3.2): hidden-line views computed from the spec", h=1.6, color="#555555", z=7)
        # the professor's rule: a visible units note on every sheet
        self.rect(x, y + H + 1.2, w, 6.2, lw=0.35, fc="white", z=4)
        self.text(x + w / 2, y + H + 2.7, MM_NOTE, h=3.2, ha="center", weight="bold", z=7)
        self.text(x + w - 2, y + 1.6, "SHEET %s" % f.get("sheet", ""), h=2.2, ha="right", z=7)
        self.projection_symbol(x + w - 32, y + 3.6, 0.55)
        self.text(x + w - 21, y + 5.2, "3rd angle", h=1.8, z=7)

    def save(self, pdf, png=None, dpi=60):
        pdf.savefig(self.fig)
        if png:
            self.fig.savefig(png, dpi=dpi)
        plt.close(self.fig)
