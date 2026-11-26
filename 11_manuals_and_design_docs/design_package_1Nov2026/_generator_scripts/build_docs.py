"""Build the five ENR206 submission PDFs + two appendices. Numbers are taken from the R3.1/R3.2 package files."""
import csv, os, sys, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pdfkit import *  # noqa: F401,F403
from reportlab.lib.units import mm
from reportlab.platypus import Spacer, PageBreak, CondPageBreak, KeepTogether

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"<home>\Desktop\ENR206_Wind_Tunnel_R3_FINAL"
OUT = os.path.join(ROOT, "13_Professor_Submission", "ENR206_WindTunnel_Final_Design")
DIAG = os.path.join(HERE, "diagrams")
TMP = os.path.join(HERE, "tmp_img")
os.makedirs(OUT, exist_ok=True)
os.makedirs(TMP, exist_ok=True)
DRW = os.path.join(ROOT, "03_Drawings", "ENR206_R3.1_Simple_Drawings.pdf")
CALC = os.path.join(ROOT, "01_START_HERE", "ENR206_R3.1_Calculations_and_Simulations.pdf")

F = {
    "D1": os.path.join(DIAG, "D1_airpath_side_view.png"),
    "D2": os.path.join(DIAG, "D2_flow_conditioning_chain.png"),
    "D3": os.path.join(DIAG, "D3_electronics_block_diagram.png"),
    "D4": os.path.join(DIAG, "D4_force_balance.png"),
    "D5": os.path.join(DIAG, "D5_airspeed_pressure_pair.png"),
}
R = lambda *p: os.path.join(ROOT, *p)
iso = prep_image(R("02_CAD_Fusion", "Renders", "asm_iso.png"), TMP, crop="auto", dark_bg=True, max_px=1800, jpeg=True)
expl = prep_image(R("02_CAD_Fusion", "Renders", "asm_exploded.png"), TMP, crop="auto", dark_bg=True, max_px=1800, jpeg=True)
balr = prep_image(R("02_CAD_Fusion", "Renders", "det_inlet_iso.png"), TMP, crop="auto", dark_bg=True, max_px=1400, jpeg=True)
CFD = R("08_Simulations", "1_Airflow_and_Fan", "CFD", "figures")
fig01 = prep_image(os.path.join(CFD, "fig01_midplane_mean_velocity.png"), TMP, crop="auto", max_px=2000)
fig04 = prep_image(os.path.join(CFD, "fig04_test_section_uniformity.png"), TMP, crop="auto", max_px=2000)
fig05 = prep_image(os.path.join(CFD, "fig05_near_wall_separation_check.png"), TMP, crop="auto", max_px=2000)
fig07 = prep_image(os.path.join(CFD, "fig07_fan_operating_point.png"), TMP, crop="auto", max_px=1600)
PL = R("08_Simulations", "1_Airflow_and_Fan", "plots")
fan_sys = os.path.join(PL, "01_fan_vs_system_curve.png")
spd_pwm = os.path.join(PL, "02_speed_vs_pwm.png")
loss_bd = os.path.join(PL, "04_loss_breakdown.png")
mc_force = R("09_Build_Test_Calibrate", "plots", "measurement_chain_force.png")
spice_pwm = R("08_Simulations", "2_SPICE_circuit", "plots", "01_fan_pwm_waveforms.png")
spice_pwr = R("08_Simulations", "2_SPICE_circuit", "plots", "08_power_budget_12V.png")
wok_drag = R("08_Simulations", "3_Wokwi_firmware", "drag_steps_plot.png")
wok_lcd = prep_image(R("08_Simulations", "3_Wokwi_firmware", "screenshots", "R31_drag_step3_duty100_lcd_F_0.003498N.png"),
                     TMP, max_px=1400, jpeg=True)

NAMES = {
    1: "01_ENR206_Overview_and_Diagrams.pdf",
    2: "02_ENR206_Structure_Order_and_Dimensions.pdf",
    3: "03_ENR206_Components_and_Bill_of_Materials.pdf",
    4: "04_ENR206_Sensors_Fan_and_Electronics_How_It_Works.pdf",
    5: "05_ENR206_Simulation_Results.pdf",
    6: "06_Appendix_A_Full_Part_Drawings_52_Sheets.pdf",
    7: "07_Appendix_B_Full_Calculations_and_Simulation_Evidence.pdf",
}
path = lambda n: os.path.join(OUT, NAMES[n])

R32_NOTE = ("Drawn for R3.1 (31 Oct). Changed on 1 Nov (R3.2), sizes unchanged: wire fan guard R02 and the foam-tape "
            "gaskets dropped - flanges bolted dry with M3 × 12 at every joint and the outside seams taped; fan on "
            "M4 × 35; a second BMP280 in the balance box and a Ø2 mm static tap with a sealed pod (P10) on the settling chamber.")


