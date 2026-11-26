"""ENR206 R3.2 Project Report - short, picture-first (same look as the printed-parts ID guide).

    python make_report.py      -> 01_START_HERE/ENR206_R3.2_Project_Report.pdf (+ page PNGs in build/report_img/check/)

Numbers: report_common (paper_design.json, measurement_chain.json, airspeed_pair.json, performance_estimates.json,
CFD_results.json) and the result files named in each 'Source' line. Proofs of every number: make_calcs.py.
"""
from docstyle import Doc, GREEN, GREY, INK, MM, NAVY, ORANGE, ORANGE_D, PALE, PALE_B, PALE_G, PALE_R, PH, PW, RED, WHITE, box, wrap
import docstyle as ds
import report_common as R
from report_common import AP, CASES, CFD, F, MC, OP, PD, PE, SM, X0, X1, CW, TOP, BOT

OUT = R.OUT_DOCS / "ENR206_R3.2_Project_Report.pdf"


def p1_cover(d):
    c = d.page("ENR206 DESKTOP WIND TUNNEL - R3.2")
    R.chip(c, "model", "DESIGN FROZEN 4 NOV 2026 - NOT BUILT YET")
    R.img(c, R.manual_img("hero"), X0, TOP + 2 * MM - 98 * MM, 190 * MM, 98 * MM, anchor="l")
    y = R.para(c, "A 120 mm PC fan pulls room air through a straw honeycomb, a 4:1 contraction, a 70 x 70 mm clear test section and a "
                  "5° diffuser. A 1 kg load cell under the floor weighs the drag of a 12 mm model. Two BMP280 pressure sensors give the "
                  "airspeed. Every size follows the KTH thesis method (Baydono & Sleiman, 2024).", X0, TOP - 101 * MM, 190 * MM, size=10.4)
    y = R.para(c, "Overall 690 x 240 mm base, 214 mm high (with 6 mm feet). Ahmedabad University, ENR206. Design R3.2 of 4 Nov 2026; "
                  "report rebuilt 11 Nov 2026.", X0, y - 1.5 * MM, 190 * MM, size=8.4, color=GREY)
    top = y - 3 * MM
    box(c, X0, 17 * MM, 190 * MM, top - 17 * MM, PALE)
    R.head(c, "IN THIS REPORT", X0 + 4 * MM, top - 6 * MM, size=9.5)
    toc = ["2  How the air flows", "3  What it measures and where", "4  Electronics in one picture", "5  Will the fan reach the speed?",
           "6  Airspeed without an anemometer", "7  Can each sensor see the change?", "8  Honest status + HOLD list", "9  What changed R3 → R3.2",
           "10  The 1.5-week plan"]
    for i, t in enumerate(toc):
        c.setFillColor(INK)
        c.setFont("Body", 8.8)
        c.drawString(X0 + 4 * MM + (i // 5) * 92 * MM, top - 12 * MM - (i % 5) * 4.1 * MM, t)
    c.setFont("Bold", 8.4)
    c.setFillColor(NAVY)
    c.drawString(X0 + 4 * MM, 19.8 * MM, "Every number is proved in ENR206_R3.2_Calculations_and_Simulations.pdf.")
    x, w = X0 + 196 * MM, 77 * MM
    tiles = [("70 x 70 mm", "test section, 140 mm long, all clear acrylic"),
             ("%.2f m/s" % OP["v_test_mps"], "full fan speed, best estimate (%.2f-%.2f m/s); target 5 m/s"
              % (CASES["high"]["v_test_100pct_mps"], CASES["low"]["v_test_100pct_mps"])),
             ("%.0f %% PWM" % F["pwm_for_design_speed_pct"], "gives the 5 m/s design speed (%d rpm)" % F["rpm_for_design_speed"]),
             ("%.2f mN" % (MC["target"]["cube_F_N"] * 1000), "cube drag at 4 m/s = %.0f HX711 counts, SNR %.1f per sample"
              % (MC["target"]["cube_F_N"] * MC["inputs"]["counts_per_N"], MC["target"]["snr_single"])),
             ("±%.1f %%" % AP["steps_nominal"][-1]["u_v_total_1sigma_pct"], "airspeed from the BMP280 pair (1σ), no anemometer"),
             ("±%.0f %%" % MC["speed_summary"]["cube 12"]["pair_U2_at_4_to_6p3_pct"], "cube drag coefficient Cd (k = 2) at 4-6.3 m/s")]
    y = TOP + 2 * MM
    for v, lab in tiles:
        R.tile(c, x, y, w, 23.5 * MM, v, lab, vsize=19)
        y -= 26 * MM
    R.src(c, "design/paper_design.json, Calibration_and_Data/measurement_chain.json + airspeed_pair.json; render from design/tunnel_spec.json.")


def p2_air(d):
    c = d.page("HOW THE AIR FLOWS")
    R.chip(c, "data")
    R.img(c, R.render_map(), X0, TOP + 2 * MM - 112 * MM, 202 * MM, 112 * MM, anchor="l")
    x, w = X0 + 205 * MM, CW - 205 * MM
    steps = [("1", "Inlet + screen", "fibreglass net 18 x 16 mesh, open area 0.64"),
             ("2", "Straw honeycomb", "529 straws Ø6 x 38 mm fill the 140 x 140 mm duct; porosity 0.855"),
             ("3", "Turbulence screen", "at the end of the 70 mm settling chamber"),
             ("4", "Contraction", "140 → 70 mm, ratio 4, 12° walls, 164.7 mm long"),
             ("5", "Test section", "70 x 70 x 140 mm; model on a Ø2 mm sting at X 319.7 mm"),
             ("6", "Diffuser", "70 → 99 mm, 5°, area ratio 2, 165.7 mm long"),
             ("7", "Fan", "Arctic P12 Pro, Ø117 mm bore, 600-3000 rpm")]
    y = TOP + 1 * MM
    for n, t, s in steps:
        c.setFillColor(NAVY)
        c.circle(x + 4.2 * MM, y - 3.2 * MM, 3.6 * MM, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.setFont("Black", 11)
        c.drawCentredString(x + 4.2 * MM, y - 4.6 * MM, n)
        c.setFillColor(INK)
        c.setFont("Bold", 10)
        c.drawString(x + 10 * MM, y - 2.4 * MM, t)
        yy = R.para(c, s, x + 10 * MM, y - 6.6 * MM, w - 10 * MM, size=8.4, color=GREY)
        y = min(y - 15.5 * MM, yy - 2.5 * MM)
    # speed strip at the 5 m/s design point (thesis eq. 22-26)
    fl = PD["flow"]
    y0 = 22 * MM
    R.head(c, "AIR SPEED AT THE 5 m/s DESIGN POINT (thesis eq. 22-25)", X0, y0 + 25 * MM, size=10)
    cells = [("1.25 m/s", "settling chamber"), ("5.00 m/s", "test section"), ("2.50 m/s", "diffuser exit"),
             ("51.9 cfm", "= 0.0245 m³/s needed"), ("%.2f mm" % fl["delta95_at_model_mm"], "boundary layer at the model"),
             ("Re %d" % fl["Re_model"], "of the 12 mm model")]
    bw = (CW - 5 * 3 * MM) / 6
    for i, (v, lab) in enumerate(cells):
        xx = X0 + i * (bw + 3 * MM)
        R.tile(c, xx, y0 + 19 * MM, bw, 19 * MM, v, lab, vsize=15, lsize=8.2, fill=PALE if i < 3 else PALE_B, color=ORANGE_D if i < 3 else NAVY)
        if i < 2:
            c.setFillColor(ORANGE_D)
            p = c.beginPath()
            ax = xx + bw + 0.4 * MM
            p.moveTo(ax, y0 + 11 * MM)
            p.lineTo(ax + 2.2 * MM, y0 + 9.5 * MM)
            p.lineTo(ax, y0 + 8 * MM)
            p.close()
            c.drawPath(p, fill=1, stroke=0)
    R.src(c, "design/paper_design.json (thesis eq. 1-26); render map_sections from design/tunnel_spec.json; sizes also on drawing sheet 2.")


def p3_sensors(d):
    c = d.page("WHAT IT MEASURES AND WHERE")
    R.chip(c, "data")
    R.img(c, R.render_sensors(), X0, TOP + 2 * MM - 100 * MM, 180 * MM, 100 * MM, anchor="l")
    a = PE["airspeed_pair"]
    pr = SM["probes"]
    rows = [["Sensor", "Where (mm)", "Gives"],
            ["1 kg load cell + HX711", "sealed box under the floor, X %.0f" % SM["stations"]["model"], "drag force"],
            ["BMP280 U5 (0x76)", "P10 pod over the Ø%g tap, X %.0f, Z %.0f" % (a["tap_mm"]["d"], a["tap_mm"]["x"], a["tap_mm"]["z"]),
             "settling p and T → air density"],
            ["BMP280 U10 (0x77)", "box +Y wall, X %.0f-%.0f" % tuple(a["u10_mm"]["x"]), "test-section p → dp → airspeed"],
            ["ambient NTC MF58", "lid port X %.0f, Y %.0f" % tuple(pr["ntc_ambient"]), "air temperature"],
            ["heated NTC (HOLD)", "lid port X %.0f, Y %.0f" % tuple(pr["ntc_heated"]), "speed index, only after calibration"],
            ["fan tach", "fan pin 3 → GPIO27", "rpm (2 pulses / rev assumed)"],
            ["INA219", "12 V fan branch", "fan V, I and power"],
            ["MPU6050", "fan saddle S5", "vibration"],
            ["Ø12 mm lid port", "lid, above the model", "borrowed probe to fit DP_K (option)"]]
    x = X0 + 184 * MM
    R.tbl(c, rows, x, TOP + 1 * MM, [25, 33, 31], size=8.0)
    y = R.para(c, "Tunnel drawn see-through; sensors in colour. Electronics (ESP32, INA219, LCD, breadboard) sit on the +Y side, behind.",
               X0, TOP - 102 * MM, 178 * MM, size=8.4, color=GREY)
    R.box_text(c, X0, y - 3 * MM, 178 * MM,
               ["The ESP32 reads every sensor and logs one CSV row every 0.1 s (10 Hz) to the laptop over USB.",
                "19 columns since R3.2, including p_test_Pa, dp_Pa and v_dp_mps.",
                "The knob sets the fan duty; the LCD shows rpm, duty and force in N."], title="LOGGING", size=9.4)
    R.src(c, "04_Electronics/ELECTRICAL_NOTES.md (locations), Calibration_and_Data/performance_estimates.json (pod, U10), "
             "CHANGELOG_R3.2.md (CSV columns); render from design/tunnel_spec.json.")


def p3b_electronics(d):
    c = d.page("ELECTRONICS IN ONE PICTURE")
    R.chip(c, "data", "FROM ELECTRICAL_NOTES")
    R.img_top(c, R.ch_block(196, 120, "rep_block.png"), X0, TOP + 2 * MM, 196 * MM, 120 * MM)
    R.para(c, "Red = 12 V power, orange = 5 V, blue = 3.3 V logic. All grounds are common.", X0, TOP - 122 * MM, 196 * MM, size=8.8, color=GREY)
    x, w = X0 + 202 * MM, CW - 202 * MM
    R.bul(c, ["The ESP32 runs from the laptop USB only; never connect 5V_AUX to its VIN pin.",
              "D1 blocks a reversed adapter; F1 is a 1 A fuse; SW1 is the hardware fan stop.",
              "Fan duty is inverted in firmware; if USB is lost the fan runs at full speed.",
              "The fan stays off until the knob has been turned to zero once.",
              "I2C at 3.3 V: U5 0x76, U10 0x77, INA219 0x40, MPU6050 0x68; LCD at 5 V via the BSS138.",
              "U10's I2C pull-ups are lifted (U5's too if needed): bus 2.2-4.0 kΩ, checked with a meter before power-up.",
              "12 V current: 360 mA normal, 426 mA worst (1 A fuse)."], x, TOP, w, size=9.2, gap=3.4)
    R.src(c, "04_Electronics/ELECTRICAL_NOTES.md (architecture, I2C pull-up fix), SPICE_results.md section 8 (12 V budget); proofs in Calculations PDF F and G.")


def p4_fan(d):
    c = d.page("WILL THE FAN REACH THE SPEED?")
    R.chip(c, "model", "MODEL + CFD - AIR TEST STILL TO DO")
    R.img(c, R.ch_fan_system(168, 124, "rep_fan_vs_system.png"), X0, 52 * MM, 168 * MM, 124 * MM)
    R.para(c, "Blue = fan curve read from Arctic's own spec sheet. Orange = tunnel loss added up part by part. "
              "The fan runs where the two lines cross.", X0, 47 * MM, 166 * MM, size=8.6, color=GREY)
    x, w = X0 + 176 * MM, CW - 176 * MM
    y = R.big_answer(c, x, TOP + 1 * MM, w, "YES, ON THE MODEL: %.2f m/s AT FULL SPEED" % OP["v_test_mps"], GREEN, 14)
    pr = CFD["predictions"]["dx1.0"]
    rows = [["Case", "Loss at 5 m/s", "Full speed", "5 m/s needs"],
            ["low loss", "%.1f Pa" % CASES["low"]["loss_at_need_Pa"], "%.2f m/s" % CASES["low"]["v_test_100pct_mps"],
             "%.0f %% PWM" % CASES["low"]["pwm_for_5mps_pct"]],
            ["**best estimate**", "**%.1f Pa**" % CASES["nominal"]["loss_at_need_Pa"], "**%.2f m/s**" % CASES["nominal"]["v_test_100pct_mps"],
             "**%.0f %% PWM**" % CASES["nominal"]["pwm_for_5mps_pct"]],
            ["high loss", "%.1f Pa" % CASES["high"]["loss_at_need_Pa"], "%.2f m/s" % CASES["high"]["v_test_100pct_mps"],
             "%.0f %% PWM" % CASES["high"]["pwm_for_5mps_pct"]],
            ["3-D CFD, 1.0 mm grid", "%.1f Pa" % pr["loss_at_5mps_Pa"], "%.2f m/s" % pr["v_test_mean_100pct_mps"], "%.1f %% PWM" % pr["pwm_for_5mps_pct"]]]
    y = R.tbl(c, rows, x, y - 1 * MM, [27, 20, 18, 32], size=8.0, hl=(2,)) - 4 * MM
    R.bul(c, ["5 m/s needs %.1f cfm; there the fan gives %.1f Pa, the tunnel loses %.1f Pa." % (F["Q_needed_cfm"], F["fan_pressure_at_need_Pa"],
                                                                                              F["system_loss_at_need_Pa"]),
              "Speed margin at full power: +%.0f %% (best estimate)." % F["speed_margin_pct"],
              "Worst stack-up (high loss, leaks, fan 10 %% slow): %.2f m/s." % F["worst_case_high_losses_fan_10pct_slow_mps"],
              "The dropped exhaust guard (~1.3 Pa) is still counted, so this is conservative.",
              "CFD: diffuser corners partly reversed (49 % of the wall perimeter); target still met.",
              "Real proof: air test B4, v_dp ≥ 5.25 m/s at 100 % PWM."], x, y, w, size=8.8)
    R.src(c, "design/paper_design.json (fan_check), 06_Simulations/1_Airflow_and_Fan/CFD/CFD_results.json; full proof: Calculations PDF part B and C.")


def p5_airspeed(d):
    c = d.page("AIRSPEED WITHOUT AN ANEMOMETER")
    R.chip(c, "model", "MODEL - NOISE ASSUMED UNTIL BENCH TEST B6")
    R.img(c, R.airspeed_schematic(196, 88, "rep_airspeed_side.png"), X0, 92 * MM, 196 * MM, 88 * MM)
    x, w = X0 + 200 * MM, CW - 200 * MM
    box(c, x, 95 * MM, w, 85 * MM, PALE_B)
    yy = TOP - 1 * MM
    R.head(c, "THE IDEA", x + 4 * MM, yy, size=10, color=NAVY)
    _, yy = R.eq(c, r"$\Delta p = p_{U5} - p_{U10} = K\,\frac{1}{2}\rho v^2$", x + 4 * MM, yy - 6 * MM, size=11.5)
    _, yy = R.eq(c, r"$v_{dp} = \sqrt{2\,\Delta p\,/\,(\rho\,K)}$", x + 4 * MM, yy - 3 * MM, size=11.5)
    k = AP["DP_K_at_5mps"]
    R.para(c, "K = DP_K = %.2f in the firmware and logger. Loss model at 5 m/s: %.3f low, %.3f best, %.3f high." %
           (AP["DP_K_firmware"], k["low"], k["nominal"], k["high"]), x + 4 * MM, yy - 5 * MM, w - 8 * MM, size=8.6)
    R.img(c, R.ch_dp(124, 70, "rep_dp_vs_duty.png"), X0, 18 * MM, 124 * MM, 70 * MM)
    st = AP["steps_nominal"]
    R.bul(c, ["dp rises from %.2f Pa at 10 %% duty to %.1f Pa at 100 %%." % (st[0]["dp_Pa"], st[-1]["dp_Pa"]),
              "Every 10 %% step changes dp by ≥ 3 x the %.2f Pa bracket noise." % AP["sigma_dp_30s_bracket_Pa"],
              "Speed known to ±%.1f %% (1σ) at 4-6.3 m/s, mostly from DP_K." % st[-1]["u_v_total_1sigma_pct"],
              "Cube Cd: ±%.0f %% (k = 2) at 4-6.3 m/s with the pair as speed." % MC["speed_summary"]["cube 12"]["pair_U2_at_4_to_6p3_pct"],
              "Cube vs sphere at the same duty does not depend on DP_K.",
              "The dp zero is learnt 8 s after the fan stops (rpm 0).",
              "Bench test B6: sensors side by side, leak check, v_dp / rpm constant within 5 %.",
              "A borrowed hot-wire or Pitot could fit DP_K once (Ø12 mm lid port)."], X0 + 132 * MM, 86 * MM, CW - 132 * MM, size=9.0)
    R.src(c, "Calibration_and_Data/airspeed_pair.json / .md, measurement_chain.json (dp per loss case), Calibration_and_Uncertainty.md (B4, B6).")


def p6_sensors_see(d):
    c = d.page("CAN EACH SENSOR SEE THE CHANGE?")
    R.chip(c, "model", "MODEL - MEASURED IN BENCH TESTS B1-B6")
    R.img(c, R.ch_steps(166, 104, "rep_sensor_steps.png"), X0, 70 * MM, 166 * MM, 104 * MM)
    R.para(c, "Each point: change between two duty steps divided by the noise of that change (two 30 s averages). Above the red line = seen.",
           X0, 65 * MM, 166 * MM, size=8.6, color=GREY)
    x, w = X0 + 172 * MM, CW - 172 * MM
    t = MC["target"]
    y = R.big_answer(c, x, TOP + 1 * MM, w, "CUBE TARGET MET: SNR %.1f AT 4 m/s (NEED 5)" % t["snr_single"], GREEN, 13)
    rows = [["Duty", "Speed", "Cube drag", "Counts", "SNR 1 / 30 s", "dp"]]
    for s in MC["steps"]:
        if s["duty_pct"] in (30, 50, 70, 100):
            cb = s["cube 12"]
            rows.append(["%d %%" % s["duty_pct"], "%.2f m/s" % s["V_mps"]["nominal"], "%.3f mN" % (cb["F_N"] * 1000), "%.0f" % cb["counts"],
                         "%.1f / %.0f" % (cb["snr_single"], cb["snr_bracket"]), "%.1f Pa" % s["airspeed_pair"]["dp_Pa"]])
    y = R.tbl(c, rows, x, y - 1 * MM, [11, 16, 18, 13, 22, 21], size=7.9) - 4 * MM
    R.bul(c, ["Seen at every 10 % step: rpm, INA219 current and power, cube drag, BMP280 pair dp.",
              "Flagged on purpose: sphere drag at 10→20 % (use 60 s segments there).",
              "MPU6050 below ~1486 rpm: fan vibration under its 7.4 mg noise floor.",
              "Ambient NTC is flat by design: it measures air temperature, not speed.",
              "Load cell: %.0f counts per N, noise %.0f counts per sample (fan off)." % (MC["inputs"]["counts_per_N"], MC["inputs"]["sigma_off_counts"]),
              "Blockage of cube + sting: %.2f %% of the section (limit 5 %%)." % MC["blockage"]["cube 12 + sting"]], x, y, w, size=8.8)
    R.src(c, "Calibration_and_Data/measurement_chain.json / .md (nominal loss case); proofs in Calculations PDF part D.")


HOLD = [["Item", "Why it is held", "What it unlocks"],
        ["Cell thread", "if M5: M5 x 12 screws are not owned (slots take M3-M5); try an M4 first", "4 cell screws"],
        ["Control-panel parts", "LCD JHD162A, 10 kΩ pot, KCD1-101 cut-outs not checked on the delivered parts", "M23 panel"],
        ["Straw wall", "0.3 mm assumed; 6 mm straws kept up to 0.5 mm (porosity 0.767)", "8 mm straws only if wall > 0.5 mm"],
        ["Heated NTC probe", "bead power rating not published; only one MF58 bought", "R7, R8, R9, C5, P06 use"],
        ["Fan tach pulses / rev", "2 assumed; check with a strobe or phone video", "true rpm"],
        ["Sheet thickness + kerf", "not measured; cut the coupon first", "release of all laser nests"],
        ["1 kg load cell", "CLOSED 4 Nov: P03 / P08 universal slots; label (mV/V) still unread", "-"]]


def p7_status(d):
    c = d.page("HONEST STATUS")
    R.chip(c, "model", "NOTHING BUILT OR MEASURED YET")
    w = 118 * MM
    y = R.box_text(c, X0, TOP + 1 * MM, w, ["Design, drawings, laser files (cut 4 Nov), print plates, wiring guide, firmware (compiles, 354,743 B).",
                                           "Logger tests 58 / 58 pass. Independent checks: no blocker open."],
                   title="DONE", fill=PALE_G, title_color=GREEN, size=8.8)
    y = R.box_text(c, X0, y - 1 * MM, w, ["Every speed, force and noise figure is a model prediction.",
                                         "Fan speed from a 1-D loss model, cross-checked by 3-D CFD.",
                                         "Airspeed uses DP_K = 1.05 from the same model (±4 %).",
                                         "Fan vibration and BMP280 noise are assumed until B1 / B6."],
                   title="PREDICTED ONLY", fill=PALE_B, title_color=NAVY, size=8.8)
    y = R.box_text(c, X0, y - 1 * MM, w, ["Fusion CAD, renders, STEP: still R3.1 (rebuild on the Fusion PC).",
                                         "KiCad ERC / netlist / schematic PDF: still R3.1 (no kicad-cli).",
                                         "SPICE decks 06 / 07 with U10: hand calculation only (no ngspice).",
                                         "Wokwi R3.2 cases: written, not run (no wokwi-cli). Servo build: library missing."],
                   title="NOT RE-RUN YET (tool missing on this PC)", fill=PALE, title_color=ORANGE_D, size=8.8)
    R.box_text(c, X0, y - 1 * MM, w, ["CFD: reversed flow in the 4 diffuser corners; costs pressure, speed still met.",
                                     "Sphere drag ≈ sting drag: its Cd is less certain (±21-23 %)."],
               title="KNOWN WEAK SPOTS", fill=PALE_R, title_color=RED, size=8.8)
    x = X0 + w + 7 * MM
    R.head(c, "HOLD LIST - parts that wait for a measurement", x, TOP - 2 * MM, size=11)
    y = R.tbl(c, HOLD, x, TOP - 7 * MM, [32, 72, 44], size=8.2)
    y = R.para(c, "To close one: measure it, enter the value in 99_Source_Files/design/tunnel_spec.py, regenerate, re-check the fit.",
               x, y - 4 * MM, 148 * MM, size=8.2, color=GREY)
    R.head(c, "WHICH EVIDENCE IS WHICH REVISION", x, y - 5 * MM, size=11)
    ev = [["Evidence", "Shown", "R3.2 status"],
          ["Drawings, wiring guide, laser + print files", "R3.2", "done (from tunnel_spec.json)"],
          ["Measurement chain, airspeed pair, design checks", "R3.2", "re-run 3 Nov 2026"],
          ["Fan check (1-D loss model)", "R3.1 run", "valid: air path and fan unchanged"],
          ["3-D CFD", "R3 run", "valid: only a sealed Ø2 mm tap added"],
          ["SPICE (ngspice)", "R3.1 run", "U10 decks edited; hand calc only"],
          ["Wokwi firmware runs", "R3.1 run", "R3.2 cases written, not run"],
          ["Fusion CAD, KiCad ERC / netlist", "R3.1", "rebuild on the tool PC"]]
    R.tbl(c, ev, x, y - 12 * MM, [62, 20, 66], size=8.2)
    R.src(c, "README.md 'Honest status', the old HOLD list and CHANGELOG_R3.2.md (both in _Archive_old_versions.zip), 09_CAD_Fusion/R3.2_CHANGE_REQUEST.md.")


def p8_changes(d):
    c = d.page("WHAT CHANGED: R3 → R3.1 → R3.2")
    R.chip(c, "data", "AIR PATH UNCHANGED SINCE R3")
    cols = [("R3", "30 Oct 2026", PALE_B, NAVY,
             ["Thesis method applied to the 120 mm fan: 70 x 70 mm section (was 75 mm).",
              "Straws fill the whole 140 x 140 mm duct: porosity 0.855 (was 0.785).",
              "New 1-D loss model: low / best / high cases, leaks, fan-inlet penalty.",
              "3-D CFD of the whole air path: 6.19 m/s at full speed.",
              "Fixes: fan-screw reliefs, lid notches, nests fit a 400 x 297 mm bed."]),
            ("R3.1", "31 Oct 2026", PALE, ORANGE_D,
             ["Every part frozen to the 31-Oct order.",
              "Force balance redesigned for the owned 1 kg bar cell, 0.1 mm stops.",
              "In-place calibration pulley (P14, P15); sealed balance box extended.",
              "MF58 B3950 NTC, fibreglass screens (open area 0.639), F1 in a PCB holder.",
              "Measurement chain added; Wokwi and SPICE re-run (72 PASS)."]),
            ("R3.2", "1-4 Nov 2026", PALE_G, GREEN,
             ["No anemometer: airspeed from two BMP280s (Ø2 mm tap + P10 pod, U10 in box).",
              "Wire fan guard and gasket tape dropped: dry M3 x 12 joints, taped seams.",
              "Firmware: 19 CSV columns (p_test_Pa, dp_Pa, v_dp_mps).",
              "U10 / U5 I2C pull-ups lifted; bus checked at 2.2-4.0 kΩ.",
              "Whole test section in clear acrylic; laser parts cut 4 Nov (frozen).",
              "P03 / P08 universal, P09 plain; 2 PLA print plates."])]
    checked = ["Thesis + fan: conditional pass on the 75 mm draft, pass on 70 mm. Mechanical (1 blocker) and package: closed. "
               "Electrical: 2 items wait for bench checks.",
               "Two verification rounds, five reviewers: no blocker; 13 major findings fixed before release.",
               "Laser package checked 3 Nov (conformance, fit, shop): PASS. Fit check found the P10 / J1 clash: pod moved 8 mm."]
    cw = (CW - 2 * 6 * MM) / 3
    for i, (rev, date, fill, col, items) in enumerate(cols):
        x = X0 + i * (cw + 6 * MM)
        box(c, x, 30 * MM, cw, TOP + 2 * MM - 30 * MM, fill)
        c.setFillColor(col)
        c.setFont("Black", 26)
        c.drawString(x + 6 * MM, TOP - 9 * MM, rev)
        c.setFont("Bold", 10)
        c.drawString(x + 6 * MM + c.stringWidth(rev, "Black", 26) + 4 * MM, TOP - 8.5 * MM, date)
        R.bul(c, items, x + 6 * MM, TOP - 20 * MM, cw - 12 * MM, size=10.2, gap=5.5)
        box(c, x + 4 * MM, 34 * MM, cw - 8 * MM, 30 * MM, WHITE)
        c.setFillColor(col)
        c.setFont("Black", 8.6)
        c.drawString(x + 8 * MM, 58.5 * MM, "CHECKED BY INDEPENDENT REVIEWERS")
        R.para(c, checked[i], x + 8 * MM, 53 * MM, cw - 16 * MM, size=8.8)
        if i < 2:
            c.setFillColor(GREY)
            p = c.beginPath()
            ax = x + cw + 1 * MM
            p.moveTo(ax, 108 * MM)
            p.lineTo(ax + 4 * MM, 104 * MM)
            p.lineTo(ax, 100 * MM)
            p.close()
            c.drawPath(p, fill=1, stroke=0)
    R.para(c, "The air path is the same in R3, R3.1 and R3.2 apart from one sealed Ø2 mm tap, so the R3 CFD still applies.",
           X0, 24 * MM, CW, size=9.4, font="Bold", color=NAVY)
    R.src(c, "CHANGELOG_R3.1.md, CHANGELOG_R3.2.md, PENDING_CHANGES.md rows 1-7, the R3 check reports (changelogs and reports are in _Archive_old_versions.zip).")


PLAN = [("DAY 1", "Measure one straw wall and the sheet; cut the kerf coupon. Flash the firmware; I2C scan finds 0x76 and 0x77; B6 step 1.",
         "coupon fits; straw wall ≤ 0.5 mm"),
        ("DAY 2", "Laser the nests; print the 2 PLA plates. Build the 12 V perfboard; LM2596 set to 5.00 V; PWM + tach check.",
         "speed control works"),
        ("DAY 3", "Glue saddles, ducts, straws, screens; P10 pod airtight over the tap. Balance on M02, stops at 0.1 mm; U10 in the box.",
         "paper slides at both stops; pod sealed"),
        ("DAY 4", "Bolt joints dry (M3 x 12), tape seams, fan on M4 x 35. Air test B4, leak check B6, noise test B1.",
         "v_dp ≥ 5.25 m/s; B1 ≤ 40 / 60 counts"),
        ("DAY 5", "Force calibration in place, 0.1-5 g over the P15 pulley (B2). PWM sweep (B3). NTC 2-point (B5).",
         "residuals ≤ 0.02 g"),
        ("DAYS 6-7", "Run D: v_dp brackets at 30-100 % duty; build the fallback speed_cal.csv. INA219, BMP280, tach PPR checks.",
         "v_dp / rpm constant within 5 %"),
        ("DAYS 8-9", "Test matrix: sting alone, cube, sphere. Every step 30 s off / 30 s on / 30 s off, 3 repeats.",
         "all steps logged, zeros return"),
        ("DAYS 10-11", "Cd vs speed with its uncertainty; cube vs sphere at the same duty; write the report.", "submit")]


def p9_plan(d):
    c = d.page("THE PLAN: 1.5 WEEKS AFTER THE PARTS ARRIVE")
    R.chip(c, "data", "EACH GATE MUST PASS")
    bw = (CW - 3 * 5 * MM) / 4
    bh = 72 * MM
    for i, (day, do, gate) in enumerate(PLAN):
        r, k = divmod(i, 4)
        x = X0 + k * (bw + 5 * MM)
        ytop = TOP + 2 * MM - r * (bh + 6 * MM)
        box(c, x, ytop - bh, bw, bh, PALE_B if day != "DAY 4" else PALE)
        c.setFillColor(NAVY if day != "DAY 4" else ORANGE_D)
        c.setFont("Black", 15)
        c.drawString(x + 5 * MM, ytop - 9 * MM, day)
        R.para(c, do, x + 5 * MM, ytop - 17 * MM, bw - 10 * MM, size=10.4)
        box(c, x + 3 * MM, ytop - bh + 3 * MM, bw - 6 * MM, 18 * MM, PALE_G)
        c.setFillColor(GREEN)
        c.setFont("Black", 8.6)
        c.drawString(x + 6 * MM, ytop - bh + 16 * MM, "GATE")
        R.para(c, gate, x + 6 * MM, ytop - bh + 11 * MM, bw - 12 * MM, size=9.4, font="Bold", color=GREEN)
    R.src(c, "99_Source_Files/Calibration_and_Data/Build_Roadmap_1.5_weeks.md; bench tests B1-B6 with pass limits in Calibration_and_Uncertainty.md.")


def build():
    d = Doc(OUT, "ENR206 Wind Tunnel R3.2 - Project Report", "project report")
    for f in (p1_cover, p2_air, p3_sensors, p3b_electronics, p4_fan, p5_airspeed, p6_sensors_see, p7_status, p8_changes, p9_plan):
        f(d)
    d.save()
    R.apply_vectors(OUT)
    R.overflow_report("report")
    return R.render_check(OUT, "report")


if __name__ == "__main__":
    for p in build():
        print(p.name)
