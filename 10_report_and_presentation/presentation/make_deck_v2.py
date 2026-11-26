"""ENR206 wind tunnel presentation, plain academic style (v2, 20 Nov 2026).

Run:  python make_deck_v2.py
Writes  NEW_ENR206_Wind_Tunnel_Presentation.pptx  (the 18 Nov deck is kept beside it)
        speaker_points.json                        (read by make_speaker_notes.py for the speaker PDF)
Numbers come from ../analysis/results_computed.json.
"""
import json
import os

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "img")
REN = os.path.join(HERE, "..", "report", "renders")
PHOTOS = os.path.join(HERE, "..", "report", "photos")
R = json.load(open(os.path.join(HERE, "..", "analysis", "results_computed.json")))

NAVY = RGBColor(0x1F, 0x2A, 0x44)
INK = RGBColor(0x22, 0x22, 0x22)
GREY = RGBColor(0x5F, 0x63, 0x68)
LINE = RGBColor(0xC8, 0xCC, 0xD2)
HEAD = RGBColor(0xE9, 0xEC, 0xF1)
BAND = RGBColor(0xF6, 0xF7, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Calibri"
MONO = "Courier New"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
SPEAKER = []          # one entry per slide, written to speaker_points.json
N_TOTAL = 18

v, ve = R["v_full_mps"], R["v_full_err_mps"]
Fc, sc, nc = R["cube_rod_mN"]
Fs, Fr = R["sphere_rod_mN"][0], R["rod_mN"][0]
cds = [p["Cd"] for p in R["cd_cube_sweep"]]
resid = max(abs(x) for x in R["sweep_resid_pct"])
st_ = R["stability"]
vm = R["model_v_at_measured_rpm"]
cal = R["cal"]


# ---------------------------------------------------------------- helpers

import re as _re
def rich(t, o=None):
    """'C_{D}' -> [('C', o), ('D', o+sub)]"""
    o = dict(o or {})
    out, pos = [], 0
    for m in _re.finditer(r"_\{([^}]*)\}", t):
        if m.start() > pos:
            out.append((t[pos:m.start()], o))
        out.append((m.group(1), dict(o, sub=True)))
        pos = m.end()
    if pos < len(t):
        out.append((t[pos:], o))
    return out or [("", o)]


def _expand(p):
    pieces = p if isinstance(p, list) else [(p, {})]
    res = []
    for t, o in pieces:
        res += rich(t, o)
    return res

def _frame(tb):
    tf = tb.text_frame
    tf.word_wrap = True
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, 0)
    return tf


def _run(para, t, size, color=INK, bold=False, italic=False, font=FONT, sub=False):
    r = para.add_run()
    r.text = t
    f = r.font
    f.name, f.size, f.bold, f.italic = font, Pt(size), bold, italic
    f.color.rgb = color
    if sub:
        r._r.get_or_add_rPr().set("baseline", "-25000")
    return r


def text(slide, x, y, w, h, paras, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         font=FONT, after=4):
    """paras: str or list; each paragraph is a str or a list of (text, opts) pieces."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = _frame(tb)
    tf.vertical_anchor = anchor
    for i, p in enumerate(paras if isinstance(paras, list) else [paras]):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        para.space_after = Pt(after)
        for t, o in _expand(p):
            _run(para, t, o.get("size", size), o.get("color", color), o.get("bold", bold), o.get("italic", False),
                 o.get("font", font), o.get("sub", False))
    return tb


def bullets(slide, x, y, w, h, items, size=17, after=8, color=INK):
    """real PowerPoint bullets (buChar), hanging indent."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = _frame(tb)
    for i, it in enumerate(items):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.space_after = Pt(after)
        pPr = para._p.get_or_add_pPr()
        pPr.set("marL", str(int(Inches(0.25))))
        pPr.set("indent", str(-int(Inches(0.25))))
        bu_font = etree.SubElement(pPr, qn("a:buFont"))
        bu_font.set("typeface", "Arial")
        bu = etree.SubElement(pPr, qn("a:buChar"))
        bu.set("char", "•")
        for t, o in _expand(it):
            _run(para, t, o.get("size", size), o.get("color", color), o.get("bold", False), sub=o.get("sub", False))
    return tb


def picture(slide, path, x, y, w, h):
    from PIL import Image
    iw, ih = Image.open(path).size
    s = min(w / iw, h / ih)
    pw, ph = iw * s, ih * s
    return slide.shapes.add_picture(path, Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))


def caption(slide, x, y, w, t):
    text(slide, x, y, w, 0.5, t, size=12, color=GREY)


