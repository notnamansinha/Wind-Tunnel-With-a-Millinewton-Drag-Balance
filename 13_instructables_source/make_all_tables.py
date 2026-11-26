"""Table and chart images for the Instructable (the Instructables editor has no tables), written to images/.

Conventions (SI / ISO 80000): space between number and unit, each number carries its unit in a size (70 mm × 70 mm),
ranges written with "to", true minus sign, × for multiplication, thousands grouped by a space from five digits.
Data come from the repo (cut list, print settings, order CSV, paper_design, CFD_results.json, SPICE key_numbers,
measurement_chain, Wokwi logs, bench results). Run:  python make_all_tables.py
"""
import csv
import json
from pathlib import Path

import fitz
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib.colors import Color, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "images"
OUT.mkdir(exist_ok=True)

for n, f in (("Body", "times.ttf"), ("Bold", "timesbd.ttf"), ("Ital", "timesi.ttf")):
    pdfmetrics.registerFont(TTFont(n, r"C:\Windows\Fonts\%s" % f))
from reportlab.pdfbase.pdfmetrics import registerFontFamily
registerFontFamily("Body", normal="Body", bold="Bold", italic="Ital", boldItalic="Bold")

INK = Color(0, 0, 0)
GREY = Color(0, 0, 0)
HEAD = Color(1, 1, 1)
RULE = Color(0.55, 0.55, 0.55)
ZEBRA = Color(1, 1, 1)
NAVY = Color(0, 0, 0)
GROUP = Color(1, 1, 1)

CELL = ParagraphStyle("c", fontName="Body", fontSize=9.4, leading=11.6, textColor=INK)
CELLB = ParagraphStyle("cb", parent=CELL, fontName="Bold")
HDR = ParagraphStyle("h", parent=CELL, fontName="Bold")
TITLE = ParagraphStyle("t", fontName="Bold", fontSize=12, leading=15, textColor=NAVY)
SUB = ParagraphStyle("s", fontName="Ital", fontSize=9, leading=11.4, textColor=GREY)
M = "\u2212"   # minus sign


def esc(x):
    s = str(x).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    for a, b in (("[[b]]", "<b>"), ("[[/b]]", "</b>"), ("[[i]]", "<i>"), ("[[/i]]", "</i>"), ("[[sub]]", "<sub>"),
                 ("[[/sub]]", "</sub>"), ("[[sup]]", "<super>"), ("[[/sup]]", "</super>")):
        s = s.replace(a, b)
    return s


import re as _re
_UNIT = _re.compile(r"(\d) (?=(mm²|mm|m/s|m³/s|m²|Pa|hPa|mN|µN|N|kg|g|°C|%|V|mV|A|mA|µF|nF|kΩ|Ω|µs|s|min|rpm|Hz|kHz|W|K|counts)\b)")


def P(x, st=CELL):
    return Paragraph(esc(_UNIT.sub("\\1\u00a0", str(x))), st)


