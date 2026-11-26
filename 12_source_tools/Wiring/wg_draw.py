"""Drawing helpers for the ENR206 wiring guide (reportlab, A3 landscape, mm, y measured from the TOP)."""
from reportlab.lib.colors import HexColor, white
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit

PAGE_W, PAGE_H = 420.0, 297.0          # A3 landscape, mm
MARGIN = 14.0

pdfmetrics.registerFont(TTFont('A', r'C:\Windows\Fonts\arial.ttf'))
pdfmetrics.registerFont(TTFont('AB', r'C:\Windows\Fonts\arialbd.ttf'))
pdfmetrics.registerFont(TTFont('AI', r'C:\Windows\Fonts\ariali.ttf'))
pdfmetrics.registerFont(TTFont('M', r'C:\Windows\Fonts\consola.ttf'))
pdfmetrics.registerFont(TTFont('MB', r'C:\Windows\Fonts\consolab.ttf'))

INK = HexColor('#1A1A1A')
MUTED = HexColor('#5E6368')
FAINT = HexColor('#9AA0A6')
RULE = HexColor('#C9CDD2')
ZEBRA = HexColor('#F2F4F6')
PANEL = HexColor('#F7F8F9')
BOARD = HexColor('#F4F1EA')
HOLE = HexColor('#BDB7AA')

WIRE_HEX = {
    'red': '#D7263D', 'orange': '#F28E2B', 'white': '#FFFFFF', 'black': '#1E1E1E', 'yellow': '#F4C20D',
    'blue': '#1F63C6', 'green': '#2E9E44', 'purple': '#8248B5', 'grey': '#8E8E8E', 'brown': '#8B5A2B',
    'usb': '#6B7280',
}
WIRE_RGB = {k: HexColor(v) for k, v in WIRE_HEX.items()}
OUTLINED = {'white', 'yellow'}           # light colours get a dark outline
WIRE_KEY = [                             # legend order: (colour, meaning)
    ('red', '+12 V nets (12V_RAW, 12V_FUSED, 12V_SW, 12V_FAN)'),
    ('orange', '5V_AUX (LM2596 output)'),
    ('white', '3V3 (ESP32 3.3 V pin)'),
    ('black', 'GND (one common ground)'),
    ('yellow', 'Fan PWM / tach (and optional servo signal)'),
    ('blue', 'I2C SDA (3.3 V and LCD 5 V side)'),
    ('green', 'I2C SCL (3.3 V and LCD 5 V side)'),
    ('purple', 'HX711 DT / SCK'),
    ('grey', 'Analog: knob, NTC, heated probe'),
    ('brown', "Load-cell bridge (use the cell's own leads)"),
]

STATUS_STYLE = {
    'HOLD': (HexColor('#9A5B00'), HexColor('#FFEFD2'), 'HOLD'),
    'OPTIONAL': (HexColor('#25507A'), HexColor('#E1ECF7'), 'OPTIONAL'),
    'DNP': (HexColor('#555555'), HexColor('#E6E6E6'), 'DNP'),
}


def P(v):
    return v * mm