# ===================================================================================== 01 overview
def doc1():
    s = cover("01", "Overview and diagrams",
              "Open-circuit suction wind tunnel with a 70 × 70 mm clear test section, sized with the method of the KTH "
              "thesis <i>Portable wind tunnel design</i> (Baydono &amp; Sleiman, 2024) for our 120 mm fan.",
              ["what the tunnel is and how the air moves through it (labelled, to-scale diagram)",
               "how the flow is kept smooth and laminar at the model",
               "the key numbers, the 3-D model, the project status and the reading order of the other PDFs"])
    s += [P("What it is", "h1"),
          P("A desktop wind tunnel that <b>pulls</b> room air through a straw honeycomb, two fine screens and a 4:1 "
            "contraction into a clear 70 × 70 × 140 mm test section, then out through a 5° diffuser and a 120 mm "
            "Arctic P12 Pro PC fan. A 12 mm cube (and a Ø13.5 mm sphere of the same frontal area) sits on a Ø2 mm sting "
            "in the middle of the test section. Its drag bends a 1 kg bar load cell in a sealed box under the floor; an "
            "HX711 24-bit ADC reads it. An ESP32 sets the fan speed from a knob, shows rpm and force on an LCD, and "
            "logs every sensor to a laptop at 10 Hz. The drag coefficient C<sub>d</sub> = 2F / (ρ v² A) comes from the "
            "force, the airspeed (measured by a pair of BMP280 pressure sensors) and the air density."),
          figure(F["D1"], "Figure 1 - The air path, side view to scale. All dimensions in millimetres (mm). Numbers (1)-(8) follow the air. Blue "
                          "lengths come from the thesis equations; each section also has a 3 mm flange at both ends."),
          P("Key numbers", "h1"),
          table([["Item", "Value", "Basis"],
                 ["Test section", "70 × 70 mm inside, 140 mm long, clear acrylic, removable lid", "thesis eq. 20-21 on the fan's Ø117 mm bore (area ratio 2.19, range 2-3)"],
                 ["Design speed", "5 m/s at about 77 % fan PWM", "thesis v<sub>3</sub>; 1-D fan/loss model"],
                 ["Full-speed airspeed", "6.27 m/s predicted (5.32-6.56 m/s over low/high loss cases); 3-D CFD 6.19 m/s", "fan curve vs tunnel losses; CFD"],
                 ["Speed range", "about 1.2 to 6.3 m/s (fan 600-3000 rpm)", "fan laws on the system curve"],
                 ["Flow quality at the model", "core speed uniform to 0.80 %, flow angle < 0.5°, laminar wall layer 2.3 mm thick", "3-D CFD; thesis eq. 26"],
                 ["Reynolds numbers at 5 m/s", "12 mm cube 3,900; straw cell ≈ 450 (laminar); duct 23,000", "ν = 1.52 × 10<super>-5</super> m²/s"],
                 ["Drag to measure (cube)", "0.54 mN at 2.5 m/s … 3.45 mN at 6.3 m/s (0.05-0.35 gram-force)", "C<sub>d</sub> 1.05, A = 144 mm²"],
                 ["Force resolution", "1 count = 4.6 µN; noise 25 counts; cube at 4 m/s = 307 counts (SNR 12 per sample)", "measurement-chain model"],
                 ["Overall size", "base 690 × 240 mm; overall 690 × 260 × 214 mm (L × W × H, the width includes the speed knob on the control panel); tunnel centreline 120 mm above the base", "CAD"],
                 ["Materials", "3 mm laser-cut acrylic (or MDF + acrylic windows), PETG / PLA 3-D prints, paper straws, fibreglass net", "thesis 5.4"],
                 ["Cost of bought parts", "about Rs 2,658 (Amazon Rs 1,744 + Robu Rs 864.69 + Rs 49 delivery)", "31-Oct order; rest owned / lab"]],
                [0.2, 0.47, 0.33]),
          CondPageBreak(90 * mm),
          P("How the flow is kept smooth and laminar", "h1"),
          img(F["D2"], 1.0),
          Spacer(1, 4)]
    s += bullets([
        "<b>Suction layout.</b> The fan is at the exit, so its swirl, blade wakes and motor vibration are downstream of the "
        "model. Every flow-conditioning element sits upstream, where the air is slow and quiet.",
        "<b>Honeycomb.</b> 529 paper straws (Ø5.4 mm bore, 38 mm long, L/D 7) fill the 140 × 140 mm inlet. The flow in each "
        "straw is laminar (Re ≈ 450 at 1.25 m/s), and the straws remove swirl and side-flow. Porosity 0.855 (thesis ≥ 0.8).",
        "<b>Settling length and screens.</b> A 70 mm settling chamber lets the straw wakes mix out. A second fibreglass "
        "screen at its end breaks the remaining eddies into small ones that decay quickly.",
        "<b>4:1 contraction (12°).</b> It speeds the air up four times, which cuts the mean-velocity variation about "
        "16× (1/CR²). CFD shows no separation at the contraction exit.",
        "<b>Test section.</b> The wall boundary layer stays laminar (Re<sub>x</sub> below 6 × 10<super>4</super> along the "
        "section even at full speed, far below transition at about 5 × 10<super>5</super>) and is only 2.3 mm thick at the model. The 3-D CFD "
        "gives a core uniform to 0.80 % over the central 42 × 42 mm, with resolved fluctuations below 0.5 % in the empty "
        "core. These are simulation estimates, to be checked once the tunnel is built.",
        "<b>Known compromise.</b> CFD shows reversed flow in the four corners of the 5° diffuser, behind the model. It "
        "costs a little pressure (included in the speed estimate), but it does not affect the test section."])
    s += [CondPageBreak(80 * mm), P("The 3-D model", "h1"),
          side_by_side([iso, expl], "Figure 2 - Fusion 360 model of the whole tunnel (left) and exploded view (right). The "
                                    "clear acrylic is shown transparent. The CAD is the R3.1 model of 31 Oct: the "
                                    "1 Nov changes (no fan guard, taped seams, second BMP280) are listed in PDF 02.", max_h=46 * mm),
          P("Status and next steps", "h1"),
          callout([P("<b>Design: final.</b> The design is frozen to the parts ordered on 31 Oct 2026. Every calculation, "
                     "drawing, laser file, 3-D print file, schematic and firmware build is ready, and the fan, airflow, "
                     "circuits and firmware have been simulated (PDF 05).", "box"),
                   P("<b>Build: next.</b> Nothing has been built or measured yet. All speeds, forces and noise figures are "
                     "predictions until the bench tests and the air acceptance test (pass if v ≥ 5.25 m/s at 100 % fan).", "box"),
                   P("<b>Still to close before or during the build:</b> caliper values of our 1 kg load cell (they set the "
                     "holes in printed parts P03 / P08); laser kerf and sheet thickness (test coupon first); straw wall "
                     "thickness; updating the CAD, wiring guide and schematic for the second BMP280 (firmware and logger "
                     "already done and compiled).", "box")], bg=colors.HexColor("#f0fdf4"), border=GREEN),
          P("Reading order", "h1"),
          table([["Next", "What it shows"],
                 ["02 Structure", "order of the sections, every dimension and its thesis equation, drawings, parts list, build order"],
                 ["03 Components", "every item used: bought (with prices), owned, laser-cut and 3-D printed"],
                 ["04 Sensors and fan", "what each component does and why it will work"],
                 ["05 Simulations", "fan/loss model, 3-D CFD, measurement chain, SPICE, Wokwi"],
                 ["06 / 07 Appendices", "all 52 A3 part drawings; the full calculation and simulation evidence"]],
                [0.22, 0.78])]
    build(path(1), s, "01 Overview and diagrams", "ENR206 wind tunnel - 01 Overview and diagrams")