def table_png(name, title, sub, header, rows, widths_mm, foot=None, bold_first=True, group_rows=()):
    W = sum(widths_mm) * mm
    pad = 6 * mm
    data = [[P(h, HDR) for h in header]]
    for i, r in enumerate(rows):
        data.append([P(c, CELLB if ((j == 0 and bold_first) or i in group_rows) else CELL) for j, c in enumerate(r)])
    t = Table(data, colWidths=[w * mm for w in widths_mm], repeatRows=1)
    style = [("LINEABOVE", (0, 0), (-1, 0), 1.0, INK), ("LINEBELOW", (0, 0), (-1, 0), 0.6, INK),
             ("LINEBELOW", (0, -1), (-1, -1), 1.0, INK),
             ("LINEBELOW", (0, 1), (-1, -2), 0.25, RULE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("TOPPADDING", (0, 0), (-1, -1), 2.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6),
             ("LEFTPADDING", (0, 0), (-1, -1), 3.5), ("RIGHTPADDING", (0, 0), (-1, -1), 3.5)]
    for i in range(1, len(data)):
        if i % 2 == 0:
            style.append(("BACKGROUND", (0, i), (-1, i), ZEBRA))
    for i in group_rows:
        style += [("SPAN", (0, i + 1), (-1, i + 1)), ("LINEBELOW", (0, i + 1), (-1, i + 1), 0.6, INK)]
    t.setStyle(TableStyle(style))
    tp, sp = P(title, TITLE), (P(sub, SUB) if sub else None)
    fp = P(foot, SUB) if foot else None
    tw, th = t.wrap(W, 10000)
    h_t = tp.wrap(W, 100)[1]
    h_s = sp.wrap(W, 100)[1] if sp else 0
    h_f = fp.wrap(W, 300)[1] if fp else 0
    H = pad + h_t + 2 * mm + h_s + 3 * mm + th + (3 * mm + h_f if fp else 0) + pad
    pdf = HERE / ("_" + name + ".pdf")
    c = canvas.Canvas(str(pdf), pagesize=(W + 2 * pad, H))
    c.setFillColor(white)
    c.rect(0, 0, W + 2 * pad, H, stroke=0, fill=1)
    y = H - pad - h_t
    tp.drawOn(c, pad, y)
    if sp:
        y -= 2 * mm + h_s
        sp.drawOn(c, pad, y)
    y -= 3 * mm + th
    t.drawOn(c, pad, y)
    if fp:
        y -= 3 * mm + h_f
        fp.drawOn(c, pad, y)
    c.showPage()
    c.save()
    d = fitz.open(pdf)
    pix = d[0].get_pixmap(dpi=200)
    pix.save(OUT / (name + ".png"))
    d.close()
    pdf.unlink()
    print(name + ".png", pix.width, "x", pix.height)


def size_mm(s):
    a, b = s.replace(".00", "").split(" x ")
    return "%s mm × %s mm" % (a, b)


# ================================================================== fabrication tables
def laser():
    loc = {"M01": "base", "M02": "base (balance holes)", "M03": "base", "M04": "base joints",
           "M05": "settling chamber ends, J1", "M06": "inlet screen frame", "M07": "settling chamber top / bottom",
           "M08": "settling chamber sides (Ø2 mm tap)", "M09": "straw stops", "M10": "contraction top / bottom",
           "M11": "contraction sides", "M12": "test-section joints J2, J3", "M13": "test-section floor (Ø8 mm sting hole)",
           "M14": "test-section side walls", "M15": "test-section lid", "M16": "diffuser top / bottom", "M17": "diffuser sides",
           "M18": "diffuser exit flange", "M19": "saddle S1", "M20": "saddles S2, S3 (box ends)", "M21": "saddle S4",
           "M22": "saddle S5", "M25": "fan plate", "M28": "balance-box sides", "M29": "balance-box cover",
           "M30": "balance-box end plates"}
    rows = []
    for f, mat in ((ROOT / "02_Laser_Cutting/MDF_3mm/CUTTING_LIST.csv", "body"),
                   (ROOT / "02_Laser_Cutting/MDF_3mm/acrylic_windows/CUTTING_LIST.csv", "clear")):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            rows.append([r["part"], r["qty"], size_mm(r["size_mm"]), mat, loc[r["part"]]])
    rows.sort(key=lambda r: int(r[0][1:]))
    n = sum(int(r[1]) for r in rows)
    table_png("tbl_laser_cut_list", "Laser-cut parts: 26 designs, %d pieces, 3 mm acrylic" % n,
              "Size = bounding box of the flat part. Part numbers are not engraved; label them as they come off the bed.",
              ["Part", "Qty", "Size", "Sheet", "Where it goes"], rows, [14, 11, 42, 16, 87],
              foot="Body: 41 pieces on eight A3 sheets (we used 3 mm red cast acrylic; 3 mm MDF also works). Clear: M13, 2 × M14 and "
                   "M15 on one 340 mm × 240 mm piece of 3 mm clear cast acrylic. Total 0.55 m² of sheet and about 26.8 m of cut.")


def prints():
    plate = {"P03": "2", "P04": "2", "P05": "2", "P06": "1", "P07": "1", "P08": "2", "P09": "2", "P10": "1",
             "P11": "1", "P12": "1", "P13": "1", "P14": "1", "P15": "2"}
    what = {"P03": "load-cell pedestal, fixed end (slotted)", "P04": "model: 12 mm cube", "P05": "model: Ø13.54 mm sphere",
            "P06": "lid-port collar", "P07": "lid screw block", "P08": "sting clamp, free end (slotted)", "P09": "MPU6050 plate",
            "P10": "sealed pressure pod", "P11": "control-panel bracket", "P12": "Ø12 mm lid-port plug", "P13": "overload-stop frame",
            "P14": "calibration pulley bracket", "P15": "calibration pulley, Ø24 mm"}
    note = {"P03": "tape-shim the 13.5 mm slot if loose", "P04": "Ø2.2 mm × 5 mm socket, slip fit on the sting",
            "P05": "tree support; clear the socket with a 2.2 mm drill", "P06": "Ø6.4 mm bore", "P07": "M3 × 6 heat-set insert",
            "P08": "Ø2.05 mm sting socket, CA glue", "P09": "GY-521 hot-glued on", "P10": "print 2; airtight, glue bead all round",
            "P11": "not needed in our build", "P12": "tape the stem if loose", "P13": "2 × M3 × 6 heat-set inserts",
            "P14": "sand the lips if tight", "P15": "spins on a Ø2 mm rod"}
    rows = []
    for r in csv.DictReader(open(ROOT / "03_3D_Printing/PRINT_SETTINGS.csv", encoding="utf-8")):
        pid = r["part"]
        layer = "0.20 mm" if plate[pid] == "1" else "0.16 mm"          # as printed: one setting per plate
        infill = "100 %" if pid in ("P08", "P10", "P15") else "20 %" if pid in ("P04", "P05") else "60 %"
        rows.append([pid, what[pid], "2" if pid == "P10" else r["qty"], plate[pid], layer, infill, note[pid]])
    table_png("tbl_print_list", "3D-printed parts: 13 designs, all PLA",
              "Anycubic Kobra 2 Neo, 220 mm × 220 mm bed. 205 °C nozzle, 60 °C bed, 4 walls, 5 mm brim. "
              "Plate 1 at 0.20 mm layers without supports; plate 2 at 0.16 mm with tree supports for the sphere only.",
              ["Part", "What it is", "Qty", "Plate", "Layer", "Infill", "Note"], rows, [12, 56, 10, 12, 15, 14, 69],
              foot="As printed. In the slicer, set P08, both P10 pods and P15 to 100 % infill and P04 / P05 to 20 %; everything else stays at the plate's 60 %. PLA softens at about 55 °C.")


def bom():
    G, rows = [], []

    def sec(t):
        G.append(len(rows))
        rows.append([t, "", "", "", ""])
    sec("Bought for this project (listing prices on 31 October 2026, GST included)")
    rows += [
        ["Arctic P12 Pro 120 mm PWM fan (ACFAN00305A)", "1", "Amazon.in (Clicktech Retail)", "₹779", "drives the air; tach gives the speed"],
        ["Fibreglass net, 120 GSM, 4 ft × 3 ft", "1", "Amazon.in (maha shiva ent.)", "₹169", "inlet and turbulence screens"],
        ["LM2596 buck converter", "2", "Amazon.in (Electronic Spices)", "₹196", "12 V to 5.0 V (1 used, 1 spare)"],
        ["Pressure sensor two-pack, listed as GY-BMP280", "1", "Amazon.in (Robodo BE0033)", "₹111", "arrived as 2 × BMP180 (GY-68)"],
        ["4-channel BSS138 level converter", "1", "Robu.in, SKU 16919", "₹39", "5 V LCD and HX711 to the 3.3 V ESP32"],
        ["NTC thermistor, 10 kΩ, B = 3950 K (MF58)", "1", "Robu.in, SKU R211389", "₹30", "air temperature"],
        ["Metal-film resistor, 10 kΩ, 1 %", "4", "Robu.in, SKU 582314", "₹1.56", "NTC divider, tach pull-up"],
        ["Ceramic capacitor, 100 nF, X7R", "3", "Robu.in, SKU R181521", "₹51", "NTC filter (1 used)"],
        ["Electrolytic capacitor, 100 µF, 25 V", "1", "Robu.in", "₹2.58", "across the 12 V (recommended)"],
        ["M3 × 6 brass heat-set inserts, pack of 25", "1", "Robu.in, SKU 261224", "₹91", "lid blocks, overload stops"],
        ["Male-female jumpers, 30 cm, 40 pieces", "1", "Robu.in, SKU 31328", "₹71", "sensor leads"],
        ["Male-male jumpers, 20 cm, 20 pieces", "2", "Robu.in", "₹58", "breadboard links"],
        ["22 AWG U-link jumper kit, 140 pieces", "1", "Robu.in, SKU 28362", "₹109", "breadboard links"],
        ["22 AWG silicone wire, red and black", "2 m + 2 m", "Robu.in", "₹100", "12 V leads"],
    ]
    sec("Already owned or bought locally (any equivalent works)")
    rows += [
        ["ESP32 DevKit V1, 30-pin, micro-USB", "1", "owned", "", "reads every sensor, CSV over USB"],
        ["1 kg bar load cell, 80 mm × 12.7 mm × 12.7 mm", "1", "owned", "", "the force balance"],
        ["HX711 module", "1", "owned", "", "24-bit load-cell ADC"],
        ["GY-521 MPU6050", "1", "owned", "", "fan vibration"],
        ["16 × 2 LCD (JHD162A) with PCF8574 I²C backpack", "1", "owned", "", "live display"],
        ["830-point breadboard", "2", "owned", "", "the ESP32 straddles both"],
        ["Plastic drinking straws, Ø6 mm × 200 mm", "106 (pack of 200)", "any local shop", "", "honeycomb: 529 cells of 38 mm"],
        ["Ø2 mm steel rod, 12 rubber feet, M3 and M4 screws", "", "owned", "", "sting, feet, fasteners"],
    ]
    sec("From the university lab")
    rows += [
        ["3 mm cast acrylic, A3 (red body, clear test section)", "9 sheets", "Tinkering Lab", "", "41 + 4 laser-cut pieces"],
        ["PLA filament", "about 150 g", "Tinkering Lab", "", "13 printed designs"],
        ["Bench power supply, 12.0 V, 1 A current limit", "1", "lab", "", "fan and LM2596"],
    ]
    table_png("tbl_bom_vendors", "Bill of materials with vendors",
              "What is in the finished tunnel. The whole order came to about ₹2660 (Amazon.in ₹1744, Robu.in ₹865, delivery ₹49).",
              ["Item", "Qty", "Vendor", "Price", "Used for"], rows, [72, 17, 45, 15, 54], group_rows=G, bold_first=False,
              foot="Also in the order but not used in the final build (about ₹800): paper straws (₹239, replaced by plastic ones because paper "
                   "swells with moisture), 12 V 2 A adapter, DC-jack pair, 1 A fuse and holder, 1N5822 diode, rocker switch, 10 kΩ "
                   "potentiometer, INA219, 2N2222A with 1 kΩ, perfboard, header strip, 4.7 kΩ and 47 kΩ resistors. The bench supply's current limit and output button replace the fuse and the switch.")


def pins():
    rows = [
        ["HX711", "VCC, GND", "5 V rail, GND", "powered from the LM2596"],
        ["HX711", "DT (data out)", "converter HV2 → LV2 → GPIO33", "5 V logic shifted to 3.3 V"],
        ["HX711", "SCK (clock in)", "GPIO26 → LV3 → HV3", "6 µs clock pulses"],
        ["Load cell", "red, black, green, white", "HX711 E+, E" + M + ", A+, A" + M, "channel A, gain 128"],
        ["BMP180 no. 1", "VCC, GND, SDA, SCL", "3.3 V, GND, GPIO21, GPIO22", "I²C bus 1, address 0x77"],
        ["BMP180 no. 2", "VCC, GND, SDA, SCL", "3.3 V, GND, GPIO16, GPIO17", "I²C bus 2 on its own (also 0x77)"],
        ["MPU6050", "VCC, GND, SDA, SCL", "3.3 V, GND, GPIO21, GPIO22", "I²C bus 1, address 0x68"],
        ["LCD backpack", "VCC, GND, SDA, SCL", "5 V, GND, HV1, HV4", "LV1, LV4 → GPIO21, GPIO22; address 0x27"],
        ["Level converter", "LV, HV, GND", "3.3 V, 5 V, GND", "4-channel BSS138, 10 kΩ pull-ups"],
        ["NTC divider", "10 kΩ, NTC 10 kΩ, 100 nF", "3.3 V – 10 kΩ – node – NTC – GND", "node → GPIO35; 100 nF node to GND"],
        ["Fan pin 1, pin 2", "GND, +12 V", "supply " + M + ", supply +", "pull pin 2's lead to stop the fan"],
        ["Fan pin 3", "tach", "GPIO27, 10 kΩ pull-up to 3.3 V", "2 pulses per revolution"],
        ["Fan pin 4", "PWM", "not connected", "fan runs at full speed"],
        ["LM2596", "IN+, IN" + M + ", OUT+, OUT" + M, "supply +, supply " + M + ", 5 V rail, GND", "set to 5.00 V before connecting"],
        ["ESP32", "GPIO34", "GND", "unused input, tied low"],
        ["ESP32", "USB", "laptop", "3.3 V supply and serial link"],
        ["Ground", "", "supply " + M + ", LM2596 OUT" + M + ", ESP32 GND", "one common ground"],
    ]
    table_png("tbl_pin_map", "Every connection in the finished tunnel",
              "12 V from the bench supply feeds the fan and the LM2596; 5 V from the LM2596 feeds the LCD, HX711 and converter HV side; "
              "3.3 V from the ESP32's regulator feeds both BMP180s, the MPU6050, the NTC divider and the tach pull-up.",
              ["Module", "Pin", "Connects to", "Note"], rows, [34, 44, 64, 60])


def rules():
    rows = [
        ["Test section", "square; model width ≤ 0.8 × side", "200 mm × 200 mm, 400 mm long", "70 mm × 70 mm, 140 mm long; 12 mm model"],
        ["Contraction", "area ratio 4 to 6; wall angle 12° (eq. 1 to 3)", "ratio 4, 470 mm long", "140 mm to 70 mm, ratio 4, 164.7 mm long"],
        ["Settling chamber", "length = half the inlet side (eq. 31)", "200 mm long", "140 mm × 140 mm, 70 mm long"],
        ["Honeycomb", "cell L/D 7 to 10; porosity about 0.8 (eq. 4, 16)", "L/D 7, porosity 0.81", "529 straws, L/D 7.0, porosity 0.855"],
        ["Screens", "open area ≥ 0.57, at the end of the settling chamber", "", "2 fibreglass nets, open area 0.64"],
        ["Diffuser", "area ratio < 2.5; half-angle 5° to 7° (eq. 18, 19)", "ratio 2, 7°", "ratio 2.0, 5°, 165.7 mm long, 99 mm exit"],
        ["Fan", "fan area / test-section area = 2 to 3 (eq. 20, 21)", "2", "2.19 on the Ø117 mm opening"],
        ["Design speed", "air speed in the test section", "5 m/s", "5 m/s target; (6.1 ± 0.4) m/s measured"],
    ]
    table_png("tbl_design_rules", "Design rules from the KTH thesis, and what we built",
              "Baydono and Sleiman, Portable wind tunnel design, KTH 2024. Equation numbers are the thesis's.",
              ["Section", "Rule", "Thesis example", "Our tunnel"], rows, [28, 66, 42, 66])


def troubleshoot():
    rows = [
        ["Second BMP180 missing; first one 20 times noisier", "both BMP180s on GPIO21/22, and both are 0x77", "BMP180 no. 2 moved to GPIO16 / GPIO17"],
        ["ESP32 reset about 60 times at boot", "LCD powered from the 3.3 V pin", "LCD moved to the 5 V rail"],
        ["0 rpm with the fan spinning", "tach wire one breadboard column off", "moved to the GPIO27 column"],
        ["HX711 reads 0, " + M + "1 or garbage", "loose DT jumper at GPIO33", "re-seated; fallback is GPIO4"],
        ["HX711 stuck at " + M + "8 388 608", "loose load-cell wire at the HX711", "re-seated, cable taped, pads hot-glued"],
        ["Drag " + M + "11.4 mN and very noisy", "sting touching the Ø8 mm floor hole", "hole filed to 3 mm clearance all round"],
        ["Force 0 with the fan running", "balance tared while the fan spun", "firmware now tares only after 3 s with no tach pulse"],
        ["USB drops when the fan is plugged in", "12 V surge, no bulk capacitor", "fit 100 µF across the 12 V; plug in firmly"],
        ["Random characters on the LCD", "glitch when the fan is plugged in", "firmware re-initialises the LCD every 30 s"],
        ["Pressure-pair air speed low and jumpy", "balance box leaks through its cable hole", "seal the hole; use the fan-speed air speed"],
        ["Air speed lower than expected", "a lid port left open, lid seams not taped", "seal all three ports and the seams"],
        ["Thermistor 2 °C to 3 °C high", "bead next to the LM2596 on the breadboard", "bead moved into the lid port"],
    ]
    table_png("tbl_troubleshooting", "Faults we hit on the bench, and how we fixed them",
              "All of these happened between 15 and 17 November 2026 and are in the raw logs.",
              ["Symptom", "Cause", "Fix"], rows, [64, 66, 70])


# ================================================================== design and simulation tables
def constraints():
    rows = [
        ["Fit on a desk; one person carries it", "course brief", "690 mm × 240 mm footprint, about 2.4 kg"],
        ["Use a fan we can buy", "only part we could not make", "Arctic P12 Pro, Ø117 mm opening: the whole tunnel is sized from it"],
        ["Reach at least 5 m/s in the test section", "thesis design speed", "pass mark 5.25 m/s; fan and losses checked first (next steps)"],
        ["Small budget for bought parts", "about ₹2000 target", "flat acrylic panels, drinking straws, insect net; final order ₹2660"],
        ["About 1.5 weeks from parts to tests", "course timeline", "straight-walled contraction and diffuser, glue instead of a jig"],
        ["Laser bed 400 mm × 300 mm, A3 sheet", "university lab", "base in three pieces with splice plates; largest part 320 mm × 240 mm"],
        ["Printer bed 220 mm × 220 mm, PLA only", "Kobra 2 Neo, lab stock", "13 parts on two plates, all PLA settings"],
        ["Use the 1 kg load cell we own", "no budget for a 100 g cell", "slotted mounts that fit any bar cell; resolution checked in Step 6"],
        ["No anemometer or Pitot tube", "not available", "pressure pair, two reference bodies, fan-speed scaling"],
        ["Measure drag on a 12 mm model", "test object", "blockage 2.9 %, model in the uniform core"],
        ["Clear view of the model", "flow visualisation", "all four test-section walls in clear acrylic"],
        ["Units on every dimension", "instructor's rule", "all sizes in mm, written on every drawing"],
    ]
    table_png("tbl_constraints", "What we had to design around",
              "Each constraint fixed part of the design before any calculation.",
              ["Constraint", "Why", "What it decided"], rows, [62, 44, 96])


def loss_chart():
    parts = [("inlet edge", 0.47), ("inlet screen", 0.94), ("straw honeycomb", 2.54), ("corner stops", 0.03),
             ("turbulence screen", 0.94), ("contraction", 0.29), ("test-section walls", 0.74), ("model + sting", 0.68),
             ("diffuser", 1.17), ("fan plate", 0.26), ("exhaust guard (not fitted)", 1.28)]
    plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11, "mathtext.fontset": "stix"})
    fig, ax = plt.subplots(figsize=(9, 4.6))
    names = [p[0] for p in parts][::-1]
    vals = [p[1] for p in parts][::-1]
    cols = ["white" if "not fitted" in n else "#333333" for n in names]
    ax.barh(names, vals, color=cols, edgecolor="black", linewidth=0.8, height=0.62)
    for y, v in enumerate(vals):
        ax.text(v + 0.04, y, "%.2f Pa" % v, va="center", fontsize=10, color="black")
    ax.set_xlabel("pressure loss at 5 m/s in the test section / Pa")
    ax.set_xlim(0, 3.0)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color="#d0d0d0", lw=0.6)
    ax.set_axisbelow(True)
    ax.set_title("Best-estimate pressure-loss budget at 5 m/s (total 9.3 Pa; open bar = guard not fitted)", loc="left",
                 fontsize=12, color="black")
    fig.tight_layout()
    fig.savefig(OUT / "chart_loss_budget.png", dpi=170, facecolor="white")
    print("chart_loss_budget.png")


