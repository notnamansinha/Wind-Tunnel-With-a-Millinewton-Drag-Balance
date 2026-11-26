"""Assembly-level sheets from Fusion renders (R2 / R3 / R3.1). NOT used by the R3.2 drawings: simple_asm.py now draws
every assembly sheet from tunnel_spec.json (spec_hlr.py). Kept for reference; importing it no longer needs the Fusion files."""
import csv
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

from sheetlib import Sheet, fmt, INK, GREY, HOLDC

ROOT = Path(__file__).resolve().parents[1]
SPEC = json.loads((ROOT / "design" / "tunnel_spec.json").read_text(encoding="utf-8"))
ASM = ROOT / "build" / "assembly"
try:            # Fusion render maps: only on the Fusion PC. R3.2 drawings do not use this module (simple_asm.py draws from the spec).
    MAPS = json.loads((ASM / "maps.json").read_text())
    MAPS.update({k: v["map"] for k, v in json.loads((ASM / "maps_details.json").read_text()).items() if isinstance(v, dict) and "map" in v})
    DET = json.loads((ASM / "maps_details.json").read_text())
except FileNotFoundError:
    MAPS, DET = {}, {}


class Render:
    """A Fusion render placed on paper at a given scale (paper mm per model mm)."""

    def __init__(self, name, scale=None, fit=None, pad=8):
        im = Image.open(ASM / ("%s.png" % name)).convert("RGBA")
        x0, y0, x1, y1 = im.getchannel("A").getbbox()
        x0, y0, x1, y1 = max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, im.width), min(y1 + pad, im.height)
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        self.img = np.asarray(bg.convert("RGB").crop((x0, y0, x1, y1)))
        self.c0 = (x0, y0)
        self.h_px, self.w_px = self.img.shape[:2]
        m = MAPS[name]
        self.o = m["origin_px"]
        self.ppm = m["px_per_mm"]
        unit = max(math.hypot(*a) for a in self.ppm)
        if scale is not None:
            self.k = scale / unit
        else:  # fit into (w, h)
            self.k = min(fit[0] / self.w_px, fit[1] / self.h_px)
        self.w, self.h = self.w_px * self.k, self.h_px * self.k
        self.scale = self.k * unit

    def at(self, x, y):
        self.x, self.y = x, y
        return self

    def place(self, sh, x, y):
        self.x, self.y = x, y
        sh.image(self.img, x, y, w=self.w, h=self.h)
        return self

    def P(self, p):
        u = self.o[0] + sum(p[i] * self.ppm[i][0] for i in range(3)) - self.c0[0]
        v = self.o[1] + sum(p[i] * self.ppm[i][1] for i in range(3)) - self.c0[1]
        return (self.x + u * self.k, self.y + (self.h_px - v) * self.k)

    def from_px(self, q):
        return (self.x + (q[0] - self.c0[0]) * self.k, self.y + (self.h_px - (q[1] - self.c0[1])) * self.k)


def scale_label(s):
    return "%g:1" % s if s >= 1 else "1:%g" % round(1 / s, 2)


def base_sheet(title, dwg, sheet, scale="as shown", status="FOR REVIEW", material="see BOM", qty="1 assembly"):
    sh = Sheet()
    sh.frame()
    sh.title_block({"title": title, "id": dwg, "material": material, "qty": qty, "status": status, "scale": scale, "sheet": sheet})
    return sh