def table(slide, x, y, widths, rows, size=14, row_h=0.42):
    shp = slide.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y), Inches(sum(widths)), Inches(row_h * len(rows)))
    tbl = shp.table
    tblPr = tbl._tbl.tblPr
    for a in ("bandRow", "firstRow"):
        tblPr.set(a, "0")
    style = tblPr.find(qn("a:tableStyleId"))
    if style is not None:
        style.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"   # "No Style, Table Grid"
    for j, wd in enumerate(widths):
        tbl.columns[j].width = Inches(wd)
    for i, r in enumerate(rows):
        tbl.rows[i].height = Inches(row_h)
        for j, val in enumerate(r):
            c = tbl.cell(i, j)
            c.text = ""
            p = c.text_frame.paragraphs[0]
            for t, o in rich(val):
                _run(p, t, size, INK, bold=(i == 0), sub=o.get("sub", False))
            c.fill.solid()
            c.fill.fore_color.rgb = HEAD if i == 0 else (BAND if i % 2 == 0 else WHITE)
            c.margin_left = c.margin_right = Inches(0.08)
            c.margin_top = c.margin_bottom = Inches(0.03)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            tcPr = c._tc.get_or_add_tcPr()
            for edge in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
                ln = etree.SubElement(tcPr, qn(edge))
                ln.set("w", "6350")
                sf = etree.SubElement(ln, qn("a:solidFill"))
                clr = etree.SubElement(sf, qn("a:srgbClr"))
                clr.set("val", "C8CCD2")
    return tbl