class Pen:
    """Thin wrapper: mm coordinates, y from the top of the page."""

    def __init__(self, c):
        self.c = c

    def Y(self, y):
        return P(PAGE_H - y)

    # ---- text
    def text(self, x, y, s, size=10, font='A', color=INK, anchor='l'):
        c = self.c
        c.setFont(font, size)
        c.setFillColor(color)
        if anchor == 'l':
            c.drawString(P(x), self.Y(y), s)
        elif anchor == 'c':
            c.drawCentredString(P(x), self.Y(y), s)
        else:
            c.drawRightString(P(x), self.Y(y), s)

    def width(self, s, size=10, font='A'):
        return pdfmetrics.stringWidth(s, font, size) / mm

    def fit(self, s, maxw, size=10, font='A', min_size=6.5):
        """Largest size <= size so that s fits maxw (mm)."""
        while size > min_size and self.width(s, size, font) > maxw:
            size -= 0.25
        return size

    def clip(self, s, maxw, size=10, font='A'):
        if self.width(s, size, font) <= maxw:
            return s
        while s and self.width(s + '...', size, font) > maxw:
            s = s[:-1]
        return s.rstrip() + '...'

    def para(self, x, y, s, maxw, size=10, font='A', color=INK, lead=None):
        """Wrapped text; returns y after the last line."""
        lead = lead or size * 0.42
        for line in simpleSplit(s, font, size, P(maxw)):
            self.text(x, y, line, size, font, color)
            y += lead
        return y

    def lines_needed(self, s, maxw, size=10, font='A'):
        return len(simpleSplit(s, font, size, P(maxw)))

    # ---- shapes
    def rect(self, x, y, w, h, stroke=RULE, fill=None, lw=0.6, r=0, dash=None):
        c = self.c
        c.saveState()
        c.setLineWidth(lw)
        if dash:
            c.setDash(*dash)
        c.setStrokeColor(stroke if stroke is not None else white)
        if fill is not None:
            c.setFillColor(fill)
        if r:
            c.roundRect(P(x), self.Y(y + h), P(w), P(h), P(r), stroke=1 if stroke is not None else 0,
                        fill=1 if fill is not None else 0)
        else:
            c.rect(P(x), self.Y(y + h), P(w), P(h), stroke=1 if stroke is not None else 0,
                   fill=1 if fill is not None else 0)
        c.restoreState()

    def line(self, x1, y1, x2, y2, color=RULE, lw=0.6, dash=None, cap=1):
        c = self.c
        c.saveState()
        c.setLineCap(cap)
        c.setStrokeColor(color)
        c.setLineWidth(lw)
        if dash:
            c.setDash(*dash)
        c.line(P(x1), self.Y(y1), P(x2), self.Y(y2))
        c.restoreState()

    def poly(self, pts, color=RULE, lw=0.6, dash=None, fill=None, close=False):
        c = self.c
        c.saveState()
        c.setLineJoin(1)
        c.setLineCap(1)
        c.setStrokeColor(color)
        c.setLineWidth(lw)
        if dash:
            c.setDash(*dash)
        p = c.beginPath()
        p.moveTo(P(pts[0][0]), self.Y(pts[0][1]))
        for x, y in pts[1:]:
            p.lineTo(P(x), self.Y(y))
        if close:
            p.close()
        if fill is not None:
            c.setFillColor(fill)
        c.drawPath(p, stroke=1, fill=1 if fill is not None else 0)
        c.restoreState()

    def circle(self, x, y, r, stroke=INK, fill=None, lw=0.5):
        c = self.c
        c.saveState()
        c.setLineWidth(lw)
        c.setStrokeColor(stroke if stroke is not None else white)
        if fill is not None:
            c.setFillColor(fill)
        c.circle(P(x), self.Y(y), P(r), stroke=1 if stroke is not None else 0, fill=1 if fill is not None else 0)
        c.restoreState()

    def bezier(self, x1, y1, cx1, cy1, cx2, cy2, x2, y2, color, lw, dash=None):
        c = self.c
        c.saveState()
        c.setLineCap(1)
        c.setStrokeColor(color)
        c.setLineWidth(lw)
        if dash:
            c.setDash(*dash)
        p = c.beginPath()
        p.moveTo(P(x1), self.Y(y1))
        p.curveTo(P(cx1), self.Y(cy1), P(cx2), self.Y(cy2), P(x2), self.Y(y2))
        c.drawPath(p, stroke=1, fill=0)
        c.restoreState()

    # ---- wires
    def wire(self, pts, colour, lw=1.6, dash=None):
        """Polyline in wire colour; light colours get a dark outline."""
        rgb = WIRE_RGB.get(colour, WIRE_RGB['grey'])
        if colour in OUTLINED:
            self.poly(pts, INK, lw + 0.9, dash)
        self.poly(pts, rgb, lw, dash)

    def wire_curve(self, x1, y1, x2, y2, colour, lw=1.4, bow=0.0, dash=None):
        """Jumper drawn as a gentle curve (bow = sideways bulge in mm)."""
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        dx, dy = x2 - x1, y2 - y1
        L = max((dx * dx + dy * dy) ** 0.5, 1e-6)
        nx, ny = -dy / L * bow, dx / L * bow
        c1 = (x1 + dx * 0.25 + nx, y1 + dy * 0.25 + ny)
        c2 = (x1 + dx * 0.75 + nx, y1 + dy * 0.75 + ny)
        rgb = WIRE_RGB.get(colour, WIRE_RGB['grey'])
        if colour in OUTLINED:
            self.bezier(x1, y1, c1[0], c1[1], c2[0], c2[1], x2, y2, INK, lw + 0.9, dash)
        self.bezier(x1, y1, c1[0], c1[1], c2[0], c2[1], x2, y2, rgb, lw, dash)

    def swatch(self, x, y, colour, w=9, h=3.2):
        rgb = WIRE_RGB.get(colour, WIRE_RGB['grey'])
        self.rect(x, y, w, h, stroke=INK if colour in OUTLINED else rgb, fill=rgb, lw=0.5, r=1.2)

    def badge(self, x, y, status, size=8.5, anchor='l'):
        """Status pill; y = top. Returns width (0 for OK)."""
        if status not in STATUS_STYLE:
            return 0
        fg, bg, label = STATUS_STYLE[status]
        w = self.width(label, size, 'AB') + 4
        h = size * 0.5
        if anchor == 'r':
            x -= w
        self.rect(x, y, w, h, stroke=fg, fill=bg, lw=0.5, r=h / 2)
        self.text(x + w / 2, y + h * 0.74, label, size, 'AB', fg, 'c')
        return w

    # ---- page furniture
    def header(self, title, subtitle='', status=None):
        self.text(MARGIN, 20, title, 21, 'AB')
        if status:
            self.badge(MARGIN + self.width(title, 21, 'AB') + 4, 13.2, status, 10)
        if subtitle:
            self.text(MARGIN, 27.5, subtitle, 11, 'A', MUTED)
        self.line(MARGIN, 31, PAGE_W - MARGIN, 31, RULE, 0.6)

    def footer(self, n, total, section=''):
        self.line(MARGIN, PAGE_H - 11, PAGE_W - MARGIN, PAGE_H - 11, RULE, 0.4)
        self.text(MARGIN, PAGE_H - 6.5, 'ENR206 wind tunnel  |  Wiring guide  |  generated from design/electrical_connections.csv',
                  8.5, 'A', FAINT)
        if section:
            self.text(PAGE_W / 2, PAGE_H - 6.5, section, 8.5, 'A', FAINT, 'c')
        self.text(PAGE_W - MARGIN, PAGE_H - 6.5, 'Page %d of %d' % (n, total), 8.5, 'A', FAINT, 'r')


def colour_label(colour, wire=None):
    """Human name for a wire colour key."""
    if colour == 'usb':
        return 'USB cable'
    return colour