def loss_cases():
    rows = [
        ["low", "7.9 Pa", "0 % / 0 %", "6.56 m/s", "+31 %", "2307 rpm (73 %)", "5.88 m/s"],
        ["best estimate", "9.3 Pa", "2 % / 5 %", "6.27 m/s", "+25 %", "2410 rpm (77 %)", "5.62 m/s"],
        ["high", "19.1 Pa", "5 % / 15 %", "5.32 m/s", "+6 %", "2828 rpm (93 %)", "4.76 m/s"],
        ["[[b]]measured[[/b]]", "", "", "[[b]](6.1 ± 0.4) m/s[[/b]] at 3037 rpm", "+22 %", "", ""],
    ]
    table_png("tbl_loss_cases", "Does the fan reach 5 m/s? Three loss cases",
              "Fan: Arctic P12 Pro curve digitised from its data sheet (6.86 mmH₂O at zero flow, 77.8 cfm free air). "
              "Needed for 5 m/s: 0.0245 m³/s (51.9 cfm). The fan still gives 30.6 Pa at that flow, 3.3 times the best-estimate loss.",
              ["Loss case", "Loss at 5 m/s", "Leakage / inlet penalty", "Speed at full fan", "Margin over 5 m/s",
               "Fan speed for 5 m/s (PWM)", "Full fan, fan 10 % slow"], rows, [24, 22, 26, 34, 22, 34, 30],
              foot="Robustness: if the real losses were 1.5, 2 or 3 times the best estimate, full fan would still give 5.88 m/s, "
                   "5.58 m/s or 5.02 m/s. The worst stack-up (high losses, 5 % leakage, 15 % inlet penalty and a fan 10 % slow) gives 4.76 m/s.")