def photo_slot(slide, fname, x, y, w, h, label):
    p = os.path.join(PHOTOS, fname)
    if os.path.exists(p):
        return picture(slide, p, x, y, w, h)
    s = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = BAND
    s.line.color.rgb = LINE
    s.line.dash_style = MSO_LINE.DASH
    s.shadow.inherit = False
    text(slide, x + 0.2, y, w - 0.4, h, [[("Photo: " + label, {"color": GREY})],
                                         [(fname, {"size": 11, "color": GREY, "font": MONO})]],
         size=14, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def slide(title, takeaway=None, points=None):
    s = prs.slides.add_slide(BLANK)
    n = len(prs.slides)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = WHITE
    if title:
        text(s, 0.6, 0.38, 12.1, 0.6, title, size=28, bold=True, color=NAVY)
    if takeaway:
        text(s, 0.6, 0.98, 12.1, 0.45, takeaway, size=16, color=GREY)
    if n > 1:
        ln = s.shapes.add_connector(1, Inches(0.6), Inches(7.0), Inches(12.73), Inches(7.0))
        ln.line.color.rgb = LINE
        ln.line.width = Pt(0.75)
        text(s, 0.6, 7.07, 9, 0.3, "ENR206 Sensors, Instruments and Experimentation  |  Desktop suction wind tunnel", size=10, color=GREY)
        text(s, 11.2, 7.07, 1.53, 0.3, "%d / %d" % (n, N_TOTAL), size=10, color=GREY, align=PP_ALIGN.RIGHT)
    if points:
        s.notes_slide.notes_text_frame.text = "\n".join("- " + p for p in points)
        SPEAKER.append({"n": n, "title": title or "Title", "points": points})
    return s


# ================================================================ 1 title
s = slide(None, points=[
    "Greet the panel; say the project title in one line.",
    "What it is: a desk-sized suction wind tunnel built to the KTH portable-tunnel method, fitted with sensors so it measures drag on a 12 mm model and the airspeed, without an anemometer.",
    "Introduce each member and what they did (CAD and laser parts, 3D prints, electronics, firmware, testing and analysis).",
    "Time plan: about 10 minutes, then the live demo.",
])
text(s, 0.6, 0.55, 7.0, 0.35, "ENR206  Sensors, Instruments and Experimentation", size=14, color=GREY)
text(s, 0.6, 1.0, 6.9, 1.9, "Desktop Suction Wind Tunnel with Sensor-Based Drag and Airspeed Measurement", size=34, bold=True, color=NAVY)
text(s, 0.6, 3.05, 6.6, 0.4, "Naman Kumar Sinha", size=18, bold=True, color=INK)
# (public copy: the team table with names and student IDs is left out)
text(s, 0.6, 5.85, 6.6, 0.8, ["Ahmedabad University  |  November 2026"], size=14, color=GREY, after=2)
picture(s, os.path.join(REN, "cad_overall.png"), 7.6, 1.0, 5.15, 4.6)
caption(s, 7.6, 5.7, 5.15, "The complete tunnel (CAD model): 690 × 240 × 214 mm; air enters on the left")

# ================================================================ 2 summary
s = slide("Objective and Key Results", "A 70 mm test-section tunnel that met the thesis design speed and resolves millinewton drag",
          points=[
              "Objective 1: build a portable tunnel by the KTH thesis method and reach at least 5 m/s in the test section.",
              "Objective 2: measure the drag of a 12 mm model (a few mN) and the airspeed using only on-board sensors.",
              "Airspeed at full fan: %.1f +/- %.1f m/s, above the 5 m/s target." % (v, ve),
              "Cube + sting drag: %.2f +/- %.2f mN over %d fan switches (about 0.4 g of force)." % (Fc, sc, nc),
              "Physics checks pass: drag follows N^2 within %.1f %%; cube Cd %.2f-%.2f vs textbook 1.05; sphere/cube ratio 0.39 vs 0.38." % (resid, min(cds), max(cds)),
              "Say the two limits up front: the force scale uses one 1 g mass, and the pressure-pair airspeed was unreliable.",
          ])
text(s, 0.6, 1.75, 5.2, 0.4, "Objectives", size=18, bold=True, color=NAVY)
bullets(s, 0.6, 2.25, 5.2, 4.4, [
    "Apply the KTH portable-tunnel method to a 120 mm PC fan",
    "Reach at least 5 m/s in a 70 × 70 mm test section",
    "Measure millinewton drag on a 12 mm model",
    "Measure airspeed with on-board sensors only (no anemometer)",
    "Log every sensor at 10 Hz and reduce the data to C_{D} and Re",
], size=16)
text(s, 6.3, 1.75, 6.4, 0.4, "Results (bench tests, 15–17 Nov 2026)", size=18, bold=True, color=NAVY)
table(s, 6.3, 2.25, [2.6, 1.6, 2.2], [
    ("Quantity", "Reference", "Measured"),
    ("Airspeed, full fan", "≥ 5 m/s", "%.1f ± %.1f m/s" % (v, ve)),
    ("Drag, cube + sting", "–", "%.2f ± %.2f mN" % (Fc, sc)),
    ("Drag vs fan speed", "F ∝ N²", "within %.1f %%" % resid),
    ("Cube C_{D} (Re 3000–4600)", "1.05", "%.2f–%.2f" % (min(cds), max(cds))),
    ("Sphere / cube drag", "0.38", "%.2f" % R["sphere_cube_ratio"][0]),
    ("Fan speed, 15 min", "–", "%d ± %d rpm" % (round(st_["rpm_mean"]), round(st_["rpm_sd"]))),
], size=14, row_h=0.5)

# ================================================================ 3 design basis
s = slide("Design Basis: KTH Portable Wind Tunnel Method", "Every dimension follows the thesis rules (Baydono and Sleiman, 2024), scaled to the fan",
          points=[
              "Source: KTH bachelor thesis 'Portable wind tunnel design' (2024). Design order: test section, settling chamber, contraction, honeycomb, diffuser, fan.",
              "We started from the fan, the one part we could not make: fan area must be 2-3x the test area, so on the 117 mm opening the section can be at most 73 mm. We chose 70 mm.",
              "Contraction ratio 4 with 12 degree walls gives 164.7 mm length (thesis eq. 3). Settling chamber = half the inlet side = 70 mm.",
              "Honeycomb: 529 paper straws, 38 mm long, L/D 7, porosity 0.855 (rule: 7-10 and about 0.8).",
              "Diffuser: area ratio 2, 5 degrees, the lowest separation risk in the 5-7 degree range; 165.7 mm long.",
              "Built from 3 mm laser-cut acrylic (clear test section) and PLA prints. Overall 690 x 240 x 214 mm.",
          ])
table(s, 0.6, 1.75, [1.75, 2.45, 2.55], [
    ("Part", "Thesis rule", "Our tunnel (mm)"),
    ("Test section", "square; model ≤ 0.8 × width", "70 × 70, length 140"),
    ("Contraction", "area ratio 4–6, walls 12°", "140 → 70, length 164.7"),
    ("Settling chamber", "length = ½ inlet side", "140 × 140, length 70"),
    ("Honeycomb", "L/D 7–10, porosity ≈ 0.8", "529 straws, L/D 7.0, 0.855"),
    ("Diffuser", "area ratio < 2.5, 5–7°", "ratio 2.0, 5°, length 165.7"),
    ("Fan section", "fan area 2–3 × test area", "Ø117 opening: 2.19"),
], size=14, row_h=0.6)
picture(s, os.path.join(REN, "cad_labelled.png"), 7.55, 1.65, 5.2, 4.7)
caption(s, 7.55, 6.4, 5.2, "All dimensions in mm. Air enters at the screen (left); the fan pulls it out (right).")

# ================================================================ 4 air path
s = slide("Air Path and Continuity", "Air passes the straws slowly, speeds up four times in the contraction and slows again before the fan",
          points=[
              "Top graph: side profile of the duct. Bottom: mean speed v = Q/A from the continuity equation (thesis eq. 22-25).",
              "At the 5 m/s design point the straws see only 1.25 m/s, which keeps their pressure loss small.",
              "Contraction speeds the air up 4x; the fan end runs at half the test-section speed. The blue line is our measured %.1f m/s case." % v,
              "Boundary layer (thesis eq. 26, delta = 5x / sqrt(Re_x)): %.1f mm thick at the cube; the cube sits 29 mm above the floor, in clean flow." % R["delta95_at_model_mm"],
              "Side note if asked: the thesis prints 0.055 cm for its own boundary layer; the same formula gives 5.5 mm. We recomputed everything ourselves.",
          ])
picture(s, os.path.join(IMG, "fig_axis_profile.png"), 0.6, 1.6, 8.4, 5.25)
bullets(s, 9.2, 1.9, 3.55, 4.9, [
    "v₁A₁ = v₂A₂ at every section",
    "Straws: 1.25 m/s at the design point",
    "Contraction ratio 4: speed × 4",
    "Boundary layer at the cube: %.1f mm" % R["delta95_at_model_mm"],
    "Cube 29 mm above the floor: clean flow",
], size=16)

# ================================================================ 5 fan check
s = slide("Fan Selection Check: Fan Curve vs Tunnel Loss",
          "Predicted %.2f m/s at the measured fan speed; measured %.1f ± %.1f m/s" % (vm["nominal"], v, ve),
          points=[
              "The thesis stops at fan size; we added a check that the fan can overcome the tunnel's pressure loss.",
              "Blue: Arctic P12 Pro fan curve from its datasheet, scaled to the measured 3036 rpm.",
              "Orange: total loss of every part (inlet, two screens, straws, contraction, walls, model, diffuser, fan plate); shaded band = low to high estimate.",
              "Where the curves cross is the operating point: %.2f m/s best estimate, %.1f-%.1f m/s range." % (vm["nominal"], vm["high"], vm["low"]),
              "Measured %.1f m/s (green band) is inside the range, 4 %% below the best estimate. 5 m/s target met with about 20 %% margin." % v,
          ])
picture(s, os.path.join(IMG, "fig_fan_operating_point.png"), 0.6, 1.6, 9.0, 5.25)
bullets(s, 9.9, 1.9, 2.85, 4.9, [
    "Loss of every part summed",
    "Range %.1f–%.1f m/s" % (vm["high"], vm["low"]),
    "Best estimate %.2f m/s" % vm["nominal"],
    "Measured %.1f m/s" % v,
    "Target 5 m/s met",
], size=16)

# ================================================================ 6 sensors
s = slide("Sensors and Force Balance", "Six sensors feed one ESP32; the load cell sits in a closed box under the test section",
          points=[
              "Drag: the model sits on a 2 mm steel sting through an 8 mm floor hole, clamped to the free end of a 1 kg bar load cell lying on its side. Drag bends the bar along the flow.",
              "The HX711 (24-bit, gain 128) reads the bridge's microvolt change. Stops 0.1 mm away protect the cell.",
              "Two BMP180 pressure sensors: both have the fixed address 0x77, so the second one has its own I2C bus (GPIO 16/17).",
              "NTC thermistor in a 10 k divider on the ADC; fan tach is open-collector, 2 pulses per turn, with a 10 k pull-up.",
              "MPU6050 on the fan saddle reports vibration RMS.",
          ])
table(s, 0.6, 1.75, [1.8, 2.05, 2.6, 1.35], [
    ("Quantity", "Sensor", "Signal conditioning", "ESP32 pins"),
    ("Drag", "1 kg load cell", "HX711, 24-bit, gain 128", "GPIO 33 / 26"),
    ("Pressure, density", "BMP180 #1", "I²C bus 1", "GPIO 21 / 22"),
    ("Box pressure", "BMP180 #2", "I²C bus 2", "GPIO 16 / 17"),
    ("Air temperature", "NTC 10 kΩ", "divider + 100 nF, ADC", "GPIO 35"),
    ("Fan speed", "fan tach", "10 kΩ pull-up, interrupt", "GPIO 27"),
    ("Vibration", "MPU6050", "I²C bus 1, RMS over 1 s", "GPIO 21 / 22"),
], size=14, row_h=0.6)
picture(s, os.path.join(REN, "cad_force_balance.png"), 8.6, 1.7, 4.15, 3.9)
caption(s, 8.6, 5.7, 4.15, "Force balance (CAD): load cell between its pedestal and the sting clamp. As built, the parts are glued.")

# ================================================================ 7 block diagram
s = slide("Block Diagram", "Quantity → sensor → conditioning → ESP32 → display, log and analysis",
          points=[
              "Read left to right: physical quantity, sensor, signal conditioning, ESP32, outputs.",
              "Outputs: 16x2 LCD for live values; USB serial CSV at 10 Hz to a Python logger on the laptop; offline analysis.",
              "Power: lab supply 12 V drives the fan and an LM2596 buck converter (5 V for LCD, HX711, level shifter). The ESP32 runs from the laptop USB and gives 3.3 V to the sensors.",
              "On the ESP32: force = counts / K; density = p / (R T); rpm from tach edge timing; automatic tare only when the fan has stopped.",
          ])
picture(s, os.path.join(IMG, "diag_block_diagram.png"), 1.4, 1.55, 10.5, 5.35)

# ================================================================ 8 circuit
s = slide("Circuit Diagram (As Built)", "Three supply rails: 12 V for the fan, 5 V from the LM2596, 3.3 V from the ESP32",
          points=[
              "12 V lab supply (1 A limit) goes straight to the fan and the LM2596; the supply's output button is the on/off switch.",
              "5 V rail: LCD, HX711 and the high side of the BSS138 level shifter. The ESP32 is 3.3 V and not 5 V tolerant, hence the shifter.",
              "3.3 V from the ESP32: both BMP180s, MPU6050, NTC divider, tach pull-up. All grounds joined.",
              "Fan PWM wire left open, so the fan runs at full speed; it is stopped by unplugging its lead, and lower speeds come from lowering the supply voltage.",
              "Lessons: the LCD first ran from 3.3 V and reset the board about 60 times, so it moved to 5 V. C1 (100 uF) is not fitted yet; without it the USB dropped when the fan was plugged in.",
              "Drawn in CircuitikZ because Tinkercad has no ESP32, HX711 or BMP180.",
          ])
picture(s, os.path.join(IMG, "diag_circuit.png"), 0.6, 1.5, 12.1, 5.4)

# ================================================================ 9 flowchart
s = slide("Firmware Flowchart", "Non-blocking loop: each task runs on its own timer, the CSV line goes out every 100 ms",
          points=[
              "setup(): serial at 115200 baud, two I2C buses, find all devices, load the calibration K from flash, attach the tach interrupt.",
              "loop() never waits: serial commands, HX711 read, then timed tasks (1 s rpm, 100 ms sensors + CSV, 0.5 s LCD, 2 s device check).",
              "Tare only after the tach has been silent for 3 s, so the zero is never taken with the fan spinning (an early bug).",
              "HX711 words are rejected if the data line is not released after the 25th clock pulse (loose-wire garbage).",
              "Safe stop: if the HX711 or LCD disappears, the 12 V supply is off, and any fan command is cancelled.",
          ])
picture(s, os.path.join(IMG, "diag_flowchart.png"), 0.6, 1.5, 5.6, 5.4)
bullets(s, 6.7, 1.9, 6.0, 4.8, [
    "setup(): two I²C buses, device search, K from flash, tach interrupt",
    "Every 1 s: rpm from tach edge timing, vibration RMS",
    "Every 100 ms: BMP180s, density, NTC, 19-column CSV line",
    "Tare only after 3 s with no tach pulse",
    "Invalid HX711 words rejected",
    "Safe stop if the HX711 or LCD drops out",
], size=17, after=10)

# ================================================================ 10 code
s = slide("Code Excerpts", "Fan speed from edge timing; air density and pressure-pair airspeed",
          points=[
              "Left: the tach interrupt counts falling edges with a 2 ms debounce. Every second rpm = 60 x f / 2, where f comes from the time between the first and last edge, which is finer than plain counting.",
              "Right: air density from BMP180 #1 with the ideal-gas law, rho = p / (R T).",
              "Pressure-pair airspeed v = sqrt(2 dp / (rho K)); the dp zero is learnt only while the fan is stopped.",
              "Full firmware: about 1,300 lines, C++ (Arduino framework), built with PlatformIO.",
          ])
code_l = ["void IRAM_ATTR onTachFalling() {",
          "  uint32_t now = micros();",
          "  if (now - tachLastEdgeUs < DEBOUNCE_US) return;",
          "  tachLastEdgeUs = now;",
          "  tachCount++;",
          "}",
          "",
          "// every 1 s",
          "tachHz = pulses * 1.0e6f / spanUs;",
          "rpm    = tachHz * 60.0f / TACH_PPR;   // PPR = 2"]
code_r = ["// every 100 ms",
          "rho  = pPa / (R_AIR * (tBmpC + 273.15f));",
          "",
          "dpPa = (pPa - pTestPa) - dpZero;",
          "if (dpPa < DP_MIN_PA) vDp = 0;",
          "else vDp = sqrtf(2.0f * dpPa / (rho * DP_K));",
          "",
          "// zero learnt only with the fan stopped",
          "if (fanStoppedForDpZero())",
          "  dpZero += DP_ZERO_ALPHA * (dpRaw - dpZero);"]
for x, title, code in ((0.6, "Fan tach interrupt and rpm", code_l), (6.85, "Air density and airspeed", code_r)):
    text(s, x, 1.7, 5.9, 0.4, title, size=16, bold=True, color=NAVY)
    b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(2.2), Inches(5.9), Inches(3.6))
    b.fill.solid()
    b.fill.fore_color.rgb = BAND
    b.line.color.rgb = LINE
    b.shadow.inherit = False
    text(s, x + 0.2, 2.4, 5.5, 4.1, code, size=13, font=MONO, after=2)

