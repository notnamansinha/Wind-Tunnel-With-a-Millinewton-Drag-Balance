"""Off-the-board job pages for the NEW Electronics Manual, lab-supply build (15 Nov 2026, user: lab power supply, no switch).

    from elec_new_offboard import job_perf, job_12v, job_lm

Each function draws one page body on a canvas whose header band is already drawn (same layout as the builder's pages).
- No power switch SW1: W03 is a short red wire on the perfboard, F4 (12V_PROT) -> H2 (12V_SW); W04 is not used.
- No 12 V adapter: the lab supply's red / black leads go into the DC jack J1's 2 screw terminals (same screws as W01 / W08).
  The supply's OUTPUT button is the on / off.
"""
import make_electronics_manual as em
import elec_new_data  # noqa: F401  (swaps NEW_wire_list.csv into em in place)

from reportlab.lib.colors import Color, HexColor
from docstyle import para, box, wrap, PH, NAVY, GREEN, PALE_G, INK, GREY, WHITE, LINE, RED, ORANGE_D  # noqa: F401

X0, XR = em.X0, em.XR
WC = em.WC

PERF_WIRES = ["W01", "W03", "W05", "W06", "W07", "W08", "W09", "W26", "W27", "W28"]   # highlighted on the perfboard
JOB_WIRES = {"Solder the 12 V perfboard": ["W03"],
             "Wire the 12 V parts + fan test": ["W01", "W05", "W06", "W07", "W08", "W09", "W10", "W11", "W12", "W13"]}


# ------------------------------------------------------------------ small helpers (copies of the builder's)
def say(c, t, sub=None):
    c.setFillColor(INK)
    c.setFont("Bold", 12.5)
    c.drawString(X0, PH - 56, t)
    if sub:
        c.setFillColor(GREY)
        c.setFont("Body", 9.2)
        c.drawString(X0, PH - 69, sub)


def numbered(c, x, y, w, items, size=11.0, col=NAVY, gap=8):
    for i, t in enumerate(items):
        c.setFillColor(col)
        c.circle(x + 9, y + size * 0.35, 9, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 9.5)
        c.drawCentredString(x + 9, y + size * 0.35 - 3.3, str(i + 1))
        y = para(c, t, x + 26, y, w - 26, "Body", size, color=INK) - gap
    return y


def poly(c, pts):
    p = c.beginPath()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    return p


def stroke_wire(c, mk, col, lw):
    """mk(c) builds and returns a path; draws it as an insulated wire (dark edge + colour)."""
    k = WC[col]
    c.saveState()
    c.setLineCap(1)
    c.setLineJoin(1)
    c.setStrokeColor(Color(k.red * 0.55, k.green * 0.55, k.blue * 0.55) if col != "white" else HexColor("#7A7A7A"))
    c.setLineWidth(lw + 1.2)
    c.drawPath(mk(), stroke=1, fill=0)
    c.setStrokeColor(k)
    c.setLineWidth(lw)
    c.drawPath(mk(), stroke=1, fill=0)
    c.restoreState()


def lab_supply_icon(c, cx, cy):
    """bench power supply: grey box, display 12.0 V, OUTPUT button, red + / black - terminals."""
    em._rr(c, cx - 30, cy - 19, 60, 38, HexColor("#D9DCE1"), 3, INK, 0.7)
    em._rr(c, cx - 25, cy + 1, 32, 13, HexColor("#1E2430"), 1.5)
    c.setFillColor(HexColor("#7CF07C"))
    c.setFont("Mono", 8.2)
    c.drawCentredString(cx - 9, cy + 4.3, "12.0 V")
    em._rr(c, cx + 11, cy + 3, 13, 9, HexColor("#2F6FD0"), 1.5)
    c.setFillColor(WHITE)
    c.setFont("Bold", 4.2)
    c.drawCentredString(cx + 17.5, cy + 6.2, "OUT")
    for xx, col in ((cx - 10, "#D7263D"), (cx + 10, "#1E1E1E")):
        c.setFillColor(HexColor(col))
        c.setStrokeColor(INK)
        c.setLineWidth(0.5)
        c.circle(xx, cy - 9, 4.2, fill=1, stroke=1)
        c.setFillColor(HexColor("#C0C4CA"))
        c.circle(xx, cy - 9, 1.5, fill=1, stroke=0)
    c.setFillColor(INK)
    c.setFont("Black", 6.5)
    c.drawCentredString(cx - 18, cy - 11.5, "+")
    c.drawCentredString(cx + 18, cy - 11.5, "-")