# ===================================================================================== 02 structure
def doc2():
    p = path(2)
    s = cover("02", "Structure: order and dimensions",
              "The sections in the order the air meets them, with every size, the thesis equation it comes from, "
              "the drawings and the build order.",
              ["the order of the structure, inlet to fan, with inside sizes, lengths and positions",
               "the thesis equations with our numbers (sizes scaled from the 120 mm fan)",
               "dimensioned side / top drawing, exploded view, close-ups, parts list with the size of every part",
               "supports, joints and the build order"])
    s += [P("1. Order of the structure (air flows +X)", "h1"),
          P("<b>All dimensions in this document are in millimetres (mm)</b> unless another unit is given. X is measured from the inlet face along the flow; the duct centreline is 120 mm above the underside of the base. "
            "Each section is one box with a 3 mm flange at both ends; flanges are bolted together at the joints J1-J4."),
          table([["#", "Section", "Inside size (mm)", "Length (mm)", "X position (mm)", "Thesis rule", "Main parts"],
                 ["1", "Inlet mesh + retainer frame", "140 × 140 opening", "net", "0", "5.4", "M06 frame, fibreglass net 120 GSM (open area 0.64)"],
                 ["2", "Straw honeycomb", "fills 140 × 140", "38 (L/D 7)", "3-41", "eq. 4, 14-16", "529 paper straws Ø6 / Ø5.4 mm in a 23 × 23 pack; 4 corner stops M09"],
                 ["3", "Settling chamber", "140 × 140", "70", "3-73", "eq. 1, 31", "M07 top/bottom, M08 sides (Ø2 mm static tap at X 57 mm)"],
                 ["4", "Turbulence screen", "140 × 140", "net", "76 (joint J1)", "5.4", "2nd fibreglass net clamped between flanges M05"],
                 ["5", "Contraction", "140 → 70", "164.7", "79-243.7", "eq. 1-3 (CR 4, 12°)", "M10 top/bottom, M11 sides"],
                 ["6", "Test section", "70 × 70", "140", "249.7-389.7", "eq. 20-21, L = 2 × side", "M13 floor (Ø8 mm sting hole), M14 walls, M15 removable lid"],
                 ["", "- model on the sting", "12 mm cube / Ø13.54 mm sphere", "-", "centre X 319.7, Z 120", "model ≤ 0.8 × width", "P04 / P05 on the Ø2 × 48 mm sting M24"],
                 ["7", "Diffuser", "70 → 99.0", "165.7", "395.7-561.4", "eq. 18-19 (5°, AR 2)", "M16 top/bottom, M17 sides, M18 exit flange"],
                 ["8", "Fan plate + fan", "Ø117 opening", "3 + 25", "564.4-592.4", "eq. 20-21 (δ 2.19)", "M25 plate, Arctic P12 Pro 120 × 120 × 25 mm"],
                 ["-", "Balance box (under 6)", "67 × 117 × 79", "-", "286-353", "-", "M28 sides, M29 cover, M30 end plates: 1 kg cell, HX711, BMP280 #2"]],
                [0.03, 0.16, 0.13, 0.08, 0.13, 0.15, 0.32]),
          P("Supports: a three-piece 3 mm base (M01 220 mm + M02 320 mm + M03 150 mm = 690 × 240 mm, joined by two splice plates M04), "
            "five saddles under the duct (S1 at X 38 mm, S2/S3 at X 284.7 / 354.7 mm either side of the balance, S4 at X 478.5 mm, "
            "S5 under the fan at X 579.9 mm) and 12 rubber feet. Joints: 3 mm flanges bolted dry with M3 × 12 (M3 thread, 12 mm long) at every joint "
            "(32 bolts), outside seams wrapped with tape. The lid is held by 4 M3 screws into heat-set inserts so it can be "
            "opened to change the model.", "small"),
          CondPageBreak(110 * mm),
          P("2. Sizes from the thesis equations", "h1"),
          P("The test section is the largest 5 mm step whose fan area ratio (eq. 20) stays at least 2 on the fan's real Ø117 mm "
            "bore: 70 mm. Every other rule is a ratio of the test-section size, so the shape is the thesis design scaled down."),
          table([["Step (thesis eq.)", "Formula", "Thesis (200 mm)", "Ours (70 mm)", "Same ratio?"],
                 ["Test section (4.1)", "width ≥ model / 0.8; L = 2 × side", "200 × 200 mm, L 400 mm", "70 × 70 mm, L 140 mm", "yes"],
                 ["Inlet side (1)", "h = √(A<sub>c</sub> · CR), CR 4", "400 mm", "140 mm", "yes (2 × side)"],
                 ["Height step (2)", "h<sub>1</sub> = (h − √A<sub>c</sub>) / 2", "100 mm", "35.0 mm", "yes"],
                 ["Contraction length (3)", "L = h<sub>1</sub> / tan 12°", "470 mm", "164.7 mm", "yes"],
                 ["Settling length (31)", "L<sub>s</sub> = h / 2", "200 mm", "70 mm", "yes"],
                 ["Honeycomb length (4)", "L = 7 · D<sub>h</sub>", "103 mm (hex 14.7 mm)", "37.8 → 38 mm (straw bore 5.4 mm)", "same rule"],
                 ["Porosity (14-16)", "β = 1 − A<sub>walls</sub>/A ≥ 0.8", "0.81", "0.855", "pass"],
                 ["Diffuser length (18)", "L = D<sub>h1</sub>(√AR − 1)/(2 tan θ)", "337 mm (7°)", "165.7 mm (5°)", "5° chosen (safer)"],
                 ["Diffuser exit (19)", "h = √(D<sub>h1</sub>² · AR), AR 2", "283 mm", "99.0 mm", "yes"],
                 ["Fan area (20-21)", "A<sub>fan</sub> / A<sub>ts</sub> = δ, 2…3", "δ 2", "δ 2.19 on the Ø117 mm bore (2.31 on a Ø120 mm circle)", "pass"],
                 ["Speeds (22-25)", "v<sub>1</sub> = v<sub>2</sub> = A<sub>3</sub>v<sub>3</sub>/A<sub>2</sub>; v<sub>4</sub> = A<sub>3</sub>v<sub>3</sub>/A<sub>4</sub>", "1.25 / 5 / 2.5 m/s", "1.25 / 5 / 2.5 m/s", "yes"],
                 ["Boundary layer (26)", "δ<sub>95</sub> = 5x / √(Ux/ν)", "-", "2.31 mm at the model", "small vs 70 mm"]],
                [0.2, 0.28, 0.16, 0.22, 0.14]),
          P("Lengths in mm, speeds in m/s; porosity, δ and AR are ratios (no unit). Source: paper_design.py (equations in thesis numbering) and the thesis Appendix A/B.", "small"),
          PageBreak(),
          sheet(DRW, 1, "Figure 1 - Drawing sheet 2: whole tunnel, side and top views, scale 1:3 on A3 (vector: zoom in "
                        "for detail). All dimensions in millimetres (mm). " + R32_NOTE, p, heading="3. Dimensioned drawing (side and top views)"),
          sheet(DRW, 2, "Figure 2 - Drawing sheet 3: exploded assembly with item balloons. All dimensions in millimetres (mm). " + R32_NOTE, p,
                heading="4. Exploded view with the item list"),
          sheet(DRW, 4, "Figure 3 - Drawing sheet 5. All dimensions in millimetres (mm). A: the force balance (sting through a Ø8 mm floor hole into the clamp on "
                        "the load cell's free end; 0.1 mm overload stops). B: test section with the removable lid and probe "
                        "ports. C: inlet mesh, straws and corner stops. D: fan plate. " + R32_NOTE, p,
                heading="5. Close-ups: force balance, test section, inlet, fan"),
          sheet(DRW, 5, "Figure 4 - Drawing sheet 6: parts list 1/2 (laser-cut M-parts with L × W × T in mm, 3-D printed P-parts, "
                        "bought / owned R-parts). R02 (fan guard) is no longer used.", p,
                heading="6. Parts list with the size of every part"),
          sheet(DRW, 6, "Figure 5 - Drawing sheet 7: parts list 2/2 (fasteners and consumables; sizes in mm). Changed on 1 Nov: F01 / "
                        "F02 become 32 × M3 × 12 at all joints; F05 is M4 × 35; C01 foam tape dropped (seams taped with C08).", p),
          CondPageBreak(120 * mm),
          P("7. Build order", "h1")]
    s += numbered([
        "<b>Check fit.</b> Measure the sheet thickness and cut the kerf coupon (a 3 mm tab must slide into a 3.2 mm slot). "
        "Measure one straw wall (6 mm straws are kept up to a 0.5 mm wall). Measure the load cell (hole spacing, end distance, "
        "thread) and enter the values so the P03 / P08 print files are regenerated.",
        "<b>Laser cut and print.</b> 9 A3 nests in 3 mm acrylic (or MDF + 2 acrylic windows); print P04-P15.",
        "<b>Base.</b> Lay the three base plates flat, glue and bolt the two splice plates, glue saddles S1, S4, S5, stick on "
        "the 12 feet.",
        "<b>Boxes.</b> For each section glue the walls to one flange, square them, add the other flange. The test-section "
        "lid is not glued (4 lid blocks + inserts).",
        "<b>Straws and screens.</b> Glue the 4 corner stops 38 mm from the inlet face, cut 529 straws to 38 mm, push the "
        "23 × 23 pack in from the inlet; fit the inlet mesh + retainer at the front and the second mesh at joint J1.",
        "<b>Balance (before S2 / S3).</b> Bolt P03 and P13 to base M02, screw the cell (on its side, along Y) to P03, fit "
        "P08 on its free end, set both stop screws 0.1 mm from P08 with an 80 gsm paper gauge. Fit the HX711 and BMP280 #2 "
        "inside the +Y wall, then S2 / S3, the end plates and the sides.",
        "<b>Join and fan.</b> Bolt the sections dry with M3 × 12 and tape every outside seam. Lay the duct in the saddles, "
        "push the sting down through the Ø8 mm hole into P08 (3 mm gap all round), fit the M29 cover. Fan to M25 with "
        "4 × M4 × 35, then M25 to M18 with 8 × M3 × 12. Glue the BMP280 #1 pod airtight over the Ø2 mm tap.",
        "<b>Electronics.</b> 12 V side on the perfboard (jack, fuse, diode, switch), buck set to 5.00 V before loads, then "
        "the rest pin by pin from the wiring guide; flash the firmware.",
        "<b>Air acceptance test.</b> 30 s off / 30 s at 100 % / 30 s off; read v from the BMP280 pair: pass if ≥ 5.25 m/s.",
        "<b>Calibrate and test.</b> Bench tests B1-B6 (noise, force calibration over the pulley with 0.1-5 g masses, PWM "
        "sweep, NTC, pressure pair), then the test matrix: sting alone, cube, sphere, each duty as an off / on / off bracket, "
        "3 repeats."])
    build(p, s, "02 Structure: order and dimensions", "ENR206 wind tunnel - 02 Structure, order and dimensions")