# ================================================================ 11 calibration + method
s = slide("Calibration and Measurement Method", "One-point calibration with a 1 g mass; drag taken as the step at each fan switch",
          points=[
              "Calibration in place: the 1 g cube hangs on a level thread over a pulley and pulls the sting downstream with 9.81 mN; then it rests on the sting, adding no drag-direction force.",
              "Difference %d counts, so K = -2.94 x 10^5 counts/N; one count is 3.4 micronewtons. Negative because a downstream push lowers the count." % round(cal["delta"]),
              "Problem: the zero creeps by up to 0.7 mN in a few minutes, a big part of a 4 mN drag.",
              "Step method: switch the fan on and off every 1-2 minutes; average 20 s before each switch and 20 s starting 15 s after it. Drift cancels because the two windows are under a minute apart.",
              "Right graph: 11 switches in one run (triangles); shaded = fan on.",
          ])
picture(s, os.path.join(IMG, "fig_calibration.png"), 0.6, 1.55, 4.4, 3.7)
text(s, 0.6, 5.4, 4.4, 1.4, ["K = −%d counts / 9.81 mN" % round(cal["delta"]),
                             "   = −2.94 × 10⁵ counts/N",
                             "1 count = 3.4 µN"], size=16, after=2)
picture(s, os.path.join(IMG, "fig_drag_timeseries.png"), 5.3, 1.55, 7.45, 4.3)
caption(s, 5.3, 5.95, 7.45, "Cube run, 17 Nov. Shaded: fan on. Triangles: the 11 switches. The fan-off level wanders by about 0.7 mN; each step compares data under a minute apart, so the drift cancels.")