# ------------------------------------------------------------------ cover
def cover(pdf, index, holds, sheet):
    sh = base_sheet("Cover, index and status", "ENR206-000", sheet)
    sh.text(20, 268, "ENR206 Desktop Suction Wind Tunnel", h=7.5, weight="bold")
    sh.text(20, 259, "Mechanical drawing package - R2, clear acrylic rebuild of the R1 review model", h=3.6)
    sh.text(20, 250, "Ahmedabad University - ENR206 Sensors, Instruments and Experimentation - 30 October 2026", h=3.2, color="#555555")
    lines = [
        "Inlet -> straw honeycomb -> settling chamber (160 sq) -> 4:1 contraction ->",
        "80 x 80 x 220 clear test section -> 2.9 deg diffuser -> 120 mm PWM fan (suction).",
        "Axes: +X downstream, inlet face X = 0, centreline Y = 0 / Z = 120, base underside Z = 0.",
        "Third-angle projection. Units mm. One source: design/tunnel_spec.py -> Fusion model",
        "ENR206_Wind_Tunnel_R2 -> these sheets, the DXFs and the print files.",
    ]
    y = 240
    for l in lines:
        sh.text(20, y, l, h=2.6)
        y -= 4.6
    sh.text(20, 214, "STATUS LEGEND", h=3, weight="bold")
    leg = [("FOR FIT CHECK", "Design complete; cut / print only after the kerf coupon and stock thickness are checked.", INK),
           ("HOLD", "Depends on an owned part not yet measured (load cell, LCD, HX711, ESP32 board). Not released.", HOLDC),
           ("REFERENCE", "Purchased / owned item shown as an envelope. Do not fabricate.", "#555555")]
    y = 207
    for k, v, c in leg:
        sh.text(20, y, k, h=2.6, weight="bold", color=c)
        sh.text(52, y, v, h=2.5)
        y -= 5
    sh.text(20, 186, "OPEN HOLDS (must be closed before release)", h=3, weight="bold", color=HOLDC)
    y = 179
    for hline in holds:
        sh.text(22, y, "- " + hline, h=2.4)
        y -= 4.6
    # index
    sh.text(262, 270, "SHEET INDEX", h=3.2, weight="bold")
    y = 264
    for no, title in index:
        sh.text(262, y, "%3s" % no, h=2.2)
        sh.text(272, y, title[:58], h=2.2)
        y -= 4.15
        if y < 56:
            break
    sh.save(pdf)


# ------------------------------------------------------------------ general arrangement
STATIONS = [(0, "inlet"), (100, ""), (300, ""), (520, ""), (820, ""), (860, ""), (889, "exit")]
SEGMENTS = [(0, 100, "settling 100"), (100, 300, "contraction 200"), (300, 520, "test section 220"), (520, 820, "diffuser 300"), (820, 889, "fan stack")]


def ga_front_top(pdf, sheet):
    s = 0.25
    sh = base_sheet("General arrangement - front and top views", "ENR206-GA1", sheet, scale="1:4")
    fr = Render("asm_front", scale=s)
    fr.place(sh, 60, 168)
    tp = Render("asm_top", scale=s).at(60, 62)
    dx = fr.P((0, 0, 0))[0] - tp.P((0, 0, 0))[0]   # align the top view under the front view
    tp.place(sh, 60 + dx, 62)
    # --- front dims
    sh.dim(fr.P((-20, 0, -6)), fr.P((930, 0, -6)), -10, value=950, kind="h")
    sh.dim(fr.P((-20, 0, -6)), fr.P((-20, 0, 218)), 14, value=224, kind="v")
    sh.dim(fr.P((-20, 0, 0)), fr.P((-20, 0, 120)), 7, value=120, kind="v")
    sh.text(fr.P((935, 0, 120))[0] + 1, fr.P((935, 0, 120))[1] - 0.8, "C/L Z120", h=2.2, color="#c06000")
    sh.line(fr.P((-25, 0, 120)), fr.P((935, 0, 120)), lw=0.13, color="#c06000", ls="-.")
    ytop = fr.P((0, 0, 218))[1] + 10
    for x, lab in STATIONS:
        p = fr.P((x, 0, 218))
        sh.line((p[0], p[1] + 1), (p[0], ytop), lw=0.13, color=GREY)
        sh.text(p[0] + 0.5, ytop + 0.8, "X %s" % fmt(x), h=2.0, rot=90)
    for a, b, lab in SEGMENTS:
        pa, pb = fr.P((a, 0, 218)), fr.P((b, 0, 218))
        sh.text((pa[0] + pb[0]) / 2, ytop - 4, lab, h=2.1, ha="center", color="#333333")
    # saddle stations below the base
    for xs, nm in [(50, "S1"), (325, "S2"), (495, "S3"), (670, "S4"), (874.5, "S5")]:
        p = fr.P((xs, 0, -6))
        sh.line((p[0], p[1] - 1), (p[0], p[1] - 4), lw=0.13, color=GREY)
        sh.text(p[0], p[1] - 7.5, "%s X%s" % (nm, fmt(xs)), h=2.0, ha="center")
    # key sensor call-outs: upper row above the station labels, lower row in the gap below the base
    row_up = ytop + 17
    row_dn = fr.P((0, 0, -6))[1] - 22
    for p3, label, xl, row in [((40, 90, 137), "R14 BMP280 (outside wall)", -20, row_up), ((330, -20, 140), "R17 ambient NTC X330", 200, row_up),
                               ((420, 0, 120), "P04 model A  X420 Z120", 470, row_up), ((874.5, 0, 160), "R01 fan 120 mm PWM", 760, row_up),
                               ((420, 0, 45), "R03 load cell (HOLD) X420", 360, row_dn), ((881, 0, 36), "R15 MPU6050 on S5", 760, row_dn)]:
        a3 = fr.P(p3)
        q = (fr.P((xl, 0, 0))[0], row)
        sh.leader(a3, q, label, h=2.1, ha="left")
    sh.text(fr.x, row_up + 8, "FRONT VIEW (from -Y)   flow ->", h=2.8, weight="bold")
    # --- top dims
    sh.dim(tp.P((-20, -130, 0)), tp.P((-20, 130, 0)), 10, value=260, kind="v")
    sh.dim(tp.P((517, -43, 160)), tp.P((517, 43, 160)), 6, value=86, kind="v", h=2.2)
    sh.dim(tp.P((355, 117, 12)), tp.P((520, 117, 12)), 4, value=165, kind="h", h=2.2)
    for xj in (230, 590):
        p = tp.P((xj, -130, 0))
        sh.line((p[0], p[1] - 1), (p[0], p[1] - 5), lw=0.13, color=GREY)
        sh.text(p[0], p[1] - 8, "base joint X%s" % xj, h=2.0, ha="center")
    sh.text(tp.x, tp.y - 14, "TOP VIEW (from +Z)   breadboard / ESP32 on +Y side, control panel at Y = 125-128", h=2.8, weight="bold")
    sh.text(15, 18, "Renders are true orthographic Fusion views placed at 1:4. Acrylic shown transparent so the balance, probes and wiring stay visible.", h=2.2, color="#555555")
    sh.save(pdf)