# ===================================================================================== 03 BOM
DESC = {
    "A01": ("Arctic P12 Pro 120 mm PWM fan (ACFAN00305A)", "drives the air (suction); tach gives rpm"),
    "A02": ("Paper straws 6 × 200 mm, pack of 200", "honeycomb: 529 cells × 38 mm (106 straws)"),
    "A03": ("120 GSM fibreglass net, 1.22 × 0.91 m", "inlet mesh + turbulence screen (open area 0.64)"),
    "A06": ("12 V 2 A adapter, 5.5 × 2.1 mm", "main power"),
    "A07": ("LM2596 buck converter", "5 V rail (2nd for the optional servo)"),
    "A08": ("BMP280 6-pin, pack of 2", "air density + airspeed pressure pair"),
    "R01": ("DC jack screw-terminal pair", "power inlet"),
    "R02": ("1 A 5 × 20 mm fuse", "F1 + 2 spares"),
    "R03": ("PCB 5 × 20 mm fuse holder with lid", "holds F1"),
    "R04": ("1N5822 Schottky diode", "reverse-polarity protection"),
    "R05": ("KCD1-101 rocker switch", "main switch / hard stop"),
    "R06": ("4-ch bidirectional level converter", "3.3 V ↔ 5 V for LCD and HX711"),
    "R07": ("2N2222A transistor", "fan PWM driver"),
    "R08": ("1 kΩ metal-film resistor", "driver base resistor"),
    "R09": ("10 kΩ metal-film resistor", "base pull-down, tach pull-up, NTC divider"),
    "R10": ("4.7 kΩ metal-film resistor", "spare / optional pull-ups"),
    "R11": ("47 kΩ metal-film resistor", "heated-probe divider (option)"),
    "R12": ("Murata 0.1 µF capacitor", "ADC input filters"),
    "R13": ("Rubycon 100 µF 25 V capacitor", "12 V bulk capacitor"),
    "R14": ("10 kΩ potentiometer", "fan-speed knob"),
    "R15": ("MF58 10 kΩ B3950 NTC thermistor", "air temperature"),
    "R16": ("INA219 module (0.1 Ω shunt)", "fan voltage, current, power"),
    "R17": ("1 × 40 pin header", "perfboard connections"),
    "R18": ("5 × 7 cm perfboard", "12 V side board"),
    "R19": ("M-F jumpers 30 cm × 40", "sensor leads"),
    "R20": ("M-M jumpers 20 cm (2 × 20)", "breadboard wiring"),
    "R21": ("22 AWG U-link kit, 140 pcs", "breadboard links"),
    "R22": ("Silicone wire 22 AWG red", "12 V leads"),
    "R23": ("Silicone wire 22 AWG black", "12 V leads"),
    "R24": ("M3 × 6 brass heat-set inserts × 25", "lid screws, stop screws"),
}


def order_rows():
    rows = list(csv.DictReader(open(os.path.join(ROOT, "99_Source_Files", "tools", "order", "order_31oct.csv"),
                                    encoding="utf-8", errors="replace")))
    am, ro = [], []
    for r in rows:
        if r["status"] != "TO ORDER":
            continue
        d, use = DESC[r["id"]]
        q = r["qty"] + ("" if r["unit"] in ("", "pcs", "pc") else " " + r["unit"])
        line = [r["id"], d, q, "%.2f" % float(r["line_total_inr"]), use]
        (am if r["vendor"].startswith("Amazon") else ro).append(line)
    return am, ro


def doc3():
    am, ro = order_rows()
    tot_a = sum(float(x[3]) for x in am)
    tot_r = sum(float(x[3]) for x in ro)
    s = cover("03", "Components and bill of materials",
              "Every item the tunnel uses: what we bought on 31 Oct 2026, what we already own, and what we make "
              "ourselves (laser-cut and 3-D printed).",
              ["cost summary", "bought parts (Amazon and Robu) with listing prices and what each one is for",
               "owned parts and lab materials", "the laser-cut and 3-D printed parts, fasteners, and the tools we borrow"])
    s += [P("Cost summary", "h1"),
          table([["Source", "Lines", "Amount (Rs)"],
                 ["Amazon.in (free delivery)", str(len(am)), "%.2f" % tot_a],
                 ["Robu.in", str(len(ro)), "%.2f" % tot_r],
                 ["Robu delivery", "-", "49.00"],
                 ["Total cash spend", "", "%.2f" % (tot_a + tot_r + 49)]],
                [0.6, 0.15, 0.25], align_right_cols=(1, 2), bold_last=True),
          P("Prices are the listing prices seen on 31 Oct 2026 (not yet the invoices). Everything else is owned by the team "
            "or comes from the Tinkering Lab. Dropped to save cost on 1 Nov: the 120 mm wire fan guard (Rs 90) and the foam "
            "gasket tape (Rs 186). Not needed: an anemometer, because the second BMP280 measures the airspeed.", "small"),
          P("Bought - Amazon.in", "h1"),
          table([["#", "Item", "Qty", "Rs", "Used for"]] + am, [0.06, 0.38, 0.1, 0.09, 0.37], align_right_cols=(3,)),
          P("Bought - Robu.in", "h1"),
          table([["#", "Item", "Qty", "Rs", "Used for"]] + ro, [0.06, 0.38, 0.1, 0.09, 0.37], align_right_cols=(3,)),
          P("Already owned (no cost)", "h1"),
          table([["Item", "Used for"],
                 ["1 kg bar load cell, 80 × 12.7 × 12.7 mm (red E+, black E−, green S+, white S−)", "drag force on the model"],
                 ["HX711 load-cell amplifier module (24-bit)", "reads the load cell"],
                 ["ESP32 DevKit V1 (30-pin, micro-USB)", "controller and data logger"],
                 ["16 × 2 LCD with PCF8574 I2C backpack", "shows rpm, duty and force"],
                 ["GY-521 MPU6050", "fan vibration monitor (optional)"],
                 ["830-point breadboard, micro-USB data cable", "wiring, link to the laptop"],
                 ["M3 / M4 screws, nuts, washers", "M3 × 12: 44, M3 × 10: 8, M3 × 8: 4, M4 × 12: 4, M4 × 35: 4; 58 M3 nuts, 70 M3 washers"],
                 ["Ø2 mm steel / brass rod", "the sting (cut to 48 mm)"],
                 ["Acrylic cement, CA glue, hot glue; masking / electrical tape; Blu-Tack", "assembly; tape seals every flange seam"],
                 ["12 rubber feet Ø15 × 6 mm", "under the base"],
                 ["Thread, small masses 0.1-5 g, 80 gsm paper", "force calibration; 0.1 mm stop gauge"],
                 ["SG90 servo (optional)", "not used in the base build"]],
                [0.55, 0.45]),
          P("Lab material and tools (borrowed)", "h1"),
          table([["Item", "Note"],
                 ["3 mm clear cast acrylic, 10 A3 sheets (or 10 MDF + 1 acrylic for the windows)", "9 nests + 1 spare / kerf coupon"],
                 ["CO<sub>2</sub> laser cutter (bed ≥ 400 × 300 mm) and FDM 3-D printer", "Tinkering Lab"],
                 ["Digital multimeter, calipers, soldering iron", "buck at 5.00 V, adapter polarity, straw wall, kerf"],
                 ["Calibration masses (or coins weighed on a 0.01 g scale)", "force calibration B2"]],
                [0.6, 0.4]),
          CondPageBreak(100 * mm),
          P("Made by us - laser-cut parts (3 mm sheet)", "h1"),
          P("Acrylic build: 26 parts, 45 pieces, 0.55 m² of sheet, 26.8 m of cut on 9 A3 nests. Sizes are L × W × T in mm.", "small"),
          table([["ID", "Part", "Qty", "Size (mm)"],
                 ["M01 / M02 / M03", "Base segments A / B / C", "1 each", "220 / 320 / 150 × 240 × 3"],
                 ["M04", "Base splice plate", "2", "50 × 180 × 3"],
                 ["M05", "Flange 140 (settling / contraction)", "3", "176 × 176 × 3"],
                 ["M06", "Inlet retainer frame", "1", "176 × 176 × 3"],
                 ["M07 / M08", "Settling chamber top-bottom / side", "2 / 2", "70 × 146 / 70 × 140"],
                 ["M09", "Straw corner stop", "4", "12 × 12 × 3"],
                 ["M10 / M11", "Contraction top-bottom / side", "2 / 2", "168.34 × 146 / 168.34 × 140"],
                 ["M12", "Flange 70 (test-section joints)", "4", "106 × 106 × 3"],
                 ["M13", "Test-section floor (Ø8 mm sting hole)", "1", "140 × 76 × 3"],
                 ["M14", "Test-section side wall", "2", "140 × 70 × 3"],
                 ["M15", "Test-section removable lid (window, probe ports)", "1", "139 × 104 × 3"],
                 ["M16 / M17", "Diffuser top-bottom / side", "2 / 2", "166.34 × 104.99 / 166.34 × 98.99"],
                 ["M18", "Flange 99 (diffuser exit)", "1", "147 × 147 × 3"],
                 ["M19-M22", "Saddles: settling / test section (2) / diffuser / fan", "5", "173 × 77, 104 × 104, 118.5 × 98.75, 144 × 85"],
                 ["M23", "Control panel (LCD, knob, rocker)", "1", "180 × 90 × 3"],
                 ["M25", "Fan mounting plate (Ø117 mm opening)", "1", "147 × 147 × 3"],
                 ["M28 / M29 / M30", "Balance box side / cover / end plate", "2 / 1 / 2", "67 × 79 / 73 × 46.7 / 33 × 79"],
                 ["M24", "Sting rod (from Ø2 mm rod)", "1", "Ø2 × 48"]],
                [0.17, 0.43, 0.1, 0.3]),
          P("Made by us - 3-D printed parts", "h1"),
          table([["ID", "Part", "Qty", "Material", "Purpose"],
                 ["P03", "Load-cell pedestal (fixed end)", "1", "PETG", "holds the cell; holes follow the caliper values (on hold until measured)"],
                 ["P04", "Model A - cube 12 mm", "1", "PLA", "test model (A = 144 mm²)"],
                 ["P05", "Model B - sphere Ø13.54 mm", "1", "PLA", "same frontal area as the cube"],
                 ["P06", "Probe port collar", "2", "PETG", "NTC through the lid"],
                 ["P07", "Lid screw block", "4", "PETG", "lid fixing with heat-set inserts"],
                 ["P08", "Sting clamp (cell free end)", "1", "PETG", "joins the sting to the cell (on hold until measured)"],
                 ["P10", "BMP280 pod (sealed)", "1", "PETG 100 %", "over the Ø2 mm static tap (R3.2)"],
                 ["P11", "Control panel bracket", "2", "PETG", "holds M23"],
                 ["P12", "Lid port plug", "1", "PETG", "closes the Ø12 mm lid port"],
                 ["P13", "Overload-stop frame", "1", "PETG", "0.1 mm stops protect the cell"],
                 ["P14 / P15", "Calibration pulley bracket / Ø24 mm pulley", "1 / 1", "PETG / PLA", "force calibration in place"]],
                [0.09, 0.3, 0.07, 0.13, 0.41])]
    build(path(3), s, "03 Components and bill of materials", "ENR206 wind tunnel - 03 Components and bill of materials")