def cfd_grid():
    d = json.load(open(ROOT / "06_Simulations/1_Airflow_and_Fan/CFD/CFD_results.json", encoding="utf-8"))
    c, g, pr = d["cases"], d["grids"], d["predictions"]
    rows = []
    for k in ("2.0", "1.4", "1.0"):
        f, q = c["dx%s_cube_fan100" % k], c["dx%s_cube_q5" % k]
        rows.append(["%s mm" % k, "%.2f million" % g[k]["cells_million"], "%d" % g[k]["cells_across_test_section"],
                     "%.2f m/s" % f["v_test_mean_mps"], "%.1f Pa" % f["loss_total_incl_lumped_Pa"],
                     "%.1f Pa" % q["loss_total_incl_lumped_Pa"], "%d rpm (%.1f %%)" % (pr["dx" + k]["rpm_for_5mps"], pr["dx" + k]["pwm_for_5mps_pct"]),
                     "%.2f" % f["diffuser_Cp"], "%.0f s" % f["wall_time_s"]])
    rows.append(["1-D model", "", "", "6.27 m/s", "", "9.3 Pa", "2410 rpm (77 %)", "0.75 ideal", ""])
    table_png("tbl_cfd_grids", "3-D CFD: grid study (cube installed)",
              "Lattice-Boltzmann LES, D3Q19, Smagorinsky C[[sub]]s[[/sub]] = 0.10, run on a laptop RTX 4050 GPU through OpenCL "
              "(about 1.8 billion lattice updates per second). Full fan = fan face driven along the P12 Pro curve; "
              "'5 m/s' runs hold the flow at 0.0245 m³/s and report the pressure the fan must supply.",
              ["Grid", "Cells", "Cells across", "Speed at full fan", "Loss at full fan", "Loss at 5 m/s", "Fan for 5 m/s",
               "Diffuser C[[sub]]p[[/sub]]", "Run time"], rows, [18, 22, 16, 22, 20, 20, 30, 18, 16],
              foot="Speeds at the fan's rated 3000 rpm. The speed rose and the loss fell with each refinement, so neither is fully grid-converged "
                   "(6.19 m/s is probably a lower bound). Empty tunnel, 1.4 mm grid: core uniform to 0.80 % over 42 mm × 42 mm, no reversed flow "
                   "at the contraction exit. Diffuser: mean reversed flow on 49 % of the wall perimeter with the model (61 % empty), mostly in "
                   "the corners. C[[sub]]s[[/sub]] = 0.14 gave 6.12 m/s, 18.2 Pa and 55 % stalled perimeter.")