# ================================================================ 12 airspeed
s = slide("Results: Airspeed at Full Fan", "All estimates are above the 5 m/s target; two reference bodies give %.1f ± %.1f m/s" % (v, ve),
          points=[
              "No anemometer, so we used the cube and the sphere as two known standards: textbook Cd 1.05 and 0.40, same frontal area 144 mm^2, same sting.",
              "Subtracting their drags cancels the sting: q = (F_cube - F_sphere) / ((1.05 - 0.40) A) = %.1f Pa, so v = sqrt(2q / rho) = %.2f m/s." % (R["q_two_body_Pa"], v),
              "Check: the same equations give the sting's share as %.2f mN; measured alone it was %.2f mN." % (R["rod_share_two_body_mN"], Fr),
              "Chart: design model 6.35, CFD 6.19, pressure pair 6.83 (16 Nov, before we found the box leak), our two drag methods 6.10 and 6.16.",
              "Lower speeds: v = %.5f x rpm from the fan law; the tach is steady to +/-1 rpm." % R["v_per_rpm"],
          ])
picture(s, os.path.join(IMG, "fig_airspeed_methods.png"), 0.6, 1.55, 8.1, 4.4)
text(s, 9.0, 1.75, 3.75, 0.4, "Two reference bodies", size=17, bold=True, color=NAVY)
text(s, 9.0, 2.25, 3.75, 3.9, [
    "Cube C_{D} = 1.05, sphere C_{D} = 0.40",
    "Same area A = 144 mm², same sting",
    "q = (F_{cube} − F_{sphere}) / (0.65 A)",
    "q = %.1f Pa  →  v = %.2f m/s" % (R["q_two_body_Pa"], v),
    "Sting share: %.2f mN solved, %.2f mN measured" % (R["rod_share_two_body_mN"], Fr),
], size=15, after=9)
text(s, 0.6, 6.15, 8.1, 0.6, "Other speeds: v = %.5f × rpm (fan law)" % R["v_per_rpm"], size=15)