# ===================================================================================== 04 sensors / fan / electronics
def doc4():
    s = cover("04", "Sensors, fan and electronics: how it works",
              "What each component does, where it sits, and why it will work with the fan, the load cell and the "
              "sensors we are using, with the numbers behind each claim.",
              ["electronics block diagram", "a table of every component: its job, location and why it works",
               "the fan: is it strong enough for this tunnel?", "the drag balance: can a 1 kg load cell see millinewtons?",
               "airspeed without an anemometer (BMP280 pair)", "what every sensor sees at each fan step"])
    s += [P("1. The system in one picture", "h1"),
          figure(F["D3"], "Figure 1 - Electronics block diagram. The fan has its own 12 V branch through the INA219; the "
                          "ESP32 runs from the laptop USB; 3.3 V sensors share one I2C bus; the LCD and HX711 run at 5 V "
                          "through the level converter."),
          P("2. Every component: job, location and why it works", "h1"),
          table([["Component", "What it does", "Where", "Why it will work"],
                 ["<b>Arctic P12 Pro</b> 120 mm PWM fan (12 V, 0.33 A, 600-3000 rpm)", "pulls the air through the tunnel; PWM sets the speed; tach gives rpm",
                  "exit, on plate M25 (X 567-592 mm)", "needs 51.9 cfm at 9.3 Pa for 5 m/s; it gives 30.6 Pa at that flow (3.3× margin) → 6.27 m/s at full speed (CFD 6.19). Area ratio 2.19 is inside the thesis 2-3."],
                 ["<b>1 kg bar load cell</b> + <b>HX711</b> (gain 128, 10 SPS)", "measures the drag on the model through the Ø2 mm sting",
                  "sealed box under the test-section floor, cell along Y at X 319.7 mm", "1 count = 4.6 µN; noise 25 counts; the cube at 4 m/s gives 307 counts (SNR 11.9 per sample, 71 with a 30 s off/on/off bracket). Target SNR ≥ 5: pass."],
                 ["<b>BMP280 #1</b> (0x76)", "settling-chamber static pressure and air temperature",
                  "sealed pod over a Ø2 mm wall tap, X 57 mm", "gives p and T for density (u(ρ)/ρ = 0.20 %) and the upstream half of the airspeed pair"],
                 ["<b>BMP280 #2</b> (0x77)", "test-section static pressure", "inside the sealed balance box (open to the test section only through the Ø8 mm sting hole)",
                  "Δp = 1.3-24.5 Pa from 10 to 100 % fan; every 10 % step is resolved; v to ±4.5 % (1σ)"],
                 ["<b>INA219</b> (0.1 Ω shunt)", "fan voltage, current and power", "base, X 462-488 mm, 12 V fan branch",
                  "current changes 6-66 mA per 10 % step against < 2.3 mA noise: every step resolved"],
                 ["<b>NTC 10 kΩ B3950</b>", "air temperature (for density and viscosity)", "through the lid, X 274.7 mm, bead 22 mm below",
                  "36.7 mV/K; 2-point calibration brings it to ±0.3 °C (uncalibrated ±4.9 °C)"],
                 ["<b>MPU6050</b> (optional)", "vibration of the fan saddle", "saddle S5, X 585 mm",
                  "a monitor only: above ~40 % duty the vibration is above its 7.4 mg noise floor"],
                 ["<b>2N2222A</b> + 1 kΩ / 10 kΩ", "25 kHz PWM into the fan's pin 4 (open collector)", "12 V perfboard",
                  "SPICE: fan input pulled to 16.6 mV (< 0.8 V needed); clean edges"],
                 ["<b>ESP32 DevKit V1</b>", "fan control, start interlock, reads all sensors at 10 Hz, CSV over USB", "breadboard beside the test section",
                  "firmware compiles (354,743 B, 27 % flash); tested in Wokwi against mock sensors: all 16 test cases pass"],
                 ["<b>LCD 16×2, knob, rocker</b>", "local display and control; rocker = hard stop", "control panel on the +Y edge",
                  "fan stays off until the knob is turned to zero once (interlock, tested)"],
                 ["<b>Power</b>: 12 V 2 A, 1 A fuse, 1N5822, LM2596 → 5.00 V", "supply, protection, 5 V rail", "perfboard + base",
                  "normal load 360 mA (36 % of the fuse); fan node 11.5 V (10.6 V worst case) > 10 V"]],
                [0.18, 0.21, 0.22, 0.39]),
          CondPageBreak(150 * mm),
          P("3. The fan: is it strong enough?", "h1"),
          P("The fan curve was read exactly from Arctic's own spec sheet (vector graphics, not traced by eye). The tunnel's "
            "pressure loss was added up part by part (inlet, mesh, straws, screen, contraction, walls, model, diffuser, fan "
            "plate) for a low, a best and a high estimate, including leakage and a fan-inlet penalty. Where the fan curve "
            "meets the tunnel curve is the operating point."),
          figure(fan_sys, "Figure 2 - Fan curves at four speeds against the tunnel's system curve (red band = low-high "
                          "loss estimate). Full speed meets the best-estimate curve at 66.4 cfm → 6.27 m/s in the test section.", width=0.82),
          table([["Loss case", "Loss at 5 m/s", "Full-speed test-section speed", "Margin over 5 m/s", "5 m/s needs"],
                 ["low", "7.9 Pa", "6.56 m/s", "+31 %", "2307 rpm, 73 % PWM"],
                 ["best estimate", "9.3 Pa", "6.27 m/s", "+25 %", "2410 rpm, 77 % PWM"],
                 ["high (+5 % leak, +15 % inlet penalty)", "19.1 Pa", "5.32 m/s", "+6 %", "2828 rpm, 93 % PWM"],
                 ["3-D CFD (1.0 mm grid)", "11.8 Pa", "6.19 m/s", "+24 %", "2440 rpm, 78 % PWM"]],
                [0.3, 0.14, 0.22, 0.14, 0.2]),
          P("Why it works: the fan curve is steep near free delivery, so even 2× or 3× the best-estimate loss still gives "
            "5.58 or 5.02 m/s. The acceptance test after assembly checks it for real (pass ≥ 5.25 m/s at 100 %).", "small"),
          CondPageBreak(120 * mm),
          P("4. The drag balance: can a 1 kg cell see millinewtons?", "h1"),
          side_by_side([F["D4"]], "Figure 3 - Section through the balance, looking downstream. The cell lies on its side along "
                                  "Y; drag on the model (into the page) bends its free end in X.", max_h=95 * mm)]
    s += bullets([
        "<b>Sensitivity.</b> With 1.0 mV/V (to be confirmed from the label) and 4.3 V excitation the HX711 at gain 128 gives "
        "218,982 counts per newton: one count is 4.6 µN (0.0005 gram-force).",
        "<b>Noise.</b> HX711 input noise plus bridge thermal noise: 25 counts rms per 10 Hz sample with the fan off "
        "(0.012 gram-force). Bench test B1 checks it stays ≤ 60 counts with the fan running.",
        "<b>Signal.</b> The cube's drag at 4 m/s is 1.40 mN = 307 counts, so SNR 11.9 for a single sample, 60 for the "
        "2.5 s rolling mean, 71 for a 30 s off / on / off step. The sphere has about 0.43× the cube's drag.",
        "<b>Drift cancels.</b> Each point is fan off / on / off; the zero is interpolated between the two off segments, and "
        "the sting-alone run is subtracted (29/34 of the sting is in the flow when a model is on).",
        "<b>Protection and calibration.</b> 0.1 mm stops stop the cell being overloaded when the model is handled. The "
        "balance is calibrated in place: a thread from the model runs over the P15 pulley with 0.1-5 g masses.",
        "<b>Blockage.</b> Cube + sting 4.1 % of the test-section area (limit 5 %)."])
    s += [CondPageBreak(70 * mm),
          P("5. Airspeed without an anemometer: the BMP280 pair", "h1"),
          figure(F["D5"], "Figure 4 - The two BMP280s read the static pressure before the contraction and in the test "
                          "section. Their difference gives the airspeed; DP_K = 1.05 comes from the 1-D loss model (range "
                          "1.02-1.13 over the loss cases)."),
          P("Both sensors use the same oversampling and filter settings, and the firmware learns the zero automatically "
            "while the fan is stopped. If an anemometer or Pitot tube can be borrowed later, it only re-fits DP_K."),
          CondPageBreak(90 * mm),
          P("6. What every sensor sees at each fan step (predicted, best-estimate losses)", "h1"),
          table([["Fan duty", "rpm", "Speed (m/s)", "Cube drag (mN)", "HX711 counts", "SNR 1 sample / 30 s", "Δp pair (Pa)"],
                 ["10 %", "726", "1.43", "0.178", "39", "1.5 / 9", "1.32"],
                 ["20 %", "979", "1.96", "0.335", "73", "2.9 / 18", "2.45"],
                 ["30 %", "1232", "2.49", "0.543", "119", "4.7 / 28", "3.95"],
                 ["40 %", "1484", "3.02", "0.802", "176", "6.8 / 42", "5.80"],
                 ["50 %", "1737", "3.56", "1.112", "244", "9.5 / 59", "8.01"],
                 ["60 %", "1990", "4.10", "1.475", "323", "12.5 / 76", "10.58"],
                 ["70 %", "2242", "4.64", "1.889", "414", "15.9 / 99", "13.51"],
                 ["80 %", "2495", "5.18", "2.356", "516", "19.8 / 122", "16.81"],
                 ["90 %", "2747", "5.72", "2.875", "630", "24.0 / 153", "20.47"],
                 ["100 %", "3000", "6.27", "3.447", "755", "28.6 / 176", "24.49"]],
                [0.11, 0.1, 0.13, 0.15, 0.14, 0.21, 0.16], align_right_cols=(1, 2, 3, 4, 6)),
          P("rpm, INA219 current / power, the cube drag and the pressure pair change by at least 3× their noise at every "
            "10 % step. Flagged on purpose: the sphere at the slowest steps (use 60 s segments there), the MPU6050 below "
            "~40 % duty (vibration below its noise floor), and the ambient NTC and BMP280 #1, which measure the room air and "
            "should not follow the fan.", "small")]
    build(path(4), s, "04 Sensors, fan and electronics", "ENR206 wind tunnel - 04 Sensors, fan and electronics")


