"""ENR206 R3.2 Calculations and Simulations - every number with its equation, inputs, result and source.

    python make_calcs.py   -> 01_START_HERE/ENR206_R3.2_Calculations_and_Simulations.pdf (+ page PNGs in build/report_img/check/)

Same look as the printed-parts ID guide (docstyle.py). One idea per page; each page says which revision its evidence is (chip in
the header) and where the numbers come from (Source line). Data: report_common.py. Tables copied from result files that are being
archived (SPICE_results.md, TEST_MATRIX_RESULTS.md, CFD_results.md, the check reports) are typed here with their file named.
The thesis is cited by its printed page numbers (PDF page = printed page + 3).
"""
from docstyle import Doc, GREEN, GREY, INK, MM, NAVY, ORANGE, ORANGE_D, PALE, PALE_B, PALE_G, PALE_R, PH, PW, RED, WHITE, box
import docstyle as ds
import report_common as R
from report_common import AP, CASES, CFD, F, MC, OP, PD, PE, SM, X0, X1, CW

OUT = R.OUT_DOCS / "ENR206_R3.2_Calculations_and_Simulations.pdf"
T = PH - 31 * MM            # content top under a big (24 mm) header
DRAW = R.ROOT / "Drawings_PDF" / "ENR206_R3.2_Simple_Drawings.pdf"
CFDF = "06_Simulations/1_Airflow_and_Fan/CFD/figures/"
SPP = "06_Simulations/2_SPICE_circuit/plots/"
WKS = "06_Simulations/3_Wokwi_firmware/screenshots/"
TOC_PREV = []               # (page, id, title) from the first pass, for the contents page


def P(d, big, title, sub, chip, chip_text=None):
    c = d.page(title, sub, big=big)
    R.chip(c, chip, chip_text)
    return c


def eqs(c, x, y, items, size=12.5, gap=4.0, note_w=None, note_size=8.6):
    """equation images one under the other; items = (tex, note). note to the right if note_w else under it."""
    for tex, note in items:
        w, yb = R.eq(c, tex, x, y, size=size)
        if note:
            if note_w:
                R.para(c, note, x + w + 4 * MM, y - 4 * MM, note_w, size=note_size, color=GREY)
            else:
                yb = R.para(c, note, x, yb - 3.2 * MM, 120 * MM, size=note_size, color=GREY) + note_size * 0.6
        y = yb - gap * MM
    return y


# ============================================================================================ front matter
def summary(d):
    c = d.page("CALCULATIONS AND SIMULATIONS - R3.2", "")
    R.chip(c, "model", "MODEL + SIMULATION EVIDENCE")
    h = PD["honeycomb"]
    cs = MC["speed_summary"]["cube 12"]
    rows = [["Check", "Result", "Verdict", "See"],
            ["Thesis rules (CR 4, 12°, L/D 7, AR 2, 5°, 5 m/s)", "every value inside the thesis ranges", "PASS", "A1-A6"],
            ["Fan / test-section area ratio, eq. 20", "δ = %.2f on the Ø117 mm bore (%.2f on the frame); range 2-3" % (PD["fan_section"]["delta_on_bore"],
                                                                                                     PD["fan_section"]["delta_on_frame"]), "PASS", "A2"],
            ["Honeycomb porosity, eq. 14-16", "%.3f on the whole section (0.3 mm straw wall assumed)" % h["beta_porosity"], "PASS - measure the straws", "A4"],
            ["Fan delivers the flow for 5 m/s", "%.1f cfm needed; fan %.1f Pa vs tunnel %.1f Pa (%.1f-%.1f Pa)" % (F["Q_needed_cfm"], F["fan_pressure_at_need_Pa"],
                                                                                                  F["system_loss_at_need_Pa"], *F["system_loss_range_Pa"]),
             "PASS (model)", "B2"],
            ["Full-speed test-section speed", "%.2f m/s best; %.2f (high loss) ... %.2f m/s (low loss)" % (OP["v_test_mps"], CASES["high"]["v_test_100pct_mps"],
                                                                                         CASES["low"]["v_test_100pct_mps"]), "PASS (model)", "B4"],
            ["5 m/s design point", "%d rpm, %.0f %% PWM best; %.0f %% PWM in the high case" % (F["rpm_for_design_speed"], F["pwm_for_design_speed_pct"],
                                                                                     CASES["high"]["pwm_for_5mps_pct"]), "reachable", "B4"],
            ["Worst stack-up", "high loss + 5 %% leak + 15 %% inlet penalty + fan 10 %% slow: %.2f m/s" % F["worst_case_high_losses_fan_10pct_slow_mps"],
             "edge - air test decides", "B4"],
            ["3-D CFD of the whole air path (R3 run)", "6.19 m/s at 100 % PWM; 11.8 Pa at 5 m/s; 5 m/s at 77.8 % PWM", "PASS (CFD)", "C1-C9"],
            ["CFD diffuser separation", "mean reversed flow on up to 49 % of the wall perimeter (corners)", "FAIL (noted) - target still met", "C6"],
            ["Force chain: cube at 4 m/s", "SNR %.1f per 10 Hz sample, %.0f per 30 s bracket (target 5)" % (MC["target"]["snr_single"], MC["target"]["snr_bracket"]),
             "PASS (model)", "D1"],
            ["Airspeed from the BMP280 pair", "dp %.2f-%.1f Pa; every 10 %% step seen; u(v) %.1f %% (1σ)" % (AP["steps_nominal"][0]["dp_Pa"],
                                                                                         AP["steps_nominal"][-1]["dp_Pa"],
                                                                                         AP["steps_nominal"][-1]["u_v_total_1sigma_pct"]),
             "PASS (model, noise assumed)", "E1-E3"],
            ["Cube Cd with the pair as speed", "±%.0f %% (k = 2) at 4-6.3 m/s; ±10 %% needs a borrowed reference" % cs["pair_U2_at_4_to_6p3_pct"], "PASS (model)",
             "D2"],
            ["I2C bus with U10 (hand calc)", "pull-ups lifted: 2.64 mA LCD-line sink, rise 205 ns at 100 pF", "PASS (hand calc; ngspice to re-run)", "F2"],
            ["SPICE decks (R3.1 run)", "72 PASS, 23 FAIL (what-if / bounding), 4 INFO / HOLD", "PASS (real items noted)", "F1"],
            ["Power: 12 V through the 1 A fuse", "360 mA normal, 426 mA worst; servo stalled 816 mA", "PASS (do not stall the servo)", "G1"],
            ["Wokwi firmware (R3.1 run)", "section-12 cases 1-14b, tach sweep, NTC, drag steps", "PASS", "H2-H4"],
            ["Wokwi R3.2 airspeed cases", "written from source + gcc host check (9 / 9 segments)", "NOT RUN - expected only", "H5-H6"],
            ["Air acceptance test (the real proof)", "100 % PWM, v_dp from the BMP280 pair: pass if ≥ 5.25 m/s", "to do on build day 4", "B4"]]
    y = R.tbl(c, rows, X0, R.TOP + 1 * MM, [64, 126, 64, 19], size=9.2, vcols=(2,), lead=1.18)
    R.para(c, "Every fan, force and noise number here is a prediction. Nothing has been built or measured yet. The real proof is the air test "
              "B4 and the bench tests B1-B6.", X0, y - 6 * MM, CW, size=10, font="Bold", color=NAVY)
    R.src(c, "design/paper_design.json, CFD_results.json, Calibration_and_Data/*.json, SPICE_results.md, TEST_MATRIX_RESULTS.md, "
             "the verification reports (now in _Archive_old_versions.zip). Thesis: Baydono & Sleiman, Portable wind tunnel design, KTH 2024 (08_Reference/).")