def predicted_vs_measured():
    rows = [
        ["Air speed at 3037 rpm", "6.35 m/s (1-D), 6.27 m/s (CFD), both scaled to 3037 rpm", "(6.1 ± 0.4) m/s", "4 % below the loss model; the measured value rests on textbook drag coefficients and the 1.00 g mass"],
        ["Load-cell scale", "218 982 counts/N (assumed 1.0 mV/V)", M + "293 800 counts/N", "our cell is about 1.3 mV/V; sign depends on wiring"],
        ["Noise of one reading, fan off", "25 counts (0.12 mN)", "about 60 counts (0.20 mN)", "2.4 times in counts, 1.7 times in force"],
        ["Noise of one reading, fan on", "26 counts; limit 62 counts", "about 120 counts (0.41 mN)", "target missed: one-reading SNR about 10 at full fan (model 29); 20 s averages recover it"],
        ["Zero drift", "10 counts/min (assumed)", "0.013 mN/min (4 counts/min)", "better than assumed"],
        ["Cube drag (cube alone)", "3.53 mN at 3037 rpm", "(3.4 ± 0.2) mN at 3037 rpm", "5 % low; independent of the air-speed method (still tied to the 1.00 g mass)"],
        ["Sphere drag (sphere alone)", "1.51 mN at 3037 rpm", "(1.3 ± 0.2) mN at 3037 rpm", "13 % low"],
        ["Sting alone", "1.73 mN", "0.60 mN (4 noisy steps)", "model used a textbook cylinder over 34 mm; least certain number"],
        ["Pressure pair Δp at full fan", "24.5 Pa (K[[sub]]p[[/sub]] = 1.04)", "(8.6 ± 3.6) Pa, K[[sub]]p[[/sub]] = 0.39 (firmware 0.37)", "balance box leaks through the cable hole"],
        ["Fan vibration at full speed", "0.29 m/s² (assumed)", "0.101 m/s²", "lower than assumed"],
        ["Drag against (fan speed)²", "straight line through zero", "4 points within 3.5 %", "independent of the calibration and the speed scale"],
        ["Smallest steady test speed", "SNR ≥ 5 down to 2.6 m/s (one reading)", "tested down to 3.9 m/s (1964 rpm)", "lower speeds not tried"],
    ]
    table_png("tbl_predicted_vs_measured", "Before and after: model predictions against bench measurements",
              "Predictions from our measurement-chain model (written before the parts arrived); measurements from the logs of 15 to 17 November 2026.",
              ["Quantity", "Predicted", "Measured", "Comment"], rows, [42, 50, 44, 68])


