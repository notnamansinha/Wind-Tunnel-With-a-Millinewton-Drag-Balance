"""LEGO-manual style annotations drawn on the supersampled render canvas (PIL), positioned from 3-D points via the Cam."""
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT = r"C:\Windows\Fonts\arial.ttf"
FONTB = r"C:\Windows\Fonts\arialbd.ttf"
_F = {}

NAVY = (24, 52, 92, 255)
INK = (25, 25, 30, 255)
BLUE = (31, 95, 190, 255)
FLOWC = (20, 120, 210, 255)
RED = (200, 40, 40, 255)
GREEN = (22, 130, 60, 255)
ORANGE = (230, 110, 10, 255)
WHITE = (255, 255, 255, 255)
YEL = (255, 205, 40, 255)


def font(px, bold=True):
    k = (px, bold)
    if k not in _F:
        _F[k] = ImageFont.truetype(FONTB if bold else FONT, int(px))
    return _F[k]


class Ann:
    """annotation pen bound to one render (canvas image + cam)."""

    def __init__(self, im, cam):
        self.im = im
        self.cam = cam
        self.s = cam.ss
        self.d = ImageDraw.Draw(im, "RGBA")

    # -------------------------------------------------------------- basics
    def P(self, p3):
        return tuple(self.cam.p(p3))

    def _text_box(self, xy, text, size=15, bold=True, fg=INK, bg=WHITE, border=NAVY, pad=5, anchor="mm", radius=6, bw=2):
        s = self.s
        f = font(size * s, bold)
        lines = text.split("\n")
        bbs = [self.d.textbbox((0, 0), ln, font=f) for ln in lines]
        lh = max(b[3] - b[1] for b in bbs) + 3 * s
        w = max(b[2] - b[0] for b in bbs) + 2 * pad * s
        h = lh * len(lines) + 2 * pad * s - 3 * s
        x, y = xy
        if anchor[0] == "m":
            x0 = x - w / 2
        elif anchor[0] == "l":
            x0 = x
        else:
            x0 = x - w
        if anchor[1] == "m":
            y0 = y - h / 2
        elif anchor[1] == "t":
            y0 = y
        else:
            y0 = y - h
        self.d.rounded_rectangle([x0, y0, x0 + w, y0 + h], radius=radius * s, fill=bg, outline=border, width=bw * s)
        for i, ln in enumerate(lines):
            bb = self.d.textbbox((0, 0), ln, font=f)
            self.d.text((x0 + (w - (bb[2] - bb[0])) / 2 - bb[0], y0 + pad * s + i * lh - bb[1]), ln, font=f, fill=fg)
        return (x0, y0, x0 + w, y0 + h)

    def text(self, xy2, text, size=14, bold=False, fill=INK, anchor="la"):
        self.d.text(xy2, text, font=font(size * self.s, bold), fill=fill, anchor=anchor)

    # -------------------------------------------------------------- part labels with leader lines
    def measure(self, text, size=15, bold=True, pad=5):
        s = self.s
        f = font(size * s, bold)
        lines = text.split("\n")
        bbs = [self.d.textbbox((0, 0), ln, font=f) for ln in lines]
        lh = max(b[3] - b[1] for b in bbs) + 3 * s
        return max(b[2] - b[0] for b in bbs) + 2 * pad * s, lh * len(lines) + 2 * pad * s - 3 * s

    def clamp(self, b, text, size):
        """keep a centred label box inside the canvas."""
        w, h = self.measure(text, size)
        W, H = self.im.size
        m = 6 * self.s
        return np.array([min(max(b[0], w / 2 + m), W - w / 2 - m), min(max(b[1], h / 2 + m), H - h / 2 - m)])

    def label(self, p3, text, off=(60, -40), kind="part", size=15, dot=True):
        """label box at the projected point + off (final px), with a leader line to the point."""
        s = self.s
        a = np.array(self.P(p3))
        b = self.clamp(a + np.array(off, float) * s, text, size)
        style = {"part": (INK, WHITE, NAVY), "print": (WHITE, ORANGE, (150, 60, 0, 255)), "note": (INK, (255, 248, 225, 255), (200, 150, 40, 255)),
                 "warn": (WHITE, RED, (120, 0, 0, 255)), "ok": (WHITE, GREEN, (10, 80, 30, 255)), "buy": (WHITE, (60, 64, 72, 255), INK),
                 "acr": (INK, (215, 238, 252, 255), (40, 120, 170, 255)), "blue": (WHITE, BLUE, NAVY)}[kind]
        self.d.line([tuple(a), tuple(b)], fill=style[2], width=int(2 * s))
        if dot:
            r = 4 * s
            self.d.ellipse([a[0] - r, a[1] - r, a[0] + r, a[1] + r], fill=style[2], outline=WHITE, width=s)
        return self._text_box(tuple(b), text, size=size, fg=style[0], bg=style[1], border=style[2])

    def tag(self, xy_final, text, kind="part", size=15, anchor="mm"):
        """free label at a final-px position on the canvas."""
        x, y = xy_final[0] * self.s, xy_final[1] * self.s
        if anchor == "mm":
            x, y = self.clamp((x, y), text, size)
        style = {"part": (INK, WHITE, NAVY), "print": (WHITE, ORANGE, (150, 60, 0, 255)), "note": (INK, (255, 248, 225, 255), (200, 150, 40, 255)),
                 "warn": (WHITE, RED, (120, 0, 0, 255)), "ok": (WHITE, GREEN, (10, 80, 30, 255)), "buy": (WHITE, (60, 64, 72, 255), INK),
                 "blue": (WHITE, BLUE, NAVY), "acr": (INK, (215, 238, 252, 255), (40, 120, 170, 255))}[kind]
        return self._text_box((x, y), text, size=size, fg=style[0], bg=style[1], border=style[2], anchor=anchor)

    # -------------------------------------------------------------- arrows / lines
    def arrow2(self, a, b, color=BLUE, width=9, head=26, outline=WHITE):
        """fat LEGO-style arrow between canvas points a -> b."""
        s = self.s
        a, b = np.asarray(a, float), np.asarray(b, float)
        v = b - a
        L = np.linalg.norm(v)
        if L < 1:
            return
        t = v / L
        n = np.array([-t[1], t[0]])
        hw, hl = width * s / 2, head * s
        hl = min(hl, 0.6 * L)
        base = b - t * hl
        pts = [a + n * hw, base + n * hw, base + n * hl * 0.62, b, base - n * hl * 0.62, base - n * hw, a - n * hw]
        pts = [tuple(p) for p in pts]
        self.d.polygon(pts, fill=outline)
        self.d.line(pts + [pts[0]], fill=outline, width=int(5 * s), joint="curve")
        self.d.polygon(pts, fill=color)

    def arrow(self, p_from, p_to, color=BLUE, width=9, head=26):
        self.arrow2(self.P(p_from), self.P(p_to), color, width, head)

    def arrow_dir(self, p3, d3, length_px=90, color=BLUE, back=0, width=9, head=26):
        """arrow ending at p3 (minus `back` px), pointing along 3-D direction d3 (screen projected)."""
        s = self.s
        e = np.array(self.P(p3))
        t = self.cam.dir2d(d3)
        e = e - t * back * s
        self.arrow2(e - t * length_px * s, e, color, width, head)

    def dashed(self, p1, p2, color=(60, 60, 70, 255), width=2, dash=9, gap=7):
        self.dashed2(self.P(p1), self.P(p2), color, width, dash, gap)

    def dashed2(self, a, b, color=(60, 60, 70, 255), width=2, dash=9, gap=7):
        s = self.s
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        if L < 1:
            return
        t = (b - a) / L
        k = 0.0
        while k < L:
            e = min(k + dash * s, L)
            self.d.line([tuple(a + t * k), tuple(a + t * e)], fill=color, width=int(width * s))
            k += (dash + gap) * s

    def line(self, p1, p2, color=INK, width=2):
        self.d.line([self.P(p1), self.P(p2)], fill=color, width=int(width * self.s))

    # -------------------------------------------------------------- dimensions (always with units: mm)
    def dim(self, p1, p2, text, off3=(0, 0, 0), color=(30, 30, 35, 255), size=14, ext=True, text_off=(0, 0)):
        s = self.s
        o = np.asarray(off3, float)
        a3, b3 = np.asarray(p1, float) + o, np.asarray(p2, float) + o
        a, b = np.array(self.P(a3)), np.array(self.P(b3))
        if ext and np.linalg.norm(o) > 0:
            for p, q in ((p1, a3), (p2, b3)):
                pa, pb = np.array(self.P(p)), np.array(self.P(q))
                t = (pb - pa) / max(np.linalg.norm(pb - pa), 1e-6)
                self.d.line([tuple(pa + t * 4 * s), tuple(pb + t * 6 * s)], fill=color, width=int(1.3 * s))
        self.d.line([tuple(a), tuple(b)], fill=color, width=int(1.6 * s))
        t = (b - a) / max(np.linalg.norm(b - a), 1e-6)
        n = np.array([-t[1], t[0]])
        for p, sg in ((a, 1), (b, -1)):
            hl, hw = 11 * s, 4 * s
            self.d.polygon([tuple(p), tuple(p + sg * t * hl + n * hw), tuple(p + sg * t * hl - n * hw)], fill=color)
        m = (a + b) / 2 + np.array(text_off) * s
        self._text_box(tuple(m), text, size=size, bold=True, fg=color, bg=(255, 255, 255, 235), border=(255, 255, 255, 0), pad=3, bw=1)

    # -------------------------------------------------------------- symbols
    def flow(self, p3, d3=(1, 0, 0), length_px=120, label="FLOW"):
        s = self.s
        e = np.array(self.P(p3))
        t = self.cam.dir2d(d3)
        a = e - t * length_px * s
        self.arrow2(a, e, FLOWC, width=12, head=30)
        m = (a + e) / 2
        n = np.array([-t[1], t[0]])
        if n[1] > 0:
            n = -n
        self._text_box(tuple(m + n * 22 * s), label, size=13, fg=WHITE, bg=FLOWC, border=FLOWC, pad=3)

    def num(self, xy_final, n, color=NAVY, r=15):
        s = self.s
        x, y = xy_final[0] * s, xy_final[1] * s
        self.d.ellipse([x - r * s, y - r * s, x + r * s, y + r * s], fill=color, outline=WHITE, width=2 * s)
        self.d.text((x, y), str(n), font=font(int(r * 1.15) * s), fill=WHITE, anchor="mm")

    def num3(self, p3, n, off=(0, 0), color=NAVY, r=15):
        a = np.array(self.P(p3)) / self.s + np.array(off)
        self.num(tuple(a), n, color, r)

    def ring(self, p3, r_px=26, color=RED, width=4):
        s = self.s
        x, y = self.P(p3)
        self.d.ellipse([x - r_px * s, y - r_px * s, x + r_px * s, y + r_px * s], outline=color, width=width * s)

    def rot_arrow(self, p3, r_px=30, color=GREEN, start=200, end=500):
        """curved arrow (turn / tighten)."""
        s = self.s
        x, y = self.P(p3)
        R = r_px * s
        self.d.arc([x - R, y - R, x + R, y + R], start=start, end=end, fill=color, width=int(6 * s))
        a = math.radians(end)
        tip = np.array([x + R * math.cos(a), y + R * math.sin(a)])
        tang = np.array([-math.sin(a), math.cos(a)])
        nrm = np.array([math.cos(a), math.sin(a)])
        hl = 16 * s
        self.d.polygon([tuple(tip + tang * hl * 0.9), tuple(tip + nrm * hl * 0.55), tuple(tip - nrm * hl * 0.55)], fill=color)