# ===================================================================================== 05 simulations
def doc5():
    s = cover("05", "Simulation results",
              "Everything we simulated before building: the air path, the fan, the sensor signals, the circuits and the "
              "firmware. Each result says what was simulated, the number, and the verdict.",
              ["summary of every simulation", "1-D fan and loss model", "3-D CFD of the whole air path",
               "measurement chain (sensor signals)", "SPICE circuit simulations", "Wokwi firmware tests",
               "limits of the simulations and what the build must confirm"])
    s += [P("Summary", "h1"),
          table([["Simulation", "Tool", "Key result", "Verdict"],
                 ["Thesis equations", "Python (paper_design.py)", "all ratios inside the thesis ranges (CR 4, 12°, L/D 7, AR 2, 5°, δ 2.19)", "PASS"],
                 ["Fan vs tunnel losses", "1-D loss model, 3 cases", "6.27 m/s at full speed (5.32-6.56); 5 m/s at ~77 % PWM", "PASS (model)"],
                 ["3-D airflow", "own GPU lattice-Boltzmann LES, 11.6 M cells, 1.0 mm", "6.19 m/s; 11.8 Pa loss at 5 m/s; core uniform to 0.80 %; contraction exit attached", "PASS; diffuser corners noted"],
                 ["Boundary layer", "thesis eq. 26", "2.31 mm at the model (laminar)", "PASS"],
                 ["Measurement chain", "Python model of each sensor", "cube SNR 11.9 per sample at 4 m/s (target 5)", "PASS"],
                 ["Airspeed pair", "Python (airspeed_pair.py)", "Δp 1.3-24.5 Pa; every 10 % step resolved; u(v) ≈ 4.5 %", "PASS (noise assumed)"],
                 ["Circuits", "ngspice 47 + LTspice 26", "build configuration passes; 23 FAILs are what-ifs / rejected options", "PASS"],
                 ["Firmware", "Wokwi (real firmware, mock sensors)", "all 16 test cases; drag steps through firmware → logger", "PASS"],
                 ["Structure", "plate / beam theory", "wall deflection 0.013 mm at 67 Pa; base 0.54 mm", "OK"]],
                [0.17, 0.25, 0.43, 0.15]),
          P("1. Fan and loss model (1-D)", "h1"),
          P("The loss of every part at 5 m/s was computed with standard correlations (Idelchik, Barlow-Rae-Pope, "
            "Shah-London for the straws) in low / best / high cases, and solved against the digitised fan curve at each PWM "
            "step with the fan laws."),
          side_by_side([loss_bd, spd_pwm], "Figure 1 - Left: where the 9.3 Pa (best estimate) is lost at 5 m/s; the straws "
                                           "are the largest single loss. Right: test-section speed against fan PWM for the "
                                           "three loss cases.", max_h=62 * mm),
          P("The loss model still counts the dropped fan guard (1.28 Pa), so the speeds above are slightly conservative.", "small"),
          CondPageBreak(110 * mm),
          P("2. 3-D CFD of the whole air path", "h1"),
          P("A three-dimensional lattice-Boltzmann large-eddy simulation (D3Q19, Smagorinsky sub-grid model, interpolated "
            "walls) of the full air path, from a room-pressure inlet to the fan face, with the 12 mm cube and sting in place. "
            "Straws and screens are porous zones fitted to the 1-D losses; the fan is a boundary that follows the Arctic curve. "
            "Three grids (2.0, 1.4, 1.0 mm; up to 11.6 million cells) were run on an RTX 4050 GPU."),
          figure(fig01, "Figure 2 - Mean axial velocity on the vertical mid-plane at 100 % fan with the cube on the sting. The "
                        "flow speeds up smoothly through the contraction; the orange line marks reversed flow (the cube's "
                        "wake and the diffuser corners)."),
          figure(fig04, "Figure 3 - Velocity profiles across the test section at the model station (empty tunnel). The central "
                        "core stays within ±2 % (0.80 % on the 1.4 mm grid); the edges are the thin wall boundary layers."),
          KeepTogether([P("Key CFD numbers", "h2"),
                        table([["Quantity", "2.0 mm", "1.4 mm", "1.0 mm", "1-D model"],
                               ["test-section speed at 100 % (m/s)", "6.00", "6.05", "6.19", "6.27"],
                               ["system loss at 5 m/s (Pa)", "14.0", "13.9", "11.8", "9.28"],
                               ["PWM for 5 m/s (%)", "80.6", "80.4", "77.8", "76.5"],
                               ["core non-uniformity at the model, central 42 mm (%)", "1.78", "0.80", "-", "-"],
                               ["max flow angle in the core (°)", "0.88", "0.49", "-", "-"],
                               ["contraction-exit wall with reversed flow (%)", "0", "0", "-", "-"],
                               ["diffuser wall with reversed flow, with model (max %)", "-", "-", "49", "0 (assumed)"],
                               ["mass balance error / convergence drift", "", "", "0.39 % / 0.09 %", "-"]],
                              [0.46, 0.12, 0.12, 0.14, 0.16], align_right_cols=(1, 2, 3, 4))]),
          side_by_side([fig07, fig05], "Figure 4 - Left: CFD operating points on the fan curve. Right: share of the wall "
                                       "perimeter with reversed flow along the tunnel - zero in the contraction and test "
                                       "section, partly separated in the diffuser corners.", max_h=60 * mm),
          P("Reading: the CFD confirms the fan choice (6.19 vs 6.27 m/s) and the flow quality at the model. Its loss is 1.3× "
            "the 1-D figure, mostly in the diffuser, where the corners stall; this costs pressure but the speed target is "
            "still met. Limits: straws and screens are porous zones (not resolved), the fan has no swirl, the joints are "
            "sealed and smooth, and the thin laminar wall layers get only 2-4 cells, so wall effects are over-predicted.", "small"),
          CondPageBreak(110 * mm),
          P("3. Measurement chain: does each sensor see the change?", "h1"),
          P("For each 10 % fan step the model predicts the speed, the drag on the cube and sphere, the HX711 counts, the "
            "noise, and the change seen by every sensor. Noise comes from datasheets plus an assumed fan-vibration level; "
            "bench test B1 measures the real value."),
          figure(mc_force, "Figure 5 - Left: predicted drag signal-to-noise for the cube and sphere against speed, for one "
                           "10 Hz sample and for a 30 s off / on / off bracket (target: cube SNR ≥ 5 at 4 m/s). Right: "
                           "expected C<sub>d</sub> uncertainty (k = 2), force precision alone and full budget with a good "
                           "speed reference (R3.1 model).", width=0.95),
          P("Result: the cube is resolved with SNR ≥ 5 from about 2.6 m/s for a single sample (target: at 4 m/s). "
            "With the BMP280 pair as the speed reference the cube's C<sub>d</sub> is expected to about ±20 % (k = 2), "
            "dominated by the pair's DP_K; cube-to-sphere ratios at the same duty do not depend on DP_K. A borrowed Pitot tube "
            "or anemometer would re-fit DP_K and bring this to about ±10 %. Full table: PDF 04, section 6.", "small"),
          CondPageBreak(100 * mm),
          P("4. Circuit simulations (SPICE)", "h1"),
          table([["Check (ngspice 47, LTspice 26 cross-check)", "Result", "Verdict"],
                 ["Fan PWM driver 2N2222A", "fan input pulled to 16.6 mV (< 0.8 V), 25 kHz, inverted in firmware", "pass"],
                 ["Tach input", "GPIO stays within 0 … 3.3 V", "pass"],
                 ["HX711 clock through the level converter", "clean levels with 6 µs pulses", "pass"],
                 ["Switch-on inrush through the 1 A fuse", "13-29 % of the fuse I²t", "pass"],
                 ["Fan supply after the 1N5822 at 0.33 A", "11.50 V nominal, 10.62 V worst case", "pass"],
                 ["I2C 3.3 V side (converter + module pull-ups)", "rise 266-781 ns; sink 2.93 mA (limit 3 mA)", "pass"],
                 ["I2C 5 V side (LCD)", "rise 627-769 ns up to 100 pF", "keep LCD leads short"],
                 ["12 V power budget", "360 mA normal, 426 mA worst (fuse 1 A)", "pass"],
                 ["Ambient NTC divider", "36.7 mV/K at 25 °C; ±4.9 °C uncalibrated", "calibrate (B5)"]],
                [0.36, 0.46, 0.18]),
          P("The run reports 72 PASS and 23 FAIL. The FAILs are what-ifs, rejected options or conditions outside normal use (1 µs "
            "HX711 pulses, extra pull-ups fitted, a stalled servo, 300-400 pF bus capacitance, NTC below 3 °C, rocker off while "
            "the ESP32 is on USB). They became build rules: keep R10/R11 unfitted, short LCD leads, 6 µs HX711 timing, servo "
            "optional and never stalled, rocker on before logging, NTC calibrated.", "small"),
          side_by_side([spice_pwm], "Figure 6 - SPICE: GPIO25 PWM, the transistor and the fan's PWM input at 25 kHz.", max_h=72 * mm),
          CondPageBreak(110 * mm),
          P("5. Firmware simulation (Wokwi)", "h1"),
          P("The real ESP32 firmware ran in Wokwi against mock sensors: a clock as the fan tach, an HX711 mock whose drag "
            "follows the fan duty, and BMP280 / INA219 mocks. Wokwi does not simulate the fan, the airflow or the power parts "
            "(SPICE covers those)."),
          table([["Cases", "What was tested", "Result"],
                 ["1-4, 15a-e", "tach 0 / 20 / 40 / 50 / 60 / 80 / 100 Hz → 0-3000 rpm exact; stall flagged ~3 s after duty > 20 %", "PASS"],
                 ["5-7", "start interlock (fan stays off until the knob is at 0), 20 %/s ramp, stop band below 6 %", "PASS"],
                 ["8-11", "missing MPU6050, LCD or HX711; 5 V switched on late / off again: no hang, tare only on valid data", "PASS"],
                 ["12, 16a-b", "open NTC flagged; NTC readings match the ADC model at 0 °C and 24 °C", "PASS"],
                 ["13-14", "servo pin held low when disabled; LCD found while running without disturbing rpm", "PASS"],
                 ["drag run", "fan steps 58 / 77 / 100 % → force on the LCD and CSV → Python logger replay", "PASS"]],
                [0.13, 0.72, 0.15]),
          side_by_side([wok_drag, wok_lcd], "Figure 7 - Left: drag steps logged by the real firmware and replayed by the Python "
                                            "logger (off / on / off brackets at 58, 77 and 100 % duty). Right: the Wokwi LCD at "
                                            "100 % showing F = 0.003498 N (the mock's drag).", max_h=88 * mm),
          CondPageBreak(60 * mm),
          P("6. Limits and what the build must confirm", "h1")]
    s += bullets([
        "All speeds, forces and noise figures are predictions. The air acceptance test (≥ 5.25 m/s at 100 %) and bench tests "
        "B1-B6 (noise, force calibration, PWM sweep, NTC, pressure pair) turn them into measurements before any C<sub>d</sub> "
        "is reported.",
        "The second BMP280 (R3.2) is in the firmware, logger and analysis (58 / 58 logger tests pass, firmware compiles), but the "
        "SPICE and Wokwi runs above are R3.1. The extra pull-up pair adds about 0.3 mA to the I2C sink current (hand estimate "
        "≈ 3.2 mA against the 3 mA limit); this will be re-simulated, and if needed the pull-up resistors on one BMP280 module "
        "are removed or the optional MPU6050 is left off.",
        "The airspeed pair's noise (0.3 Pa per reading) is from the datasheet; test B6 measures it.",
        "The CFD treats the straws, screens and fan as models; the diffuser-corner separation it shows is real but costs only "
        "pressure, which the fan margin covers."])
    build(path(5), s, "05 Simulation results", "ENR206 wind tunnel - 05 Simulation results")