def snr_table():
    rows = [
        ["30 %", "1232", "2.49 m/s", "0.54 mN", "119", "4.7", "28"],
        ["50 %", "1737", "3.56 m/s", "1.11 mN", "244", "9.5", "59"],
        ["60 %", "1990", "4.10 m/s", "1.48 mN", "323", "12.5", "76"],
        ["80 %", "2495", "5.18 m/s", "2.36 mN", "516", "19.8", "122"],
        ["100 %", "3000", "6.27 m/s", "3.45 mN", "755", "28.6", "176"],
    ]
    table_png("tbl_force_snr", "Can the balance see the drag? Prediction for the 12 mm cube",
              "Model: 1 kg cell at 1.0 mV/V, HX711 gain 128, 4.3 V excitation, 25 counts of noise per reading (HX711 noise "
              "plus bridge Johnson noise). Target: signal-to-noise ratio ≥ 5 for one reading at 4 m/s.",
              ["Fan duty", "Fan speed / rpm", "Air speed", "Cube drag", "Counts", "SNR, one reading", "SNR, 30 s step"], rows,
              [18, 26, 24, 22, 18, 30, 28],
              foot="Result: pass, with no design change. With the pressure pair as the speed reference the predicted uncertainty of the "
                   "cube's drag coefficient was ±19 % (k = 2), dominated by the pressure-pair constant K; the sphere-to-cube ratio "
                   "does not depend on K at all.")


def spice():
    rows = [
        ["01 Fan PWM driver (2N2222A)", "fan input low 16.6 mV (limit 0.8 V); edges 26 ns and 2.84 µs (limit 4 µs); GPIO current 2.48 mA",
         "pass", "not fitted in the end; showed the fan runs at full speed while the ESP32 resets, hence 'supply off when flashing'"],
        ["02 Tach input", "GPIO27 stays within " + M + "0.22 V to 3.32 V; rise time 3.42 µs (2 % of the half period)", "pass",
         "what-if: a fan with an internal pull-up to 12 V would give 3.96 V (fail), so never pull the tach up to 12 V"],
        ["03 NTC divider", "1.14 V to 2.21 V for 10 °C to 40 °C; self-heating 0.14 °C", "pass",
         "uncalibrated error up to ±4.9 °C (fail): compare against the BMP180"],
        ["05 RC filters", "25 kHz PWM ripple at the ADC pins " + M + "23 dB; sampling error < 1 LSB at 1 kS/s", "pass",
         "fails at 20 kS/s, so the firmware samples slowly"],
        ["06 I²C rise times", "main bus (1.95 kΩ): 165 ns at 100 pF, passes up to 605 pF; sink current 1.65 mA", "pass",
         "without the MPU6050 the bus passes only to 354 pF: keep wires short"],
        ["07 BSS138 level converter", "HX711 clock at 6 µs reaches 4.99 V; data valid 55 ns after its edge", "pass",
         "1 µs pulses peak at only 3.56 V (fail), so the firmware uses 6 µs"],
        ["07 BSS138, LCD line", "sink current 2.93 mA (limit 3 mA)", "pass, 0.07 mA margin",
         "a hand calculation with a second sensor's pull-ups gave 3.22 mA; in the final build that sensor has its own bus"],
        ["07 BSS138, 5 V side off", "3.3 V bus idles at only 2.05 V with the 12 V supply off", "fail",
         "I²C unreliable with the supply off: firmware stops the fan and re-scans when devices drop out"],
        ["08 Power budget", "as built, 12 V: 359 mA typical, 423 mA maximum; USB: 63 mA to 117 mA of 500 mA", "pass",
         "1 A current limit on the bench supply is ample"],
        ["11 Switch-on surge", "fuse I²t 65 % of melting (worst case); fan node 11.5 V; overshoot 11.6 V", "pass",
         "design had a fuse; the final build relies on the supply's current limit"],
        ["09, 10 Cross-check", "decks 01 (fan PWM driver) and 04 (heated probe) re-run in LTspice", "agree within 0.1 %", "both for parts we did not fit"],
    ]
    table_png("tbl_spice_checks", "Circuit simulations: what we checked and what changed because of it",
              "ngspice 47 and LTspice; manufacturer models for the 2N2222A, BSS138 (onsemi and Fairchild) and 1N5822. "
              "Deck 04 (heated probe) covered a sensor we did not fit.",
              ["Deck", "Result", "Verdict", "What it changed"], rows, [38, 72, 22, 72])


def power_table():
    rows = [
        ["12 V (bench supply)", "fan", "330 mA", "330 mA", "Arctic data sheet"],
        ["", "LM2596 input (for the 5 V rail, 70 % efficient)", "29 mA", "93 mA", "calculated"],
        ["", "total", "359 mA", "423 mA", "36 % and 42 % of the 1 A limit"],
        ["5 V (LM2596)", "LCD logic + backlight", "31.5 mA", "123 mA", "backlight dominates; measure yours"],
        ["", "HX711 + load-cell bridge", "6.0 mA", "6.5 mA", "data sheet, ~1 kΩ bridge"],
        ["", "pull-ups, backpack, divider", "1.1 mA", "4.5 mA", "calculated"],
        ["3.3 V (ESP32 regulator)", "ESP32 at 240 MHz, radio off", "30 mA", "68 mA", "Espressif data sheet"],
        ["", "power LED, 2 × BMP180, MPU6050, NTC, pull-ups", "8 mA", "13 mA", "data sheets"],
        ["USB port", "3.3 V rail + USB-serial chip + regulator", "63 mA", "117 mA", "limit 500 mA"],
    ]
    table_png("tbl_power_budget", "Power budget (as built)", "Typical and worst-case current on each supply.",
              ["Supply", "Load", "Typical", "Maximum", "Basis"], rows, [36, 66, 22, 22, 56], bold_first=True)