def contents(d):
    c = d.page("CONTENTS AND HOW TO READ IT", "")
    R.chip(c, "data", "PAGE IDs = BIG LETTERS IN EACH HEADER")
    groups = {"R": "Front matter", "A": "Thesis, equation by equation", "B": "Fan curve vs tunnel losses", "C": "3-D CFD", "D": "Measurement chain",
              "E": "Airspeed from the BMP280 pair", "F": "Circuit simulations (SPICE)", "G": "Power and electrical checks",
              "H": "Wokwi firmware runs", "I": "Structure and fit", "J": "Independent checks", "K": "What has NOT been run"}
    ents = [(p, b, t) for p, b, t in TOC_PREV if b]
    colw = (CW - 2 * 6 * MM) / 3
    per = (len(ents) + 2) // 3
    for k in range(3):
        x = X0 + k * (colw + 6 * MM)
        y = R.TOP + 1 * MM
        last = None
        for p, b, t in ents[k * per:(k + 1) * per]:
            if b[0] != last:
                c.setFillColor(ORANGE_D)
                c.setFont("Black", 8.6)
                c.drawString(x, y - 8, groups.get(b[0], "").upper())
                y -= 12
                last = b[0]
            c.setFillColor(NAVY)
            c.setFont("Black", 8.6)
            c.drawString(x, y - 8, b)
            c.setFillColor(INK)
            c.setFont("Body", 7.8)
            tt = t
            while c.stringWidth(tt, "Body", 7.8) > colw - 22 * MM:
                tt = tt[:-2]
            c.drawString(x + 13 * MM, y - 8, tt if tt == t else tt.rstrip(" ,:-") + "...")
            c.drawRightString(x + colw, y - 8, str(p))
            y -= 11.2
    # chip legend
    y0 = 46 * MM
    R.head(c, "THE COLOURED TAG IN EACH HEADER SAYS HOW OLD THE EVIDENCE IS", X0, y0, size=9.5)
    kinds = [("new", "re-run for R3.2 (3-4 Nov 2026)"), ("r31", "R3.1 run (31 Oct 2026); nothing it covers changed"),
             ("r3", "R3 run (30 Oct 2026); the air path is identical"), ("hand", "hand calculation; the tool is missing on this PC"),
             ("notrun", "written down, not run yet"), ("model", "model prediction, not a measurement"), ("check", "independent reviewer"),
             ("data", "taken from tunnel_spec.json / the source files")]
    for i, (k, t) in enumerate(kinds):
        col, lab = R.CHIP[k]
        xx = X0 + (i % 4) * (CW / 4)
        yy = y0 - 9 * MM - (i // 4) * 11 * MM
        c.setFillColor(col)
        w = c.stringWidth(lab, "Black", 7.2) + 8
        c.roundRect(xx, yy - 1, w, 10.5, 2.5, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 7.2)
        c.drawString(xx + 4, yy + 2, lab)
        R.para(c, t, xx, yy - 9.5, CW / 4 - 6 * MM, size=7.6, color=GREY)
    R.src(c, "this document; thesis cited by printed page (PDF page = printed + 3).")


def evidence(d):
    c = P(d, "R3.2", "WHAT CHANGED, WHICH EVIDENCE IS WHICH", "R3.2 = R3.1 + airspeed pair, no guard, no gasket tape", "data")
    a = PE["airspeed_pair"]
    rows = [["What", "R3.1", "R3.2 (now)"],
            ["Airspeed reference", "handheld anemometer through the Ø12 mm lid port (never bought)",
             "BMP280 pair: dp = p_U5 - p_U10 = DP_K q, DP_K 1.05"],
            ["M08 settling-chamber sides", "plain wall", "Ø%g mm static tap at X %.0f mm, Z %.0f mm (-Y copy taped over); laser cut 4 Nov" %
             (a["tap_mm"]["d"], a["tap_mm"]["x"], a["tap_mm"]["z"])],
            ["P10 (U5, 0x76)", "open holder outside the wall", "sealed pod X %.0f-%.0f mm, 4 walls, 100 %% infill, glued airtight over the tap"
             % tuple(a["pod_mm"]["x"])],
            ["U10 (second BMP280, 0x77)", "spare in the 2-pack", "+Y balance-box wall, X %.0f-%.0f mm, Z %.0f-%.1f mm; sees the test section "
             "through the Ø8 mm sting hole" % (*a["u10_mm"]["x"], *a["u10_mm"]["z"])],
            ["Wire fan guard R02", "120 mm guard on the exhaust", "dropped; its ~1.3 Pa loss is still counted (conservative)"],
            ["Flange joints", "foam gasket tape, M3 x 12 / M3 x 16", "dry, M3 x 12 at every joint (32 bolts), every outside seam taped"],
            ["Fan screws", "M4 x 40 through the guard", "M4 x 35 button head (M4 x 40 + washers also fits)"],
            ["Firmware / logger", "16 CSV columns", "19 columns (+ p_test_Pa, dp_Pa, v_dp_mps), flags 0x2000 / 0x4000; 354,743 B; tests 58 / 58"]]
    y = R.tbl(c, rows, X0, T, [50, 75, 148], size=9.0, color_words=False)
    ev = [["Evidence", "Revision shown", "R3.2 status"],
          ["Fusion model, renders, STEP", "R3.1 (guard drawn, open P10 holder, no U10)", "rebuild on the Fusion PC (R3.2_CHANGE_REQUEST.md step 1)"],
          ["A3 drawings, wiring guide, CSVs", "R3.2 (3 Nov 2026)", "done: drawn from tunnel_spec.json; U10 = wires W89-W95"],
          ["KiCad schematic", ".kicad_sch R3.2", "ERC / netlist / PDF still R3.1: re-run kicad-cli"],
          ["SPICE (ngspice)", "R3.1 run, 31 Oct 2026", "decks 06 / 07 edited for U10 (2.42 k / 3.33 k), not re-run; hand calc (F2)"],
          ["Wokwi firmware runs", "R3.1 firmware, 31 Oct 2026", "R3.2 mocks and expected results written; not run (H5, H6)"],
          ["3-D CFD", "R3 (air path unchanged)", "valid: only a sealed Ø2 mm tap added (D6 air-path check)"]]
    R.tbl(c, ev, X0, y - 8 * MM, [50, 75, 148], size=9.0, color_words=False)
    R.src(c, "CHANGELOG_R3.2.md, R3.2_CHANGE_REQUEST.md, PENDING_CHANGES.md rows 1-7; geometry from Calibration_and_Data/performance_estimates.json.")


# ============================================================================================ A - thesis
def a1(d):
    c = P(d, "A1", "THESIS DESIGN VS OURS", "every rule is a ratio of the test-section side", "r31", "R3.1 RUN - SIZES UNCHANGED")
    rows = [["Step (thesis eq., page)", "Formula", "Thesis (200 mm section)", "Ours (70 mm section)", "Same ratio?"],
            ["Test section (4.1, p.12)", "width ≥ model / 0.8;  L = 2 x side", "200 x 200 mm, L 400 mm", "70 x 70 mm, L 140 mm", "yes, L/side = 2"],
            ["Inlet side (eq. 1, p.6; 27, p.12)", "h_tot = √(A_c · CR), CR 4", "400 mm", "140 mm", "yes, 2 x side"],
            ["Height step (eq. 2, p.6)", "h1 = (h_tot − √A_c) / 2", "100 mm", "35.0 mm", "yes, 0.5 x side"],
            ["Contraction length (eq. 3, p.6; 30, p.12)", "L = h1 / tan 12°", "470 mm", "164.7 mm", "yes, 2.35 x side"],
            ["Settling length (eq. 31, p.13)", "L_s = h_tot / 2", "200 mm", "70 mm", "yes, 1 x side"],
            ["Honeycomb length (eq. 4, p.7; p.14)", "L = 7 D_h", "10.3 cm (hexagon D 1.47 cm)", "37.8 → 38 mm (straw bore 5.4 mm)", "same rule"],
            ["Porosity (eq. 14-16, p.9; p.14)", "β = 1 − A_walls / A ≥ 0.8", "0.81", "0.855 (529 straws)", "PASS both"],
            ["Diffuser length (eq. 18, p.9; 34, p.15)", "L = D_h1 (√AR − 1) / (2 tan θ)", "337 mm at 7°", "165.7 mm at 5° (118.1 mm at 7°)", "5° chosen"],
            ["Diffuser exit (eq. 19, p.10; 35, p.15)", "h = √(D_h1² · AR), AR 2", "283 mm", "99.0 mm", "yes, 1.414 x side"],
            ["Fan area (eq. 20, p.10; 36, p.15)", "δ = A_fan / A_ts, 2 ... 3", "2 (0.08 m²)", "2.19 on the Ø117 mm bore (2.31 frame)", "PASS"],
            ["Fan diameter (eq. 21, p.10; 37, p.15)", "D_fan = 2 √(A_fan / π)", "0.319 m (printed 0.357 m)", "111.7 mm → 120 mm fan", "yes"],
            ["Settling speed (eq. 23, 25, p.11; 38, p.15)", "v1 = v2 = A3 v3 / A2", "1.25 m/s", "1.25 m/s", "yes"],
            ["Diffuser exit speed (eq. 24, p.11; 39, p.16)", "v4 = A3 v3 / A4", "2.497 m/s", "2.50 m/s", "yes"],
            ["Boundary layer (eq. 26, p.11; p.16)", "δ95 = 5x / √(U x / ν)", "0.055 cm reported", "2.31 mm at the model, 3.26 mm at the end", "unit slip, A6"]]
    y = R.tbl(c, rows, X0, T, [70, 58, 46, 68, 31], size=9.0, vcols=(4,))
    R.bul(c, ["Order: the test section is sized from the fan (eq. 20-21 inverted), then thesis chapter 4.",
              "Same shapes, smaller: only the diffuser angle sits at the safe end of 5-7°.",
              "Thesis slip: eq. 37 prints 0.357 m; 2 √(0.08 / π) = 0.319 m. Our script uses eq. 21 correctly."],
          X0, y - 6 * MM, CW, size=9.8)
    R.src(c, "99_Source_Files/design/paper_design.py -> paper_design.json; 06_Simulations/1_Airflow_and_Fan/paper_design_report.md; "
             "thesis pages as printed (08_Reference/KTH_Portable_Wind_Tunnel_Design_2024.pdf).")


def a2(d):
    c = P(d, "A2", "TEST SECTION FROM THE FAN", "thesis eq. 20-21 (p.10), used backwards", "r31", "R3.1 RUN - SIZES UNCHANGED")
    t, f = PD["test_section"], PD["fan_section"]
    y = eqs(c, X0, T, [(r"$2 \leq \delta = \dfrac{A_{fan}}{A_{ts}} \leq 3$", "eq. 20: fan area 2-3 x the test-section area"),
                       (r"$D_{fan} = 2\sqrt{A_{fan}/\pi}$", "eq. 21: fan diameter"),
                       (r"$a_{max} = \sqrt{A_{bore}/2} = \sqrt{\pi\,(0.117\,m)^2/8} = 73.3\,mm$", "inverted: the largest side with δ ≥ 2 on the real bore")],
            size=12.5, gap=3)
    rows = [["Input", "Value"], ["Fan opening (Arctic panel cut-out)", "Ø117 mm bore; frame 120 mm; hub Ø42 mm"],
            ["Model width", "12 mm cube / Ø13.54 mm sphere; needs side ≥ 12 / 0.8 = 15 mm"]]
    y = R.tbl(c, rows, X0, y - 1 * MM, [55, 70], size=8.4)
    res = [["Result", "Value"], ["a_max for δ = 2 on the bore", "%.2f mm → rounded down to 5 mm: %d mm" % (t["a_max_for_delta2_mm"], t["side_mm"])],
           ["A_ts, A_fan = 2 A_ts", "%.4f m², %.4f m² → D_fan %.1f mm → 120 mm fan" % (t["area_m2"], f["A_fan_m2"], f["D_fan_mm"])],
           ["δ on the bore / frame / blade annulus", "%.3f / %.3f / %.3f (annulus: information only)" % (f["delta_on_bore"], f["delta_on_frame"],
                                                                                            f["delta_on_blade_annulus_info"])],
           ["Length", "2 x side = %d mm (thesis ratio 400 / 200)" % t["length_mm"]],
           ["Model width ratio", "%.3f (limit 0.8)" % t["model_width_ratio"]]]
    R.tbl(c, res, X0, y - 4 * MM, [55, 70], size=8.4, hl=(1,))
    R.img(c, R.ch_delta(140, 112, "a2_delta.png"), X0 + 133 * MM, 50 * MM, 140 * MM, 112 * MM)
    R.para(c, "δ falls as the side grows. 73 mm would still give δ 2.02, so 70 mm is the conservative whole 5 mm size.",
           X0 + 135 * MM, 45 * MM, 136 * MM, size=8.6, color=GREY)
    R.src(c, "paper_design.json (test_section, fan_section); Arctic P12 Pro mounting sheet (Ø117 mm cut-out); independent re-check J1.")


def a3(d):
    c = P(d, "A3", "CONTRACTION AND SETTLING CHAMBER", "thesis eq. 1-3 (p.6) and 31 (p.13)", "r31", "R3.1 RUN - SIZES UNCHANGED")
    k = PD["contraction"]
    x2 = X0 + 140 * MM
    eqs(c, X0, T, [(r"$h_{tot} = \sqrt{A_c\,CR} = \sqrt{0.0049 \cdot 4} = 140.0\,mm$", "eq. 1, CR = 4 (portable; thesis range 4-6)"),
                   (r"$h_1 = \dfrac{h_{tot} - \sqrt{A_c}}{2} = \dfrac{140 - 70}{2} = 35.00\,mm$", "eq. 2")], size=12, gap=2.5)
    eqs(c, x2, T, [(r"$L = \dfrac{h_1}{\tan\alpha} = \dfrac{35.00}{\tan 12°} = 164.66\,mm$", "eq. 3, α = 12° (Hernandez 2013)"),
                   (r"$L_s = h_{tot}/2 = 70.0\,mm$", "eq. 31: settling-chamber length")], size=12, gap=2.5)
    R.para(c, "CR 5 or 6 would need a %.1f or %.1f mm inlet. Honeycomb at the chamber start, screen at its end (thesis 5.4)."
           % (k["all_CR"]["5"], k["all_CR"]["6"]), X0, 135 * MM, CW, size=9.2)
    R.para(c, "Drawing sheet 2, side view (vector, drawn from tunnel_spec.json): blue = duct wall lengths from the thesis equations.",
           X0, 126.5 * MM, CW, size=8.2, color=GREY)
    box(c, X0, 17 * MM, CW, 106 * MM, WHITE, LINE_C)
    R.vector(c, DRAW, 1, X0 + 2 * MM, 19 * MM, CW - 4 * MM, 102 * MM, clip=(108, 80, 760, 385))
    R.src(c, "paper_design.json (contraction, settling); drawing sheet 2 (Laser-Cut Parts Guide, page 16).")


LINE_C = R.LINE


def a4(d):
    c = P(d, "A4", "STRAW HONEYCOMB AND SCREENS", "thesis eq. 4 (p.7), 14-16 (p.9); Appendix B basis", "r31", "R3.1 RUN - MEASURE THE STRAWS")
    h, s = PD["honeycomb"], PD["screen"]
    y = eqs(c, X0, T, [(r"$L = 7\,D_h = 7 \times 5.4 = 37.8 \rightarrow 38\,mm\ (L/D\ 7.04)$", "eq. 4; round straw: D_h = bore"),
                       (r"$\sigma = \dfrac{n\,\frac{\pi}{4}(OD^2 - ID^2)}{H^2} = \dfrac{529 \cdot \frac{\pi}{4}(6.0^2 - 5.4^2)}{140^2} = 0.145$",
                        "eq. 14-15 on the whole 140 x 140 mm section"),
                       (r"$\beta = 1 - \sigma = 0.855 \geq 0.8$", "eq. 16: PASS")], size=11.5, gap=2.5)
    rows = [["Straw wall (mm)", "ID (mm)", "β", "cut for L/D 7 (mm)"]] + [
        ["%.2f" % r["wall_mm"], "%.1f" % r["ID_mm"], "%.3f" % r["beta"], "%d" % r["L_cut_for_LD7_mm"]] for r in h["wall_table"]]
    y = R.tbl(c, rows, X0, y - 1 * MM, [28, 18, 18, 30], size=8.2, hl=(2,))
    R.bul(c, ["23 x 23 = 529 straws, pack 138 mm in the 140 mm duct; 106 straws of 200 mm.",
              "β ≥ 0.8 up to a 0.42 mm wall. Kept up to 0.5 mm (β 0.767, L/D 7.6).",
              "Only above 0.5 mm: 8 mm straws, 289 cells, cut 49 mm, β 0.83."], X0, y - 4 * MM, 128 * MM, size=8.8)
    x2 = X0 + 136 * MM
    R.img(c, R.ch_porosity(137, 82, "a4_porosity.png"), x2, T - 82 * MM, 137 * MM, 82 * MM)
    R.head(c, "SCREENS: 120 GSM FIBREGLASS NET, 18 x 16 MESH PER INCH", x2, T - 89 * MM, size=9.5)
    yy = eqs(c, x2, T - 95 * MM, [(r"$\beta_s = (1 - d/p_1)(1 - d/p_2),\ \ p = 25.4/18,\ 25.4/16\ mm$", None)], size=11, gap=1.5)
    rr = [["Strand d (mm)", "0.25 (low)", "0.30 (nominal)", "0.36 (high)", "limit"],
          ["Open area β_s", "%.3f" % s["open_area_by_case"]["low"], "%.3f" % s["open_area_by_case"]["nominal"], "%.3f" % s["open_area_by_case"]["high"],
           "≥ 0.57 (Mehta & Bradshaw); reached at %.3f mm" % s["strand_at_limit_mm"]]]
    yy = R.tbl(c, rr, x2, yy - 1 * MM, [24, 17, 21, 18, 57], size=8.0)
    R.para(c, "Mass check: 120 g/m² over 1339 m of strand per m² = 0.090 g/m → Ø0.25 mm solid at 1.9 g/cm³; a coated ~0.3 mm yarn fits.",
           x2, yy - 4 * MM, 137 * MM, size=8.2, color=GREY)
    R.src(c, "paper_design.json (honeycomb, screen); paper_design_report.md section 4; HOLD list (straw wall).")


def a5(d):
    c = P(d, "A5", "DIFFUSER AND FAN SECTION", "thesis eq. 18-19 (p.9-10), 21 (p.10)", "r31", "R3.1 RUN - SIZES UNCHANGED")
    di = PD["diffuser"]
    y = eqs(c, X0, T, [(r"$L = \dfrac{D_{h1}(\sqrt{AR} - 1)}{2\,\tan\theta_e} = \dfrac{70\,(\sqrt{2} - 1)}{2\,\tan 5°} = 165.71\,mm$",
                        "eq. 18 rearranged; θ_e = half angle, AR = 2 (thesis: < 2.5)"),
                       (r"$h = \sqrt{D_{h1}^2 \cdot AR} = \sqrt{70^2 \cdot 2} = 98.99\,mm$", "eq. 19: exit side")], size=12.5, gap=3)
    rows = [["Half angle θ_e", "5°", "6°", "7°"], ["Length L (mm)", "%.2f" % di["L_by_theta_mm"]["5.0"], "%.2f" % di["L_by_theta_mm"]["6.0"],
                                                    "%.2f" % di["L_by_theta_mm"]["7.0"]],
            ["Thesis (200 mm section)", "473 mm", "394 mm", "337 mm"]]
    y = R.tbl(c, rows, X0, y - 1 * MM, [42, 28, 28, 28], size=8.8)
    R.bul(c, ["5° chosen: lowest separation risk in the thesis range; still compact.",
              "Equivalent-cone half angle %.2f°." % di["equivalent_cone_half_angle_deg"],
              "CFD still finds the 4 corners partly reversed (C6)."], X0, y - 5 * MM, 128 * MM, size=9.2)
    x2 = X0 + 140 * MM
    f = PD["fan_section"]
    R.head(c, "FAN SECTION (thesis 4.6)", x2, T - 2 * MM, size=10)
    yy = eqs(c, x2, T - 8 * MM, [(r"$A_{fan} = \delta\,A_{ts} = 2 \times 0.0049 = 0.0098\,m^2$", None),
                                 (r"$D_{fan} = 2\sqrt{0.0098/\pi} = 111.7\,mm \rightarrow 120\,mm\ fan$", None)], size=12, gap=3)
    rr = [["Fan", "Arctic P12 Pro ACFAN00305A, 120 x 120 x 25 mm"], ["Bore / hub", "Ø117 mm / Ø42 mm"],
          ["Rating", "12 V, 0.33 A, 600-3000 rpm (PWM 5-100 %)"], ["δ on the bore", "%.2f (thesis 2-3)" % f["delta_on_bore"]],
          ["Mounting", "own plate M25 (Ø117 mm opening) bolted to the diffuser exit flange"]]
    R.tbl(c, rr, x2, yy - 1 * MM, [30, 103], size=8.8, head=False, bold0=True)
    R.img(c, R.ch_fan_plate(CW / MM, 62, "a5_fan_plate.png"), X0, 18 * MM, CW, 62 * MM)
    R.src(c, "paper_design.json (diffuser, fan_section); thesis eq. 32-37 (p.14-15) for its own 200 mm values.")


def a6(d):
    c = P(d, "A6", "FLOW AND BOUNDARY LAYER", "thesis eq. 22-26 (p.10-11) at v3 = 5 m/s", "r31", "R3.1 RUN - SIZES UNCHANGED")
    fl = PD["flow"]
    y = eqs(c, X0, T, [(r"$Q = A_3 v_3 = 0.0049 \times 5 = 0.0245\,m^3/s = 51.9\,cfm$", "eq. 22: flow the fan must deliver"),
                       (r"$v_1 = v_2 = \dfrac{A_3 v_3}{A_2} = \dfrac{70^2 \times 5}{140^2} = 1.25\,m/s$", "eq. 23, 25"),
                       (r"$v_4 = \dfrac{A_3 v_3}{A_4} = \dfrac{70^2 \times 5}{98.99^2} = 2.50\,m/s$", "eq. 24"),
                       (r"$\delta_{95} = \dfrac{5x}{\sqrt{U x/\nu}},\ \ \nu = 1.52 \times 10^{-5}\,m^2/s$", "eq. 26 (laminar)")], size=12, gap=2.6)
    rows = [["Result", "Value"], ["δ95 at the model (x 70 mm) / end (x 140 mm)", "%.2f mm / %.2f mm (4.7 %% of the 70 mm height)" % (
        fl["delta95_at_model_mm"], fl["delta95_max_mm"])],
        ["Duct Reynolds number (test section, D_h)", "%d" % fl["Re_test_Dh"]], ["Model Reynolds number (12 mm)", "%d" % fl["Re_model"]]]
    y = R.tbl(c, rows, X0, y - 1 * MM, [62, 66], size=8.4)
    R.img(c, R.ch_bl(138, 80, "a6_bl.png"), X0 + 135 * MM, T - 80 * MM, 138 * MM, 80 * MM)
    R.box_text(c, X0 + 135 * MM, T - 86 * MM, 138 * MM,
               ["Thesis p.16 reports 0.055 cm for its 40 cm section.",
                "Its Appendix A code (p.21) enters x in cm but U and ν in SI: it returns 0.0551, read as cm.",
                "Consistent SI units give 5.51 mm: 10 x larger, still small next to 200 mm.",
                "Eq. 26's factor 5 is really δ99; true δ95 ≈ 3.9 x / √Re_x, so eq. 26 is conservative.",
                "Eq. 37 (p.15) prints 0.357 m; 2 √(0.08 / π) = 0.319 m."],
               title="TWO SLIPS IN THE THESIS (not copied)", fill=PALE, title_color=ORANGE_D, size=8.6)
    R.src(c, "paper_design.json (flow, thesis_check); thesis p.11, 15-16, Appendix A p.21; independent check F2 / F14 (J1).")


# ============================================================================================ B - fan
def b1(d):
    c = P(d, "B1", "THE FAN CURVE FROM ARCTIC'S SPEC SHEET", "read exactly from the PDF vector path", "r31", "R3.1 RUN - FAN UNCHANGED")
    R.img_top(c, R.EV("06_Simulations/1_Airflow_and_Fan/plots/00_fan_curve_digitisation_proof.png"), X0, T, 180 * MM, T - 18 * MM)
    x2, w2 = X0 + 186 * MM, CW - 186 * MM
    y = R.bul(c, ["The P/Q curve on page 2 of the spec sheet is one vector path (6 Bezier pieces).",
                  "Orange dots = points read from the path; no tracing by eye.",
                  "Axis calibration from the tick labels: 0-8 mmH2O, 0-90 cfm (green lines).",
                  "End points: 6.86 mmH2O at 0 cfm, 0 mmH2O at 77.8 cfm (sheet: 6.9, 77).",
                  "Fan laws for other speeds: Q ~ rpm, p ~ rpm²."], x2, T, w2, size=9.4)
    rows = [["cfm", "independent (Pa)", "script (Pa)"], ["10", "58.28", "58.48"], ["20", "49.18", "49.36"], ["30", "40.56", "40.70"]]
    yy = R.tbl(c, rows, x2, y - 4 * MM, [18, 35, 30], size=9.0)
    R.para(c, "Independent re-digitisation from the gridlines: within 0.27 cfm and 0.016 mmH2O of the script.", x2, yy - 4 * MM, w2, size=9.0,
           color=GREY)
    R.src(c, "08_Reference/datasheets/Spec_Sheet_P12_Pro_EN.pdf p.2; 99_Source_Files/build/fan/pq_raw.json; paper_design.fan_curve(); "
             "Independent_Paper_and_Fan_Check.md F6.")


def b2(d):
    c = P(d, "B2", "FAN CURVE VS TUNNEL LOSS", "operating point: fan static pressure = tunnel loss", "r31", "R3.1 RUN - GUARD STILL COUNTED")
    R.img_top(c, R.ch_fan_system(165, 130, "b2_fan_vs_system.png"), X0, T, 165 * MM, 130 * MM)
    x2, w2 = X0 + 171 * MM, CW - 171 * MM
    y = eqs(c, x2, T, [(r"$p_{fan}(Q_f,n)\,(1 - pen) = \Sigma\Delta p_{loss}(Q)$", None),
                       (r"$Q_f = Q\,(1 + leak),\ \ Q \sim n,\ \ p \sim n^2$", None)], size=11, gap=2)
    N = CASES["nominal"]
    rows = [["Quantity (best estimate)", "Value"], ["flow needed for 5 m/s", "%.1f cfm" % F["Q_needed_cfm"]],
            ["fan pressure there (100 %)", "%.1f Pa" % F["fan_pressure_at_need_Pa"]],
            ["tunnel loss there", "%.1f Pa (%.1f-%.1f Pa)" % (F["system_loss_at_need_Pa"], *F["system_loss_range_Pa"])],
            ["pressure ratio", "%.1f" % F["pressure_ratio_at_need"]],
            ["full speed: fan flow, pressure", "%.1f cfm, %.1f Pa" % (N["Q_fan_100pct_cfm"], N["p_fan_100pct_Pa"])],
            ["full speed: test section", "**%.1f cfm, %.2f m/s**" % (N["Q_test_100pct_cfm"], N["v_test_100pct_mps"])],
            ["speed margin", "+%.0f %%" % F["speed_margin_pct"]],
            ["5 m/s needs", "%d rpm, %.0f %% PWM" % (F["rpm_for_design_speed"], F["pwm_for_design_speed_pct"])],
            ["slowest stable speed, 600 rpm", "%.2f m/s" % F["v_test_at_600rpm_mps"]]]
    y = R.tbl(c, rows, x2, y - 1 * MM, [53, 49], size=8.8)
    R.bul(c, ["Steep fan curve: a 3.3 x pressure ratio buys only +25 % speed.",
              "Leak 2 % and fan-inlet penalty 5 % are inside the best estimate.",
              "Static-pressure curve vs total losses inlet → fan + guard: right check (F7)."], x2, y - 4 * MM, w2, size=9.0)
    R.src(c, "paper_design.json fan_check; paper_design.py solve_Q(), speed_for(), pwm_of() (600 rpm at 5 %, 3000 rpm at 100 %).")


REFS = {"inlet edge": "Idelchik, sharp inlet K 0.3 / 0.5 / 0.5", "inlet mesh": "Barlow screen eq., K_mesh 1.0 / 1.3 / 2.1",
        "straw honeycomb": "Shah & London developing laminar + entry + mixed-out exit", "corner stops": "~1 % blockage step",
        "turbulence screen": "as the inlet mesh", "contraction": "Barlow 0.32 f L/D; high: Idelchik confuser",
        "test-section walls": "laminar plate 1.328/√Re_L; high: turbulent", "model + sting": "Cd 1.05 x area, +5 % blockage",
        "diffuser": "Idelchik pyramidal + friction; low: Barlow K_e; high x1.5", "fan plate": "sudden contraction into the square / circle overlap",
        "exhaust finger guard": "grille K 0.2 / 0.3 / 0.5 on the annulus; dropped in R3.2, kept"}


def b3(d):
    c = P(d, "B3", "WHERE THE PRESSURE GOES", "loss of each part at 5 m/s, three cases", "r31", "R3.1 RUN - GUARD STILL COUNTED")
    rows = [["Component", "Low", "Best", "High", "Model / reference"]]
    for k in R.LOSS_NAMES:
        rows.append([k, "%.2f" % CASES["low"]["loss_breakdown_Pa"][k], "%.2f" % CASES["nominal"]["loss_breakdown_Pa"][k],
                     "%.2f" % CASES["high"]["loss_breakdown_Pa"][k], REFS[k]])
    rows.append(["**TOTAL at 5 m/s (Pa)**", "**%.2f**" % CASES["low"]["loss_at_need_Pa"], "**%.2f**" % CASES["nominal"]["loss_at_need_Pa"],
                 "**%.2f**" % CASES["high"]["loss_at_need_Pa"], ""])
    y = R.tbl(c, rows, X0, T, [34, 13, 13, 13, 77], size=8.0, hl=(len(rows) - 1,), aligns="lrrrl")
    y = eqs(c, X0, y - 5 * MM, [(r"$K_{scr} = K_{mesh} K_{Rn}\,\sigma_s + \sigma_s^2/\beta_s^2$", "screens (Barlow eq. 3.43)"),
                                (r"$\Delta p_{hc} = \left(f_{app}\dfrac{L}{D} + 0.5(1-\beta)^{0.75} + (1-\beta)^2\right)\dfrac{\rho v_c^2}{2}$", "straws")],
            size=10.5, gap=2, note_w=40 * MM, note_size=8.0)
    R.img(c, R.ch_loss_breakdown(118, 100, "b3_losses.png"), X0 + 155 * MM, T - 100 * MM, 118 * MM, 100 * MM)
    R.bul(c, ["Straws dominate: %.2f of %.2f Pa (best)." % (CASES["nominal"]["loss_breakdown_Pa"]["straw honeycomb"], CASES["nominal"]["loss_at_need_Pa"]),
              "High case: 0.5 mm straw wall, flow through the bores only, x1.25.",
              "Velocities: settling 1.25 m/s, straw cell %.2f m/s, fan annulus %.2f m/s." % (F["velocities_at_need"]["v_cell"],
                                                                                          F["velocities_at_need"]["v_fan_annulus"])],
          X0 + 157 * MM, T - 105 * MM, 114 * MM, size=8.6)
    R.src(c, "paper_design.py system_losses() and CASES; Barlow, Rae & Pope (1999), Idelchik, Shah & London (1978); re-computed independently (J1, F8).")


def b4(d):
    c = P(d, "B4", "LOSS CASES, SLOW FAN, ROBUSTNESS", "how sure is the 5 m/s?", "r31", "R3.1 RUN - AIR TEST DECIDES")
    rows = [["Case", "Loss at 5 m/s", "Leak / inlet penalty", "Full speed", "Margin", "5 m/s needs", "Fan 10 % slow"]]
    for k in ("low", "nominal", "high"):
        v = CASES[k]
        rows.append([{"nominal": "best"}.get(k, k), "%.1f Pa" % v["loss_at_need_Pa"], "%.0f %% / %.0f %%" % (100 * v["leakage"], 100 * v["fan_inlet_penalty"]),
                     "%.2f m/s" % v["v_test_100pct_mps"], "+%.0f %%" % v["speed_margin_pct"], "%d rpm / %.0f %%" % (v["rpm_for_5mps"], v["pwm_for_5mps_pct"]),
                     "%.2f m/s" % v["v_test_if_fan_10pct_slow_mps"]])
    y = R.tbl(c, rows, X0, T, [20, 22, 28, 20, 15, 28, 24], size=9.0, hl=(2,), color_words=False)
    sens = [["If the real losses were", "Full-speed flow", "Test-section speed"]] + [
        ["x%s the best estimate" % k.split("x")[1], "%.1f cfm" % v["Q_cfm"], "%.2f m/s" % v["v_test_mps"]]
        for k, v in F["sensitivity_if_losses_are_higher"].items()]
    y = R.tbl(c, sens, X0, y - 6 * MM, [55, 50, 52], size=9.0, color_words=False)
    R.box_text(c, X0, y - 6 * MM, 157 * MM,
               ["Assemble the air path: straws, both screens, fan plate; no guard.",
                "Bolt every joint dry with M3 x 12; tape every seam.",
                "100 % PWM, off / on / off bracket: read rpm and v_dp.",
                "PASS if v_dp ≥ 5.25 m/s; 5.0-5.5 m/s is marginal (pair ±4.5 %).",
                "If it fails: leaks first, then remove the inlet mesh."],
               title="ACCEPTANCE TEST B4 (build day 4)", fill=PALE_G, title_color=GREEN, size=9.4)
    R.img(c, R.ch_speed_pwm(112, 92, "b4_speed_pwm.png"), X0 + 161 * MM, T - 92 * MM, 112 * MM, 92 * MM)
    R.bul(c, ["Speed range: %.2f m/s at 600 rpm to %.2f m/s at 100 %% PWM." % (F["v_test_at_600rpm_mps"], OP["v_test_mps"]),
              "Worst stack-up (high, 5 %% leak, 15 %% penalty, fan 10 %% slow): %.2f m/s." % F["worst_case_high_losses_fan_10pct_slow_mps"],
              "Measure the real curve with v_dp brackets (run D, B6 step 3)."], X0 + 163 * MM, T - 98 * MM, 108 * MM, size=9.2)
    R.src(c, "paper_design.json fan_check (cases, sensitivity, worst case, acceptance_test: no guard, v_dp from the BMP280 pair); "
             "Calibration_and_Uncertainty.md B4.")


# ============================================================================================ C - CFD
def c1(d):
    c = P(d, "C1", "CFD: WHAT WAS SIMULATED", "3-D lattice-Boltzmann LES of the whole air path", "r3")
    y = R.img_top(c, R.EV(CFDF + "fig01_midplane_mean_velocity.png"), X0, T, 186 * MM, 92 * MM)
    y = R.para(c, "Mean axial speed on the vertical mid-plane, 1.0 mm grid, cube on the sting, fan at 100 % (Q 0.0303 m³/s, 6.19 m/s). "
                  "The u = 0 line marks reversed flow.", X0, y - 4 * MM, 184 * MM, size=8.6, color=GREY)
    g = CFD["grids"]
    rows = [["Grid", "Cells", "Across test section", "Across cube", "Time step"]] + [
        ["%s mm" % k, "%.2f M" % v["cells_million"], "%d" % v["cells_across_test_section"], "%.2f" % v["cells_across_cube"], "%.2f µs" % (v["dt_s"] * 1e6)]
        for k, v in sorted(g.items(), key=lambda kv: float(kv[0]))]
    R.tbl(c, rows, X0, y - 5 * MM, [28, 28, 40, 30, 30], size=9.0, color_words=False)
    x2, w2 = X0 + 192 * MM, CW - 192 * MM
    R.bul(c, ["Solver: D3Q19, regularised BGK + Smagorinsky Cs 0.10, Guo forcing, Bouzidi walls, float32, OpenCL (RTX 4050 laptop GPU).",
              "Domain: inlet plane X -3 mm to 5 mm inside the fan annulus; no symmetry planes.",
              "Screens: one-cell porous layers (K_mesh 1.3, β 0.65).",
              "Straws: 38 mm porous zone fitted to Shah-London (0.8 % error).",
              "Fan: fan-face total pressure follows the Arctic curve; 'q5' runs hold the 5 m/s flow.",
              "Lumped 1-D terms: sharp inlet edge K 0.5, exhaust guard K 0.3.",
              "Time: 0.18 s + 0.12 s averaging (100 %); 0.06 s + 0.10 s (q5).",
              "GPU time of the final runs: 32.2 min."], x2, T, w2, size=8.8, gap=2.8)
    R.src(c, "06_Simulations/1_Airflow_and_Fan/CFD/CFD_results.md / .json (method, grids), figures/fig01; solver 99_Source_Files/CFD/ (run_cfd.py).")


def c2(d):
    c = P(d, "C2", "CFD KEY NUMBERS", "model installed, fan at 100 % unless stated", "r3")
    rows = [["Quantity", "2.0 mm", "1.4 mm", "1.0 mm", "1-D model"],
            ["test-section speed Q/A at 100 % (m/s)", "6.00", "6.05", "**6.19**", "6.27 (5.50-6.53)*"],
            ["core speed at the model station (m/s)", "6.92", "6.79", "-", "-"],
            ["air flow at 100 % (cfm)", "62.3", "62.8", "64.3", "65.1"],
            ["system loss at 5 m/s, room to fan incl. guard (Pa)", "14.0", "13.9", "**11.8**", "9.28 (sealed 9.18)*"],
            ["fan speed for 5 m/s (rpm)", "2510", "2510", "2440", "sealed 2350"],
            ["PWM for 5 m/s (%)", "80.6", "80.4", "**77.8**", "76.5 (sealed 74.4)*"],
            ["core non-uniformity, central 42 mm, empty (%)", "1.78", "0.795", "-", "-"],
            ["same over the central 56 mm, empty (%)", "58.4", "31.1", "-", "-"],
            ["max flow angle in the central 42 mm (°)", "0.877", "0.488", "-", "-"],
            ["floor boundary layer at the model, empty: δ99 (mm)", "5.00", "4.90", "-", "2.3 (δ95, eq. 26)"],
            ["floor displacement thickness, empty (mm)", "2.01", "1.50", "-", "-"],
            ["diffuser perimeter with mean reversed flow, empty (max %)", "60.0", "61.0", "-", "0 (assumed)"],
            ["diffuser pressure recovery Cp (ideal 0.750)", "0.332", "0.584", "0.606", "-"],
            ["contraction-exit perimeter reversed, empty (max %)", "0", "0", "-", "-"],
            ["cube recirculation length behind the rear face (mm)", "28.2", "10.7", "29.5", "-"],
            ["cube pressure-drag coefficient (face pressures)", "1.15", "1.60", "-", "1.05 (assumed)"],
            ["model + sting loss coefficient on q_test", "0.130", "0.110", "-", "-"],
            ["sub-grid / molecular viscosity, test section", "1.50", "0.920", "0.630", "-"]]
    y = R.tbl(c, rows, X0, T, [84, 17, 17, 17, 33], size=8.2, aligns="lrrrl", color_words=False)
    R.para(c, "Grid 1.4 → 1.0 mm: speed +2.3 %, loss at 5 m/s -15 %, PWM for 5 m/s -3.2 %.  * 1-D column = the R3 nominal model the CFD was "
              "compared with; R3.1 fibreglass screens give 9.34 Pa, 6.27 m/s (5.32-6.56 m/s), 76.6 % (B2).", X0, y - 4 * MM, 168 * MM, size=8.2,
           color=GREY)
    R.img_top(c, R.ch_cfd_op(100, 104, "c2_cfd_op.png"), X0 + 173 * MM, T, 100 * MM, 104 * MM)
    R.bul(c, ["CFD speed within 1.3 % of the 1-D best estimate.",
              "CFD loss is x1.3 the 1-D loss: steep fan curve, so little speed is lost.",
              "Extra loss mostly in the diffuser (+1.4 Pa) and inlet mesh (+0.43 Pa)."], X0 + 175 * MM, T - 109 * MM, 96 * MM, size=8.8)
    R.src(c, "CFD_results.md 'Key numbers' / CFD_results.json (predictions, cases, grid_change_pct, one_d); chart redrawn from the json (as fig07).")


def c3(d):
    c = P(d, "C3", "CFD LOSSES VS THE 1-D MODEL", "5 m/s flow held, 1.0 mm grid, model installed", "r3")
    R.img_top(c, R.ch_cfd_losses(140, 118, "c3_cfd_losses.png"), X0, T, 140 * MM, 118 * MM)
    q5 = CFD["cases"]["dx1.0_cube_q5"]
    rows = [["Component", "CFD", "1-D sealed", "Diff."]]
    for k, v in q5["loss_components_Pa"].items():
        o = q5["one_d_sealed_same_Q_Pa"][k]
        rows.append([k, "%.3g" % v, "%.3g" % o, "%.2g" % (v - o) if abs(v - o) > 0.001 else "0"])
    rows.append(["**total (Pa)**", "**11.8**", "**9.16**", "**2.6**"])
    y = R.tbl(c, rows, X0 + 146 * MM, T, [67, 18, 22, 20], size=8.8, aligns="lrrr", color_words=False)
    R.bul(c, ["Flow held at 0.0245 m³/s (4.99 m/s).",
              "Inlet-edge and guard rows are 1-D terms inside the CFD balance, not CFD results.",
              "Biggest gaps: diffuser +1.4 Pa (corner separation), inlet mesh +0.43 Pa, contraction and test section +0.30 Pa each.",
              "Coarse-grid wall layers over-predict friction and separation: an upper-side estimate."], X0 + 146 * MM, y - 5 * MM, 126 * MM, size=9.0)
    R.src(c, "CFD_results.md 'Loss breakdown at 5 m/s'; CFD_results.json cases dx1.0_cube_q5 (loss_components_Pa, one_d_sealed_same_Q_Pa).")


def c3b(d):
    c = P(d, "C4", "CFD: WHERE THE LOSS BUILDS UP", "cumulative total-pressure loss, room → fan face", "r3")
    y = R.img_top(c, R.EV(CFDF + "fig03_total_pressure_loss_vs_1D.png"), X0, T, CW, 120 * MM, align="c")
    R.bul(c, ["Model installed, fan at 100 %; loss divided by q_test = 23.0 Pa (1.0 mm grid).",
              "Three CFD grids (with the lumped inlet edge) against the 1-D model at the same flow (dashed steps).",
              "The CFD curves pull away from the 1-D steps in the diffuser (X 396-564 mm): the corner separation."],
          X0, y - 5 * MM, CW, size=9.4)
    R.src(c, "06_Simulations/1_Airflow_and_Fan/CFD/figures/fig03_total_pressure_loss_vs_1D.png; CFD_results.md 'Figures'.")


def c4(d):
    c = P(d, "C5", "CFD PASS / FAIL CHECKS", "finest grid unless stated", "r3")
    rows = [["Check", "Value", "Criterion", "Result", "What it means"],
            ["Core flow uniformity, model station, 1.4 mm", "0.80 % in the central 42 x 42 mm (31 % in 56 x 56 mm)",
             "≤ 2 % pass, 2-3 % marginal (empty, central 60 %)", "PASS", "model and wake sit in air of one speed; wider square reaches the corners"],
            ["Diffuser separation, empty, 1.4 mm", "61 % of the wall perimeter reversed (max at X 548 mm)", "≤ 2 % of the perimeter = attached",
             "FAIL", "corners stalled: less recovery, more loss, uneven flow at the fan"],
            ["Contraction-exit separation, empty, 1.4 mm", "0 % reversed", "≤ 2 %", "PASS", "the 12° straight-wall contraction gives attached flow"],
            ["Diffuser separation, with model", "49 % reversed", "≤ 2 %", "FAIL", "same, with the cube wake in the diffuser"],
            ["Test-section speed at 100 %, with model", "6.19 m/s (Q / A)", "≥ 5.25 m/s (acceptance test)", "PASS", "the fan reaches 5 m/s with margin"],
            ["Mass balance", "0.39 % max deviation along the tunnel", "< 1 %", "PASS", "same flow through every section"],
            ["Statistical convergence", "-0.089 % drift of Q, 0.13 % rms", "drift < 0.5 %", "PASS", "averages are steady, not a transient"]]
    y = R.tbl(c, rows, X0, T, [52, 58, 50, 18, 95], size=8.2, vcols=(3,))
    R.img(c, R.EV(CFDF + "fig04_test_section_uniformity.png"), X0, 17 * MM, CW, y - 23 * MM)
    R.src(c, "CFD_results.md 'Pass / fail'; figures/fig04 (velocity profiles and deviation map at the model station, empty tunnel).")


def c5(d):
    c = P(d, "C6", "CFD: SEPARATION CHECK", "why the diffuser corners fail and why it does not matter much", "r3")
    R.img_top(c, R.EV(CFDF + "fig05_near_wall_separation_check.png"), X0, T, 196 * MM, T - 18 * MM)
    x2, w2 = X0 + 202 * MM, CW - 202 * MM
    R.bul(c, ["Top: speed 1 mm from the wall, empty tunnel, 100 % fan; negative = reversed.",
              "Bottom: share of the wall perimeter with mean reversed flow.",
              "Contraction: 0 %. Diffuser: up to 61 % empty, 49 % with the model.",
              "First above 2 % at X 396 mm, just after J3; max at X 484 mm (model) / 548 mm (empty).",
              "Wall mid-lines stay attached (0 % midline length reversed at 1 mm, 1.0 mm grid): it is the 4 corners.",
              "Effect: diffuser Cp 0.606 instead of 0.750; the speed target is still met.",
              "Coarse grids and sub-grid viscosity thicken wall layers: an upper-side estimate."], x2, T, w2, size=9.0, gap=3)
    R.src(c, "CFD_results.json cases (separation_diffuser, separation_contraction, diffuser_Cp); CFD_results.md; figures/fig05.")


def c5b(d):
    c = P(d, "C7", "CFD: SPEED AND PRESSURE ALONG THE TUNNEL", "three grids", "r3")
    R.img_top(c, R.EV(CFDF + "fig02_centreline_speed_and_static_pressure.png"), X0, T, 196 * MM, T - 18 * MM)
    x2, w2 = X0 + 202 * MM, CW - 202 * MM
    R.bul(c, ["Top: mean axial speed on a line 20 mm above the model (three grids), the centre line through the model (dashed) and the "
              "1-D Q / A(x).",
              "Core speed at the model station: 6.92 / 6.79 m/s (2.0 / 1.4 mm grid); test-section mean Q / A: 6.00 / 6.05 m/s.",
              "Bottom: area-mean static pressure (gauge) along the tunnel, three grids.",
              "Grey bands: settling chamber, contraction, test section, diffuser."], x2, T, w2, size=9.0, gap=3)
    R.src(c, "06_Simulations/1_Airflow_and_Fan/CFD/figures/fig02_centreline_speed_and_static_pressure.png; CFD_results.md 'Key numbers'.")


def c6(d):
    c = P(d, "C8", "CFD: CUBE WAKE AND CONVERGENCE", "", "r3")
    R.img(c, R.EV(CFDF + "fig06_cube_wake.png"), X0, 17 * MM, 115 * MM, T - 17 * MM)
    x2, w2 = X0 + 120 * MM, CW - 120 * MM
    R.img(c, R.EV(CFDF + "fig08_convergence_history.png"), x2, T - 54 * MM, w2, 54 * MM)
    R.para(c, "Test-section speed during every run; grey = averaging windows.", x2, T - 58 * MM, w2, size=8.2, color=GREY)
    R.head(c, "SUB-GRID MODEL SENSITIVITY (1.0 mm, model, 100 % PWM)", x2, T - 68 * MM, size=9.2)
    s = CFD["sgs_sensitivity"]
    rows = [["Smagorinsky Cs", "Speed", "Loss at 100 %", "Diffuser reversed", "Diffuser Cp"],
            ["0.10 (used)", "%.2f m/s" % s["Cs_0.10"]["v_test_mps"], "%.1f Pa" % s["Cs_0.10"]["loss_Pa"], "%.0f %%" % s["Cs_0.10"]["diffuser_reversed_pct"],
             "%.3f" % s["Cs_0.10"]["diffuser_Cp"]],
            ["0.14", "%.2f m/s" % s["Cs_0.14"]["v_test_mps"], "%.1f Pa" % s["Cs_0.14"]["loss_Pa"], "%.0f %%" % s["Cs_0.14"]["diffuser_reversed_pct"],
             "%.3f" % s["Cs_0.14"]["diffuser_Cp"]]]
    y = R.tbl(c, rows, x2, T - 72 * MM, [32, 26, 28, 34, 28], size=8.2)
    R.bul(c, ["Cube: recirculation 29.5 mm behind the rear face (1.0 mm grid).",
              "Cube face pressures: -15.3 Pa front, -45.3 Pa rear at 100 % (1.0 mm).",
              "Resolved turbulence in the core < 1.4 % with the model.",
              "Averages cover 0.12 s ≈ 6 shedding periods: means to ~1 %."], x2, y - 5 * MM, w2, size=8.6)
    R.src(c, "CFD_results.json (sgs_sensitivity, cases dx1.0_cube_fan100); figures/fig06 (wake: mean, instantaneous, resolved turbulence), fig08.")


def c7(d):
    c = P(d, "C9", "CFD: RUNS NOT USED AND LIMITS", "", "r3")
    w = (CW - 8 * MM) / 2
    y = R.box_text(c, X0, T, w, ["dx1.0_empty_fan100: spurious 2.4 % core turbulence (numerical instability).",
                                 "First set (U_lb 0.04, Cs 0.14): instability from the contraction exit, 6-7 % core 'turbulence'; replaced by U_lb 0.02.",
                                 "1.4 mm runs of that set: grid-origin bug left two inlet layers, 11.8 m/s and -345 Pa; fixed (one inlet layer asserted).",
                                 "Development tests: staircase walls, total-pressure room plenum, actuator-disc fan, U_lb / Cs stability; set-up only.",
                                 "results/debug/ and the raw .npz fields are not in the package (regenerate: run_cfd.py, OpenCL GPU, ~45 min)."],
                   title="RUNS NOT USED, AND WHY", fill=PALE, title_color=ORANGE_D, size=9.4)
    R.box_text(c, X0, y - 2 * MM, w, ["run_cfd.py runs every case, then postprocess.py.", "lbm3d.py = geometry + GPU solver; cfd_case.py = fan control, "
                                      "averaging, reduction.", "CFD_results.json = all numbers; results/ = per-run .json and .log."],
               title="FILES", fill=PALE_B, size=9.4)
    R.box_text(c, X0 + w + 8 * MM, T, w,
               ["Straws = porous zone: single straws, their wakes and the 1 mm gaps round the pack are not resolved.",
                "Screens = one-cell layers with the 1-D Barlow K(Re): only as good as that input.",
                "Fan = boundary following the published curve: no rotor, swirl, tip gap, hub wake or inlet distortion.",
                "Guard and sharp inlet edge are lumped 1-D terms, not CFD.",
                "2-3 mm wall layers get 2-4 cells at 1 mm: boundary layers, friction and separation are least converged (over-predicted).",
                "Weakly compressible: lattice Mach 0.035 at 6 m/s, density change < 0.1 %.",
                "Inlet = uniform total-pressure plane; the inlet-lip vena contracta is lumped (K 0.5).",
                "Sealed and smooth: no leaks, no flange steps or misalignment.",
                "One digitised fan curve; a real fan can differ by about ±10 %."],
               title="LIMITATIONS", fill=PALE_R, title_color=RED, size=9.4)
    R.src(c, "CFD_results.md 'Runs not used', 'Limitations', 'Files'; 06_Simulations/README.md.")


# ============================================================================================ D - measurement chain
def d1(d):
    c = P(d, "D1", "FORCE CHAIN: CAN THE CELL SEE THE CUBE?", "1 kg bar cell + HX711 (gain 128, 10 SPS)", "new", "RE-RUN FOR R3.2 (3 NOV)")
    i, t = MC["inputs"], MC["target"]
    y = eqs(c, X0, T, [(r"$\dfrac{1.0\,mV/V \times 4.3\,V}{9.807\,N} = 438.5\,\mu V/N,\ \ \ 1\ count = \dfrac{4.3\,V}{128 \cdot 2^{24}} = 2.0\,nV$",
                        "cell output per newton; HX711 step at gain 128 (ratiometric)"),
                       (r"$k = 438.5\,\mu V/N\ /\ 2.0\,nV = 218\,982\ counts/N$", None),
                       (r"$F = C_d\,\frac{1}{2}\rho V^2 A,\ \ A = 144\,mm^2,\ \ SNR = F\,k\,/\,\sigma$", None)], size=11, gap=2.2)
    rows = [["Input / result", "Value"], ["cell, excitation", "owned 1 kg bar, 1.0 mV/V (label not read), AVDD 4.3 V"],
            ["sensitivity", "%.0f counts/N (%.1f µV/N; 1 count = %.2f µN)" % (i["counts_per_N"], i["uV_per_N"], i["N_per_count"] * 1e6)],
            ["noise, fan off", "%.1f counts rms per 10 Hz sample = %.4f gram-force" % (i["sigma_off_counts"], i["sigma_off_gf"])],
            ["cube drag at 4 m/s", "%.3f mN = %.0f counts" % (t["cube_F_N"] * 1000, t["cube_F_N"] * i["counts_per_N"])],
            ["SNR at 4 m/s", "**%.1f one sample, %.0f 2.5 s mean, %.0f 30 s bracket**" % (t["snr_single"], t["snr_rolling_2p5s"], t["snr_bracket"])],
            ["target", "SNR ≥ 5 at ≥ 4 m/s: PASS"],
            ["holds while fan-on noise <", "%.0f counts rms (B1 limit 60)" % t["max_sigma_counts_for_pass"]],
            ["min. detectable drag (3 SE)", "about 0.057 mN at every step"]]
    y = R.tbl(c, rows, X0, y - 1 * MM, [42, 90], size=8.8, hl=(5,))
    R.bul(c, ["Noise = HX711 50 nV + bridge Johnson noise; fan vibration and unsteady drag added when running.",
              "Design change needed: none (12 mm cube, 30 s segments, 10 SPS).",
              "Reduction: F_model = F(model + sting) − (29 / 34) F(sting alone); ρ = p / (287.05 T); Cd = 2 F / (ρ V² A)."],
          X0, y - 4 * MM, 132 * MM, size=9.2)
    R.img(c, R.ch_snr(136, 112, "d1_snr.png"), X0 + 137 * MM, T - 112 * MM, 136 * MM, 112 * MM)
    R.src(c, "Calibration_and_Data/measurement_chain.py -> measurement_chain.json / .md 'Force chain' (inputs, target, sweep).")


def d2(d):
    c = P(d, "D2", "HOW WELL Cd IS KNOWN", "expanded uncertainty (k = 2), sting tare subtracted", "new", "RE-RUN FOR R3.2 (3 NOV)")
    y = eqs(c, X0, T, [(r"$\dfrac{u_{Cd}}{Cd} = \sqrt{\left(\dfrac{u_F}{F}\right)^2 + \left(\dfrac{u_\rho}{\rho}\right)^2 + \left(2\dfrac{u_V}{V}\right)^2 + "
                        r"\left(\dfrac{u_A}{A}\right)^2 + \left(\dfrac{u_k}{k}\right)^2}$", None)], size=11.5, gap=2)
    rows = [["Term (1σ)", "Model value", "Source"],
            ["u_F / F, 2 bracketed runs", "cube 2.0 % at 4 m/s, 0.9 % at 6 m/s; sphere 4.6 / 2.1 %", "HX711 noise + drift"],
            ["sting tare", "5 % of the sting drag (~2.2 % of cube drag)", "assumed interference"],
            ["u_V / V (counts twice)", "~4.5 % from the BMP280 pair; 1.5 % with a hot-wire / Pitot", "E2"],
            ["blockage", "Cd reads ~2.4 % high: correct it, keep 1.2 %", "cube + sting 4.12 %"],
            ["u_ρ / ρ", "0.2 %", "BMP280 ±1 hPa, ±1 °C"], ["u_A / A", "1.0 % (12 ± 0.1 mm print)", "assumed"], ["u_k / k", "0.7 %", "B2 calibration"]]
    y = R.tbl(c, rows, X0, y - 1 * MM, [36, 62, 34], size=8.0)
    S = MC["speed_summary"]
    nr = lambda v: "not reached" if v is None else "from %.2f m/s" % v
    rr = [["Model", "Cd ±10 %, force only", "±10 %, + sting tare", "±10 %, good speed ref.", "±25 %, good speed ref.", "best (k=2)", "±25 %, BMP280 pair",
           "pair, at 4-6.3 m/s"]]
    for m in ("cube 12", "sphere 13.54"):
        s = S[m]
        rr.append([m.replace("cube 12", "cube 12 mm").replace("sphere 13.54", "sphere Ø13.54"), nr(s["Cd_within_10pct_precision_only_V"]),
                   nr(s["Cd_within_10pct_with_sting_tare_V"]), nr(s["Cd_within_10pct_full_budget_V"]), nr(s["Cd_within_25pct_full_budget_V"]),
                   "%.1f %%" % s["full_budget_floor_pct"], nr(s["Cd_within_25pct_pair_V"]), "**±%.1f %%**" % s["pair_U2_at_4_to_6p3_pct"]])
    y2 = R.tbl(c, rr, X0, 62 * MM, [27, 32, 32, 34, 34, 22, 36, 32], size=8.0)
    R.para(c, "Comparison only, handheld anemometer ±(3 % + 0.1 m/s): cube ±10 % not reached, ±25 % from 2.05 m/s, best 11.9 %; sphere best 15.2 %. "
              "Cube vs sphere at the same duty does not depend on DP_K: force terms only, ~±5-10 %.", X0, y2 - 3 * MM, CW, size=8.2, color=GREY)
    R.img(c, R.ch_cd_unc(138, 92, "d2_cd.png"), X0 + 135 * MM, T - 92 * MM, 138 * MM, 92 * MM)
    R.src(c, "measurement_chain.json speed_summary, sweep; Calibration_and_Uncertainty.md section 5 (uncertainty terms).")


def d3(d):
    c = P(d, "D3", "PER DUTY STEP: SPEED, DRAG, NOISE", "nominal loss case; speeds for all three cases", "new", "RE-RUN FOR R3.2 (3 NOV)")
    rows = [["Duty", "rpm", "V low / best / high (m/s)", "Cube F (mN)", "Counts", "Noise on (counts)", "SNR 1 sample", "SNR 30 s", "Min. detect. (mN)",
             "Sphere F (mN)", "Sting alone (mN)", "dp pair (Pa)"]]
    for s in MC["steps"]:
        cb, sp, st = s["cube 12"], s["sphere 13.54"], s["sting alone"]
        v = s["V_mps"]
        f = lambda x, fmt: "-" if x is None else fmt % x
        rows.append(["%d %%" % s["duty_pct"], "%.0f" % s["rpm"], "%.2f / %.2f / %.2f" % (v["low"], v["nominal"], v["high"]), "%.3f" % (cb["F_N"] * 1000),
                     "%.0f" % cb["counts"], "%.1f" % cb["sigma_on_counts"], f(cb["snr_single"], "%.1f"), f(cb["snr_bracket"], "%.0f"),
                     f(cb["min_detectable_N_3se"] and cb["min_detectable_N_3se"] * 1000, "%.4f"), "%.3f" % (sp["F_N"] * 1000), "%.3f" % (st["F_N"] * 1000),
                     "%.2f" % s["airspeed_pair"]["dp_Pa"]])
    y = R.tbl(c, rows, X0, T, [16, 15, 38, 21, 17, 22, 22, 19, 24, 24, 26, 22], size=8.6, aligns="lrcrrrrrrrrr", color_words=False)
    R.bul(c, ["4 m/s ≈ 58 % duty (nominal); the cube target is met from there up.",
              "Speeds from paper_design's fan + loss model at each duty (fan laws, PWM map 600 rpm at 5 %).",
              "Sting alone: 34 mm in the flow; with a model 29 mm (tare scaled 29 / 34).",
              "Sphere drag ~0.43 x the cube's; the sting alone drags about as much as the sphere."], X0 + 150 * MM, y - 6 * MM, CW - 150 * MM, size=9.2)
    R.img(c, R.ch_drag_duty(144, y / MM - 22, "d3_drag.png"), X0, 18 * MM, 144 * MM, y - 22 * MM)
    R.src(c, "measurement_chain.json steps (nominal) and steps_by_case (V low / high); measurement_chain.md 'Per duty step'.")


def d4(d):
    c = P(d, "D4", "EVERY SENSOR, STEP TO STEP", "pass = change ≥ 3 x the noise of the change (two 30 s means)", "new", "RE-RUN FOR R3.2 (3 NOV)")
    keys = [("rpm", "rpm", "%.0f / %.0f"), ("ina219_mA", "INA219 mA", "%.2f / %.2f"), ("ina219_mW", "INA219 mW", "%.1f / %.1f"),
            ("mpu_mg", "MPU6050 mg", "%.2f / %.2f"), ("ntc_K", "NTC K", "%.4f / %.4f"), ("dp_pair_Pa", "pair dp Pa", "%.2f / %.2f"),
            ("force_cube 12", "cube counts", "%.0f / %.0f"), ("force_sphere 13.54", "sphere counts", "%.1f / %.1f")]
    rows = [["Step"] + [k[1] for k in keys]]
    for ck in MC["checks"]:
        r = [ck["from_to"]]
        for k, lab, fmt in keys:
            ch, res = ck[k]
            v = ck["verdict"][k]
            r.append((fmt % (ch, res)) + "  " + ("PASS" if v == "PASS" else "FLAG"))
        rows.append(r)
    y = R.tbl(c, rows, X0, T, [21] + [31.5] * 8, size=8.0, color_words=False)
    # colour the verdict words: redraw is simpler as a legend line
    R.para(c, "Each cell: change / noise of the change, then the verdict. Nominal loss case.", X0, y - 3 * MM, CW, size=8.2, color=GREY)
    fl = MC["flags_by_case"]
    nice = {"rpm": "rpm", "ina219_mA": "INA219 current", "ina219_mW": "INA219 power", "ntc_K": "ambient NTC", "dp_pair_Pa": "BMP280 pair dp",
            "mpu_mg": "MPU6050", "force_cube 12": "cube drag", "force_sphere 13.54": "sphere drag"}
    fr = [["Flags in each loss case", "low", "best estimate", "high"]]
    for k in nice:
        fr.append([nice[k]] + [(", ".join(fl[cs][k]) if fl[cs][k] else "none") for cs in ("low", "nominal", "high")])
    R.tbl(c, fr, X0, y - 9 * MM, [38, 78, 78, 79], size=8.4, color_words=False)
    R.src(c, "measurement_chain.json checks, checks_by_case, flags_by_case; measurement_chain.md 'Every sensor, step to step'.")


def d5(d):
    c = P(d, "D5", "WHY SOME SENSORS ARE FLAGGED", "flags are expected, not faults", "new", "RE-RUN FOR R3.2 (3 NOV)")
    y0 = R.img_top(c, R.ch_steps(160, 128, "d5_steps.png"), X0, T, 160 * MM, 128 * MM)
    x2, w2 = X0 + 166 * MM, CW - 166 * MM
    y = R.box_text(c, x2, T, w2, ["Sphere drag ≈ 0.43 x the cube's. Below ~2 m/s a step is under 3 x noise.",
                                  "Use 60 s segments there, or report the sphere from ~2.5 m/s."], title="SPHERE DRAG", size=9.0)
    y = R.box_text(c, x2, y, w2, ["Below ~1486 rpm the fan vibration (30 mg at full speed, ~rpm², assumed) is under the 7.4 mg floor.",
                                  "Sampled at 100 Hz: the 50 Hz fan line sits at Nyquist. B3 measures it."], title="MPU6050", size=9.0)
    y = R.box_text(c, x2, y, w2, ["Air temperature does not follow the duty: correct.",
                                  "It sees its own self-heating fall (0.075 K at the first step, then mK).",
                                  "35.8 mV/K at 28 °C; ADC step 0.021 K; row ±0.040 K; CSV prints 0.01 K."], title="AMBIENT NTC", size=9.0)
    R.box_text(c, x2, y, w2, ["U5 sits in the pod: settling-chamber static, 7.2 Pa below room at 100 %.",
                              "Not a speed sensor (N/A). Its job is density: u(ρ)/ρ = 0.20 %."], title="BMP280 U5 ALONE", size=9.0)
    R.para(c, "BMP280 pair dp passes every step in all three loss cases (≥ 3 x 0.28 Pa; noise assumed until B6).", X0, y0 - 5 * MM, 158 * MM,
           size=9.2, font="Bold", color=GREEN)
    R.src(c, "measurement_chain.md 'Flags and what they mean'; measurement_chain.json (ntc, bmp280, mpu6050 per step).")


def d6(d):
    c = P(d, "D6", "FALLBACKS, BLOCKAGE, AIR PATH", "", "new", "RE-RUN FOR R3.2 (3 NOV)")
    rows = [["If the force had missed (allowed, not needed)", "Gain"], ["13.7 mm cube (blockage with sting 5.0 %)", "force x1.3"],
            ["flat plate 13.7 x 13.7 mm normal to the flow", "force x1.45"], ["60 s instead of 30 s segments", "bracket SE x1.41 better"],
            ["firmware 2.5 s moving average (display only; CSV keeps raw)", "SNR x5"],
            ["HX711 80 SPS (lift RATE pin 15 from GND)", "white noise 15.81 → 10.06 nV per second, but loses the 10 Hz filter nulls; hardware change"]]
    y = R.tbl(c, rows, X0, T, [80, 54], size=9.2, color_words=False)
    b = MC["blockage"]
    rr = [["Blockage, model + exposed sting / 4900 mm²", "%"], ["cube 12 mm + sting", "%.2f" % b["cube 12 + sting"]],
          ["sphere Ø13.54 mm + sting", "%.2f" % b["sphere 13.54 + sting"]], ["13.7 mm cube + sting", "%.2f" % b["13.7 mm cube + sting"]],
          ["each NTC probe at its own station", "1.04 (30 / 45 mm upstream, 18 mm aside)"], ["limit", "5"]]
    R.tbl(c, rr, X0, y - 8 * MM, [80, 54], size=9.2, color_words=False)
    x2, w2 = X0 + 140 * MM, CW - 140 * MM
    R.box_text(c, x2, T, w2,
               ["Checked part by part against air_path_reference_R3.1.json: 23 air-path, model and probe parts incl. the Ø8 mm sting hole.",
                "Result: IDENTICAL apart from the intended R3.2 changes.",
                "M08: one Ø2 mm tap at X 57 mm, Z 120 mm; sealed by the pod (+Y), taped (-Y).",
                "R02 guard removed: downstream of the fan; its ~1.3 Pa still counted.",
                "R3.1 vs R3: screens now fibreglass (0.3 mm modelled, open area 0.64); P05 stored elsewhere; sting 1 mm shorter at the bottom, "
                "top still Z 119 mm, 29 mm in the flow.",
                "So the R3 CFD still applies: 0.80 % core non-uniformity, ~2-3 mm wall layer at the model, 6.19 m/s."],
               title="AIR PATH: WHY THE R3 CFD STILL HOLDS", fill=PALE_G, title_color=GREEN, size=9.4)
    R.src(c, "measurement_chain.json (options_if_force_missed, blockage, air_path_check); air_path_reference_R3.1.json; Design_Checks.md 'Flow numbers'.")


ASSUME = [("hx711_noise_nV", "50 nV", "HX711: 50 nV rms at gain 128, 10 SPS"), ("hx711_noise_80sps_nV", "90 nV", "HX711: at 80 SPS"),
          ("bridge_ohm", "1000 Ω", "typical 1 kg bar cell (measure)"), ("johnson_bw_hz", "5 Hz", "noise bandwidth of the 10 SPS output"),
          ("moving_mass_g", "15 g", "cube 1 + sting 1.2 + P08 4 + cell free end 9 g"),
          ("vib_x_at_balance_mg_at_3000rpm", "3 mg", "ASSUMED drag-direction vibration at full speed (B1)"),
          ("hx711_filter", "sinc min(1, 10/(πf))", "10 SPS filter, worst case between nulls"),
          ("unsteady_drag_frac", "0.1", "rms unsteady / mean drag at St 0.13, filtered"),
          ("random_walk_counts_per_min", "10 counts", "ASSUMED zero wander after 15 min warm-up (B1)"),
          ("thermal_zero_drift_counts_per_s", "0.06", "0.1 % FS / 10 °C x 1 °C/h room drift"),
          ("sting_tare_interference", "0.05", "1σ of the sting-alone tare"),
          ("u_V_rel", "0.015", "1σ speed with a GOOD reference (not in the BOM)"),
          ("handheld_anemometer_spec", "±(3 % + 0.1 m/s)", "comparison only; none bought"),
          ("pair_sigma_p_Pa", "0.3 Pa", "ASSUMED one BMP280 reading (x16, IIR 16); B6"),
          ("pair_n_eff_30s", "9", "independent dp values in 30 s (~1.7 s correlation)"),
          ("pair_zero_drift_Pa", "0.1 Pa", "ASSUMED zero change within a bracket; B6"),
          ("pair_floor_tap_bias", "0.03", "ASSUMED ±3 % of q: model's field at the sting hole"),
          ("pair_DP_K_firmware", "1.05", "model: 1.023 / 1.044 / 1.130 at 5 m/s"),
          ("blockage_u_rel", "0.012", "half the ~2.4 % blockage correction"),
          ("fan_bus_V", "11.5 V", "INA219 bus after the 1N5822 (SPICE deck 11)"),
          ("u_area_rel", "0.0096", "12 ± 0.1 mm print: 2 x 0.1 / 12 / √3"),
          ("u_force_cal_rel", "0.007", "masses ±1 mg on ≥ 1 g, pulley friction residual"),
          ("bmp280_abs_Pa / _K", "100 Pa / 1 K", "BMP280 datasheet absolute accuracy"),
          ("bmp280_noise_Pa", "0.2 Pa", "datasheet, x16 + IIR 16 (firmware setting)"),
          ("fan_current_A_at_3000", "0.3 A", "rating 0.33 A; I ~ I0 + k rpm³"),
          ("fan_current_I0_A / stopped", "0.015 / 0.008 A", "electronics, bearing friction; 0 rpm mode"),
          ("fan_current_ripple_rel", "0.1", "commutation ripple in one 532 µs conversion"),
          ("ina219_lsb_mA / power", "0.1 mA / 2.0 mW", "Adafruit 32 V / 2 A calibration"),
          ("fan_rpm_jitter_rel", "0.002", "rms of the 1 s tach values"),
          ("esp32_adc_noise / lsb", "4 mV / 0.76 mV", "per reading (WiFi off); 12 bit over ~3.1 V; 8 reads averaged"),
          ("ntc_delta_still_mW_per_K", "2.0", "MF58 still air (≥ 2 mW/°C); leads 1.5 mW/K"),
          ("ntc_body_mm / recovery", "Ø1.9 x 3.8 / 0.85", "DO-35 glass body; reads static + 0.85 V²/2cp"),
          ("mpu_noise / bandwidth", "400 µg/√Hz / 113 Hz", "datasheet; DLPF 94 Hz x 1.2"),
          ("vib_fan_saddle_mg_at_3000rpm", "30 mg", "ASSUMED at the fan saddle (~1.6 mm/s at 50 Hz); B3"),
          ("room_T_C", "28 °C", "lab air temperature")]


def d7(d):
    c = P(d, "D7", "MEASUREMENT-CHAIN ASSUMPTIONS", "ASSUMED values are measured by the bench tests", "new", "RE-RUN FOR R3.2 (3 NOV)")
    half = (len(ASSUME) + 1) // 2
    w = (CW - 6 * MM) / 2
    for k in range(2):
        rows = [["Name", "Value", "Basis"]] + [list(r) for r in ASSUME[k * half:(k + 1) * half]]
        R.tbl(c, rows, X0 + k * (w + 6 * MM), T, [46, 30, w / MM - 76], size=8.0, color_words=False)
    R.src(c, "measurement_chain.md / .json 'Assumptions' (values and basis as written there).")


# ============================================================================================ E - airspeed pair
def e1(d):
    c = P(d, "E1", "AIRSPEED FROM TWO BMP280s", "no anemometer: dp between settling chamber and test section", "new", "NEW IN R3.2 - NOISE ASSUMED")
    R.img(c, R.airspeed_schematic(184, 84, "e1_side.png"), X0, T - 84 * MM, 184 * MM, 84 * MM)
    x2, w2 = X0 + 188 * MM, CW - 188 * MM
    y = eqs(c, x2, T, [(r"$\Delta p = p_{U5} - p_{U10} = K\,\frac{1}{2}\rho v^2$", None),
                       (r"$v_{dp} = \sqrt{\dfrac{2\,\Delta p}{\rho\,K}},\ \ K = 1.05$", None)], size=11.5, gap=3)
    k = AP["DP_K_at_5mps"]
    rows = [["Loss case", "DP_K at 5 m/s", "speed read with 1.05"], ["low", "%.3f" % k["low"], "1.3 % low"], ["best", "**%.3f**" % k["nominal"], "0.5 % low"],
            ["high", "%.3f" % k["high"], "3.8 % high"]]
    R.tbl(c, rows, x2, y - 1 * MM, [22, 26, 37], size=8.8, color_words=False)
    y2 = eqs(c, X0, T - 92 * MM, [(r"$K = 1 - \left(\dfrac{A_{test}}{A_{settle}}\right)^2 + \dfrac{\Delta p_{J1\,screen} + \Delta p_{contraction} + "
                                   r"\frac{1}{2}\Delta p_{walls}}{q}$", "from the 1-D loss model; area term 1 - (70² / 140²)² = 0.9375")],
             size=11.5, gap=2)
    R.bul(c, ["U5 (0x76): sealed P10 pod over the Ø2 mm tap, after the straws.",
              "U10 (0x77): sealed balance box, open to the test section only by the Ø8 mm sting hole.",
              "The dropped exhaust guard is downstream of both taps: DP_K unaffected.",
              "Noise (assumed): 0.3 Pa per reading → dp 0.42 Pa; 30 s off/on/off bracket 0.20 Pa incl. 0.1 Pa zero drift.",
              "Firmware learns the dp zero 8 s after duty 0 and rpm 0 (EMA 0.05); shows 0 below 0.3 Pa."], X0, y2 - 2 * MM, CW, size=9.4)
    R.src(c, "Calibration_and_Data/airspeed_pair.py -> airspeed_pair.json / .md; ELECTRICAL_NOTES.md 'Airspeed pair'; firmware DP_K 1.05.")


def e2(d):
    c = P(d, "E2", "dp AND SPEED UNCERTAINTY PER STEP", "nominal case; the other two cases on the right", "new", "NEW IN R3.2 - NOISE ASSUMED")
    rows = [["Duty", "v (m/s)", "dp (Pa)", "Step (Pa)", "u(v) 1 reading", "u(v) 30 s", "u(v) DP_K", "u(v) floor tap", "u(v) total 1σ"]]
    for s in AP["steps_nominal"]:
        rows.append(["%d %%" % s["duty_pct"], "%.2f" % s["v_mps"], "%.2f" % s["dp_Pa"], "%.2f" % s["dp_change_vs_prev_Pa"], "%.1f %%" % s["u_v_rand_per_reading_pct"],
                     "%.2f %%" % s["u_v_rand_30s_bracket_pct"], "%.1f %%" % s["u_v_sys_K_pct"], "%.1f %%" % s["u_v_sys_floor_tap_pct"],
                     "**%.1f %%**" % s["u_v_total_1sigma_pct"]])
    y = R.tbl(c, rows, X0, T, [14, 15, 15, 16, 21, 17, 17, 20, 21], size=8.5, aligns="lrrrrrrrr", color_words=False)
    rr = [["Duty", "V low / best / high (m/s)", "dp low / best / high (Pa)", "v_dp shown, best (m/s)", "u(v) 1σ", "U5 below room (Pa)"]]
    for i, s in enumerate(MC["steps"][1:], 1):
        lo, hi = MC["steps_by_case"]["low"][i], MC["steps_by_case"]["high"][i]
        ap = s["airspeed_pair"]
        rr.append(["%d %%" % s["duty_pct"], "%.2f / %.2f / %.2f" % (s["V_mps"]["low"], s["V_mps"]["nominal"], s["V_mps"]["high"]),
                   "%.2f / %.2f / %.2f" % (lo["airspeed_pair"]["dp_Pa"], ap["dp_Pa"], hi["airspeed_pair"]["dp_Pa"]), "%.2f" % ap["v_dp_mps"],
                   "%.1f %%" % ap["u_v_1sigma_pct"], "%.1f" % ap["u5_below_room_Pa"]])
    R.tbl(c, rr, X0, y - 7 * MM, [14, 39, 41, 30, 16, 26], size=8.5, aligns="lccrrr", color_words=False)
    x2 = X0 + 171 * MM
    R.img(c, R.ch_uv(CW / MM - 171, 80, "e2_uv.png"), x2, T - 80 * MM, CW - 171 * MM, 80 * MM)
    R.bul(c, ["Every 10 % step: change ≥ 3 x 0.20 Pa (yes, all cases).",
              "At 4-6.3 m/s: u(v) ≈ 4.5 %, mostly DP_K.",
              "u(Cd) from speed = 2 u(v) ≈ 9 %.",
              "v_dp reads 0.5 % low at the best case.",
              "U5 below room = inlet + mesh + straws + stops + settling q: < 0.01 % on ρ."], x2, T - 87 * MM, CW - 171 * MM, size=9.0)
    R.src(c, "airspeed_pair.json steps_nominal; measurement_chain.json steps / steps_by_case (airspeed_pair); airspeed_pair.md table.")


def e3(d):
    c = P(d, "E3", "POD AND U10 FIT, AND THE BENCH TESTS", "", "new", "NEW IN R3.2 - FROM THE SPEC")
    a = PE["airspeed_pair"]
    rows = [["Item", "Value (from tunnel_spec.json)"],
            ["Tap in M08 (+Y; -Y taped over)", "Ø%g mm at X %.0f mm, Z %.0f mm" % (a["tap_mm"]["d"], a["tap_mm"]["x"], a["tap_mm"]["z"])],
            ["P10 pod, 34 x 12 x 28 mm, 3 mm walls, 100 % infill", "X %.0f-%.0f, Y %.0f-%.0f, Z %.0f-%.0f mm; cavity X %.0f-%.0f, Z %.0f-%.0f mm" %
             (*a["pod_mm"]["x"], *a["pod_mm"]["y"], *a["pod_mm"]["z"], *a["pod_mm"]["cavity_x"], *a["pod_mm"]["cavity_z"])],
            ["Tap inside the cavity", "yes: hole edge %.0f mm from the nearest cavity wall" % a["tap_to_cavity_end_mm"]],
            ["Pod to the J1 flange (face X 73 mm)", "%.0f mm; the J1 +Y mid-side bolt (Y 80.5, Z 120 mm) is in the pod's Y / Z footprint" % a["pod_to_J1_face_mm"]],
            ["That bolt vs the pod", "head + washer upstream: %.1f mm clear (use this way); nut upstream: %.1f mm" % (a["pod_to_bolt_head_mm"],
                                                                                                                   a["pod_to_bolt_end_if_nut_upstream_mm"])],
            ["U10 (15 x 3 x 11.5 mm) on the +Y box wall", "X %.0f-%.0f, Z %.0f-%.1f mm: %.1f mm from the +X end wall, %.1f mm above the Ø%g mm cable hole" %
             (*a["u10_mm"]["x"], *a["u10_mm"]["z"], a["u10_to_box_end_wall_mm"], a["u10_above_cable_hole_mm"], a["cable_hole_mm"]["d"])],
            ["History", "centred on the tap the pod spanned X 40-74 mm: 1 mm into J1 → moved 8 mm upstream (3 Nov)"]]
    y = R.tbl(c, rows, X0, T, [78, 195], size=9.2, color_words=False)
    w = (CW - 6 * MM) / 2
    R.box_text(c, X0, y - 7 * MM, w,
               ["1 (desk, before gluing): both modules side by side, 5 min. dp SD over 1 s ≤ 0.6 Pa; drift ≤ 0.5 Pa / 5 min.",
                "2 (installed): fan 100 %, dp ~24 Pa. Press seams / lid-port plug: dp must not move > 0.5 Pa. Fan off: 0 ± 0.3 Pa within 10 s.",
                "3 (steps): 30 / 60 / 100 % brackets; v_dp / rpm constant within 5 % above 30 % duty."],
               title="BENCH TEST B6 - THE PAIR", fill=PALE_G, title_color=GREEN, size=9.4)
    R.box_text(c, X0 + w + 6 * MM, y - 7 * MM, w,
               ["Borrow a hot-wire / Pitot once: fit DP_K = dp / (½ ρ v_ref²) at the Ø12 mm lid port.",
                "Set it in the firmware (DP_K) and the logger (wind_tunnel_logger.DP_K).",
                "Then the cube's Cd returns to ±10 % from 3.4 m/s (D2)."], title="IF A REFERENCE CAN BE BORROWED", fill=PALE_B, size=9.4)
    R.src(c, "performance_estimates.json airspeed_pair; Design_Checks.md 'Airspeed pair'; Calibration_and_Uncertainty.md B6; PENDING_CHANGES.md row 5.")


# ============================================================================================ F - SPICE
def f1(d):
    c = P(d, "F1", "CIRCUIT SIMULATIONS: WHAT WAS RUN", "ngspice 47 + LTspice 26.1.1, 31 Oct 2026", "r31", "R3.1 RUN - U10 BY HAND (F2)")
    rows = [["Deck", "What", "Key result (R3.1 run)", "Verdict"],
            ["01", "fan PWM driver Q1 2N2222A", "fan input low 16.6 mV at 4.98 mA; 25 kHz, inverted", "PASS"],
            ["02", "tach input", "GPIO27 -0.223 ... 3.315 V; rise 3.42 µs", "PASS"],
            ["03", "ambient NTC MF58 B3950", "-36.7 mV/K at 25 °C; ±4.9 °C uncalibrated", "calibrate (B5)"],
            ["04", "heated probe (HOLD)", "open NTC 1.945 V; bead 7.08 mW at 12.0 V", "HOLD: bead rating"],
            ["05", "RC filters", "25 kHz pick-up -23.0 dB worst; 1 kS/s error ≤ 0.72 mV", "PASS"],
            ["06", "I2C rise, RC per side", "3.3 V side 165 ns at 100 pF (1.95 kΩ)", "PASS (R3.1)"],
            ["07", "BSS138 level shifter", "LCD-line sink 2.93 mA (limit 3); 5 V side to 100 pF", "PASS - short LCD leads"],
            ["08", "power budget (calc)", "12 V: 360 mA normal, 426 mA worst; USB 122 mA max", "PASS"],
            ["09-10", "old LTspice decks vs ngspice", "identical to 6 digits; 1.9e-11 V", "PASS"],
            ["11", "power path: inrush, surge, fan node", "fan node 11.50 V nominal, 10.62 V worst", "PASS"],
            ["R3.2", "decks 06 / 07 with U10", "edited for 2.42 k / 3.33 k; not re-run (no ngspice here)", "hand calc PASS (F2)"]]
    y = R.tbl(c, rows, X0, T, [16, 58, 128, 71], size=9.2)
    R.bul(c, ["Whole run: 72 PASS, 23 FAIL, 4 INFO / HOLD. Most FAILs are deliberate what-ifs or rejected options.",
              "Models: Q2N2222A (National 1988; Zetex check), BSS138 (onsemi; Fairchild check), 1N5822 ST model + a worst-case VF variant.",
              "1N5822 model: VF 0.318 V at 0.33 A, 0.355 V at 1 A, 0.408 V at 3 A (typical); VFMAX variant 0.525 V at 3 A.",
              "Re-run: python run_all.py (~3.5 min); finds ngspice by option, env variable, known folders, PATH.",
              "Not modelled: fan motor, PCF8574 output stage, ESP32 ADC beyond a sampling network, adapter loop, fuse heating; all at 27 °C."],
          X0, y - 7 * MM, CW, size=9.6)
    R.src(c, "06_Simulations/2_SPICE_circuit/SPICE_results.md (all sections), out/key_numbers.txt, out/results.json, out/run_all_console.txt.")


def f2(d):
    c = P(d, "F2", "I2C WITH U10: THE PULL-UP FIX", "decks 06 / 07 edited, solved by hand (no ngspice here)", "hand")
    R.img(c, R.ch_i2c(168, 84, "f2_i2c.png"), X0, T - 84 * MM, 168 * MM, 84 * MM)
    x2, w2 = X0 + 173 * MM, CW - 173 * MM
    y = eqs(c, x2, T, [(r"$t_{rise} = R_p C \ln(7/3) = 0.847\,R_p C$", "0.3 → 0.7 VDD; ≤ 1000 ns"),
                       (r"$I = \dfrac{3.3 - 0.4}{R_{3V3}} + \dfrac{5.0 - 0.4}{R_{5V}}$", "sink at VOL 0.4 V; ≤ 3 mA")], size=11, gap=2.5, note_size=8.4)
    R.bul(c, ["Check: 1.95 kΩ at 100 pF gives 165.2 ns, the R3.1 ngspice value.",
              "5 V side: converter 10 kΩ || backpack 4.7 kΩ = 3.197 kΩ → 1.44 mA.",
              "Each GY-BMP280 carries its own 10 kΩ pair (ASSUMED).",
              "U10 adds module + 30 cm lead: ~20-40 pF per line (assumed)."], x2, y - 2 * MM, w2, size=8.8)
    rows = [["3.3 V-side configuration", "Rp per line", "Rise 50 / 100 / 200 / 300 / 400 pF (ns)", "Largest C for 1000 ns", "LCD-line sink", "Verdict"],
            ["R3.1 (U5, no U10), MPU fitted", "1.950 kΩ", "83 / 165 / 330 / 496 / 661", "605 pF", "1.49 + 1.44 = 2.93 mA", "pass, 0.07 mA margin"],
            ["R3.2, every pull-up kept", "1.632 kΩ", "69 / 138 / 277 / 415 / 553", "723 pF", "1.78 + 1.44 = 3.22 mA", "FAIL"],
            ["R3.2, U10 lifted only (= R3.1 bus)", "1.950 kΩ", "83 / 165 / 330 / 496 / 661", "605 pF", "2.93 mA", "pass, 2 % margin only"],
            ["**R3.2 case A: U5 + U10 lifted, MPU fitted**", "**2.423 kΩ**", "103 / 205 / 411 / 616 / 821", "487 pF", "1.20 + 1.44 = 2.64 mA",
             "PASS, 12 % margin"],
            ["**R3.2 case B: U10 lifted, no MPU6050**", "**3.333 kΩ**", "141 / 282 / 565 / 847 / 1130", "354 pF", "0.87 + 1.44 = 2.31 mA",
             "PASS (rise fails > 354 pF)"],
            ["R3.2, U5 + U10 lifted, no MPU (avoid)", "5.000 kΩ", "212 / 424 / 847 / 1271 / 1695", "236 pF", "0.58 + 1.44 = 2.02 mA", "weak bus"]]
    y = R.tbl(c, rows, X0, T - 90 * MM, [64, 22, 58, 32, 40, 57], size=8.6, hl=(4, 5))
    R.para(c, "Deck-07 cases at 2.423 kΩ: backpack 10 kΩ → 2.12 mA; backpack without pull-ups → 1.66 mA; R10 / R11 wrongly fitted → 3.61 mA (FAIL, "
              "so R10 / R11 stay DNP). Decision 4 Nov (user: 'no risks'): PENDING_CHANGES row 6 applied with the larger margin.", X0, y - 4 * MM, CW,
           size=8.8, color=GREY)
    R.src(c, "06_Simulations/2_SPICE_circuit/decks/06_i2c_rise_R3.2_hand_calc.md; SPICE_results.md R3.2 note; ELECTRICAL_NOTES.md.")


def f3(d):
    c = P(d, "F3", "I2C BUS CHECK AND HOW TO LIFT A PULL-UP", "applied 4 Nov 2026 - do it before power-up", "hand")
    w = (CW - 8 * MM) / 2
    y = R.box_text(c, X0, T, w, ["Whole I2C bus wired, EVERYTHING unpowered (USB out, SW1 off).",
                                 "Meter on 20 kΩ: red on the breadboard 3V3 rail, black on SDA (column 25), then SCL (column 26).",
                                 "Red on 3V3 keeps the chips' protection diodes reverse-biased: the meter reads only the pull-ups."],
                   title="MEASURE", fill=PALE_B, size=10)
    rows = [["Reading on both lines", "Do"], ["2.2-4.0 kΩ", "OK: sink ≤ 2.76 mA (8 % under 3 mA); rise ≤ 1000 ns up to ~295 pF"],
            ["below 2.2 kΩ (expect ~1.95 kΩ with the MPU6050)", "lift U5's two pull-ups too; measure again (expect ~2.4 kΩ)"],
            ["above 4.0 kΩ", "do not power up: a module or link is missing, or both BMP280s lifted without the MPU6050 (fit it, or add 4.7 kΩ "
                             "from SDA and SCL to 3V3)"]]
    y = R.tbl(c, rows, X0, y - 3 * MM, [50, w / MM - 50], size=9.4, color_words=False)
    R.box_text(c, X0 + w + 8 * MM, T, w,
               ["Module unpowered and unplugged. Meter on 20 kΩ, one probe on the module's VCC pin.",
                "Touch both ends of each tiny resistor (0603 / 0402). The one with 0 Ω from an end to SDA and ~10 kΩ across itself is the SDA "
                "pull-up; find SCL the same way.",
                "Do NOT touch the resistors on CSB / SDO.",
                "Remove only those two: heat one end and lift with tweezers, or break it off with a craft-knife tip.",
                "Check: SDA-VCC and SCL-VCC now read far above 10 kΩ. Then do the bus check."],
               title="HOW TO LIFT A GY-BMP280 PULL-UP", fill=PALE, title_color=ORANGE_D, size=10)
    ds.warn(c, "Still to do on the PC with ngspice: python run_all.py; expect deck 07 near 2.64 mA. Above 3 mA: report it before anyone powers the bus.",
            X0, min(y, 90 * MM) - 10 * MM, CW, size=10)
    R.src(c, "06_i2c_rise_R3.2_hand_calc.md 'Acceptance window', 'How to lift', 'Still to do'; R3.2_CHANGE_REQUEST.md step 5.")


def f4(d):
    c = P(d, "F4", "DECK 01: FAN PWM DRIVER", "GPIO25 → 1 kΩ → Q1 2N2222A (10 kΩ base pull-down) → fan pin 4", "r31")
    R.img_top(c, R.EV(SPP + "01_fan_pwm_waveforms.png"), X0, T, 140 * MM, T - 17 * MM)
    x2, w2 = X0 + 145 * MM, CW - 145 * MM
    y = R.img_top(c, R.EV(SPP + "01_fan_pwm_edges.png"), x2, T, w2, 60 * MM)
    rows = [["Check", "Result", "Limit"], ["fan input low (Vce sat)", "16.6 mV at 4.98 mA (Zetex 28.5 mV)", "< 0.8 V: PASS"],
            ["GPIO25 source current", "2.48 mA", "< 20 mA: PASS"], ["edges", "low 26 ns after GPIO rise; 90 % high in 2.84 µs (weak)", "< 4 µs: PASS"],
            ["high fraction at 10 / 50 / 90 %", "88.8 / 48.8 / 8.8 % (SPEC); 87.1 / 47.1 / 7.1 % (WEAK)", "1-3 points offset"],
            ["GPIO floating at reset", "fan input 5.25 V (full speed); 5.15 / 4.33 V with the ~45 kΩ pull-up", "stays high: PASS"]]
    y = R.tbl(c, rows, x2, y - 4 * MM, [38, 62, 28], size=8.4, color_words=False)
    R.bul(c, ["Fan input bracketed: SPEC 5.25 V / 1.05 kΩ (5 mA), WEAK 5.25 V / 10 kΩ, 100 pF each.",
              "Duty is inverted in firmware (GPIO high = fan low).",
              "Bench: confirm the Q1 pinout (E-B-C); scope pin 4 at 10 % duty."], x2, y - 4 * MM, w2, size=8.8)
    R.src(c, "SPICE_results.md section 1; decks/01_fan_pwm_driver.cir; plots 01_fan_pwm_waveforms.png, 01_fan_pwm_edges.png.")


def f5(d):
    c = P(d, "F5", "DECK 02: TACH INPUT", "fan open collector → 100 pF / 0.5 µH cable → GPIO27, 10 kΩ to 3.3 V, 50 pF", "r31")
    R.img_top(c, R.EV(SPP + "02_tach_input.png"), X0, T, 186 * MM, T - 17 * MM)
    x2, w2 = X0 + 192 * MM, CW - 192 * MM
    rows = [["Check", "Result"], ["rise 10-90 %", "3.42 µs = 2.0 % of the 3 kHz half period: PASS"], ["low level", "7.2 mV: PASS (< VIL)"],
            ["GPIO27 range", "-0.223 ... +3.315 V, no clamp current: PASS"],
            ["what-if: 47 kΩ pull-up to 12 V in the fan", "3.96 V, 105 µA into the clamp: FAIL (hypothetical)"]]
    y = R.tbl(c, rows, x2, T, [30, w2 / MM - 30], size=8.6, color_words=False)
    R.bul(c, ["The 3 kHz case is a stress test; the real tach is 100 Hz at 3000 rpm (2 PPR).",
              "Bench: measure the tach pin's open-circuit voltage (must not exceed 3.3 V) and its pulses per rev."], x2, y - 5 * MM, w2, size=9.0)
    R.src(c, "SPICE_results.md section 2; decks/02_tach_input.cir; plot 02_tach_input.png.")


def f5b(d):
    c = P(d, "F6", "DECK 05: RC FILTERS AND ADC SAMPLING", "knob C3 and NTC C4 100 nF, assumed ADC load 20 pF / 1 kΩ / 0.5 µs", "r31")
    y = R.img_top(c, R.EV(SPP + "05_rc_filters.png"), X0, T, CW, 92 * MM, align="c")
    rows = [["Check (knob C3, NTC C4 100 nF)", "Result", "Verdict"],
            ["-3 dB corners", "knob 637 Hz (mid) / 1769 Hz (10 %); NTC 207 / 318 / 799 Hz at 0 / 25 / 60 °C", "INFO"],
            ["25 kHz pick-up", "attenuated 23.0 dB (worst) to 41.7 dB", "PASS (≥ 20 dB)"],
            ["sampling error at 1 kS/s", "-0.35 / -0.45 / -0.72 mV", "PASS (< 0.8 mV)"],
            ["at 20 kS/s continuous", "-1.81 / -2.17 / -8.06 mV (0.26 °C on the NTC at 0 °C)", "FAIL - do not raise the rate"]]
    y = R.tbl(c, rows, X0, y - 5 * MM, [62, 150, 61], size=8.8)
    R.para(c, "NTC source 7.7 kΩ at 0 °C (33.6 kΩ, B3950). Firmware: 8 quick reads at 10 Hz ≈ 3 mV / 0.1 °C, acceptable. Do not raise the sample "
              "rate on these nodes.", X0, y - 4 * MM, CW, size=9.0, color=GREY)
    R.src(c, "SPICE_results.md section 5; decks/05_rc_filters.cir; plot 05_rc_filters.png.")


def f6(d):
    c = P(d, "F7", "DECK 03: AMBIENT NTC DIVIDER", "3.3 V → R6 10 kΩ → GPIO35 → MF58 10 kΩ B3950 → GND, C4 100 nF", "r31")
    y = R.img_top(c, R.EV(SPP + "03_ntc_ambient.png"), X0, T, CW, 86 * MM, align="c")
    rows = [["T (°C)"] + ["%d" % t for t, _, _ in R.NTC_TABLE], ["V_ADC (V)"] + ["%.3f" % v for _, v, _ in R.NTC_TABLE],
            ["R_NTC (kΩ)"] + ["%g" % r for _, _, r in R.NTC_TABLE]]
    y = R.tbl(c, rows, X0, y - 4 * MM, [24] + [20.75] * 12, size=8.4, aligns="l" + "r" * 12, bold0=True, color_words=False)
    R.bul(c, ["Sensitivity -30.9 mV/K at 0 °C, -36.7 at 25 °C, -30.1 at 40 °C; steepest -37.5 mV/K at 18.5 °C; 1 LSB ≈ 0.02-0.03 °C.",
              "Lab 10-40 °C: 1.143-2.206 V (1.033-2.352 V all corners): PASS (0.15-2.45 V range).",
              "0-60 °C: FAIL below 2.9 °C (2.543 V at 0 °C); does not matter indoors.",
              "Fault thresholds 3000 mV = -19.1 °C, 20 mV = 212 °C: no false NTC_FAULT over 0-60 °C (581-2686 mV).",
              "Divider ≤ 0.264 mA; bead ≤ 0.272 mW = 0.14 °C self-heating at 2 mW/°C: PASS.",
              "Uncalibrated: corners -4.88 ... +4.42 °C; Monte Carlo 95 % within ±3.00 °C (±2.48 °C at 10-40 °C): FAIL vs ±1 °C → calibrate (B5).",
              "Bench: measure R6 and the 3V3 rail, set NTC_R_TOP / NTC_SUPPLY_MV, then a 1-2 point calibration against a thermometer."],
          X0, y - 4 * MM, CW, size=8.6, gap=2.4)
    R.src(c, "SPICE_results.md section 3 (16 corners, 500 Monte Carlo runs: R6 ±5 %, R25 ±5 %, B ±1 %, 3V3 3.2-3.4 V); plot 03_ntc_ambient.png.")


def f7(d):
    c = P(d, "F8", "DECK 04: HEATED PROBE (HOLD)", "12 V → R7 4.7 kΩ → RT2; R8 47 kΩ / R9 10 kΩ divider, C5 100 nF", "r31")
    R.img_top(c, R.EV(SPP + "04_heated_probe.png"), X0, T, 150 * MM, T - 17 * MM)
    x2, w2 = X0 + 156 * MM, CW - 156 * MM
    y = eqs(c, x2, T, [(r"$V_{open} = 12 \cdot \dfrac{10}{4.7 + 47 + 10} = 1.945\,V$", "open NTC at the ADC (12.0 V)")], size=11.5, gap=3)
    rows = [["Check", "Result", "Verdict"], ["open NTC", "1.945 V; worst tolerances at 12.6 V: 2.219 V", "PASS (< 2.45 V)"],
            ["shorted NTC", "R7 dissipates 33.8 mW at 12.6 V", "PASS (1/4 W)"],
            ["bead power peak (RT2 4.37 kΩ, 45 °C)", "7.08 mW at 12.0 V; 7.80 mW at 12.6 V; at 25 °C 5.98 mW, 1.356 V", "HOLD: bead rating"],
            ["C5 settling", "τ 0.83 ms; within 0.4 mV after 7.1 ms", "INFO"]]
    y = R.tbl(c, rows, x2, y - 1 * MM, [36, 52, 29], size=8.6)
    R.bul(c, ["12V_SW is ~0.35-0.45 V lower in practice (after D1): conservative.",
              "Electrical limits only; RT2 = same MF58 type if fitted.",
              "Only if fitted: check the bead's maximum power in still air."], x2, y - 4 * MM, w2, size=9.0)
    R.src(c, "SPICE_results.md section 4; decks/04_heated_probe.cir; plot 04_heated_probe.png; HOLD list (heated NTC probe).")


def f8(d):
    c = P(d, "F9", "DECK 06: I2C RISE TIME, RC PER SIDE", "R3.1 bus; module pull-ups ASSUMED - measure each module", "r31", "R3.1 RUN - U10 SEE F2")
    y = R.img_top(c, R.EV(SPP + "06_i2c_rise.png"), X0, T, CW, 98 * MM, align="c")
    w = (CW - 8 * MM) / 2
    R.bul(c, ["Open-drain release (50 Ω) into the parallel pull-ups; bus 50-400 pF; limit 1000 ns (100 kHz, PCF8574 ticr ≤ 1 µs).",
              "3.3 V side: BMP280 10 kΩ || INA219 10 kΩ || GY-521 4.7 kΩ || converter 10 kΩ = 1.95 kΩ (3.33 kΩ without MPU6050).",
              "3.3 V all modules: 83 / 165 / 330 / 496 / 661 ns; sink 1.65 mA: PASS up to 605 pF.",
              "3.3 V without MPU6050: 141-1130 ns: FAIL at 400 pF only (passes to 354 pF)."], X0, y - 5 * MM, w, size=8.8, gap=2.4)
    R.bul(c, ["5 V side: converter 10 kΩ || MH backpack 4.7 kΩ = 3.20 kΩ; R10 / R11 DNP.",
              "5 V RC only: 135 / 271 / 542 / 813 / 1084 ns; sink 1.54 mA: FAIL at 400 pF only (to 369 pF). Real shifter slower (F10).",
              "Backpack measuring 10 kΩ (5.0 kΩ): fails from 300 pF; converter 10 kΩ only: from 200 pF.",
              "R10 / R11 also fitted (1.90 kΩ): passes to 620 pF, but see the sink current (F10)."], X0 + w + 8 * MM, y - 5 * MM, w, size=8.8, gap=2.4)
    R.src(c, "SPICE_results.md section 6; decks/06_i2c_rise.cir; plot 06_i2c_rise.png.")


def f8b(d):
    c = P(d, "F10", "DECK 07: BSS138 LEVEL SHIFTER", "4-channel board, 10 kΩ pull-ups both sides; onsemi and Fairchild models", "r31",
          "R3.1 RUN - U10 SEE F2")
    y = R.img_top(c, R.EV(SPP + "07_bss138_level_shifter.png"), X0, T, CW, 100 * MM, align="c")
    rows = [["LCD-line edge, 50 / 100 / 200 / 300 / 400 pF", "onsemi (ns)", "Fairchild (ns)", "Result"],
            ["5 V side (PCF8574 SDA / SCL)", "627 / 769 / 1052 / 1334 / 1616", "325 / 472 / 736 / 1025 / 1300", "FAIL from 200 pF - fine to 100 pF"],
            ["5 V side, 30-70 % of the real swing (low 0.16 V)", "618 / 760 / 1041 / 1323 / 1604", "-", "same verdict"],
            ["3.3 V side (ESP32 + sensors)", "266 / 339 / 486 / 634 / 781", "152 / 229 / 383 / 537 / 692", "PASS"],
            ["5 V-side variants (onsemi)", "backpack 10 kΩ: fails from 100 pF; R10 / R11 added: passes to 300 pF", "converter 10 kΩ only: fails at every C; "
                                                                                                                   "no MPU: as realistic", "-"]]
    y = R.tbl(c, rows, X0, y - 3 * MM, [70, 62, 62, 79], size=8.2)
    w = (CW - 8 * MM) / 2
    R.bul(c, ["HX711 PD_SCK at 6 µs: high ≤ 6.00 µs, ≥ 3.5 V for ≥ 5.06 µs: PASS. 1 µs pulses (superseded): 3.56 V, FAIL.",
              "DT → GPIO33 valid 55 ns after the edge; 3.3 V side ≤ 3.38 V; fall ≤ 135 ns: PASS.",
              "Sink, PCF8574 or a sensor pulling low: 2.93 mA (0.39 / 0.40 V): PASS, 0.07 mA margin.",
              "Why the 5 V edge is slow: the BSS138 turns off once the 3.3 V side passes ~2.2 V; the 3.2 kΩ pull-ups carry the last 1.3 V."],
          X0, y - 3 * MM, w, size=8.2, gap=1.6)
    R.bul(c, ["R10 / R11 on top of the backpack: 3.79 mA FAIL (keep DNP); backpack 10 kΩ 2.46 mA; no MPU 2.36 mA.",
              "SW1 off, ESP32 on USB: bus idles at 2.05 V (onsemi) / 2.10 V: FAIL vs 2.475 V VIH; sensors NA, firmware re-scans.",
              "Bench: measure SDA / SCL pull-ups; LCD leads ≤ ~30 cm (~100 pF); 50 kHz if the LCD fails."],
          X0 + w + 8 * MM, y - 3 * MM, w, size=8.4, gap=1.8)
    R.src(c, "SPICE_results.md section 7; decks/07_bss138_level_shifter.cir; plot 07_bss138_level_shifter.png.")


def f9(d):
    c = P(d, "F11", "DECK 11: POWER PATH, INRUSH, FAN NODE", "adapter → jack → F1 (PCB 5x20) → 1N5822 → SW1 → C1, LM2596, fan", "r31")
    R.img_top(c, R.EV(SPP + "11_power_inrush.png"), X0, T, 150 * MM, T - 17 * MM)
    x2, w2 = X0 + 153 * MM, CW - 153 * MM
    R.img(c, R.ch_inrush(w2 / MM, 62, "f9_inrush.png"), x2, T - 62 * MM, w2, 62 * MM)
    rows = [["Case", "12V_FAN steady", "Min. in surge", "Margin to 10.0 V"], ["nominal (case 2)", "11.498 V", "11.343 V", "+1.34 V: PASS"],
            ["second LM2596 (case 3)", "11.494 V", "11.339 V", "+1.34 V: PASS"], ["worst (case 8)", "10.621 V", "10.423 V", "+0.42 V: PASS"]]
    y = R.tbl(c, rows, x2, T - 66 * MM, [36, 28, 26, 30], size=8.0)
    R.bul(c, ["Peak inrush 21.4-78.0 A within ~1 µs (INFO; the fuse is judged on I²t).",
              "Fan surge (2 x 0.33 A, 0.3 s assumed): F1 ≤ 0.75 A after 20 ms (0.92 A with the servo moving): PASS.",
              "Drops at 0.425 A: cord 85 mV, holder 2.1 mV, fuse 41 mV, D1 0.326 V (0.455 V max VF), SW1 8.5 mV, shunt 40 mV.",
              "12V_SW reaches 10.5 V 0.76 ms after SW1; max 11.61 V, no overshoot.",
              "Bought fuses unbranded, likely F type; Littelfuse 217 / 218 data are stand-ins.",
              "Stand-in fuse data: F = Littelfuse 217 001 (0.0964 Ω, 1.045 A²s); T = 218 001 (0.0613 Ω, 6.73 A²s).",
              "1,000 switch-ons (≤ 38 %): F realistic cases ≤ 29 %, bounding 53-65 %; T ≤ 10 %.",
              "Not modelled: fuse heating, adapter current limit and output cap, SW1 bounce, LM2596 output-cap charging.",
              "Bench: 20 switch-ons at 100 % must not open the fuse; read the cap marking."], x2, y - 4 * MM, w2, size=8.0, gap=1.8)
    R.src(c, "SPICE_results.md section 11 (8 cases: F / T fuse, 220-1360 µF, bounding ESRs, cord, worst steady state); plot 11_power_inrush.png.")


def f10(d):
    c = P(d, "F12", "LTSPICE CHECK, ASSUMPTIONS, OPEN ITEMS", "", "r31")
    y = R.img_top(c, R.EV(SPP + "09_ltspice_vs_ngspice_fan.png"), X0, T, 128 * MM, 60 * MM)
    R.bul(c, ["Old LTspice decks re-run by LTspice 26.1.1 and translated to ngspice (decks 09 / 10).",
              "Fan deck: pwm_low 0.0368701 V, pwm_high 5.25 V, 2.58623 mA - identical to 6 digits; 99 % of points within 1.0 mV.",
              "Heated-probe deck: largest difference 1.9e-11 V: PASS.",
              "LTspice could not write .meas here (apostrophe in the user path); values read from the .raw.",
              "Model limits: third-party transistor models; the two BSS138 models differ up to 1.9x on the 5 V rise (the slower onsemi is "
              "used); NTC from the B-equation, not the HaiWang R-T table."], X0, y - 5 * MM, 128 * MM, size=8.8)
    x2, w2 = X0 + 134 * MM, CW - 134 * MM
    y = R.box_text(c, x2, T, w2, ["Module pull-ups: BMP280 10 kΩ, INA219 10 kΩ, GY-521 4.7 kΩ, backpack 4.7 kΩ; converter 10 kΩ. A 2.2 kΩ GY-521 → ~3.4 mA.",
                                  "Bus 50-400 pF; LCD side ≤ ~100 pF. MF58 R25 ±5 %, B ±1 %, 2 mW/°C.",
                                  "Adapter 0.2 Ω, 12.0 V ±5 %; holder 5 mΩ; SW1 20-50 mΩ; C1 ESR 0.2 Ω; LM2596 Cin 220-680 µF.",
                                  "Fan surge 2 x 0.33 A for 0.3 s, 4.7 µF; backlight 30 / 120 mA; SG90 10 / 250 / 700 mA."],
                   title="ASSUMPTIONS TO CONFIRM ON THE BENCH", fill=PALE_B, size=9.0)
    R.box_text(c, x2, y - 1 * MM, w2, ["LCD 5 V-side rise passes only to ~100 pF: short leads, R10 / R11 off, 50 kHz if needed.",
                                       "LCD-side sink 2.93 mA vs 3 mA (R3.1): measure pull-ups first (R3.2 fix: F2).",
                                       "SW1 off pulls the 3.3 V bus to ~2.05 V: sensors NA until SW1 is on.",
                                       "NTC: calibrate; below ~3 °C outside the ADC's best range.",
                                       "Servo stalled + worst loads > 75 % of F1; + fan surge > 1 A.",
                                       "Fuse type (F / T) and the real fan start current."], title="OPEN ITEMS", fill=PALE, title_color=ORANGE_D, size=9.0)
    R.src(c, "SPICE_results.md sections 9-10, 'Assumptions to confirm', 'Open items', 'Model limitations'; plot 09_ltspice_vs_ngspice_fan.png.")


# ============================================================================================ G - power / electrical
def g1(d):
    c = P(d, "G1", "POWER BUDGET", "every line tagged DS / SIM / CALC / ASSUMED", "r31", "R3.1 CALC - R3.2 EDIT NOT RE-RUN")
    rows = [["Rail", "Typ", "Max", "Main items (source)"],
            ["12 V loads besides the bucks", "330.9 mA", "332.7 mA", "fan 330 mA (DS 0.33 A); heated probe 0.9 / 2.7 mA (SIM 04); INA219 bias"],
            ["5V_AUX (LM2596 #1)", "38.5 mA", "134.0 mA", "backlight 30 / 120 mA (ASSUMED); LCD logic 1.5 / 3; 1 kg cell 4.3 / 4.8 (CALC); HX711 1.5; pull-ups 1.0 / 4.1; "
                                                       "PCF8574 0.1 / 0.4 mA"],
            ["3V3 (ESP32 regulator)", "40.7 mA", "85.9 mA", "ESP32 30-68 mA radio off (DS); MPU6050 4.9 / 5.4; BMP280 0.6 / 1.12; INA219 0.7 / 1.0; I2C pull-ups 0.3 / 3.3 "
                                                         "(SIM 06); NTC 0.17 / 0.26 mA"],
            ["USB port total", "65.7 mA", "121.9 mA", "3V3 + CP2102 20 / 26 mA + AMS1117 5 / 10 mA: PASS (≤ 500 mA)"]]
    y = R.tbl(c, rows, X0, T, [45, 20, 20, 188], size=9.0, color_words=False)
    R.img(c, R.ch_power(150, 80, "g1_power.png"), X0, y - 86 * MM, 150 * MM, 80 * MM)
    x2, w2 = X0 + 156 * MM, CW - 156 * MM
    R.bul(c, ["LM2596 efficiency 70 % below 300 mA; quiescent 5 / 10 mA; buck input 11.5 V.",
              "Worst LM2596 #1 input 1.07 W (the buck load in deck 11).",
              "Servo stalled (700 mA assumed): 816 mA = 82 % of F1, FAIL (derated); + fan start 1146 mA > 1 A.",
              "Do not leave the servo stalled; heavy servo use: a 1.25 A fuse restores the margin.",
              "INA219 (32 V / 2 A cal, PGA /8, ±3.2 A): fan 0.33 A = 33 mV; surge 0.64 A: PASS.",
              "Bench: 5V_AUX current with the backlight on; 12 V current at 100 % duty."], x2, y - 6 * MM, w2, size=9.4)
    R.src(c, "SPICE_results.md section 8, power_budget.py -> out/08_power_budget.txt (R3.2: power_budget.py edited for 2422.7 / 3333.3 Ω, not re-run).")


def g2(d):
    c = P(d, "G2", "ELECTRICAL DESIGN CHECKS", "rules the design keeps (ELECTRICAL_NOTES.md, source of truth)", "data", "R3.2 NOTES")
    w = (CW - 6 * MM) / 2
    y = R.box_text(c, X0, T, w, ["12 V 2 A adapter → jack → F1 1 A → D1 1N5822 (reverse polarity) → SW1 → 12V_SW.",
                                 "INA219 measures the fan branch only; LM2596 U2 set to 5.00 V before any load.",
                                 "ESP32 from laptop USB only; common ground; never 5V_AUX to the ESP32 VIN pin.",
                                 "USB or firmware lost: Q1 off, fan input floats high = FULL speed. SW1 is the hardware stop.",
                                 "Knob interlock: the fan stays off until the knob is turned to zero once."],
                   title="POWER AND SAFETY", fill=PALE_B, size=9.4)
    R.box_text(c, X0, y - 1 * MM, w, ["I2C 3.3 V on GPIO21 / 22: U5 0x76, U10 0x77, INA219 0x40, MPU6050 0x68; LCD 0x27 / 0x3F via the converter at 5 V.",
                                     "U5 links CSB-VCC + SDO-GND (they cross: insulate one); U10 links CSB-VCC + SDO-VCC.",
                                     "HX711 at 5 V, DT / SCK through converter channels 3-4; PD_SCK 6 µs high / 6 µs low (< 50 µs).",
                                     "Tach: measure the pin's open-circuit voltage first (must not exceed 3.3 V); RPM = 60 f / PPR, PPR 2 assumed."],
               title="BUS AND PINS", fill=PALE_B, size=9.4)
    y = R.box_text(c, X0 + w + 6 * MM, T, w, ["Backpack with its own pull-ups (owned MH board): R10 / R11 OFF; with both: 3.79 mA > 3 mA.",
                                              "Backpack without pull-ups: fit R10 / R11 4.7 kΩ.",
                                              "Keep LCD wires ≤ ~30 cm (~100 pF); slow to Wire.setClock(50000) if the LCD misbehaves."],
                   title="LCD-SIDE I2C RULE", fill=PALE, title_color=ORANGE_D, size=9.4)
    R.box_text(c, X0 + w + 6 * MM, y - 1 * MM, w,
               ["Literal rule (silicone for BMP280 / MPU runs > 20 cm) needs 2.72 m red of the 2.0 m bought: FAIL.",
                "Approved deviation (31 Oct): chained 30 cm M-F jumpers → 1.71 m red / 0.72 m black: PASS.",
                "Jumpers used: M-F 29 of 40 (38 with optional parts), M-M 9 of 40, U-kit 21 of 140.",
                "Heated probe (HOLD) would need ~0.6 m more red silicone.",
                "88 wires W01-W95; U10 = W89-W95; validate() passes."], title="WIRING STOCK", fill=PALE_G, title_color=GREEN, size=9.4)
    R.src(c, "04_Electronics/ELECTRICAL_NOTES.md (architecture, LCD-side rule, wiring stock); CHANGELOG_R3.2.md (wiring, jumper counts).")


# ============================================================================================ H - Wokwi
def h1(d):
    c = P(d, "H1", "WOKWI: WHAT RUNS AND WHAT DOES NOT", "the real firmware on a simulated ESP32 with MOCK sensors", "r31")
    rows = [["Part", "Wokwi model", "Notes"],
            ["ESP32 DevKit V1", "wokwi-esp32-devkit-v1", "built with Arduino-ESP32 core 3.3.7"],
            ["speed knob GPIO34", "potentiometer", "starts at 700 / 1023 to show the interlock"],
            ["ambient NTC GPIO35", "ntc-temperature-sensor", "B 3950, 24 °C; 10 kΩ to 3.3 V"],
            ["heated-probe ADC GPIO32", "potentiometer", "stand-in for the HOLD divider; used to measure Wokwi's ADC"],
            ["LCD 16x2 I2C 0x27", "lcd1602 (i2c)", ""], ["HX711 + cell", "hx711 (5 kg) / MOCK hx711-drag-mock", "drag-step bench uses the mock: 1 kg cell + cube drag"],
            ["MPU6050 0x68", "mpu6050", "static values, acc_rms 0"], ["BMP280 U5 0x76", "MOCK chip", "fixed: 25.08 °C, 100653 Pa"],
            ["BMP280 U10 0x77 (R3.2)", "MOCK chip, same source", "100653.25 + 4 Pa - 1.05 x 0.5 x 1.18 v², v from the duty"],
            ["INA219 0x40", "MOCK chip", "fixed 12.000 V, 30.00 mV shunt = 300 mA"],
            ["fan tach GPIO27", "clock generator 100 Hz", "= 3000 rpm at 2 PPR; R3.2 drag run: MOCK fan-tach-mock follows the duty"],
            ["logic analyser", "wokwi-logic-analyzer", "D0 GPIO25, D1 GPIO27, D2 / D3 HX711, D4 GPIO18"]]
    y = R.tbl(c, rows, X0, T, [44, 56, 80], size=8.8, color_words=False)
    x2, w2 = X0 + 186 * MM, CW - 186 * MM
    R.box_text(c, x2, T, w2, ["Q1 fan driver, the fan itself, both LM2596, F1, SW1, jack, C1 / C2.",
                              "BSS138 converter (Wokwi lines run at 3.3 V).",
                              "Dividers and filters (R6 / C4, R7-R9 / C5, C3, R3).",
                              "Real load cell, real BMP280 / INA219, 12 V rail.",
                              "Servo path; R4 / R5, R10 / R11 (DNP).",
                              "Wokwi powers LCD + HX711 from VIN: opposite of the hardware rule, harmless here."],
               title="NOT SIMULATED (SPICE / bench only)", fill=PALE_R, title_color=RED, size=9.0)
    R.bul(c, ["R3.1 runs on wokwi.com, 31 Oct 2026, firmware f49bb46c...; every file SHA-256-checked in the page.",
              "Runs A-E (section 12), T40 / T60 / T80 (tach sweep, NTC), DRAG (mock HX711).",
              "Limits seen: NVS blank at each start; GPIO25 high during boot (real board: full speed until firmware starts); sim at 55-60 % real time.",
              "Firmware hashes: run f49bb46c (R3.1); brief 603f3c98 and later 40de3824 differ only in comments; R3.2 sketch aff92f89.",
              "Not exercised: NO_12V (INA219 mock fixed at 12.0 V), PWM capture at 6-10 % duty, the servo build (R3.2 not compiled)."],
          X0, y - 5 * MM, 182 * MM, size=9.2)
    R.src(c, "06_Simulations/3_Wokwi_firmware/README.md (circuit, not simulated, what ran, limits); diagram.json, diagram_drag_steps.json.")


H2_ROWS = [["#", "Case", "Stimulus", "Expected", "Observed (R3.1 run)", "Result"],
           ["1", "tach 20 Hz", "clock 20 Hz (run A)", "600 rpm", "600 rpm, 20.00 Hz in every row after the first 1 s", "PASS"],
           ["2", "tach 50 Hz", "clock 50 Hz (run B)", "1500 rpm", "1500 rpm, 50.00 Hz; LCD 'RPM 1500'", "PASS"],
           ["3", "tach 100 Hz", "clock 100 Hz (run C)", "3000 rpm", "3000 rpm, 100.00 Hz; LCD 'RPM 3000'", "PASS"],
           ["4", "tach 0 Hz / stall", "clock removed, knob 100 % (run D)", "0 rpm; TACH_FAULT 0x0400 ~3 s after duty > 20 %",
            "duty > 20 % at 12.25 s; 0x0400 at 15.35 s (82.4 %), flags 0x1518", "PASS"],
           ["5", "off-at-start interlock", "knob 700 / 1023 at boot (run A)", "duty 0, INTERLOCK 0x0001",
            "duty 0.0, flags 0x0011 (0x0015 taring) until knob 0 at 20.5 s, then 0x0010", "PASS (serial)"],
           ["6", "knob 100 %", "knob to 1023 (run A)", "20 %/s ramp; first step at the 6 % band", "7.2 % at 27.3 s, 100.0 % at 32.0 s (4.7 s)", "PASS"],
           ["7", "knob 0 %", "knob to 0 (run A)", "ramp down; < 6 % = stop", "99.2 % at 46.4 s ... 7.5 % at 51.0 s, 0.0 % at 51.1 s", "PASS"],
           ["8", "missing device", "MPU6050 removed (run C)", "runs; MPU_MISSING 0x0080; acc NA", "'MPU6050: missing'; rows at 10 Hz; flags 0x0090", "PASS"],
           ["9", "start without 5V_AUX", "LCD + HX711 removed (run D)", "no hang, no lock-out, no tare", "flags 0x1118; no tare; hx NA; ramp to 100 % at 16.25 s",
            "PASS"],
           ["10", "'SW1 on' later", "sw1-late-mock: off 0-12 s (run E)", "stuck reads rejected; tare on valid data; LCD re-found",
            "12.15 s valid data, tare 12.15-12.95 s (offset 1000); LCD at 0x3F after 13.25 s", "PASS"],
           ["11", "'SW1 off' again", "mock off at 40 s (run E)", "HX711, LCD lost; force NA", "LCD lost after 40.36 s; HX711 lost after 40.86 s; flags 0x0118",
            "PASS"],
           ["12", "open ambient NTC", "NTC at -40 °C (run B)", "T_ntc NA, NTC_FAULT 0x0200", "NA every row, flags 0x0210; reading ~3130 mV > 3000 mV", "PASS"],
           ["13", "GPIO18, servo off", "message (runs A-E)", "GPIO18 driven LOW", "message in every run; level not re-measured (R3 VCD: LOW from 0.62 s)",
            "PASS (message)"],
           ["14 / 14b", "LCD found while running", "run E (LCD at ~13 s)", "no effect on readings", "3000 rpm every row 2.25-53.8 s; 1.11 s CSV gap remains "
                                                                                                    "(LCD init)", "PASS"]]


def h2(d):
    c = P(d, "H2", "SECTION-12 TEST MATRIX", "R3.1 firmware, runs A-E", "r31")
    y = R.tbl(c, H2_ROWS, X0, T, [15, 34, 50, 56, 96, 22], size=8.4)
    R.para(c, "R3.2 firmware adds +0x4000 (DP_NOZERO) to every flag above while the dp zero is not learnt (H5). Evidence: serial_full_R31/run_*.txt, "
              "screenshots R31_run* (H7).", X0, y - 4 * MM, CW, size=8.8, color=GREY)
    R.src(c, "06_Simulations/3_Wokwi_firmware/TEST_MATRIX_RESULTS.md 'Section 12 cases'; serial_output_section12.txt.")


def h3(d):
    c = P(d, "H3", "TACH SWEEP AND THE NTC / ADC CHECK", "", "r31")
    rows = [["#", "Clock", "Run", "Expected", "Observed", "Result"], ["15a", "20 Hz", "A", "600 rpm", "600 rpm, 20.00 Hz", "PASS"],
            ["15b", "40 Hz", "T40", "1200 rpm", "1200 rpm, 40.00 Hz", "PASS"], ["15c", "60 Hz", "T60", "1800 rpm", "1800 rpm, 60.00 Hz", "PASS"],
            ["15d", "80 Hz", "T80", "2400 rpm", "2400 rpm, 80.00 Hz", "PASS"], ["15e", "100 Hz", "C, E", "3000 rpm", "3000 rpm, 100.00 Hz", "PASS"]]
    y = R.tbl(c, rows, X0, T, [12, 16, 14, 22, 36, 16], size=8.8)
    R.para(c, "Every row after the first 1 s window reads the clock exactly (0.00 % at 0.01 Hz print resolution).", X0, y - 3 * MM, 116 * MM, size=8.8, color=GREY)
    y = eqs(c, X0, y - 13 * MM, [(r"$reading = 1.04425\,V_{ideal} + 141.92\,mV$", "Wokwi ADC + analogReadMilliVolts, positions 0-700 (max residual 0.5 mV); "
                                                                                    "bends down above ~2.3 V (3300 mV in → 3171 mV)")], size=11, gap=2)
    R.bul(c, ["With an ideal ADC the firmware returns exactly 0.00 / 24.00 / 40.00 °C.",
              "R3's 17.36 °C at 24 °C (B 3435) is explained by the same ADC model (17.35 °C).",
              "On hardware analogReadMilliVolts uses eFuse calibration: do not tune to Wokwi."], X0, y - 1 * MM, 116 * MM, size=9.0)
    x2 = X0 + 122 * MM
    rr = [["#", "NTC set", "R_ntc", "V_ideal", "Wokwi reading (predicted)", "T predicted", "T firmware", "Diff", "Result"],
          ["16a", "0 °C (T40)", "33621 Ω", "2543.5 mV", "2734.1 mV (measured curve)", "-6.68 °C", "-6.68 °C", "0.00", "PASS"],
          ["16b", "24 °C", "10456 Ω", "1686.8 mV", "1903.3 mV (linear fit)", "18.19 °C", "18.20 °C", "0.01", "PASS"],
          ["16c", "40 °C (T80)", "5301 Ω", "1143.3 mV", "1335.9 mV (linear fit)", "33.94 °C", "33.93 °C", "0.01", "PASS"],
          ["16d", "-40 °C, open (B)", "401860 Ω", "3219.9 mV", "3130 mV (> 3000)", "NA", "NA, 0x0210", "-", "PASS"]]
    y2 = R.tbl(c, rr, x2, T, [10, 22, 17, 17, 34, 16, 17, 10, 12], size=7.9)
    y2 = R.para(c, "At 0 °C the divider (2.54 V) is above the knee: a straight-line extrapolation would give -9.22 °C (2.5 °C off), so the measured "
                   "curve is used. Wokwi's 18.20 °C for a set 24 °C comes from its ADC model, not the firmware.", x2, y2 - 4 * MM, CW - 122 * MM,
                size=8.6)
    R.img(c, R.ch_adc(100, y2 / MM - 22, "h3_adc.png"), x2 + 25 * MM, 18 * MM, 100 * MM, y2 - 22 * MM)
    R.src(c, "TEST_MATRIX_RESULTS.md 'Tach sweep', 'Ambient NTC at B 3950'; ntc_adc_model_check.py / .txt.")


def h4(d):
    c = P(d, "H4", "DRAG STEPS: FIRMWARE → LOGGER → REDUCTION", "MOCK HX711 follows the fan duty", "r31")
    R.img(c, R.ch_drag_steps(168, 82, "h4_drag.png"), X0, T - 82 * MM, 168 * MM, 82 * MM)
    x2, w2 = X0 + 173 * MM, CW - 173 * MM
    R.bul(c, ["Mock: 1 kg cell, 12 mm cube, 19.2 counts/(m/s)², 25.4 counts rms, 0.06 counts/s drift, 1 s lag.",
              "Commands: tare (offset 83998), cal 218982, 12 s off; duty 58.15 / 0 / 76.65 / 0 / 100 / 0, 15 s each.",
              "Reduced with reduce_bracketed.py --off-rpm0-s -1 (fixed tach never reads 0).",
              "LCD line 2: 'F +0.003525 N' at 86.1 s; screenshot 'F +0.003498 N'.",
              "Logger: airspeed panel shows the fixed 6.27 m/s speed-cal value (fixed tach); fan power is the fixed INA219 mock, 3600 mW."],
          x2, T, w2, size=8.4)
    rows = [["#", "Step", "Expected", "Reduced (bracketed), se", "Raw plateau", "Diff", "Result"],
            ["17a", "58.15 % (4.0 m/s)", "307 counts = 0.001403 N", "0.001399 N, se 0.000012 (n 94)", "0.001417 N", "-0.3 %", "PASS"],
            ["17b", "76.65 % (5.0 m/s)", "480 counts = 0.002192 N", "0.002198 N, se 0.000016 (n 84)", "0.002238 N", "+0.3 %", "PASS"],
            ["17c", "100 % (6.27 m/s)", "755 counts = 0.003448 N", "0.003403 N, se 0.000021 (n 74)", "0.003462 N", "-1.3 %", "PASS"],
            ["17d", "fan-off rows", "~0 N", "off means 6-68 µN; zero drift +17-22 µN per bracket", "-0.29 ... +0.52 mN rows", "-", "PASS"],
            ["17e", "LCD line 2", "F +0.00xxxx N", "F +0.003525 N (run 1: +0.002279 N at 77 %)", "-", "-", "PASS"],
            ["17f", "plot", "three steps, back to 0", "steps at ~0.0014 / 0.0022 / 0.0035 N", "-", "-", "PASS"]]
    y = R.tbl(c, rows, X0, T - 87 * MM, [12, 33, 44, 70, 38, 16, 18], size=7.9)
    R.para(c, "Why within ±5 %: the mock's speed table gives 3.98 / 4.98 / 6.25 m/s (settled 305 / 477 / 750 counts); bracketing removes the "
              "0.06 counts/s drift (+18 / +40 / +59 µN on the raw plateaus); 1 se = 12-21 µN; ~5 % of the 1 s lag is left after the 3 s cut. "
              "Run 1 (no fan-off before step 1) is kept as evidence.", X0, y - 4 * MM, CW, size=8.2, color=GREY)
    R.src(c, "TEST_MATRIX_RESULTS.md 'Drag steps'; drag_steps/replay_20261031_131753.csv (1035 rows), drag_steps_reduced.csv; serial_output_drag_steps.txt.")


def h5(d):
    c = P(d, "H5", "R3.2 AIRSPEED CASES 18a-g", "section-12 bench, fixed 100 Hz tach clock", "notrun")
    rows = [["#", "Case", "Stimulus", "Expected", "Observed"],
            ["18a", "both BMP280s found", "boot, any run with bmp10", "'BMP280b: ok (0x77, balance box)'; i2cscan lists 0x77; help prints DP_K 1.050; "
                                                                      "19 CSV columns ending p_test_Pa, dp_Pa, v_dp_mps", "to re-run"],
            ["18b", "DP_NOZERO, fixed tach", "runs A-C, E, T40-T80", "+0x4000 every row (rpm never 0); dp_Pa, v_dp NA; p_test_Pa 100657.2 at duty 0",
             "to re-run"],
            ["18c", "pzero while 'running'", "run A", "'pzero refused: stop the fan and wait until rpm is 0'", "to re-run"],
            ["18d", "zero learnt, fan stopped", "run D (no tach clock)", "0x4000 from boot to ~8 s, then clear; dp ~0.00, v_dp 0", "to re-run"],
            ["18e", "v_dp tracks the duty", "run D, knob 100 %", "v_dp rises to ~6.28 m/s (dp ~24.3 Pa), 1 s lag; TACH_FAULT as case 4", "to re-run"],
            ["18f", "U10 absent", "delete bmp10 (e.g. run C)", "'BMP280b: MISSING (0x77)'; +0x2000 (+0x4000) every row; NA; pzero refused", "to re-run"],
            ["18g", "R3.1 cases 1-14b", "as R3.1", "same results; flags +0x4000 (+0x2000 without U10): 0x0011 → 0x4011, 0x1118 → 0x5118", "to re-run"]]
    y = R.tbl(c, rows, X0, T, [12, 38, 42, 155, 26], size=8.6)
    hc = [["Host check (gcc, not Wokwi)", "duty", "dp (exp.)", "v_dp (exp.)", "rpm (exp.)", ""],
          ["seg 0", "0 %", "0.00 (0.00)", "0.000 (0.000)", "0 (0)", "PASS"], ["seg 1", "58.15 %", "9.84 (9.92)", "3.992 (4.008)", "1911 (1915)", "PASS"],
          ["seg 3", "76.65 %", "15.50 (15.50)", "5.012 (5.010)", "2391 (2393)", "PASS"], ["seg 5", "100 %", "24.32 (24.35)", "6.277 (6.280)", "2994 (3000)",
                                                                                          "PASS"],
          ["seg 7", "10 %", "1.21 (1.26)", "1.401 (1.429)", "681 (682)", "PASS"], ["segs 2, 4, 6, 8", "0 %", "0.00", "0.000", "0", "PASS"]]
    y2 = R.tbl(c, hc, X0, y - 6 * MM, [40, 17, 27, 28, 25, 13], size=8.4)
    R.bul(c, ["9 / 9 segments PASS (|dp - exp| ≤ 0.2 Pa, rpm within 1 % + 30).",
              "pzero refused at 58.15 % (1920 rpm) and 100 %; accepted stopped: -3.98 Pa (offset 4 Pa).",
              "rpm reads 0 5.0 s after duty 0; zero tracking resumes 8 s after duty 0.",
              "U5 mock 100653.25 Pa, 25.08 °C → ρ 1.1758 kg/m³, so v_dp = 1.0018 v."], X0, y2 - 5 * MM, 150 * MM, size=9.0)
    R.img(c, R.ch_host(112, y / MM - 24, "h5_host.png"), X0 + 160 * MM, 18 * MM, 112 * MM, y - 24 * MM)
    R.src(c, "TEST_MATRIX_RESULTS.md 'R3.2 airspeed pair - expected results (NOT RUN)'; host_check/bmp280_dp_host_check.txt (3 Nov 2026).")


def h6(d):
    c = P(d, "H6", "R3.2 DRAG + AIRSPEED RUN 19a-j", "diagram_drag_steps.json: drag mock + U10 + fan-tach-mock", "notrun")
    rows = [["#", "Case", "Expected (mock + firmware maths; host check in brackets)", "Observed"],
            ["19a", "DP_NOZERO clears ~8 s after stop", "0x4000 from boot to the first slow read ≥ 8.0 s, then clear all run; zero re-tracked (EMA 0.05) only stopped "
                                                       "[host: 8.0 s]", "to re-run"],
            ["19b", "pzero refused while running", "during duty 58.15: refused [host: 58.15 %, 1920 rpm; 100 %, 3000 rpm]", "to re-run"],
            ["19c", "pzero accepted when stopped", "end of the first 15 s off: dp zero = -3.98 Pa, expect -4.0 ± 0.2 [host: -3.98 Pa]", "to re-run"],
            ["19d", "v_dp at 58.15 %", "dp ~9.84 Pa (formula 9.92); v_dp 3.99-4.01 m/s; ~1915 rpm; p_test ~100647.4 Pa [9.84 Pa, 3.992 m/s]", "to re-run"],
            ["19e", "v_dp at 76.65 %", "dp ~15.5 Pa; v_dp ~5.01 m/s; ~2393 rpm [15.50 Pa, 5.012 m/s]", "to re-run"],
            ["19f", "v_dp at 100 %", "dp ~24.3 Pa; v_dp ~6.28 m/s; 3000 rpm [24.32 Pa, 6.277 m/s]", "to re-run"],
            ["19g", "v_dp at 10 % (optional)", "dp 1.2-1.26 Pa; v_dp 1.40-1.43 m/s; ~680 rpm [1.21 Pa, 1.401 m/s]", "to re-run"],
            ["19h", "fan off", "dp 0.00 ± 0.2 Pa, v_dp 0 (< 0.3 Pa) after the lag; rpm 0 ~4-5 s after duty 0", "to re-run"],
            ["19i", "drag steps (as 17a-f)", "~0.0014 / 0.0022 / 0.0035 N; reduce_bracketed.py without --off-rpm0-s -1; brackets dp 9.8 / 15.5 / 24.3 Pa",
             "to re-run"],
            ["19j", "logger replay", "airspeed panel and summary show v(dp), not the speed-cal value", "to re-run"]]
    y = R.tbl(c, rows, X0, T, [12, 52, 183, 26], size=9.2)
    R.bul(c, ["Commands: the R3.1 DRAG run plus two pzero commands (5 s into 58.15 %, end of the next 15 s off); optional 10 % step.",
              "The mocks' 1 s lag is not a pressure model: the real box and pod have their own time constants (B6).",
              "To run: build the firmware (compile_firmware.py) and every chip to .wasm, then wokwi-cli."], X0, y - 6 * MM, CW, size=9.6)
    R.src(c, "TEST_MATRIX_RESULTS.md 'R3.2-B. Drag + airspeed step run'; Wokwi README (R3.2 sources only); R3.2_CHANGE_REQUEST.md step 6.")


def gallery(c, files, x, y_top, w, h, cols, captions):
    rows = (len(files) + cols - 1) // cols
    cw, ch = w / cols, h / rows
    for i, (f, cap) in enumerate(zip(files, captions)):
        r, k = divmod(i, cols)
        xx = x + k * cw
        yy = y_top - (r + 1) * ch
        R.img(c, R.EV(WKS + f), xx + 1.5 * MM, yy + 7.5 * MM, cw - 3 * MM, ch - 9 * MM)
        R.para(c, cap, xx + 1.5 * MM, yy + 5.2 * MM, cw - 3 * MM, size=7.2, color=GREY, lead=1.15)


def h7(d):
    c = P(d, "H7", "WOKWI SCREENSHOTS (R3.1 RUNS)", "unedited captures from the browser tool, 31 Oct 2026", "r31")
    files = ["R31_runA_tach20Hz_knob100pct_serial.jpg", "R31_runB_tach50Hz_1500rpm_ntc_open.jpg", "R31_runC_tach100Hz_3000rpm_mpu_removed.jpg",
             "R31_runD_no_tach_lcd_hx_duty100_tach_fault.jpg", "R31_runE_sw1_late_mock_after_lcd_found.jpg", "R31_sweep_tach40Hz_1200rpm_ntc0C.png",
             "R31_sweep_tach60Hz_1800rpm_ntc24C.png", "R31_dragrun1_step1_end_lcd_force.png", "R31_dragrun1_step2_duty77_lcd_force.png",
             "R31_dragrun1_step3_duty100_lcd_force.png", "R31_drag_step3_duty100_lcd_F_0.003498N.png"]
    caps = ["Run A: tach 20 Hz, knob 100 % (serial)", "Run B: 50 Hz = 1500 rpm, NTC open", "Run C: 100 Hz = 3000 rpm, MPU6050 removed",
            "Run D: no tach, LCD, HX711; duty 100 %, TACH_FAULT", "Run E: sw1-late mock, after the LCD is found", "Sweep T40: 40 Hz = 1200 rpm, NTC 0 °C",
            "Sweep T60: 60 Hz = 1800 rpm, NTC 24 °C", "Drag run 1: end of step 1, LCD force", "Drag run 1: step 2 at 77 %, LCD force",
            "Drag run 1: step 3 at 100 %, LCD force", "Drag run 2: step 3 at 100 %, LCD 'F +0.003498 N'"]
    gallery(c, files, X0, T + 2 * MM, CW, T + 2 * MM - 17 * MM, 4, caps)
    R.src(c, "06_Simulations/3_Wokwi_firmware/screenshots/R31_* (run A-E: full-pane JPG; sweep and drag: PNG crops of the simulation area).")


def h8(d):
    c = P(d, "H8", "R3 WOKWI HISTORY AND LOGIC ANALYSER", "earlier firmware, superseded by R3.1 - kept as evidence", "r3", "R3 RUNS - HISTORY")
    files = ["01_running_interlock_knob_not_at_zero.jpg", "02_running_knob_50pct_lcd_rpm_duty.jpg", "03_serial_override_duty_30.jpg",
             "04_auto_rearms_interlock.jpg", "05_tare_cal_force_1.85kg.jpg", "06_run2_fixed_fw_knob_100pct.jpg", "07_run3_final_fw_50pct_force.jpg",
             "08_run4_final_fw_hx6us_50pct_force.jpg", "T01_runA_tach20Hz_600rpm_interlock.jpg", "T02_runA_knob_100pct.jpg", "T03_runA_knob_back_to_0pct.jpg",
             "T04_runB_tach50Hz_1500rpm_ntc_open.jpg", "T05_runC_tach100Hz_3000rpm_mpu_removed.jpg", "T06_runD_no_lcd_no_hx711_tare_pending.jpg",
             "T07_runD_stall_0Hz_tach_fault_duty100.jpg", "T08_runE_sw1_late_lcd_found_tare_after_power.jpg", "T09_runE2_final_fw_after_lcd_found_rpm_ok.jpg"]
    caps = [f.rsplit(".", 1)[0].replace("_", " ") for f in files]
    gallery(c, files, X0, T + 2 * MM, 180 * MM, T + 2 * MM - 17 * MM, 4, caps)
    x2, w2 = X0 + 184 * MM, CW - 184 * MM
    R.bul(c, ["GPIO25 PWM 25.000 kHz (median period 40.000 µs over 466,739 periods); high 50.1 % for duty 49.8 %.",
              "Boot: GPIO25 high to 0.62 s (Wokwi); the real board runs the fan full speed until the firmware starts.",
              "Tach clock 10.000 ms periods (100 Hz).",
              "HX711 run 1 (2 µs): 917 bursts of 25 pulses. Run 3 (5 µs): 160 high phases < 5 µs → firmware set to 6 µs.",
              "Run 4 (6 µs): high 5.76-7.23 µs, low 5.85-6.99 µs, 0 below 5 µs; bursts 310-321 µs.",
              "R3 found 3 firmware bugs, all fixed before R3.1: first rpm too high, SCK phases 4.5 µs, one 6240 rpm row."],
          x2, T, w2, size=8.2, gap=2.4)
    R.src(c, "screenshots 01-08, T01-T09 (R3 runs 1-4, A-E2); logic_analyzer_summary.txt (VCD parsed in the page, not kept); serial_output.txt.")


# ============================================================================================ I - structure
def i1(d):
    c = P(d, "I1", "STRUCTURE AND CLEARANCE CHECKS", "hand checks from tunnel_spec.json", "new", "RE-RUN FOR R3.2 (3 NOV)")
    SMs = SM
    p_block = 6.86 * 9.80665
    E, t = 3.2e9, 0.003
    Hs = PD["settling"]["side_mm"]
    w_panel = 0.00406 * p_block * (Hs / 1000) ** 4 / (E * t ** 3 / (12 * (1 - 0.37 ** 2)))
    y = eqs(c, X0, T, [(r"$w_{max} = 0.00406\,\dfrac{p\,a^4}{D},\ \ D = \dfrac{E t^3}{12(1-\nu^2)}$", "plate theory, simply supported")], size=11, gap=1.5)
    rows = [["Check", "Value", "Verdict"],
            ["largest wall panel %.0f x %.0f mm, 3 mm acrylic, at the fan's shut-off suction %.0f Pa" % (Hs, Hs, p_block),
             "max deflection %.4f mm (E 3.2 GPa, ν 0.37)" % (w_panel * 1000), "negligible"],
            ["3 mm base between feet, 3 N of electronics mid-span of the longest %.0f mm span" % PE["base"]["acrylic"]["longest_span_mm"],
             "%.2f mm acrylic / %.2f mm MDF; stress %.2f MPa" % (PE["base"]["acrylic"]["deflection_mm"], PE["base"]["MDF"]["deflection_mm"],
                                                              PE["base"]["acrylic"]["stress_MPa"]), "OK"],
            ["saddle tabs / base slots", "12 x 3 mm tabs in 12.2 x 3.2 mm slots", "check the kerf coupon"],
            ["fan-plate M3 bolts vs the 120 mm fan frame", "%.0f mm bolt square: nut %.1f mm clear; %.1f mm web to Ø117 mm" %
             (SMs["fan_plate_bolt_square"], SMs["fan_plate_bolt_square"] / 2 - 63.2, SMs["fan_plate_bolt_square"] / 2 - 60.2), "clear"],
            ["flange joints, dry", "M3 x 12: 2.3 mm thread out at inlet / J1 (mesh), 2.6 mm at J2-J4", "OK"],
            ["P10 pod vs the J1 flange", "%.0f mm to the face; %.1f mm to the +Y bolt head (head upstream)" % (PE["airspeed_pair"]["pod_to_J1_face_mm"],
                                                                                                         PE["airspeed_pair"]["pod_to_bolt_head_mm"]), "clear"]]
    y = R.tbl(c, rows, X0, y - 1 * MM, [62, 54, 20], size=8.4)
    yl = R.bul(c, ["Feet under every saddle (X 38, 285, 320, 355, 479, 580 mm; Y ±100 mm): no duct load in the base.",
                   "Base in 3 pieces (joints X 200, 520 mm), 50 x 180 mm splices, 4 x M3 x 10 each."], X0, y - 4 * MM, 136 * MM, size=8.8)
    cl = [["Clearance", "Value"], ["straws 23 x 23 (138 mm) in 140 mm", "1 mm per side; one wrap of masking tape"],
          ["sting Ø2 mm in the Ø8 mm floor hole", "3 mm radial (the box sees the test section through it)"],
          ["lid 139 mm between flanges 140 mm apart", "0.5 mm each end"], ["saddle cradles to duct walls", "0.5 mm per side, no liner"],
          ["balance box inside", "X 286.2-353.2, Y -82 ... +35, Z 3-82 mm"], ["80 mm cell in the box", "Y -67.5 ... 12.5 mm; 14 mm to the -Y wall"],
          ["moved -Y wall to base edge", "outer face Y -85, base edge Y -110: 25 mm left"],
          ["P08 clamp top to floor underside", "6.0 mm (cell axis Z 63.65; sting Z 71-119 mm)"],
          ["overload stops (P13 screws on P08 cheeks)", "0.1 mm, set with 80 gsm paper; drag ≤ 4 mN moves µm"]]
    R.tbl(c, cl, X0 + 141 * MM, T, [62, 70], size=8.4, color_words=False)
    R.src(c, "Calibration_and_Data/performance_estimates.py -> performance_estimates.json, Design_Checks.md (base, clearances).")


def i2(d):
    c = P(d, "I2", "FASTENER STACK-UPS (R3.2, DRY JOINTS)", "M3 x 12 at every flange, fan on M4 x 35, no gasket tape", "new", "RE-RUN FOR R3.2 (3 NOV)")
    rows = [["Joint", "Stack", "Fastener"],
            ["inlet (M06 + mesh + M05) and J1 at X 76 mm, dry, seam taped", "9.7 mm under the head incl. 2 washers + nut", "M3 x 12 (16): 2.3 mm out"],
            ["J2 X 247, J3 X 393 mm (M12 + M12), J4 X 564 mm (M18 + M25)", "9.4 mm", "M3 x 12 (16): 2.6 mm out"],
            ["upper J2 / J3 bolts", "cap head 3.0 + washer 0.5 = 3.5 mm in the lid notch (3.5 mm) + 0.5 mm gap", "lid lifts straight off"],
            ["fan: M25 3 mm + fan 25 + rubber washer 1 + nyloc 5 (no guard)", "grip 34 mm; button heads 2.2 mm in the Ø9 mm reliefs of M18",
             "M4 x 35 button head (4); M4 x 40 fits with 6 mm out or 2 washers"],
            ["lid", "3 mm lid on the wall tops, then 5 mm into the M3 x 6 insert in P07 (8 mm hole)", "M3 x 8 (4)"],
            ["P03 / P13 to base M02", "5 mm flange or 4 mm plate + 3 mm + 2 washers + nut = 11.4 / 10.4 mm", "M3 x 12 (6)"],
            ["cell to P03 / P08", "5 mm cheek + washer, ≥ 6 mm into the 12.7 mm tapped cell hole", "M4 x 12 (4)"],
            ["overload stops", "insert in a 7 mm post + 2.9 mm tip + ~2 mm spare, varnish-locked; re-set through Ø6 mm in S2 / S3", "M3 x 12 socket (2)"],
            ["base splices", "3 + 3 mm + washer + nut", "M3 x 10 (8)"]]
    y = R.tbl(c, rows, X0, T, [92, 110, 71], size=9.4, color_words=False)
    R.img_top(c, R.ch_stacks(122, (y - 24 * MM) / MM, "i2_stacks.png"), X0, y - 6 * MM, 122 * MM, y - 24 * MM)
    R.bul(c, ["Flange joints bolted dry (PENDING_CHANGES rows 2-3): no foam gasket, outside seams taped.",
              "Fan: M4 x 35 button heads sit in the Ø9 mm reliefs of M18.",
              "Left: thread left past the nut = screw length - stack (mm).",
              "J1 +Y middle bolt: head upstream, 3.5 mm clear of the P10 pod (E3).",
              "Lid screws M3 x 8 into heat-set inserts in the P07 blocks."], X0 + 128 * MM, y - 8 * MM, CW - 128 * MM, size=9.4)
    R.src(c, "Design_Checks.md 'Fastener stack-ups' (performance_estimates.py); PENDING_CHANGES.md rows 1-3 (no gasket, M3 x 12 everywhere, M4 x 35)."
             " Chart: screw length minus stack.")


# ============================================================================================ J - independent checks
def j1(d):
    c = P(d, "J1", "INDEPENDENT THESIS AND FAN CHECK", "own scripts, own fan-curve extraction, no project code reused", "check")
    w = (CW - 6 * MM) / 2
    y = R.box_text(c, X0, T, w, ["CONDITIONAL PASS, no blocker. Every equation right to 0.01 mm.",
                                 "Gap 1: porosity ≥ 0.8 only on the cassette basis; 0.785 on the thesis basis.",
                                 "Gap 2: δ 2.01 used the 120 mm frame; on the Ø116-117 mm bore 1.88-1.91.",
                                 "Fan margin moderate: own loss 9.9 Pa (7.4-16.1) vs script 8.0 Pa; 5.7 m/s vs 5.86 m/s; 86-90 % PWM vs 83 %.",
                                 "Both gaps closed by changing the design: 70 mm section, straws fill the duct."],
                   title="FIRST R3 DRAFT (75 mm section), 30 Oct", fill=PALE, title_color=ORANGE_D, size=9.0)
    rows = [["Final 70 mm design", "Independent", "Script"], ["full speed, best estimate", "6.29 m/s", "6.27 m/s"],
            ["range low ... high", "5.59-6.62 m/s", "5.32-6.56 m/s (R3.1)"], ["5 m/s needs", "~80 % speed, ~77 % PWM", "76.5 % (R3) / 76.6 % (R3.1)"],
            ["loss at 51.9 cfm, nominal (low-high)", "9.0 Pa (7.2-14.9)", "9.3 Pa (8.2-16.4, R3)"], ["fan pressure at 51.9 cfm", "30.5 Pa", "30.6 Pa"],
            ["high + leaks + penalty + fan 10 % slow", "5.01 m/s", "4.92 m/s (R3)"], ["600 rpm", "1.17 m/s", "1.16 m/s"],
            ["losses could grow before < 5 m/s", "x3.1", "x3 → 5.02 m/s"], ["25 % fan-inlet penalty (N1)", "6.08 / 5.46 m/s", "-"]]
    R.tbl(c, rows, X0, y - 3 * MM, [58, 38, w / MM - 96], size=8.8, color_words=False)
    st = [["Finding", "Status (re-check)"], ["F1 thesis equations", "OK"], ["F2 thesis errors not copied (eq. 37, eq. 5 wording, eq. 14 vs code)", "OK"],
          ["F3 deviations disclosed", "OK"], ["F4 porosity basis", "CLOSED (if wall ≤ 0.42 mm)"], ["F5 δ basis", "CLOSED (2.19 on Ø117 mm)"],
          ["F6 / F7 fan curve, method", "OK"], ["F8 margin / verification", "CLOSED"], ["F9 honeycomb loss", "CLOSED"], ["F10 fan-plate formula", "CLOSED"],
          ["F11 diffuser K_e branch", "CLOSED"], ["F12 screens", "CLOSED in the model; mesh then unspecified → bought 0.64 open"],
          ["F13 leaks, sting jet", "CLOSED (sealed box)"], ["F14 boundary layer", "CLOSED"], ["F15 flow quality", "CLOSED"], ["F16 report wording", "CLOSED"],
          ["N1 16 % of blade area behind the 99 mm flange", "MINOR: watch in the air test"], ["N2 10 mm straw fallback leaves 7 mm", "MINOR: use 8 mm only"],
          ["N3 thin web at fan-plate bolts", "MINOR: square 128 → 132 mm"], ["N4 plot label overlap", "MINOR: cosmetic"]]
    R.tbl(c, st, X0 + w + 6 * MM, T, [80, w / MM - 80], size=8.6)
    R.src(c, "Independent_Paper_and_Fan_Check.md, in _Archive_old_versions.zip (verdict, F1-F16, re-check of the final design (a)-(d)).")


def j2(d):
    c = P(d, "J2", "WHAT THE CHECKS CHANGED", "every finding closed by changing the design, not the words", "check")
    h, f = PD["honeycomb"], PD["fan_section"]
    rows = [["Finding (independent check)", "What was changed", "Now"],
            ["F4 porosity only 0.785 on the whole section (cassette frame)", "frame removed; straws fill the settling chamber; 4 corner stops",
             "%.3f; OK up to %.2f mm wall, else 8 mm straws" % (h["beta_porosity"], h["max_wall_for_beta_0.8_mm"])],
            ["F5 δ < 2 on the real Ø116-117 mm bore", "section 75 → 70 mm; plate opening Ø117 mm", "δ %.2f bore, %.2f frame" % (f["delta_on_bore"],
                                                                                                                   f["delta_on_frame"])],
            ["F8 margin smaller than claimed", "new loss model, low / best / high, leak + fan-inlet penalty, exact operating points",
             "%.2f m/s best (+%.0f %%), %.2f m/s high" % (OP["v_test_mps"], F["speed_margin_pct"], CASES["high"]["v_test_100pct_mps"])],
            ["F9-F12 honeycomb / fan plate / diffuser / screen formulas", "Shah f_app on the open area; contraction formula; K_e branch at 1.5°; K_mesh 1.3",
             "fixed"],
            ["F13 leakage, sting-hole jet", "sealed balance box; R3.1 -Y side moved out, M29 cover, M30 ends; R3.2 dry M3 x 12, seams taped; box = U10 chamber",
             "fixed; B6 checks the seal"],
            ["F15 stop-bar wall steps", "4 small corner stops", "fixed"], ["F15 screen at the contraction entry", "kept where thesis 5.4 puts it", "thesis-literal"],
            ["F16 report wording", "pressure ratio vs speed margin; bases stated; 'predicted' + acceptance test", "fixed"],
            ["Re-check F12: mesh not specified", "bought 120 GSM fibreglass, 18 x 16, ~0.3 mm strand → open area %.2f (≥ 0.57)" % PD["screen"]["open_area"],
             "fixed"],
            ["Re-check N1: 16 % of blade area behind the 99 mm flange", "covered by the 5-15 % inlet penalty; margin survives 25 %",
             "watch; fallback square-to-round adapter"],
            ["Re-check N2: 10 mm straw fallback", "only the 8 mm fallback recommended", "fixed"],
            ["Re-check N3: thin web at fan-plate bolts", "bolt square 128 → %.0f mm" % SM["fan_plate_bolt_square"], "fixed"],
            ["Mechanical B1: no room for fan-screw heads", "4 x Ø9 mm reliefs in M18; button heads; fan to M25 first; R3.2 M4 x 35", "fixed"],
            ["Mechanical M1: lid caught on flange nuts", "lid corner notches 3.5 x 11.5 mm", "fixed"],
            ["Mechanical M2: nests wider than a 400 mm bed", "nests within 400 x 297 mm of A3", "fixed"],
            ["R3.2 fit check (3 Nov): pod hit J1 and its +Y bolt", "pod moved 8 mm upstream to X 32-66 mm (laser parts unchanged)",
             "fixed: 7 mm to J1, 3.5 mm to the bolt head"]]
    R.tbl(c, rows, X0, T, [80, 120, 73], size=8.6)
    R.src(c, "Independent_Paper_and_Fan_Check.md, Final_R3_Mechanical_and_Drawing_Check.md, R32_Verification_3Nov.md, CHANGELOG_R3.2.md.")


def j3(d):
    c = P(d, "J3", "THE OTHER INDEPENDENT CHECKS", "R3 (30 Oct), R3.1 rounds 1-2 (31 Oct), R3.2 (3-4 Nov)", "check")
    w = (CW - 12 * MM) / 3
    blocks = [("ELECTRICAL", ["Netlist = CSV 124 / 124 rows; ERC clean; 30 nets, 0 opens, 0 shorts; no 5 / 12 V path to a GPIO.",
                              "First: not ready, 5 MAJOR (LCD wires DNP, SW1-off start-up, servo current on breadboard rails, coverage overstated, "
                              "section-12 evidence).",
                              "After fixes: MAJOR 1, 3, 4 and MINOR 6-9 CLOSED; 2 and 5 PARTLY.",
                              "Still bench checks: BSS138 with 5V_AUX off, NO_12V, 5-10 % PWM capture, servo start.",
                              "Later stale text (p17 positions, 5 µs clock, CSVs) fixed in the package (N2)."]),
              ("MECHANICAL", ["DXFs, nests, cutting lists, parts list, fasteners = spec at 0.01 mm; 107 instances clash-checked.",
                              "First: NOT READY - 1 BLOCKER (fan screws vs M18), 2 MAJOR (lid lift-off, nests > 400 mm bed).",
                              "After fixes: READY TO CUT AND BUILD; B1, M1, M2 CLOSED (0.000 mm³ clashes).",
                              "Left minor then: label collisions, P05 13.45 vs 13.54 mm, DXF TEXT engraving; later fixed (package N1)."]),
              ("PACKAGE", ["Followed README steps 1-10 as a student; zip = folder, byte for byte.",
                           "First: NOT READY - 5 MAJOR (broken CFD section, no adapter / wires in the list, missing mechanical check, open electrical "
                           "verdict, no way to close HOLDs).",
                           "After rebuild: READY TO HAND OVER; all 5 CLOSED.",
                           "New minor N1-N6 (stale check dates, debug paths, roadmap route, P10 holes, 06 README)."])]
    ys = []
    for i, (t, items) in enumerate(blocks):
        ys.append(R.box_text(c, X0 + i * (w + 6 * MM), T, w, items, title=t, fill=PALE_B, size=8.6))
    j4_table(c, min(ys) - 4 * MM)
    R.src(c, "R3_checks/Independent_Electrical_Check.md, Final_R3_Mechanical_and_Drawing_Check.md, Final_Package_Usability_Check.md; R31_Verification_Round1.md, "
             "R31_Verification_Round2.md, R32_Verification_3Nov.md; CHANGELOG_R3.2.md (4 Nov night). Superseded R2 check kept in R3_checks/superseded_R2/.")


def j4_table(c, y_top):
    rows = [["Round", "Scope", "Result", "Major findings and what was done"],
            ["R3.1 round 1 (31 Oct), 3 reviewers", "mechanical / CAD", "no blocker", "build order rewritten (balance before S2 / S3); Ø6 hex-key holes for the "
                                                                               "stops; lid back acrylic-on-acrylic (foam would make 70 x 72 mm)"],
            ["", "electrical / firmware", "no blocker", "shopping-list false shortfalls fixed; ESP32 status rule; perfboard re-planned for 24 x 18 holes; "
                                                       "jumper-chain wiring made the active plan"],
            ["", "measurement / logger", "no blocker", "B1 limits from the model's 95th percentile; reduce_bracketed SE fixed (2.2x too small); step rule with "
                                                      "quadrature noise, 3 cases; blockage term + handheld case added"],
            ["R3.1 round 2 (31 Oct), 2 reviewers", "package + round-1 fixes", "no blocker", "README / roadmap air-test order; stop text in the calibration doc; "
                                                                                       "conditional Cd ±10 % claim - all fixed; ~15 minor"],
            ["R3.2 (3 Nov), 3 reviewers", "laser conformance", "PASS", "45 pieces matched by geometry (1.4e-14 mm); Ø2 mm tap on both M08"],
            ["", "fit and assembly", "PASS", "bolt patterns, panels, M25 / M18, 10 tabs, box ≥ 6 mm round the cell; found the P10 / J1 clash → pod moved. "
                                            "Notes: sand M10 / M11 (0.62 mm) and M16 / M17 (0.26 mm) ends; check MDF thickness with the coupon"],
            ["", "laser-shop readiness", "PASS (2 rounds)", "DXF R2000 mm, CUT / ENGRAVE only, no double cuts, ≥ 4.0 mm gaps, inside 400 x 297 mm"],
            ["R3.2 (4 Nov) re-check", "all-acrylic test section", "PASS", "MDF 41 pieces / 8 sheets, acrylic 4 / 1; 26 part DXFs unchanged; max error 3.6e-15 mm"],
            ["R3.2 (4 Nov), 8 checks", "prints + plates", "PASS", "released STLs = spec (0.005 mm); inserts, ports, stops, pod over the tap; plates printable"]]
    R.tbl(c, rows, X0, y_top, [52, 42, 30, 149], size=8.2, vcols=(2,))


# ============================================================================================ K - not run
def k1(d):
    c = P(d, "K1", "WHAT HAS NOT BEEN RUN, AND WHY", "", "notrun", "OPEN - TOOLS MISSING OR NOT BUILT")
    rows = [["Not run", "Why", "What to do"],
            ["any measurement", "nothing is built yet", "bench tests B1-B6, then the test matrix (roadmap days 1-11)"],
            ["Fusion rebuild (f3d, STEP, renders)", "Fusion only on the teammate's PC", "rebuild_all.py; compare P10 / P03 / P08 / P09 STLs; then re-run the PDFs"],
            ["kicad-cli ERC / netlist / schematic PDF", "no kicad-cli here", "commands in 04_Electronics/README.md; expect ERC 0 errors, U10 on its nets"],
            ["ngspice decks 06 / 07 with U10", "no ngspice here", "run_all.py; expect ~2.64 mA; > 3 mA: report before powering the bus"],
            ["Wokwi cases 18a-g, 19a-j", "no wokwi-cli here", "build chips to .wasm, run, fill in 'Observed'"],
            ["servo firmware build", "ESP32Servo library not installed", "arduino-cli lib install ESP32Servo@3.1.3; compile both builds"],
            ["CFD for R3.1 / R3.2", "air path identical (D6)", "none needed; run_cfd.py regenerates (~45 min, OpenCL GPU)"],
            ["Wokwi logic-analyser timing in R3.1", "VCD download not approved", "R3 timings stand (code unchanged, H8)"]]
    y = R.tbl(c, rows, X0, T, [70, 62, 141], size=9.2, color_words=False)
    R.box_text(c, X0, y - 5 * MM, CW,
               ["The loss model and CFD predict the speed; only the air test B4 measures it (v_dp from the pair).",
                "DP_K 1.05 comes from the same 1-D model: the pair is only as good as DP_K (±4 %) until a reference fits it; pod and box must be airtight (B6).",
                "Straws are modelled as round tubes: glue in the gaps or ragged cuts add loss (high case, x2 / x3 cases cover it).",
                "The fan is Arctic's P/Q curve; installation is a 5-15 % penalty estimate, fan tolerance a 10 % case.",
                "Drag (0.14 gram-force at 4 m/s, 307 counts) and its noise are modelled; B1-B2 measure them before any Cd is reported.",
                "Wokwi runs the real firmware against MOCK sensors: no fan, airflow or power parts (SPICE covers those circuits)."],
               title="WHAT THE SIMULATIONS DO NOT PROVE", fill=PALE_R, title_color=RED, size=9.8)
    R.src(c, "R3.2_CHANGE_REQUEST.md 'Still to do'; CHANGELOG_R3.2.md 'NOT done here'; README.md 'Honest status'.")


PAGES = [summary, contents, evidence, a1, a2, a3, a4, a5, a6, b1, b2, b3, b4, c1, c2, c3, c3b, c4, c5, c5b, c6, c7, d1, d2, d3, d4, d5, d6, d7, e1, e2, e3,
         f1, f2, f3, f4, f5, f5b, f6, f7, f8, f8b, f9, f10, g1, g2, h1, h2, h3, h4, h5, h6, h7, h8, i1, i2, j1, j2, j3, k1]


def build_once():
    d = Doc(OUT, "ENR206 Wind Tunnel R3.2 - Calculations and Simulations", "calculations and simulations")
    for f in PAGES:
        f(d)
    d.save()
    return d


def build():
    global TOC_PREV
    d = build_once()                       # pass 1: page numbers for the contents page
    TOC_PREV = list(d.toc)
    R.VEC.clear()
    R.LOW.clear()
    build_once()
    R.apply_vectors(OUT)
    R.overflow_report("calcs")
    return R.render_check(OUT, "calcs")


if __name__ == "__main__":
    for p in build():
        print(p.name)