# ===================================================================================== appendices
def appendix(src, dst, title, lines, landscape):
    import pymupdf
    srcd = pymupdf.open(src)
    w, h = srcd[0].rect.width, srcd[0].rect.height
    out = pymupdf.open()
    pg = out.new_page(width=w, height=h)
    fontfile = os.path.join(r"C:\Windows\Fonts", "segoeui.ttf")
    boldfile = os.path.join(r"C:\Windows\Fonts", "segoeuib.ttf")
    pg.insert_font(fontname="sui", fontfile=fontfile)
    pg.insert_font(fontname="suib", fontfile=boldfile)
    m = 60 if landscape else 50
    pg.insert_text((m, m + 20), PROJECT, fontname="suib", fontsize=11, color=(0.12, 0.16, 0.2))
    pg.insert_text((m, m + 52), title, fontname="suib", fontsize=20 if landscape else 17, color=(0.11, 0.31, 0.85))
    y = m + 90
    for kind, text in lines:
        size = 11 if landscape else 9.6
        font = "suib" if kind == "h" else "sui"
        rect = pymupdf.Rect(m + (14 if kind == "b" else 0), y, w - m, h - m)
        txt = ("•  " if kind == "b" else "") + text
        rc = pg.insert_textbox(rect, txt, fontname=font, fontsize=size, color=(0.12, 0.16, 0.2), lineheight=1.35)
        used = (rect.height - rc) if rc >= 0 else rect.height
        y += used + (10 if kind == "h" else 5)
    pg.insert_text((m, h - m + 20), FOOTER, fontname="sui", fontsize=8, color=(0.32, 0.38, 0.43))
    out.insert_pdf(srcd)
    out.set_metadata({"title": "ENR206 wind tunnel - " + title, "author": "Naman Sinha - ENR206 wind tunnel team"})
    out.save(dst, garbage=3, deflate=True)