def inset(base, sub, at_final, radius_final, src_p3=None, cam=None, color=(24, 52, 92, 255), title=None, square=False):
    """paste a round (or square) zoom inset (sub: finished RGBA image) on the finished base image."""
    R = int(radius_final)
    size = 2 * R
    sub = sub.copy()
    sub.thumbnail((size, size), Image.LANCZOS)
    canvas = Image.new("RGBA", (size, size), (255, 255, 255, 255))
    canvas.alpha_composite(sub, ((size - sub.width) // 2, (size - sub.height) // 2))
    mask = Image.new("L", (size, size), 0)
    md = ImageDraw.Draw(mask)
    if square:
        md.rounded_rectangle([0, 0, size - 1, size - 1], radius=18, fill=255)
    else:
        md.ellipse([0, 0, size - 1, size - 1], fill=255)
    d = ImageDraw.Draw(base, "RGBA")
    cx, cy = at_final
    if src_p3 is not None and cam is not None:
        sx, sy = cam.p(src_p3) / cam.ss
        v = np.array([sx - cx, sy - cy])
        L = np.linalg.norm(v)
        if L > R:
            e = np.array([cx, cy]) + v / L * R
            d.line([(e[0], e[1]), (sx, sy)], fill=color, width=3)
            d.ellipse([sx - 16, sy - 16, sx + 16, sy + 16], outline=color, width=3)
    base.paste(canvas, (int(cx - R), int(cy - R)), mask)
    if square:
        d.rounded_rectangle([cx - R, cy - R, cx + R, cy + R], radius=18, outline=color, width=4)
    else:
        d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=color, width=4)
    if title:
        f = font(15)
        bb = d.textbbox((0, 0), title, font=f)
        w = bb[2] - bb[0] + 14
        d.rounded_rectangle([cx - w / 2, cy + R - 12, cx + w / 2, cy + R + 14], radius=6, fill=color)
        d.text((cx, cy + R + 1), title, font=f, fill=(255, 255, 255, 255), anchor="mm")