def ga_right_iso(pdf, sheet):
    sh = base_sheet("General arrangement - end view and isometric", "ENR206-GA2", sheet, scale="1:2 / iso")
    rt = Render("asm_right", scale=0.5)
    rt.place(sh, 30, 80)
    sh.dim(rt.P((930, 130, -6)), rt.P((930, -130, -6)), -10, value=260, kind="h")
    sh.dim(rt.P((930, 130, -6)), rt.P((930, 130, 218)), -12, value=224, kind="v")
    sh.dim(rt.P((930, -60, 60)), rt.P((930, 60, 60)), -6, value=120, kind="h", h=2.2)
    sh.dim(rt.P((0, -98, 22)), rt.P((0, -98, 218)), 9, value=196, kind="v", h=2.2)
    sh.line(rt.P((930, -140, 120)), rt.P((930, 140, 120)), lw=0.13, color="#c06000", ls="-.")
    sh.text(rt.x, rt.y - 18, "RIGHT VIEW (from +X, fan exhaust)  1:2", h=2.8, weight="bold")
    iso = Render("asm_iso", fit=(230, 150))
    iso.place(sh, 175, 120)
    sh.text(175, 116, "ISOMETRIC (Fusion render, not to scale)", h=2.6, weight="bold")
    iso2 = Render("asm_iso_rear", fit=(150, 90))
    iso2.place(sh, 30, 290 - 105)
    sh.save(pdf)