def appendices():
    appendix(DRW, path(6), "Appendix A - Full part drawings (52 A3 sheets)", [
        ("p", "These are the complete build drawings, generated from the Fusion 360 model and tunnel_spec.py on 31 Oct 2026 "
              "(revision R3.1). All dimensions are in millimetres (mm), as stated by UNITS mm in every title block. Blue "
              "dimensions come from the thesis equations; red marks parts on HOLD."),
        ("h", "Sheet guide"),
        ("b", "1 cover and key sizes · 2 whole tunnel (side + top) · 3 exploded view · 4 where the sensors go · "
              "5 close-ups (balance, lid, inlet, fan) · 6-7 parts list with sizes · 8 build order · 9-52 one sheet per part "
              "(front / top / side view, 3-D view, how to make it, which DXF / STL file)."),
        ("h", "Changes since these sheets were drawn (R3.2, 1 Nov 2026) - every dimension of the air path is unchanged"),
        ("b", "120 mm wire fan guard R02 dropped (fan exhaust left open)."),
        ("b", "10 × 2 mm foam-tape gaskets dropped: flanges bolted dry with M3 × 12 at every joint (no M3 × 16), and every "
              "outside seam wrapped with masking / electrical tape. Fan screws M4 × 35 (or M4 × 40 + washers)."),
        ("b", "No anemometer: a second BMP280 sits inside the +Y balance-box wall, and a Ø2 mm static tap in the settling-chamber "
              "side M08 (X 57 mm, Z 120 mm) is covered by P10, now a sealed pod. The Ø12 mm lid port is kept and closed by plug P12."),
        ("b", "P03 / P08 (load-cell pedestal and clamp) stay on HOLD until the load cell's caliper values are measured."),
    ], landscape=True)
    appendix(CALC, path(7), "Appendix B - Full calculations and simulation evidence", [
        ("p", "The complete 22-page evidence document of 31 Oct 2026 (R3.1): every thesis equation with our numbers, the "
              "fan-curve digitisation, the loss model, the full 3-D CFD report, the measurement chain, the SPICE and Wokwi "
              "results, the structure checks and the independent verification. PDF 05 summarises it."),
        ("h", "Still valid for R3.2"),
        ("b", "The air path is identical, so every airflow, fan and CFD result stands."),
        ("b", "The loss model still includes the dropped fan guard (1.28 Pa at 5 m/s): the predicted speeds are slightly "
              "conservative."),
        ("b", "Where this document says 'anemometer' or 'anemometer port', R3.2 reads the airspeed from the BMP280 pressure "
              "pair instead (PDF 04 section 5). The acceptance limit is the same: ≥ 5.25 m/s at 100 % fan."),
        ("b", "Where it mentions 10 × 2 mm foam-tape gaskets, R3.2 bolts the flanges dry and tapes the seams."),
    ], landscape=False)


if __name__ == "__main__":
    which = sys.argv[1:] or ["1", "2", "3", "4", "5", "a"]
    for w in which:
        {"1": doc1, "2": doc2, "3": doc3, "4": doc4, "5": doc5, "a": appendices}[w]()
        print("built", w)