# ================================================================ 13 drag
s = slide("Results: Drag Force", "Repeatable to 7.6 %%, and proportional to the square of fan speed within %.1f %%" % resid,
          points=[
              "Left: every dot is one fan switch. Cube + sting %.2f mN, standard deviation %.2f mN over %d steps (7.6 %%); standard error 2 %%." % (Fc, sc, nc),
              "Sphere + sting %.2f mN (2 clean steps), sting alone %.2f mN." % (Fs, Fr),
              "With the sting removed, sphere / cube = 0.39 against the textbook 0.38. Same area and same air, so this ratio does not depend on the calibration or the airspeed.",
              "Right: we lowered the supply voltage and got three steady fan speeds. Drag against N^2 is a straight line through zero within %.1f %%." % resid,
              "That shows two things: the force chain is linear, and airspeed is proportional to fan speed.",
          ])
picture(s, os.path.join(IMG, "fig_body_comparison.png"), 0.6, 1.55, 6.0, 4.5)
picture(s, os.path.join(IMG, "fig_drag_vs_rpm2.png"), 6.75, 1.55, 6.0, 4.5)
caption(s, 0.6, 6.15, 6.0, "Drag at full fan. Sphere / cube with the sting removed: 0.39 (textbook 0.38).")
caption(s, 6.75, 6.15, 6.0, "Cube drag against fan speed squared: three supply voltages plus full fan.")

