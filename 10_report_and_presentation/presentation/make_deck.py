"""Build the ENR206 wind tunnel presentation (16:9) with python-pptx.

Run:  python make_deck.py
Needs: img/*.png (from ../analysis/make_figures.py) and img/diag_*.png (diagrams rendered from ../report/diagrams/*.pdf)
Every number on the slides comes from ../analysis/results_computed.json or the report.
"""
import json
import os

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "img")
REN = os.path.join(HERE, "..", "report", "renders")
PHOTOS = os.path.join(HERE, "..", "report", "photos")
R = json.load(open(os.path.join(HERE, "..", "analysis", "results_computed.json")))

BLUE = RGBColor(0x2A, 0x78, 0xD6)
ORANGE = RGBColor(0xEB, 0x68, 0x34)
AQUA = RGBColor(0x1B, 0xAF, 0x7A)
INK = RGBColor(0x0B, 0x0B, 0x0B)
INK2 = RGBColor(0x52, 0x51, 0x4E)
DARK = RGBColor(0x14, 0x22, 0x33)
TINT = RGBColor(0xEE, 0xF4, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
YELLOW = RGBColor(0xFF, 0xF2, 0xA8)
FONT = "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
W, H = 13.333, 7.5
slide_no = [0]


def bg(slide, color):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = color


def text(slide, x, y, w, h, runs, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         font=FONT, spacing=6, name=None):
    """runs: str, or list of paragraphs; a paragraph is a str or a list of (text, {opts}) pieces."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, 0)
    paras = runs if isinstance(runs, list) else [runs]
    for i, p in enumerate(paras):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        para.space_after = Pt(spacing)
        pieces = p if isinstance(p, list) else [(p, {})]
        for t, o in pieces:
            r = para.add_run()
            r.text = t
            r.font.name = o.get("font", font)
            r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", bold)
            r.font.italic = o.get("italic", False)
            r.font.color.rgb = o.get("color", color)
    return tb


def bullets(slide, x, y, w, h, items, size=17, color=INK, gap=9):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, 0)
    for i, it in enumerate(items):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.space_after = Pt(gap)
        pieces = it if isinstance(it, list) else [(it, {})]
        r0 = para.add_run()
        r0.text = "▪  "
        r0.font.size = Pt(size)
        r0.font.color.rgb = BLUE
        r0.font.name = FONT
        for t, o in pieces:
            r = para.add_run()
            r.text = t
            r.font.name = FONT
            r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", False)
            r.font.color.rgb = o.get("color", color)
    return tb


def pic(slide, path, x, y, w=None, h=None):
    kw = {}
    if w is not None:
        kw["width"] = Inches(w)
    if h is not None:
        kw["height"] = Inches(h)
    return slide.shapes.add_picture(path, Inches(x), Inches(y), **kw)


def pic_fit(slide, path, x, y, w, h):
    """place an image inside the box (x, y, w, h), keeping its aspect ratio, centred."""
    from PIL import Image
    iw, ih = Image.open(path).size
    s = min(w / iw, h / ih)
    pw, ph = iw * s, ih * s
    return pic(slide, path, x + (w - pw) / 2, y + (h - ph) / 2, w=pw, h=ph)


def box(slide, x, y, w, h, fill=TINT, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, dash=False):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1.25)
        if dash:
            from pptx.enum.dml import MSO_LINE
            s.line.dash_style = MSO_LINE.DASH
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.06
    s.shadow.inherit = False
    return s


def photo_slot(slide, fname, x, y, w, h, label):
    p = os.path.join(PHOTOS, fname)
    if os.path.exists(p):
        return pic_fit(slide, p, x, y, w, h)
    box(slide, x, y, w, h, fill=RGBColor(0xF6, 0xF6, 0xF4), line=INK2, dash=True)
    text(slide, x + 0.2, y + 0.2, w - 0.4, h - 0.4, [[("PHOTO\n", {"bold": True, "size": 14, "color": INK2})],
                                                    [(label, {"size": 13, "color": INK2})],
                                                    [("report/photos/" + fname, {"size": 11, "color": INK2, "font": "Courier New"})]],
         align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def new_slide(title=None, dark=False, notes=None, kicker=None):
    s = prs.slides.add_slide(BLANK)
    slide_no[0] += 1
    bg(s, DARK if dark else WHITE)
    if title:
        if kicker:
            text(s, 0.6, 0.32, 12.1, 0.35, kicker.upper(), size=13, color=ORANGE if not dark else YELLOW, bold=True)
        text(s, 0.6, 0.62, 12.1, 0.8, title, size=32, bold=True, color=WHITE if dark else INK, name="Title")
    if not dark:
        text(s, 0.6, 7.05, 8, 0.3, "ENR206  |  Desktop suction wind tunnel", size=10, color=INK2)
        text(s, 11.7, 7.05, 1.0, 0.3, str(slide_no[0]), size=10, color=INK2, align=PP_ALIGN.RIGHT)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def stat(slide, x, y, w, big, unit, label, color=BLUE, bsize=50):
    text(slide, x, y, w, 0.9, [[(big, {"size": bsize, "bold": True, "color": color}), (" " + unit, {"size": 22, "color": color, "bold": True})]])
    text(slide, x, y + 0.95, w, 0.9, label, size=15, color=INK2)


v, ve = R["v_full_mps"], R["v_full_err_mps"]
Fc, sc, nc = R["cube_rod_mN"]
Fs = R["sphere_rod_mN"][0]
Fr = R["rod_mN"][0]
cds = [p["Cd"] for p in R["cd_cube_sweep"]]
resid = max(abs(x) for x in R["sweep_resid_pct"])
stab = R["stability"]
vmod = R["model_v_at_measured_rpm"]

# ---------------------------------------------------------------- 1 title
s = new_slide(dark=True, notes=(
    "Good afternoon. We are presenting our ENR206 project: a desktop wind tunnel that also works as a measuring instrument. "
    "It pulls air through a 70 mm test section and weighs the drag on a 12 mm model with a load cell."))
text(s, 0.6, 0.55, 7.2, 0.4, "ENR206 SENSORS, INSTRUMENTS AND EXPERIMENTATION", size=13, color=YELLOW, bold=True)
text(s, 0.6, 1.0, 7.0, 2.2, "Desktop suction wind tunnel with sensor-based drag and airspeed measurement", size=38, bold=True, color=WHITE)
text(s, 0.6, 3.45, 3.6, 0.4, [[("  Group No. ___  (fill in)", {"color": INK, "bold": True})]], size=18)
s.shapes[-1].fill.solid()
s.shapes[-1].fill.fore_color.rgb = YELLOW
members = ["Naman Sinha  –  ID ________", "Student 2  –  ID ________", "Student 3  –  ID ________", "Student 4  –  ID ________"]
text(s, 0.6, 4.1, 6.6, 2.0, members, size=18, color=WHITE, spacing=4)
text(s, 0.6, 6.45, 7.0, 0.6, "Ahmedabad University  |  November 2026", size=14, color=RGBColor(0xC9, 0xD6, 0xE8))
box(s, 7.55, 1.0, 5.25, 5.6, fill=WHITE)
pic_fit(s, os.path.join(REN, "cad_overall.png"), 7.7, 1.15, 4.95, 5.3)

# ---------------------------------------------------------------- 2 summary
s = new_slide("The tunnel reached its speed and measured drag correctly", kicker="Summary", notes=(
    "Four numbers summarise the project. The thesis we followed designs for 5 m/s; we measured 6.1 m/s at full fan. "
    "The load cell measured about 4 mN on the 12 mm cube, which is 0.4 g of force, with 2 percent standard error. "
    "Drag rose with the square of fan speed within 3.5 percent, and the cube drag coefficient stayed between 1.02 and 1.07, the textbook value is 1.05."))
stat(s, 0.6, 1.7, 3.0, "%.1f" % v, "m/s", "test-section speed at full fan\n(thesis target 5 m/s)")
stat(s, 3.7, 1.7, 3.0, "%.2f" % Fc, "mN", "drag of the 12 mm cube + sting\n%d fan switches, sd %.2f mN" % (nc, sc), color=ORANGE)
stat(s, 6.8, 1.7, 3.0, "%.1f" % resid, "%", "largest deviation of drag\nfrom a pure  F ∝ N²  line")
stat(s, 9.9, 1.7, 3.0, "%.2f–%.2f" % (min(cds), max(cds)), "", "cube drag coefficient,\nRe 3000–3430 (book: 1.05)", color=AQUA, bsize=40)
box(s, 0.6, 4.25, 12.1, 2.45, fill=TINT)
bullets(s, 0.9, 4.5, 11.6, 2.1, [
    "Sizes from the KTH thesis method (Baydono & Sleiman, 2024), scaled to a 120 mm PC fan: 70 × 70 mm test section, 4:1 contraction, 5° diffuser",
    "Sensors: 1 kg load cell + HX711, two BMP180 pressure sensors, NTC thermistor, fan tach, MPU6050; ESP32 logs 19 columns at 10 Hz",
    "Airspeed without an anemometer: two reference bodies (cube and sphere) plus the fan-speed law",
], size=17)

# ---------------------------------------------------------------- 3 design
s = new_slide("Every size follows the thesis design rules", kicker="Design basis", notes=(
    "We started from the fan, because it was the one part we could not make. The thesis asks for a fan area two to three times the test-section area, "
    "which allows at most a 73 mm section on the fan's 117 mm opening; we chose 70 mm. The rest follows the thesis order: contraction, settling chamber, honeycomb, diffuser."))
rows = [("Part", "Thesis rule", "Ours"),
        ("Test section", "square, model ≤ 0.8 × width", "70 × 70 mm, L 140 mm"),
        ("Contraction", "ratio 4–6, walls 12°", "140 → 70 mm, L 164.7 mm"),
        ("Settling chamber", "L = ½ inlet side", "140 × 140 mm, L 70 mm"),
        ("Honeycomb", "L/D 7–10, porosity ≈ 0.8", "529 straws, L/D 7.0, 0.855"),
        ("Diffuser", "AR < 2.5, 5–7°", "AR 2.0, 5°, L 165.7 mm"),
        ("Fan", "area 2–3 × test area", "Ø117 mm opening: 2.19")]
tbl = s.shapes.add_table(len(rows), 3, Inches(0.6), Inches(1.65), Inches(6.6), Inches(4.6)).table
for j, wdt in enumerate((1.85, 2.45, 2.3)):
    tbl.columns[j].width = Inches(wdt)
for i, r in enumerate(rows):
    for j, val in enumerate(r):
        c = tbl.cell(i, j)
        c.text = val
        p = c.text_frame.paragraphs[0]
        p.runs[0].font.size = Pt(15)
        p.runs[0].font.name = FONT
        p.runs[0].font.bold = (i == 0)
        p.runs[0].font.color.rgb = WHITE if i == 0 else INK
        c.fill.solid()
        c.fill.fore_color.rgb = DARK if i == 0 else (TINT if i % 2 else WHITE)
        c.margin_left = c.margin_right = Inches(0.08)
pic_fit(s, os.path.join(REN, "cad_labelled.png"), 7.4, 1.5, 5.4, 4.9)
text(s, 7.4, 6.45, 5.4, 0.4, "All dimensions in mm. Air enters on the left, the fan pulls it out on the right.", size=12, color=INK2)

# ---------------------------------------------------------------- 4 air path
s = new_slide("The air slows in the straws and speeds up 4× in the contraction", kicker="Design: continuity", notes=(
    "This is the continuity equation from the thesis, v times A constant, drawn along the axis. "
    "At the 5 m/s design point the air passes the straws at only 1.25 m/s, which keeps their loss small, and the fan sees half the test-section speed."))
pic_fit(s, os.path.join(IMG, "fig_axis_profile.png"), 0.5, 1.5, 8.6, 5.4)
bullets(s, 9.4, 1.9, 3.4, 4.8, [
    "v₁A₁ = v₂A₂ at every section",
    "Straws: 1.25 m/s at design point",
    "Test section: %.1f m/s measured" % v,
    "Fan end: half the test speed",
    "Boundary layer at the cube: %.1f mm; the cube is 29 mm off the floor" % R["delta95_at_model_mm"],
], size=16)

# ---------------------------------------------------------------- 5 fan
s = new_slide("Predicted %.2f m/s at full fan; measured %.1f m/s" % (vmod["nominal"], v), kicker="Design check", notes=(
    "Before building we added up the pressure loss of every part, with low, best and high estimates, and crossed it with the fan curve from the Arctic datasheet. "
    "At the measured 3036 rpm the best estimate is 6.35 m/s. The measured 6.1 plus or minus 0.4 sits inside the low-to-high range, 4 percent below the best estimate."))
pic_fit(s, os.path.join(IMG, "fig_fan_operating_point.png"), 0.5, 1.5, 9.0, 5.4)
bullets(s, 9.75, 1.9, 3.1, 4.8, [
    "Loss of every part added up (screens, straws, walls, diffuser, fan plate)",
    "Range %.1f–%.1f m/s, best %.2f m/s" % (vmod["high"], vmod["low"], vmod["nominal"]),
    "Measured %.1f ± %.1f m/s: inside the range" % (v, ve),
    "Target 5 m/s met with ~20 % margin",
], size=16)

# ---------------------------------------------------------------- 6 sensors
s = new_slide("Six sensors turn the tunnel into an instrument", kicker="What is measured", notes=(
    "The model sits on a 2 mm steel sting that goes through the floor into a closed box. There it is clamped to the free end of a 1 kg bar load cell lying on its side, "
    "so drag bends the bar along the flow. The other sensors give pressure, density, temperature, fan speed and vibration."))
rows = [("Quantity", "Sensor", "Conditioning", "ESP32 pin"),
        ("Drag", "1 kg load cell", "HX711 24-bit, gain 128", "GPIO33 / 26"),
        ("Pressure, density", "BMP180 #1 (settling)", "I²C bus 1", "GPIO21 / 22"),
        ("Box pressure", "BMP180 #2", "I²C bus 2 (own bus)", "GPIO16 / 17"),
        ("Air temperature", "NTC 10 kΩ", "divider + 100 nF, ADC", "GPIO35"),
        ("Fan speed", "fan tach", "10 kΩ pull-up, interrupt", "GPIO27"),
        ("Vibration", "MPU6050", "I²C bus 1, RMS 1 s", "GPIO21 / 22")]
tbl = s.shapes.add_table(len(rows), 4, Inches(0.6), Inches(1.65), Inches(7.6), Inches(4.4)).table
for j, wdt in enumerate((1.75, 2.0, 2.45, 1.4)):
    tbl.columns[j].width = Inches(wdt)
for i, r in enumerate(rows):
    for j, val in enumerate(r):
        c = tbl.cell(i, j)
        c.text = val
        p = c.text_frame.paragraphs[0]
        p.runs[0].font.size = Pt(14)
        p.runs[0].font.name = FONT
        p.runs[0].font.bold = (i == 0)
        p.runs[0].font.color.rgb = WHITE if i == 0 else INK
        c.fill.solid()
        c.fill.fore_color.rgb = DARK if i == 0 else (TINT if i % 2 else WHITE)
        c.margin_left = c.margin_right = Inches(0.07)
pic_fit(s, os.path.join(REN, "cad_force_balance.png"), 8.45, 1.6, 4.4, 3.0)
text(s, 8.45, 4.7, 4.4, 1.9, "Force balance: the sting is clamped to the free end of the load cell, which lies on its side so drag bends it along the flow. Stops 0.1 mm away protect it.", size=14, color=INK2)

# ---------------------------------------------------------------- 7 block diagram
s = new_slide("Block diagram", kicker="How it works", notes=(
    "Each row is one measured quantity: the sensor, the conditioning, then the ESP32 and the outputs. "
    "Power comes from a 12 V lab supply for the fan and a buck converter for the 5 V parts; the ESP32 itself runs from the laptop's USB."))
pic_fit(s, os.path.join(IMG, "diag_block_diagram.png"), 0.5, 1.45, 12.3, 5.5)

# ---------------------------------------------------------------- 8 circuit
s = new_slide("Circuit as built", kicker="How it works", notes=(
    "Three supply levels: 12 V straight to the fan and the LM2596, 5 V for the LCD, HX711 and the level converter, and 3.3 V from the ESP32 for the sensors. "
    "Both BMP180s have the fixed address 0x77, so the second one has its own I2C bus on GPIO 16 and 17. "
    "The fan's PWM wire is open, so it runs at full speed; we stop it by pulling its 12 V lead."))
pic_fit(s, os.path.join(IMG, "diag_circuit.png"), 0.4, 1.45, 12.5, 5.55)

# ---------------------------------------------------------------- 9 flowchart + code
s = new_slide("Firmware: non-blocking loop, 10 Hz CSV", kicker="Flowchart and code", notes=(
    "The firmware never waits; each task runs when its timer is due. Two details mattered on the bench: it tares only when the tach has been silent for 3 s, "
    "and it throws away HX711 words when the data line is not released after the 25th clock pulse. "
    "On the right is the fan-speed code: an interrupt counts falling edges and rpm is computed from edge-to-edge timing."))
pic_fit(s, os.path.join(IMG, "diag_flowchart.png"), 0.4, 1.4, 5.2, 5.6)
code = [
    "void IRAM_ATTR onTachFalling() {",
    "  uint32_t now = micros();",
    "  if (now - tachLastEdgeUs < TACH_DEBOUNCE_US) return;",
    "  tachLastEdgeUs = now;  tachCount++;",
    "}",
    "// every 1 s: rpm from edge-to-edge timing",
    "tachHz = pulses * 1.0e6f / spanUs;",
    "rpm    = tachHz * 60.0f / TACH_PPR;   // 2 pulses/turn",
    "",
    "// every 100 ms: density and pressure-pair speed",
    "rho = pPa / (R_AIR * (tBmpC + 273.15f));",
    "dpPa = (pPa - pTestPa) - dpZero;",
    "vDp  = sqrtf(2.0f * dpPa / (rho * DP_K));",
]
box(s, 5.9, 1.55, 6.9, 4.15, fill=RGBColor(0xF6, 0xF6, 0xF4), line=RGBColor(0xD9, 0xD8, 0xD4))
text(s, 6.1, 1.7, 6.6, 3.9, code, size=12.5, font="Courier New", color=INK, spacing=1)
bullets(s, 5.9, 5.85, 6.9, 1.2, [
    "Tare only after 3 s with no tach pulse (fan really stopped)",
    "Safe stop if the HX711 or LCD drops out (12 V supply off)",
], size=15, gap=4)

# ---------------------------------------------------------------- 10 calibration + method
s = new_slide("Calibrated with 1 g; drag read as a step at each switch", kicker="Method", notes=(
    "Calibration: the 1 g cube hangs on a level thread over a pulley and pulls the sting downstream with 9.81 mN. The reading moves 2883 counts, so K is minus 294 thousand counts per newton. "
    "The zero creeps by up to 0.7 mN over minutes, so we never trust a zero from the start; we switch the fan on and off and take the step at each switch, 20 s before against 20 s after."))
pic_fit(s, os.path.join(IMG, "fig_calibration.png"), 0.4, 1.5, 4.3, 3.6)
text(s, 0.6, 5.2, 4.0, 1.7, "K = −2883 counts / 9.81 mN\n   = −2.94 × 10⁵ counts/N\n1 count = 3.4 µN", size=15, color=INK, font=FONT)
pic_fit(s, os.path.join(IMG, "fig_drag_timeseries.png"), 4.9, 1.5, 8.0, 4.4)
text(s, 4.9, 6.0, 8.0, 0.9, "Shaded = fan on. Triangles = the 11 switches. The fan-off level wanders by 0.7 mN, but each step only compares data 35 s apart, so the drift cancels.", size=14, color=INK2)

# ---------------------------------------------------------------- 11 airspeed
s = new_slide("Every airspeed estimate is above the 5 m/s target", kicker="Result 1: airspeed", notes=(
    "No anemometer, so we used the cube and the sphere as two known standards. They have the same frontal area and sit on the same sting, "
    "so subtracting their drags cancels the sting: q equals the drag difference over the Cd difference times the area, 21.8 Pa, so 6.1 m/s. "
    "The pressure pair gave 6.8 on 16 November, but later we found the box it reads leaks to the room."))
pic_fit(s, os.path.join(IMG, "fig_airspeed_methods.png"), 0.4, 1.45, 8.7, 4.6)
box(s, 9.35, 1.6, 3.45, 4.3, fill=TINT)
text(s, 9.6, 1.8, 3.0, 4.0, [
    [("Two reference bodies", {"bold": True, "size": 17})],
    [("cube C", {}), ("D", {"size": 11}), (" = 1.05, sphere 0.40, same 144 mm²", {})],
    [("q = (F", {}), ("cube", {"size": 11}), (" − F", {}), ("sphere", {"size": 11}), (") / (0.65 A)", {})],
    [("   = %.1f Pa  →  v = %.2f m/s" % (R["q_two_body_Pa"], v), {"bold": True, "color": BLUE})],
    [("Sting share from the same solve: %.2f mN; measured alone: %.2f mN" % (R["rod_share_two_body_mN"], Fr), {"size": 14, "color": INK2})],
], size=15)
text(s, 0.6, 6.2, 8.4, 0.7, "Lower speeds: v = %.5f × rpm (fan law), tach steady to ±1 rpm." % R["v_per_rpm"], size=15, color=INK)

# ---------------------------------------------------------------- 12 drag
s = new_slide("Drag is repeatable and grows with the square of fan speed", kicker="Result 2: drag", notes=(
    "Left: every dot is one fan switch. The cube on its sting gave 3.96 mN with 0.30 standard deviation over 11 switches. "
    "With the sting removed the sphere-to-cube ratio is 0.39; the book says 0.38. That ratio does not depend on the load-cell scale. "
    "Right: lowering the supply voltage gave three steady speeds. All four points sit on a line through the origin against rpm squared within 3.5 percent."))
pic_fit(s, os.path.join(IMG, "fig_body_comparison.png"), 0.4, 1.45, 6.2, 4.65)
pic_fit(s, os.path.join(IMG, "fig_drag_vs_rpm2.png"), 6.75, 1.45, 6.2, 4.65)
text(s, 0.6, 6.2, 6.0, 0.8, "Sphere / cube (sting removed) = %.2f; textbook 0.38" % R["sphere_cube_ratio"][0], size=16, bold=True, color=INK)
text(s, 6.95, 6.2, 6.0, 0.8, "Straight line through 0 within %.1f %%: force chain linear, v ∝ rpm" % resid, size=16, bold=True, color=INK)

# ---------------------------------------------------------------- 13 Cd + stability
s = new_slide("Cube Cᴅ stays at 1.02–1.07; the tunnel is steady for 15 min", kicker="Result 3: Cd and stability", notes=(
    "The cube's drag coefficient sits inside the textbook band of 1.05 plus or minus 0.05 at every speed tested, as expected for a sharp-edged body "
    "where the flow separates at the front edges whatever the speed. The full-speed point is hollow because it set the airspeed. "
    "Right: 15 minutes with the fan on. Speed 3037 plus or minus 1 rpm, drift 0.013 mN per minute, temperature steady to 0.05 degrees."))
pic_fit(s, os.path.join(IMG, "fig_cd_vs_re.png"), 0.4, 1.45, 5.9, 4.6)
pic_fit(s, os.path.join(IMG, "fig_stability_15min.png"), 6.45, 1.45, 6.5, 4.6)
text(s, 0.6, 6.2, 5.8, 0.8, "Sphere: Cᴅ = %.2f at Re %d (book 0.38–0.43)" % (R["cd_sphere_direct"], round(R["Re_sphere_full"], -1)), size=16, bold=True)
text(s, 6.65, 6.2, 6.2, 0.8, "%d ± %d rpm  |  drift %.3f mN/min  |  T %.2f ± %.2f °C" % (
    round(stab["rpm_mean"]), round(stab["rpm_sd"]), stab["drift_mN_per_min"], stab["T_mean"], stab["T_sd"]), size=16, bold=True)

# ---------------------------------------------------------------- 14 hardware photos
s = new_slide("The tunnel as built", kicker="Hardware", notes="Photos of the working hardware: the whole tunnel during a run, the electronics on two breadboards, and the cube in the test section.")
photo_slot(s, "tunnel_full.jpg", 0.6, 1.55, 6.4, 5.3, "Whole tunnel on the bench, fan running")
photo_slot(s, "breadboards.jpg", 7.25, 1.55, 5.5, 2.55, "Two breadboards: ESP32, level converter, LM2596")
photo_slot(s, "test_section_cube.jpg", 7.25, 4.3, 5.5, 2.55, "Cube on the sting in the test section")

# ---------------------------------------------------------------- 15 limits
s = new_slide("What limits the result, and what we would fix next", kicker="Limits", notes=(
    "The biggest limit is the force scale: one calibration mass whose value comes from the slicer. If the cube is really 1.25 g, all forces are 25 percent larger "
    "and the airspeed 12 percent higher. Ratios do not change. The pressure pair failed because the second pod reads a box that leaks to the room."))
cards = [
    ("Force scale", "One 1 g mass from the slicer, not a balance. At 1.25 g, forces +25 %% and speed %.1f m/s. Ratios unaffected." % R["v_if_cube_1p25g"], ORANGE),
    ("Pressure pair", "Step only %.1f ± %.1f Pa (≈ %.2f q): BMP180 #2 reads a box that leaks through its cable hole." % (R["dp_steps_Pa"][0], R["dp_steps_Pa"][1], R["dp_over_q"]), ORANGE),
    ("Electrical", "USB dropped 3× when the fan lead was plugged in: fit the 100 µF capacitor across 12 V.", BLUE),
    ("Next steps", "Weigh the cube, 3–5 point calibration; seal the box; wire the fan PWM so the ESP32 sets the speed.", AQUA),
]
for i, (h, b, col) in enumerate(cards):
    x = 0.6 + (i % 2) * 6.15
    y = 1.6 + (i // 2) * 2.7
    box(s, x, y, 5.95, 2.45, fill=TINT)
    sh = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x + 0.3), Inches(y + 0.35), Inches(0.42), Inches(0.42))
    sh.fill.solid()
    sh.fill.fore_color.rgb = col
    sh.line.fill.background()
    text(s, x + 0.9, y + 0.3, 4.8, 0.5, h, size=20, bold=True)
    text(s, x + 0.9, y + 0.9, 4.8, 1.5, b, size=16, color=INK)

# ---------------------------------------------------------------- 16 applications + conclusion
s = new_slide(dark=True, notes=(
    "To conclude: we followed the thesis method, the tunnel reached 6.1 m/s against the 5 m/s target, within 4 percent of our prediction, "
    "and the sensors measured drag that behaves the way physics says it should. It can be used for teaching fluid mechanics and instrumentation, "
    "and for testing small shapes or calibrating small airflow sensors. Thank you."))
text(s, 0.6, 0.55, 12, 0.4, "CONCLUSION AND APPLICATIONS", size=13, color=YELLOW, bold=True)
text(s, 0.6, 0.95, 12.1, 1.4, "A desk-sized tunnel that reached %.1f m/s and measures millinewton drag" % v, size=34, bold=True, color=WHITE)
bullets(s, 0.6, 2.55, 6.2, 4.2, [
    [("Thesis method works at 70 mm scale: within 4 % of prediction", {"color": WHITE})],
    [("Cube drag %.2f ± %.2f mN; F ∝ N² within %.1f %%" % (Fc, sc, resid), {"color": WHITE})],
    [("Cube C", {"color": WHITE}), ("D", {"color": WHITE, "size": 12}), (" 1.02–1.07 and sphere/cube 0.39, as in the books", {"color": WHITE})],
    [("Airspeed from two reference bodies and the fan law", {"color": WHITE})],
], size=18)
box(s, 7.0, 2.55, 5.75, 4.1, fill=RGBColor(0x22, 0x33, 0x48))
text(s, 7.3, 2.75, 5.2, 0.5, "Where it can be used", size=20, bold=True, color=YELLOW)
bullets(s, 7.3, 3.35, 5.2, 3.2, [
    [("Fluid-mechanics labs: drag, C", {"color": WHITE}), ("D", {"color": WHITE, "size": 12}), (", Re, smoke flow", {"color": WHITE})],
    [("Sensor labs: bridges, I²C, thermistors, tach", {"color": WHITE})],
    [("Testing small printed shapes (≤ 15 mm)", {"color": WHITE})],
    [("Calibrating small airflow sensors at 4–6 m/s", {"color": WHITE})],
], size=17)

out = os.path.join(HERE, "ENR206_Wind_Tunnel_Presentation.pptx")
prs.save(out)
print("saved", out, len(prs.slides._sldIdLst), "slides")