# ------------------------------------------------------------------ the 3 pages
def job_perf(c):
    say(c, "Solder the 12 V perfboard. 12 V stays on this board, never on the breadboards.",
        "Coloured bands = solder bridges. Discs = where a wire is soldered (wire number inside).")
    wl = 470
    g = em.draw_pb(c, X0, PH - 84, wl, hl=set(PERF_WIRES))
    # W03: the link that replaces the switch, F4 -> H2 (draw_pb only draws the 2 end discs)
    a, b = g.H("F4"), g.H("H2")
    stroke_wire(c, lambda: poly(c, [a, b]), "red", 0.30 * g.p)
    for q in (a, b):
        em.disc(c, q[0], q[1], 0.47 * g.p, "red", "03")
    tx, ty = g.X(4.5), g.Y("K")                       # empty holes below the link
    c.setStrokeColor(RED)
    c.setLineWidth(0.9)
    c.line((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, tx, ty + 0.9 * g.p)
    em.label_box(c, tx, ty, "no switch:\nred wire F4 - H2", 7.2, WHITE, RED, border=RED)
    x = X0 + wl + 22
    y = numbered(c, x, PH - 100, XR - x, [
        "Count the holes: 24 columns x 18 rows needed.",
        "Solder the bridges first (the coloured bands).",
        "Then the fuse holder (fuse in), diode D1 (band at F6), capacitor C1 (+ at H16), fan header J2 (E19-E22).",
        "No switch: solder a short red wire from F4 to H2 (disc 03), where the switch wires would have gone. "
        "The lab supply's OUTPUT button is your on / off.",
        "A header pin on G24, H24 and R24: the fan jumpers plug on there later.",
        "Meter: 12 V band to GND band = no beep."], 10.4, gap=9)
    para(c, "Dashed holes = parts you do not fit now. Leave them empty.", x, y - 4, XR - x, "Body", 9, color=GREY)


def job_12v(c):
    say(c, "Wire the DC jack, the INA219 and the LM2596 to the perfboard. Then a fan-only test.",
        "Red silicone wire = +12 V, black = GND. Solder and heat-shrink every joint.")
    ic = dict(em.ICONS)
    ic["supply"] = lab_supply_icon
    yn = PH - 205
    nodes = {"supply": (X0 + 58, yn, "lab supply"), "jack": (X0 + 215, yn, "DC jack J1 (screws)"),
             "perfboard": (X0 + 385, yn, "12 V perfboard"), "ina219": (X0 + 570, yn + 72, "INA219 (VIN+ / VIN-)"),
             "lm2596": (X0 + 570, yn - 72, "LM2596 (IN+ / IN-)"), "fan": (X0 + 725, yn, "fan on J2")}
    links = [("jack", "perfboard", "red", "W01 + / W08 -"), ("perfboard", "ina219", "red", "W05 / W07"),
             ("perfboard", "lm2596", "red", "W06 / W09"), ("perfboard", "fan", "black", "fan plug")]
    # lab supply -> jack: 2 leads, red to +, black to -
    (sx, sy, _), (jx, jy, _) = nodes["supply"], nodes["jack"]
    for dy, col in ((7, "red"), (-7, "black")):
        stroke_wire(c, lambda dy=dy: poly(c, [(sx, sy + dy), (jx, jy + dy)]), col, 2.4)
    em.label_box(c, (sx + jx) / 2, sy + 46, "red lead to +, black lead to -", 7.4, WHITE, INK, border=LINE)
    for a, b, col, lab in links:
        (ax, ay, _), (bx, by, _) = nodes[a], nodes[b]
        stroke_wire(c, lambda ax=ax, ay=ay, bx=bx, by=by: poly(c, [(ax, ay), (bx, by)]), col, 3)
        mx, my = (ax + bx) / 2, (ay + by) / 2
        em.label_box(c, mx, my, lab, 7.6, WHITE, INK, border=LINE)
    for k, (x, y, t) in nodes.items():
        box(c, x - 54, y - 34, 108, 68, WHITE, NAVY)
        c.saveState()
        c.translate(x, y + 6)
        c.scale(1.1, 1.1)
        ic[k](c, 0, 0)
        c.restoreState()
        c.setFillColor(INK)
        c.setFont("Bold", 8)
        c.drawCentredString(x, y - 28, t)
    # setting box under the supply
    c.setLineWidth(1)
    box(c, X0, yn - 112, 300, 52, HexColor("#FFF4E5"), ORANGE_D)
    c.setFillColor(ORANGE_D)
    c.setFont("Black", 10.5)
    c.drawString(X0 + 10, yn - 77, "SET THE LAB SUPPLY FIRST")
    c.setFillColor(INK)
    c.setFont("Bold", 9.6)
    c.drawString(X0 + 10, yn - 93, "12.0 V, current limit 1.0 A, output OFF while wiring.")
    c.setFont("Body", 8.6)
    c.setFillColor(GREY)
    c.drawString(X0 + 10, yn - 105, "The leads share the J1 screws with W01 (+) and W08 (-).")
    # fan-only test
    box(c, X0, 40, XR - X0, 120, PALE_G, GREEN)
    c.setFillColor(GREEN)
    c.setFont("Black", 12)
    c.drawString(X0 + 12, 142, "FAN-ONLY TEST")
    numbered(c, X0 + 12, 120, XR - X0 - 24, [
        "Fan plug on J2: the small arrow on the plug = pin 1 = GND, on E19. Supply output ON.",
        "The fan runs at FULL speed (nothing controls it yet) and blows out of the back. Meter: J2 pin 3 to GND = 3.3 V or less.",
        "Output OFF. Unplug the fan again until the last breadboard step."], 9.8, col=GREEN, gap=5)


def lm2596_meter(c):
    """LM2596 drawn like the breadboard pages (m_lm2596): pads along the top edge, OUT+ / OUT- on the LEFT,
    IN+ / IN- on the RIGHT; meter probes on OUT+ / OUT-, the 12 V wires on IN+ / IN-. Local units, drawn at scale 2."""
    x0, x1, yb, yt = 68.0, 140.0, 4.0, 44.0
    yp = yt - 6.0
    pads = {"OUT+": 76.0, "OUT-": 88.0, "IN+": 120.0, "IN-": 132.0}
    em._rr(c, x0, yb, x1 - x0, yt - yb, em.PCB_B, 2.5, INK, 0.6)
    c.setFillColor(HexColor("#222222"))                      # inductor
    c.circle(90, 16, 9, fill=1, stroke=0)
    em._rr(c, 104, 7, 9, 15, HexColor("#3E7CC9"), 1, INK, 0.5)   # trimmer + brass screw
    c.setFillColor(em.GOLD)
    c.circle(108.5, 18, 2.0, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.setFont("Bold", 3.4)
    c.drawCentredString(126, 9, "LM2596")
    for lab, x in pads.items():
        c.setFillColor(em.GOLD)
        c.setStrokeColor(HexColor("#8A6A12"))
        c.setLineWidth(0.4)
        c.circle(x, yp, 2.6, fill=1, stroke=1)
        c.setFillColor(WHITE)
        c.setFont("Bold", 4.0)
        c.drawCentredString(x, yp - 8.5, lab)
    # meter above the OUT pads, red probe on OUT+, black on OUT-
    mx, my = 82.0, 92.0
    em.ICONS["meter"](c, mx, my)
    em.label_box(c, mx, my + 31, "5.00 V", 4.6, WHITE, INK, border=INK, font="Black")
    c.setStrokeColor(INK)
    c.setLineWidth(0.4)
    c.line(mx, my + 26, mx, my + 20)
    em.wcurve(c, (mx - 18, my - 26), (pads["OUT+"], yp + 2.6), (mx - 18, my - 40), (pads["OUT+"], yp + 16), "red", 0.9)
    em.wcurve(c, (mx + 18, my - 26), (pads["OUT-"], yp + 2.6), (mx + 18, my - 40), (pads["OUT-"], yp + 16), "black", 0.9)
    # 12 V in on IN+ / IN- (from the perfboard, W06 / W09)
    em.wcurve(c, (pads["IN+"], yp), (186, 78), (pads["IN+"], yp + 30), (158, 78), "red", 1.1)
    em.wcurve(c, (pads["IN-"], yp), (186, 64), (pads["IN-"], yp + 18), (164, 64), "black", 1.1)
    c.setFillColor(INK)
    c.setFont("Bold", 4.2)
    c.drawString(190, 72.5, "12 V in")
    c.setFillColor(GREY)
    c.setFont("Body", 3.8)
    c.drawString(190, 67, "from the perfboard")
    c.drawString(190, 62, "(W06 / W09)")
    # trimmer arrow
    em.arrow(c, 108.5, -5, 108.5, 13, RED, 0.9, 3.2)
    c.setFillColor(RED)
    c.setFont("Bold", 4.2)
    c.drawCentredString(108.5, -11, "turn the trimmer screw")


def job_lm(c):
    say(c, "Set the LM2596 to 5.00 V BEFORE it touches the breadboard.", "Too high a voltage here would damage the LCD and the HX711.")
    c.saveState()
    c.translate(X0 - 50, PH - 400)
    c.scale(2.0, 2.0)
    lm2596_meter(c)
    c.restoreState()
    numbered(c, X0 + 470, PH - 110, XR - X0 - 470, [
        "Lab supply 12.0 V, 1.0 A limit, output ON. Nothing connected to the LM2596 output.",
        "Meter (DC V) on OUT+ and OUT-.",
        "Turn the small brass screw on the blue box until the meter reads 5.00 V.",
        "Supply output OFF."], 11.5, gap=12)