# ------------------------------------------------------------------ exploded view
def exploded(pdf, sheet):
    sh = base_sheet("Exploded assembly with item balloons", "ENR206-R31-EX", sheet, scale="not to scale", status="R3.1 - follows the KTH thesis method",
                    material="see parts list", qty="1 tunnel")
    r = Render("asm_exploded", fit=(300, 225))
    r.place(sh, 15, 58)
    cents = DET["asm_exploded"]["centres_px"]
    want = [k for k in sorted(cents) if (k[0] in "MP" or k in ("R01", "R02", "R03", "R19", "R20", "R22")) and k in SPEC["parts"]]
    pts = {k: r.from_px(cents[k]) for k in want}
    # place balloons on a ring around the image centre, ordered by angle
    cx, cy = r.x + r.w / 2, r.y + r.h / 2
    order = sorted(want, key=lambda k: math.atan2(pts[k][1] - cy, pts[k][0] - cx))
    n = len(order)
    for i, k in enumerate(order):
        ang = math.atan2(pts[k][1] - cy, pts[k][0] - cx)
        ang = -math.pi + (i + 0.5) * 2 * math.pi / n
        bx = cx + math.cos(ang) * (r.w / 2 + 6)
        by = cy + math.sin(ang) * (r.h / 2 + 4)
        bx = min(max(bx, 18), 316)
        by = min(max(by, 60), 284)
        sh.balloon(pts[k], (bx, by), k, r=3.6)
    rows = [[k, SPEC["parts"][k]["name"][:40], SPEC["qty"].get(k, "")] for k in sorted(want)]
    sh.table(325, 282, ["ITEM", "NAME", "QTY"], rows, [12, 62, 9], h=1.8, row_h=3.55, max_rows=60)
    sh.text(15, 54, "Sub-assemblies separated along the flow axis; lid, probes and collars lifted; balance and base dropped. Joints: dry flanges, M3 x 12 bolts, outside seams taped (no gasket).", h=2.2)
    sh.save(pdf)


# ------------------------------------------------------------------ sensors
SENSORS = [("R03", "Load cell (owned, HOLD)", (420, 0, 45.5), "P03 bracket on base, below floor", "drag force via Ø2 sting"),
           ("P04", "Model A cube 12 mm", (420, 0, 120), "on sting, test-section centre", "frontal area 144 mm2"),
           ("R17", "Ambient NTC bead", (330, -20, 135), "lid port + P06 collar", "air temperature (after calibration)"),
           ("R18", "Heated NTC probe (HOLD)", (345, 20, 135), "lid port + P06 collar", "relative velocity index"),
           ("R14", "BMP280", (40, 89.5, 137.5), "P10 holder, outside settling wall", "ambient p, T -> air density"),
           ("R15", "MPU6050 (optional)", (881.5, 0, 36), "P09 plate on fan saddle S5", "fan vibration"),
           ("R13", "INA219", (652.8, 101.2, 5), "base, power area", "fan V / I / P"),
           ("R01", "Fan tach (in fan)", (874.5, 0, 120), "fan stack", "rpm (PPR to verify)"),
           ("R04", "HX711 (owned, HOLD)", (457, 30.5, 5), "base under floor, 25 mm from cell", "bridge digitiser"),
           ("R05", "ESP32 DevKit (HOLD)", (390.8, 89.2, 19), "breadboard, +Y side", "controller, USB to laptop"),
           ("R07", "LCD 16x2 I2C (HOLD)", (395, 112.5, 73), "behind control panel", "rpm / duty / status"),
           ("R08", "Speed knob 10k", (470, 140, 50), "control panel", "fan duty demand"),
           ("R09", "Power switch", (545, 129, 50), "control panel", "hardware OFF (12 V)"),
           ("R12", "LM2596 buck", (721.5, 100.5, 10), "base, power area", "12 V -> 5.00 V"),
           ("R10", "DC jack 5.5x2.1", (910, 111.5, 9.5), "base end", "12 V 2 A input"),
           ("P12", "Anemometer port (lid)", (420, 0, 162), "Ø12 lid port + P12 plug", "reference-velocity station (model removed)")]