def wokwi():
    rows = [
        ["Fan PWM", "25.000 kHz (median period 40.000 µs over 466 739 periods); duty ramps 0 % to 50 % at the designed 20 %/s", "pass"],
        ["Tach", "mock fan at 100 Hz read as 3000 rpm (2 pulses per turn)", "pass"],
        ["HX711 timing", "every read exactly 25 clock pulses; with 5 µs pulses some came out at 4.53 µs, so we changed to 6 µs "
         "(5.76 µs minimum, 7.23 µs maximum, far below the 50 µs power-down limit)", "fixed"],
        ["Drag steps", "mock HX711 producing the predicted cube drag at 4.00 m/s, 5.00 m/s and 6.27 m/s: read 311.8, 475.0 and 749.8 counts "
         "against 307.3, 480.1 and 755.0 expected; 0 protocol errors", "pass"],
        ["Logger", "replaying the simulated log, the step analysis recovered 1.40 mN, 2.20 mN and 3.40 mN", "pass"],
        ["Fault cases", "NTC open (flag 0x0210), MPU6050 removed, tach stalled (TACH_FAULT), LCD and HX711 missing (tare waits)", "pass"],
        ["NTC reading", "Wokwi's ADC model adds about 142 mV of offset and 4 % gain error, so a simulated 24 °C read as 18.2 °C; the maths were "
         "checked separately, and on hardware the NTC read 0.3 °C to 1.5 °C above the BMP180", "note"],
        ["Boot behaviour", "Wokwi shows an undriven pin as high, so it could not reproduce the fan running flat out during reset; "
         "SPICE deck 01 caught that instead", "limit"],
    ]
    table_png("tbl_wokwi_checks", "Firmware in the Wokwi simulator, before the hardware arrived",
              "ESP32 simulation with custom mock chips for the HX711, fan tach and pressure sensor; timing from Wokwi's logic analyser.",
              ["Check", "Result", "Verdict"], rows, [30, 150, 20])



def limitations():
    rows = [
        ["One calibration mass, not weighed (1.00 g from the slicer)", "forces up to 25 % low, air speed up to 12 % low",
         "relied on results that need no scale: sphere-to-cube ratio 0.39, drag proportional to (fan speed)², drag-coefficient trend", "weigh the masses; 3- to 5-point calibration"],
        ["No Pitot tube or anemometer", "air speed (6.1 ± 0.4) m/s rests on textbook drag coefficients",
         "two-body method; checked against CFD (6.19 m/s) and the loss model (6.35 m/s)", "Pitot-static tube + differential pressure sensor"],
        ["Balance box leaks through its cable hole", "pressure pair sees only 0.39 of the dynamic pressure, ±40 % scatter",
         "constant refitted to K[[sub]]p[[/sub]] = 0.37; used as a cross-check only", "seal the box, refit K[[sub]]p[[/sub]]"],
        ["Zero drift (0.7 mN in minutes) and fan vibration (0.41 mN per reading)", "single readings unreliable",
         "step method, 20 s windows, 11 switches: standard error 0.09 mN", "isolate the fan; warm up 15 min"],
        ["Sting drag 0.60 mN, measured from 4 noisy steps (0.22 mN to 1.09 mN)", "cube-alone and sphere-alone values uncertain",
         "two-body method cancels the sting; predicted sting share 0.65 mN agrees", "sting shroud"],
        ["Fan speed set only by the supply voltage (PWM pin unconnected)", "4 speeds, 3.9 m/s to 6.1 m/s",
         "voltage steps, never below 7 V", "PWM driver (already designed)"],
        ["Reynolds number only 3000 to 4600", "small-scale regime; no drag crisis",
         "sharp-edged cube as the main body: its drag coefficient barely depends on Re", "bigger model, stronger fan"],
        ["Blockage 4.1 % (cube + sting), uncorrected", "drag coefficients a few per cent high", "kept models small", "apply a blockage correction"],
        ["Every joint glued", "load cell, P03 and P08 can never come out", "HX711 and second pod outside the box; stops reachable through the cover and the S2 / S3 holes", "bolt the flanges as designed"],
        ["No 100 µF capacitor; loose GPIO33 jumper", "USB drops at fan plug-in; corrupt HX711 words",
         "firmware rejects bad words and re-syncs the LCD; plug the fan in firmly", "fit the capacitor; soldered board"],
        ["Flow quality never measured", "uniformity known only from CFD (0.8 %)", "", "hot-wire traverse"],
        ["NTC uncalibrated; BMP180 absolute accuracy about ±1 hPa", "density uncertainty about 0.2 %",
         "BMP180 used for density; pressure differences only", "two-point NTC calibration"],
    ]
    table_png("tbl_limitations", "Limitations, what they do to the results, and how we handled them",
              "Every limitation we know of in the finished tunnel and its data.",
              ["Limitation", "Effect on our results", "How we worked around it", "How to fix it"], rows, [50, 44, 62, 44], bold_first=False)


def improvements():
    rows = [
        ["Weigh the masses, 3- to 5-point calibration", "±25 % force scale", "scale uncertainty from 25 % to about 1 %", "low"],
        ["Pitot-static tube + ±125 Pa differential sensor", "air speed inferred from textbook values", "air speed measured to about 1.5 %", "low to medium"],
        ["Sting shroud (fixed tube round the sting)", "sting drag 0.6 mN and its uncertainty", "sting no longer measured", "low"],
        ["Fan on rubber mounts or its own stand", "fan-on noise 0.41 mN per reading", "towards the fan-off 0.20 mN", "low"],
        ["PWM driver (2N2222A, 1 kΩ, 10 kΩ)", "speed only by supply voltage", "automatic sweep 1.2 m/s to 6 m/s, Re ≈ 900 to 4600", "low"],
        ["100 µF capacitor + soldered board", "USB drops, loose jumpers", "reliable long runs", "low"],
        ["Seal the box, refit K[[sub]]p[[/sub]]", "pressure pair 0.39 q, ±40 %", "a real second air-speed method", "low"],
        ["15.6 mm cube (5 % blockage)", "Re 4600", "Re ≈ 6000 at 6.1 m/s, 1.7 × the drag", "low"],
        ["High-static-pressure 120 mm fan", "Re 4600, drag 4 mN", "about 10 m/s to 13 m/s, Re ≈ 8000 to 10 000", "medium (fan, 1 A to 3 A supply)"],
        ["100 g load cell", "resolution at low speed", "about 10 × the counts per newton", "medium (new mounts)"],
        ["Rounded or 4° diffuser, curved contraction", "diffuser stall, wall losses", "a few per cent more speed, more uniform flow", "medium (new cut)"],
        ["140 mm fan with an 85 mm test section", "tunnel size", "17 mm model, Re ≈ 6500 at 6 m/s", "high (new tunnel)"],
        ["Hot-wire traverse of the test section", "flow quality known only from CFD", "measured uniformity and turbulence level", "medium (borrow a probe)"],
    ]
    table_png("tbl_improvements", "Improvements we could not make, with rough numbers",
              "Reynolds number = air speed × model size / kinematic viscosity, with a kinematic viscosity of 1.58 × 10[[sup]]" + M + "5[[/sup]] m²/s (air at 27 °C). "
              "Gains are estimates from our own data and models.",
              ["Improvement", "What it fixes", "Expected gain", "Effort"], rows, [58, 46, 62, 34], bold_first=False)