# ================================================================ 14 Cd + stability
s = slide("Results: Drag Coefficient and Stability", "Cube C_{D} stays at %.2f–%.2f; fan speed holds to ±1 rpm over 15 minutes" % (min(cds), max(cds)),
          points=[
              "Cd = F / (0.5 rho v^2 A), Re = v d / nu with d = 12 mm.",
              "Cube: Cd %.2f, %.2f, %.2f over Re 3000-3430, inside the textbook 1.05 +/- 0.05. Sharp edges fix where the flow separates, so Cd does not change with speed." % tuple(sorted(cds)),
              "The hollow point at full fan is the calibration point (it set the airspeed), so it is not counted as evidence.",
              "Sphere: Cd %.2f at Re %d, inside the expected 0.38-0.43 for a smooth sphere." % (R["cd_sphere_direct"], round(R["Re_sphere_full"], -1)),
              "Right: 15 minutes with the fan on: %d +/- %d rpm, drift %.3f mN/min (under 1 %% per fan cycle), air %.2f +/- %.2f C." % (round(st_["rpm_mean"]), round(st_["rpm_sd"]), st_["drift_mN_per_min"], st_["T_mean"], st_["T_sd"]),
              "The NTC reads about 1.5 C high because it sits near the electronics, so density uses the BMP180.",
          ])
picture(s, os.path.join(IMG, "fig_cd_vs_re.png"), 0.6, 1.55, 5.7, 4.5)
picture(s, os.path.join(IMG, "fig_stability_15min.png"), 6.45, 1.55, 6.3, 4.5)
caption(s, 0.6, 6.15, 5.7, "Sphere: C_{D} = %.2f at Re %d (expected 0.38–0.43)." % (R["cd_sphere_direct"], round(R["Re_sphere_full"], -1)))
caption(s, 6.45, 6.15, 6.3, "%d ± %d rpm, drift %.3f mN/min, air %.2f ± %.2f °C." % (round(st_["rpm_mean"]), round(st_["rpm_sd"]), st_["drift_mN_per_min"], st_["T_mean"], st_["T_sd"]))

# ================================================================ 15 hardware
s = slide("Hardware as Built", "Red laser-cut acrylic body, clear test section, PLA force balance, electronics beside the tunnel",
          points=[
              "Photo 1 (largest): the clear test section with the cube on its sting; the glued balance box below it with the HX711 on its wall; the breadboards on the right; the aluminium-taped contraction on the left.",
              "Photo 2: close-up of the 12 mm cube on the 2 mm sting; the sting goes through an 8 mm hole in the floor to the load cell in the box.",
              "Photo 3: ESP32 on the breadboard and the 16x2 LCD, next to the fan end.",
              "Photo 4: HX711 on the outside of the box with the load-cell wires through the wall, and the taped level shifter.",
              "Seams are sealed with aluminium and masking tape; sealing mattered (lid ports open cut the measured pressure step).",
              "Then hand over to the live demo: fan on, LCD shows rpm and force; fan off, force returns to zero.",
          ])
photo_slot(s, "test_section_overview_tuned.jpg", 0.6, 1.55, 6.6, 4.95, "test section")
photo_slot(s, "test_section_cube.jpg", 7.35, 1.55, 2.8, 4.95, "cube on sting")
photo_slot(s, "esp32_lcd.jpg", 10.3, 1.55, 2.45, 2.4, "ESP32 and LCD")
photo_slot(s, "force_balance.jpg", 10.3, 4.1, 2.45, 2.4, "HX711")
caption(s, 0.6, 6.55, 12.1, "Left to right: test section and balance box; cube on the sting; ESP32 and LCD; HX711 and level shifter on the box wall.")