def sensors(pdf, sheet):
    sh = base_sheet("Sensor and electronics placement", "ENR206-SN1", sheet, scale="not to scale")
    r = Render("asm_iso", fit=(270, 165))
    r.place(sh, 15, 118)
    for i, (pid, name, p, mount, meas) in enumerate(SENSORS):
        a = r.P(p)
        side = 1 if i % 2 else -1
        q = (a[0] + side * (14 + (i % 3) * 7), a[1] + 16 + (i % 4) * 5)
        sh.balloon(a, q, pid, r=3.6, color=HOLDC if "HOLD" in name else INK)
    rows = [[pid, name, "%s, %s, %s" % tuple(fmt(v) for v in p), mount, meas] for pid, name, p, mount, meas in SENSORS]
    colors = {i: HOLDC for i, row in enumerate(rows) if "HOLD" in row[1]}
    sh.table(15, 112, ["ID", "ITEM", "X, Y, Z (mm)", "MOUNT", "MEASURES / ROLE"], rows, [11, 46, 30, 62, 58], h=2.0, row_h=3.9, color_rows=colors)
    sh.text(290, 270, "PLACEMENT RULES", h=2.8, weight="bold")
    rules = ["Load cell and HX711 outside the flow, below the floor;", "sting passes the Ø8 floor hole with 3 mm radial clearance.",
             "NTC beads 20 mm below the lid, upstream of the model,", "15 mm apart in X and 40 mm in Y (heater kept away).",
             "BMP280 in still ambient air on the outside wall;", "it never sees the jet or the heater.",
             "MPU6050 bolted to the stationary fan saddle, axes", "marked: X = flow, Z = up.",
             "Power parts (jack, fuse, INA219, buck) on the fan", "end; signal parts beside the test section.",
             "All controls on the +Y control panel; USB cable", "leaves the ESP32 on the +Y side."]
    y = 264
    for l in rules:
        sh.text(290, y, l, h=2.2)
        y -= 4.2
    sh.save(pdf)