def wire_rows():
    """Every wire of the finished tunnel: (section start indexes, rows of [wire, from, to, wire type])."""
    G, rows = [], []

    def sec(t):
        G.append(len(rows))
        rows.append([t, "", "", ""])
    sec("Rails and grounds")
    rows += [
        ["W1", "ESP32 3V3 pin (bottom board c24)", "top board outer + rail (3.3 V)", "M-M jumper"],
        ["W2", "ESP32 GND pin (top board f36)", "top board outer − rail (GND)", "U-link"],
        ["W3", "top board outer − rail", "top board middle − rail (joins the 3.3 V and 5 V grounds)", "U-link"],
        ["W4, W5", "each used rail, left half", "same rail, right half (bridge the mid-board break)", "U-links"],
        ["W6, W7", "LM2596 OUT+, OUT" + M, "middle + rail (5 V), middle − rail", "M-F jumpers"],
        ["W8, W9", "LM2596 IN+, IN" + M, "bench supply +, " + M, "red / black silicone wire"],
        ["W10, W11", "fan pin 2 (+12 V), pin 1 (GND)", "bench supply +, " + M + " (W10 is the lead you pull to stop the fan)", "crocodile leads"],
        ["C1", "100 µF 25 V capacitor", "across the supply terminals, + to + (recommended)", ""],
    ]
    sec("Fan speed")
    rows += [
        ["W12", "fan pin 3 (tach)", "top board c2", "M-F jumper"],
        ["R3", "10 kΩ resistor", "3.3 V rail to a2", ""],
        ["W13", "ESP32 GPIO27 / D27 (top f32)", "b2", "jumper"],
        ["W14", "ESP32 GPIO34 / D34 (top f26)", "GND rail (input not used, tied low)", "jumper"],
    ]
    sec("Level converter (top board, columns 12 to 17: LV4 12, LV3 13, GND 14, LV 15, LV2 16, LV1 17; HV side opposite)")
    rows += [
        ["W15 to W18", "converter LV, GND (low side) / HV, GND (high side)", "3.3 V rail, GND / 5 V rail, GND", "U-links"],
    ]
    sec("I²C bus 1: BMP180 no. 1, MPU6050, LCD")
    rows += [
        ["W19, W20", "ESP32 GPIO21 / D21 (bottom c34), GPIO22 / D22 (bottom c37)", "top e18 (SDA column), top e11 (SCL column)", "M-M jumpers"],
        ["W21, W22", "SDA column a18, SCL column a11", "converter LV1 (a17), LV4 (a12)", "U-links"],
        ["W23 to W26", "BMP180 no. 1: VIN, GND, SCL, SDA", "3.3 V, GND, b11, b18", "about 500 mm"],
        ["W27 to W30", "MPU6050: VCC, GND, SCL, SDA (XDA, XCL, AD0, INT open)", "3.3 V, GND, d11, d18", "about 350 mm"],
        ["W35 to W38", "LCD backpack: VCC, GND, SDA, SCL (LED jumper on)", "5 V, GND, converter HV1, HV4", "about 160 mm"],
    ]
    sec("I²C bus 2: BMP180 no. 2 on its own")
    rows += [
        ["W31 to W34", "BMP180 no. 2: VIN, GND, SDA, SCL", "3.3 V, GND, GPIO16 / RX2 (bottom c29), GPIO17 / TX2 (bottom c30)", "about 150 mm"],
    ]
    sec("Load cell")
    rows += [
        ["W39 to W42", "HX711: VCC, GND, DT, SCK", "5 V, GND, converter HV2, HV3", "about 190 mm"],
        ["W43, W44", "ESP32 GPIO33 / D33 (top f29), GPIO26 / D26 (top f31)", "converter LV2 (c16), LV3 (c13)", "jumpers"],
        ["(solder)", "load cell red, black, green, white", "HX711 E+, E" + M + ", A+, A" + M + " (B+, B" + M + " unused)", "cell's own wires"],
    ]
    sec("Temperature")
    rows += [
        ["R6, C4", "10 kΩ resistor; 100 nF capacitor", "3.3 V rail to column 56; column 56 to GND", ""],
        ["NTC", "thermistor leads", "d56 and GND rail", "about 460 mm"],
        ["W45", "ESP32 GPIO35 / D35 (top f27)", "c56", "jumper"],
    ]
    return G, rows


def wire_list():
    G, rows = wire_rows()
    table_png("tbl_wire_list", "Wire by wire: the finished tunnel",
              "Hole positions are those on our two boards. Our top board is turned round, so its columns count from right to left: the ESP32's "
              "VIN pin is in hole h37 and EN in h23. On the bottom board its 3V3 pin is in column 24 and D23 in column 38. If your boards sit "
              "any other way, wire by pin name (From / To columns).",
              ["Wire", "From", "To", "Wire type"], rows, [20, 70, 82, 30], group_rows=G,
              foot="Leave the ESP32's VIN pin unconnected: USB is its only supply. Keep 12 V off the breadboard. Leave every module's own "
                   "I²C pull-up resistors in place and add none.")


def wire_list_csv(path):
    """The same wire list as tbl_wire_list.png, as CSV (section, wire, from, to, wire type)."""
    import csv
    G, rows = wire_rows()
    section = ""
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["section", "wire", "from", "to", "wire_type"])
        for i, r in enumerate(rows):
            if i in G:
                section = r[0]
                continue
            w.writerow([section] + [x.replace(M, "-") for x in r])

if __name__ == "__main__":
    for fn in (laser, prints, bom, pins, rules, troubleshoot, constraints, loss_chart, loss_cases, cfd_grid,
               predicted_vs_measured, snr_table, spice, power_table, wokwi, limitations, improvements, wire_list):
        fn()