# ================================================================ 16 limitations
s = slide("Limitations and Next Steps", None, points=[
    "Force scale: one calibration mass, the 1 g cube, whose mass is a slicer estimate. If it is really 1.25 g, all forces are 25 %% larger and the airspeed %.1f m/s. Ratios are not affected." % R["v_if_cube_1p25g"],
    "Pressure pair: the step was only %.1f +/- %.1f Pa (about %.2f of the dynamic pressure). BMP180 #2 reads the balance box, which leaks through its cable hole." % (R["dp_steps_Pa"][0], R["dp_steps_Pa"][1], R["dp_over_q"]),
    "Blockage: the cube blocks 2.9 % of the section; no correction applied (a few per cent on Cd).",
    "Electrical: USB dropped three times when the fan lead was plugged in; fit the 100 uF capacitor.",
    "Next: weigh the cube on a 0.01 g scale and do a 3-5 point calibration; seal the box; wire the fan PWM so the ESP32 sets the speed.",
])
text(s, 0.6, 1.3, 5.9, 0.4, "Limitations", size=18, bold=True, color=NAVY)
bullets(s, 0.6, 1.85, 5.9, 4.9, [
    "Force scale from one 1 g mass (slicer estimate); a 1.25 g cube would mean +25 %% force and %.1f m/s" % R["v_if_cube_1p25g"],
    "Pressure pair reads a leaking box: step %.1f ± %.1f Pa, about %.2f q" % (R["dp_steps_Pa"][0], R["dp_steps_Pa"][1], R["dp_over_q"]),
    "No blockage correction (cube blocks 2.9 % of the section)",
    "USB dropped when the fan lead was plugged in (capacitor not fitted)",
], size=19, after=16)
text(s, 6.9, 1.3, 5.85, 0.4, "Next steps", size=18, bold=True, color=NAVY)
bullets(s, 6.9, 1.85, 5.85, 4.9, [
    "Weigh the cube; 3–5 point calibration",
    "Seal the balance-box cable hole so the pressure pair works",
    "Fit the 100 µF capacitor across 12 V",
    "Wire the fan PWM input so the ESP32 sets the speed",
    "Borrow a Pitot tube or anemometer for an independent speed check",
], size=19, after=16)

# ================================================================ 17 conclusion
s = slide("Conclusion and Applications", None, points=[
    "The thesis method worked at 70 mm scale: measured speed within 4 % of our prediction and above the 5 m/s target.",
    "The tunnel is a working instrument: 4 mN drag measured with 2 % standard error; drag follows N^2; cube Cd and the sphere/cube ratio match the textbooks.",
    "Airspeed without an anemometer from two reference bodies plus the fan law.",
    "Uses: fluid-mechanics labs (drag, Cd, Re, smoke flow), sensor labs (bridge + ADC, I2C, thermistor, tach), testing small printed shapes, calibrating small airflow sensors.",
    "Close: thank the panel and invite questions; move to the demo.",
])
text(s, 0.6, 1.3, 5.9, 0.4, "Conclusion", size=18, bold=True, color=NAVY)
bullets(s, 0.6, 1.85, 5.9, 4.9, [
    "Thesis method works at 70 mm scale: %.1f m/s, within 4 %% of our prediction" % v,
    "Drag of a 12 mm cube: %.2f ± %.2f mN" % (Fc, sc),
    "F ∝ N² within %.1f %%; cube C_{D} %.2f–%.2f; sphere / cube 0.39" % (resid, min(cds), max(cds)),
    "Airspeed from two reference bodies and the fan law",
], size=19, after=16)
text(s, 6.9, 1.3, 5.85, 0.4, "Applications", size=18, bold=True, color=NAVY)
bullets(s, 6.9, 1.85, 5.85, 4.9, [
    "Fluid-mechanics labs: drag, C_{D}, Reynolds number, smoke visualisation",
    "Sensor labs: strain-gauge bridge with ADC, I²C, thermistor, tachometer",
    "Testing small 3D-printed shapes (up to about 15 mm)",
    "Calibrating small airflow sensors at 4–6 m/s",
], size=19, after=16)

# ================================================================ 18 references + questions
s = slide("References", None, points=[
    "Leave this slide up during questions.",
])
text(s, 0.6, 1.3, 12.1, 4.2, [
    "[1]  D. Baydono and S. Sleiman, Portable wind tunnel design, degree project, KTH, Stockholm, 2024.",
    "[2]  J. B. Barlow, W. H. Rae and A. Pope, Low-Speed Wind Tunnel Testing, 3rd ed., Wiley, 1999.",
    "[3]  R. D. Mehta and P. Bradshaw, Design rules for small low speed wind tunnels, Aeronautical Journal 83, 1979.",
    "[4]  I. E. Idelchik, Handbook of Hydraulic Resistance, 3rd ed., Begell House, 1996.",
    "[5]  S. F. Hoerner, Fluid-Dynamic Drag, 1965.   [6]  F. M. White, Fluid Mechanics, 7th ed., McGraw-Hill, 2011.",
    "[7]  Data sheets: Arctic P12 Pro, Bosch BMP180, Avia HX711, Espressif ESP32, InvenSense MPU6050.",
], size=15, after=10)
text(s, 0.6, 5.6, 12.1, 0.8, "Thank you. Questions?", size=28, bold=True, color=NAVY)

assert len(prs.slides) == N_TOTAL, len(prs.slides)
out = os.path.join(HERE, "NEW_ENR206_Wind_Tunnel_Presentation.pptx")
prs.save(out)
json.dump(SPEAKER, open(os.path.join(HERE, "speaker_points.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print("saved", out, len(prs.slides), "slides")