# ------------------------------------------------------------------ details
def details(pdf, sheet):
    sh = base_sheet("Details - force balance, lid and probes, inlet, fan stack", "ENR206-DT1", sheet, scale="as shown")
    # D1 balance front at 1:1
    b = Render("det_balance_front", scale=0.5)
    b.place(sh, 22, 120)
    sh.text(b.x, b.y - 14, "DETAIL A - FORCE BALANCE (front, 1:2)", h=2.6, weight="bold")
    sh.dim(b.P((419, 0, 70)), b.P((419, 0, 119)), -16, value=49, kind="v", h=2.2)
    sh.leader(b.P((420, 0, 78.5)), (b.P((420, 0, 78.5))[0] + 22, b.P((420, 0, 78.5))[1] + 6), "Ø8 floor hole / Ø2 sting: 3 mm radial gap", h=2.1)
    sh.dim(b.P((423, 0, 22)), b.P((423, 0, 69)), 10, value=47, kind="v", h=2.2, color=HOLDC)
    sh.leader(b.P((420, 0, 72)), (b.P((420, 0, 72))[0] + 26, b.P((420, 0, 72))[1] - 8), "P08 clamp - 2 mm below floor (HOLD)", h=2.1, color=HOLDC)
    sh.leader(b.P((420, 0, 126)), (b.P((420, 0, 126))[0] + 18, b.P((420, 0, 126))[1] + 8), "P04 cube 12, socket Ø2.2 x 5", h=2.1)
    sh.leader(b.P((411, 0, 18)), (b.P((411, 0, 18))[0] + 34, b.P((411, 0, 18))[1] - 4), "P03 fixed bracket (HOLD)", h=2.1, color=HOLDC)
    # D2 lid iso
    l = Render("det_lid_iso", fit=(118, 80))
    l.place(sh, 160, 196)
    sh.text(l.x, l.y - 5, "DETAIL B - TEST SECTION, REMOVABLE LID, PROBE PORTS", h=2.6, weight="bold")
    for p3, txt in [((313, 50, 163), "M3 x 8 into heat-set insert (P07)"), ((330, -20, 168), "R17 ambient port Ø6 + P06"),
                    ((345, 20, 168), "R18 heated port Ø6 + P06 (HOLD)"), ((420, 0, 165), "anemometer port Ø12 + P12 plug"),
                    ((420, 0, 78.5), "sting hole Ø8")]:
        a = l.P(p3)
        sh.leader(a, (a[0] + 26, a[1] + 10), txt, h=2.0)
    # D3 inlet
    n = Render("det_inlet_iso", fit=(95, 74))
    n.place(sh, 305, 205)
    sh.text(n.x, n.y - 25, "DETAIL C - INLET: RETAINER, SCREEN, CASSETTE", h=2.6, weight="bold")
    for k, (p3, txt) in enumerate([((-3, -98, 200), "M06 retainer + R20 inlet mesh"), ((22, 0, 199), "P01 cassette + 625 straw cells"),
                                   ((46, 0, 198), "M09 stop bars X44.5"), ((100, 98, 120), "R20 turbulence screen in joint")]):
        a = n.P(p3)
        sh.leader(a, (n.x + 2 + (k % 2) * 46, n.y - 6 - (k // 2) * 8), txt[:30], h=1.9, ha="left")
    # D4 fan stack front 1:2
    f = Render("det_fan_front", scale=0.5)
    f.place(sh, 158, 70)
    sh.text(f.x, f.y - 22, "DETAIL D - FAN STACK (front, 1:2)", h=2.6, weight="bold")
    sh.dim(f.P((820, 0, 47)), f.P((860, 0, 47)), -14, value=40, kind="h", h=2.2)
    sh.dim(f.P((862, 0, 60)), f.P((887, 0, 60)), -6, value=25, kind="h", h=2.2)
    sh.leader(f.P((873, 0, 175)), (f.P((873, 0, 175))[0] + 18, f.P((873, 0, 175))[1] + 6), "4 x M4 x 40 + nyloc, rubber washers", h=2.0)
    sh.leader(f.P((861, 0, 150)), (f.P((861, 0, 150))[0] + 30, f.P((861, 0, 150))[1] - 30), "R02 grilles both sides", h=2.0)
    sh.leader(f.P((818, 0, 175)), (f.P((818, 0, 175))[0] + 40, f.P((818, 0, 175))[1] + 14), "M18 + P02: 8 x M3 x 12", h=2.0, ha="left")
    sh.save(pdf)


# ------------------------------------------------------------------ BOM
def bom_rows():
    rows = []
    for pid, part in sorted(SPEC["parts"].items()):
        if pid.startswith("B_"):
            continue
        q = SPEC["qty"].get(pid, 0)
        if part["kind"] == "sheet":
            xs = [p[0] for p in part["outline"]]
            ys = [p[1] for p in part["outline"]]
            size = "%s x %s x %s" % (fmt(max(xs) - min(xs)), fmt(max(ys) - min(ys)), fmt(part["thickness"]))
        else:
            size = ""
        rows.append([pid, part["name"][:52], q, part["material"][:30], size, part.get("process", "")[:22], part["status"]])
    return rows


EXTRA = [  # purchased items not modelled as separate bodies
    ["F01", "M3 x 12 screw + washer + nut, all flange joints (X0 8, X100 8, X300 4, X520 4, X820 8)", 32, "steel", "", "purchase", "OK"],
    ["F03", "M3 x 10 screw + nut (base splices)", 8, "steel", "", "purchase", "OK"],
    ["F04", "M3 x 8 screw (lid) + M3 heat-set insert (Ø4.2 hole in P07)", 4, "steel / brass", "", "purchase", "OK"],
    ["F05", "M4 x 40 screw + nyloc nut + 2 rubber washers (fan)", 4, "steel", "", "purchase", "OK"],
    ["F06", "M3 washers", 80, "steel", "", "purchase", "OK"],
    ["C01", "EVA foam tape 1 mm x 10 mm (gaskets 2.7 m, saddle linings 0.9 m, lid 0.5 m)", "5 m", "EVA", "", "purchase", "OK"],
    ["C02", "Solvent acrylic cement (+ needle applicator)", 1, "", "", "purchase", "OK"],
    ["C03", "Paper straws 6 x 197 mm, pack of 100 (cut 4 cells each)", 2, "paper", "", "purchase", "OK"],
    ["C04", "Fine mesh (insect screen) 170 x 170", 2, "nylon/steel", "", "purchase", "OK"],
    ["C05", "Clear cast acrylic 3 mm, A3 420 x 297 (12 nest sheets, see FAB1)", 12, "acrylic", "", "purchase", "OK"],
]


def bom(pdf, sheet_no, total_label):
    rows = bom_rows() + EXTRA
    per = 58
    pages = [rows[i:i + per] for i in range(0, len(rows), per)]
    for i, chunk in enumerate(pages):
        sh = base_sheet("Bill of materials (%d/%d)" % (i + 1, len(pages)), "ENR206-BOM", total_label[i])
        colors = {r: HOLDC for r, row in enumerate(chunk) if row[6] == "HOLD"}
        sh.table(15, 284, ["ID", "NAME", "QTY", "MATERIAL", "SIZE (L x W x T)", "PROCESS", "STATUS"], chunk,
                 [13, 108, 12, 66, 40, 50, 30], h=2.05, row_h=3.85, color_rows=colors)
        sh.text(15, 54, "M = laser-cut acrylic / stock part, P = FDM print, R = purchased or owned reference, F = fastener, C = consumable. "
                        "Electrical components: see schematic + wiring guide.", h=2.2)
        sh.save(pdf)
    return len(pages)


# ------------------------------------------------------------------ fabrication overview
def fabrication(pdf, sheet):
    import ezdxf
    sh = base_sheet("Fabrication overview - laser nests and print list", "ENR206-FAB1", sheet)
    nest_dir = ROOT / "Laser_Released_by_Material" / "Acrylic_3mm_clear" / "nested"
    files = sorted(nest_dir.glob("*.dxf"))
    tw, th = 40, 28.3
    for i, fn in enumerate(files):
        col, row = i % 6, i // 6
        x0, y0 = 15 + col * (tw + 5), 248 - row * (th + 9)
        k = tw / 420.0
        doc = ezdxf.readfile(fn)
        segs = []
        for e in doc.modelspace():
            if e.dxf.layer not in ("CUT", "SHEET_EDGE_DO_NOT_CUT"):
                continue
            if e.dxftype() == "LWPOLYLINE":
                pts = [p[:2] for p in e.get_points()] + [e.get_points()[0][:2]]
                segs += [[(x0 + a[0] * k, y0 + a[1] * k), (x0 + b[0] * k, y0 + b[1] * k)] for a, b in zip(pts, pts[1:])]
            elif e.dxftype() == "CIRCLE":
                c, r = e.dxf.center, e.dxf.radius
                t = np.linspace(0, 2 * np.pi, 16)
                pts = [(x0 + (c[0] + r * math.cos(a)) * k, y0 + (c[1] + r * math.sin(a)) * k) for a in t]
                segs += [[a, b] for a, b in zip(pts, pts[1:])]
        sh.lines(segs, lw=0.12)
        sh.text(x0, y0 - 3.2, fn.stem.replace("NEST_A3_", ""), h=1.8)
    # manifest summary
    man = [m for m in csv.DictReader(open(ROOT / "Laser_Released_by_Material" / "Acrylic_3mm_clear" / "CUTTING_MANIFEST.csv", encoding="utf-8"))
           if m["status"] != "HOLD"]
    import trimesh
    pvol = sum(trimesh.load(ROOT / "build" / "mesh" / ("%s.stl" % pid)).volume * SPEC["qty"][pid]
               for pid in SPEC["parts"] if pid.startswith("P") and SPEC["parts"][pid]["status"] != "HOLD") / 1000.0
    tot_area = sum(float(m["net_area_mm2"]) * int(m["qty"]) for m in man)
    tot_cut = sum(float(m["cut_length_mm"]) * int(m["qty"]) for m in man)
    sh.text(290, 282, "LASER (3 mm clear acrylic)", h=2.8, weight="bold")
    for j, l in enumerate(["%d part types, %d pieces on %d A3 nests" % (len(man), sum(int(m["qty"]) for m in man), len(files)),
                           "Net acrylic area %.2f m2; cut length %.1f m" % (tot_area / 1e6, tot_cut / 1000),
                           "Cut 00_KERF_FIT_COUPON first; decide kerf once", "(CAD is nominal; apply kerf in laser software).",
                           "Layers: CUT red - ENGRAVE blue - HOLD magenta", "(never cut) - LABEL green (never cut).",
                           "M23 control panel held (LCD / switch unknown).", "Never laser-cut PVC / sunboard."]):
        sh.text(290, 276 - j * 4.3, l, h=2.2)
    pr = [[pid, SPEC["parts"][pid]["name"][:26], SPEC["qty"][pid], SPEC["parts"][pid]["material"],
           (SPEC["parts"][pid].get("print") or {}).get("orientation", "")[:22], SPEC["parts"][pid]["status"]]
          for pid in sorted(SPEC["parts"]) if pid.startswith("P")]
    colors = {r: HOLDC for r, row in enumerate(pr) if row[5] == "HOLD"}
    sh.table(15, 168, ["ID", "PRINTED PART", "QTY", "MATERIAL", "ORIENTATION", "STATUS"], pr, [11, 52, 10, 26, 44, 28], h=2.0, row_h=3.9, color_rows=colors)
    sh.text(195, 164, "PRINT NOTES", h=2.6, weight="bold")
    for j, l in enumerate(["Bambu X1C (TL) build volume 256 mm covers the largest part (P01 159 x 159 x 44).",
                           "STL + 3MF for every printed part in Print_Released (HOLD parts in Holds_and_Validation).",
                           "Solid volume of the released printed parts x qty = %.0f cm3 (P01 + P02 dominate);" % pvol,
                           "about %.0f g PETG if printed solid - get the slicer's gram / time estimate (roughly 8-12 h total)." % (pvol * 1.27),
                           "Print P04 / P05 at 0.12 mm layers; check the Ø2.2 socket on the real rod first."]):
        sh.text(195, 158 - j * 4.4, l, h=2.2)
    sh.save(pdf)


# ------------------------------------------------------------------ sequence
def sequence(pdf, sheet):
    sh = base_sheet("Assembly and calibration sequence", "ENR206-SEQ1", sheet)
    steps = [
        ("FIT CHECKS", ["Measure acrylic stock thickness; cut the kerf coupon; confirm 3.2 slot fit for 3 mm tabs and Ø3.4 for M3.",
                        "Print P04 and a short P01 corner; check the straw OD (expect 6.0) and the Ø2 rod in the Ø2.2 socket."]),
        ("BASE", ["Lay M01-M03 on a flat bench; glue + bolt the two M04 splices (8 x M3 x 10).",
                  "Fit saddles S1-S5 in their slots (glue tabs); line each cradle with 1 mm EVA; stick 12 rubber feet under the saddles."]),
        ("DUCT MODULES", ["Each module: glue walls to one end flange first, square it on the bench, then add the other flange.",
                          "Contraction / diffuser: tack top + bottom to the flanges, then sides; fill corner gaps with thickened cement.",
                          "Test section: floor + sides + flanges glued; lid NOT glued; glue P07 blocks flush with the side tops; press inserts."]),
        ("INLET", ["Glue straws (cut 44 mm) into P01 with Fevicol MR, no blocked cells; slide cassette in until it seats on M09.",
                   "Fit inlet mesh + M06 retainer (8 x M3 x 12); clamp the turbulence screen in the X100 joint."]),
        ("JOIN + FAN", ["Bolt modules on their saddles with EVA gaskets; check for air leaks with a tissue at each joint.",
                        "Bolt P02 to M18 (8 x M3 x 12); stack grille - fan - grille with rubber washers (4 x M4 x 40). Airflow arrow on the fan -> +X."]),
        ("BALANCE (after HOLD closed)", ["Measure the cell; finish P03 / P08 with +/-0.5 mm X overload stops; mount the cell vertical so drag bends it in X.",
                                         "Thread the sting through the Ø8 hole; confirm no contact at full fan speed (tissue / feeler)."]),
        ("ELECTRONICS", ["Follow the wiring guide; set LM2596 to 5.00 V before connecting loads; ESP32 on USB only.",
                         "I2C scan must show 0x40, 0x68, 0x76 and 0x27 / 0x3F."]),
        ("CALIBRATION", ["Force: hang 0.1-5 g masses over a low-friction pulley in +X; fit counts/N; repeat 3x; record residuals.",
                         "Baselines: fan off and fan on with the sting only (no model) at each duty step.",
                         "Velocity: hot-wire / thin probe anemometer through the Ø12 lid port at X420 (model removed, P12 plug out) vs duty / rpm.",
                         "NTCs vs a reference thermometer (2 points).",
                         "INA219 vs multimeter; rpm vs a phone strobe or tach to confirm PPR."]),
    ]
    y = 278
    for head, items in steps:
        sh.text(18, y, head, h=2.8, weight="bold")
        y -= 5
        for it in items:
            sh.text(24, y, "- " + it, h=2.35)
            y -= 4.4
        y -= 2.5
    sh.save(pdf)
