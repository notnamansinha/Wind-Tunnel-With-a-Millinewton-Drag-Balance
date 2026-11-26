> **Working notes from the bench, kept as they were written.** Some numbers here are early estimates. The final values are
> in the main README (Steps 26 to 29): (6.1 ± 0.4) m/s at full fan (3037 rpm), 0.00201 (m/s)/rpm, cube drag 3.96 mN,
> calibration −293 800 counts per newton. Paths refer to our original project folder. In this repository:
> `NEW_BringUp_Tests/logs/` is `08_test_data_and_calibration/raw_bench_logs_15-17Nov2026/`; `src/main.cpp` and its
> `platformio.ini` are in `06_firmware/bring_up_test_firmware/`; `bringup.py`, `analyze.py` and the other bench scripts are in
> `07_logger_and_analysis/bench_tools/`; `Logger/` is `07_logger_and_analysis/logger/`; `_firmware_backups/` is
> `06_firmware/history/`; the `NEW_` prefix was dropped from the file names.

# ENR206 wind tunnel: test and calibration plan (as built, 16 Nov 2026)

**Based on:** the bring-up and calibration logs of 15–16 Nov (`NEW_test_and_calibration_results_15Nov.md`), the design method (`99_Source_Files/Calibration_and_Data/Calibration_and_Uncertainty.md`, tests B1–B6) and the as-built state.

**As built:**
- Glued structure, test section 70 × 70 × 140 mm, lid removable.
- Fan runs at full speed only: no PWM, no knob. **It is stopped by unplugging its +12 V wire.**
- No INA219.
- 2 × BMP180: #1 in the settling chamber, #2 in a pod on the balance box.
- One NTC, MPU6050, HX711 + 1 kg cell.
- Final firmware with `cal -293800`.

**Priority:**
- **P0:** must pass before any data goes in the report.
- **P1:** makes the results solid.
- **P2:** nice to have, or needs borrowed equipment.

**Status:**
- ✅ done (value shown)
- 🟡 partly done
- ⬜ to do

## Standard run procedure (every test that uses the fan)
1. Fan unplugged, at least 10 s. The firmware learns the pressure zero.
2. Type `tare`.
3. Plug the fan in **firmly in one go** and wait 10 s (spin-up takes about 8 s).
4. Log 30–60 s.
5. Unplug, wait 10 s, log 30 s. The force must return to 0 ±0.5 mN.
6. Use the **bracket**: on − mean(off before, off after). It cancels the zero drift (about 0.1 mN/min).

---

## A. Electrical and data chain

| ID | P | Test | How | Pass | Status / result |
|---|---|---|---|---|---|
| A1 | P0 | Every module answers | `bringup` `all`, or the final firmware boot report | All ok; INA219 is missing by design | ✅ 8/8 |
| A2 | P0 | Rail voltages | Meter: 5 V row, 3V3 rail, supply | 5 V row 4.9–5.1 V; 3V3 3.25–3.35 V (enter it as `NTC_SUPPLY_MV`) | ⬜ |
| A3 | P0 | **USB survives fan plug-in** | Fit **C1 100 µF/25 V** across the fan's 12 V. Plug and unplug the fan 10 times while logging. | No freeze, no lost COM port, no reset | ⬜ It failed twice without C1 |
| A4 | P0 | **HX711 contact robustness** | Test firmware `wiggle 60` (blue LED). Wiggle the fan lead, cables and breadboard. | 0 invalid reads | 🟡 D33 dropped 5 times. Fallback: DT → D4 (C28) |
| A5 | P0 | **Firmware boot auto-tare** | Reset the ESP32 with the fan **running**, then check the force | No tare until RPM has been *measured* at 0 for 2 s or more | ⬜ Fails now (tares with the fan on). Needs a firmware fix. |
| A6 | P1 | Supply-off safe stop | Supply OUTPUT off while logging, then on | SAFE STOP printed; no wrong force after recovery; tare kept | ⬜ |
| A7 | P1 | Logger end to end | `Logger/wind_tunnel_logger.py --plot` and `reduce_bracketed.py` on a bracket | CSV saved, plot live, the bracket gives the same drag as by hand | ⬜ |
| A8 | P2 | 30 min stability | Fan-off log, 30 min | No freeze, status 0x0000, zero drift < 2 mN | ⬜ |

## B. Air path and flow

| ID | P | Test | How | Pass | Status / result |
|---|---|---|---|---|---|
| B1 | P0 | **Seal and leak check** | Fan on. A tissue strip at every joint, the lid edges, the pods and the cable hole. Then press a finger on seams and the lid while watching dp. | No tissue movement. dp changes ≤ 0.5 Pa when pressed. BMP #2 drops about 24 Pa with the fan on. | 🟡 Box sealed by the user on 16 Nov; needs checking |
| B2 | P0 | **Air acceptance** | Bracket. Read `v_dp` from the firmware and from the raw p1 − p2. | v ≥ 5.25 m/s; firmware v_dp within 3 % of the raw value | ✅ 6.8 m/s (sealed, 16 Nov). Recheck the firmware v_dp after sealing. |
| B3 | P0 | Fan direction and flow direction | Tissue at the inlet: it must be pulled IN. Incense smoke at the inlet: it must go straight through. | Inflow at the inlet, straight streak lines | ⬜ |
| B4 | P1 | **Flow visualisation (tufts)** | Tape 10 mm wool or thread tufts on the floor and side walls of the test section (lid on, view through the clear walls). Run the fan. | Tufts point straight downstream and steady; no reverse flow in the corners; no flapping at the inlet | ⬜ |
| B5 | P1 | Flow steadiness | Fan-on log of 5 min: SD of 1 s dp means, and the force noise | dp 1 s SD ≤ 2 Pa; RPM SD ≤ 1 % | ✅ RPM 3037 ±16; dp ±2 Pa |
| B6 | P1 | Spin-up and spin-down time | From the RPM column when the fan is plugged and unplugged | Note the times (they set how long to wait) | 🟡 Spin-up about 8 s; spin-down to measure |
| B7 | P2 | Velocity profile and DP_K | Borrowed anemometer or Pitot + manometer through the Ø12 mm lid port, at 5 heights, model removed | Uniform within ±3 % across the core. Fit DP_K = dp / (½ρv²); the model value is 1.05. | ⬜ Needs an instrument |
| B8 | P2 | Blockage correction | Calculation: cube 144 mm² / 4900 mm² = 2.9 % | Apply about +6 % to q in the Cd (or report it) | ⬜ |

## C. Pressure pair (BMP180) and air density

| ID | P | Test | How | Pass | Status / result |
|---|---|---|---|---|---|
| C1 | P0 | Zero learning | Fan off ≥ 10 s: status bit 0x4000 clears | dp 0 ±1 Pa | ✅ |
| C2 | P1 | Zero drift | Fan-off log, 30 min | Drift ≤ 5 Pa per 10 min (BMP180) | 🟡 About ±5 Pa within minutes. Always bracket. |
| C3 | P1 | Noise | Fan off, 2 min | 1 reading ≈ 3 Pa; 1 s mean ≤ 2 Pa | ✅ 2.6–2.7 Pa |
| C4 | P1 | **Absolute pressure (density)** | Compare BMP #1 with the local weather station's **station** pressure (QFE), or a phone barometer | Within 1.5 hPa | ⬜ BMP #1 1007–1011 hPa; #2 reads 12.8 hPa higher (offset, zeroed) |
| C5 | P1 | Temperature for density | BMP #1 against a reference thermometer | Within 1 °C | ⬜ |

## D. Force balance (load cell)

| ID | P | Test | How | Pass | Status / result |
|---|---|---|---|---|---|
| D1 | P0 | **Cube mass** | Weigh the cube on a **0.01 g** scale. Then `cal` = −293800 ÷ mass_g. | Mass known to ±0.01 g | ⬜ Slicer said 1 g; the as-printed estimate is 1.25 g, so **±25 % on every force** until this is done |
| D2 | P0 | **Multi-point calibration** | Lid off. Thread from the rod top, level downstream over the P15 pulley or a pencil. Paper weights (80 gsm A4: A8 0.31, A8 0.31, A7 0.63, A6 1.25, A5 2.5 g), up 0 → 5 g then down; 15 s per step. | Linear: residuals ≤ 0.02 g. Up/down difference (friction) ≤ 0.06 g + 12 %. Slope repeatable within 1 %. | ⬜ One point only so far (−293800) |
| D3 | P0 | Noise and zero, fan off | 2 min log after a tare | Single reading ≤ 0.4 mN; 20 s means ±0.2 mN | ✅ 0.29 mN; ±0.1 mN |
| D4 | P0 | Zero return after the fan runs | Bracket: off → on → off | The off levels agree within 0.5 mN | ✅ About 0.4 mN in 4 min |
| D5 | P0 | **Drag repeatability** | 5 brackets in a row, cube unchanged | Spread ≤ ±5 % | 🟡 3 brackets: 4.49 / 4.13 / 4.83 mN (±8 %) |
| D6 | P0 | **Rod-only (sting) drag** | Cube off, rod only; 3 brackets | Gives F_rod; cube drag = F_total − F_rod | ⬜ Needed for the cube-only Cd (the rod is probably 1–2 mN of the 4.5 mN) |
| D7 | P1 | Cross-axis (vertical load) | Fan off. Lay a folded 1.25 g paper ON TOP of the cube, then remove it | Change ≤ 3 % of the same weight hung sideways | ⬜ |
| D8 | P1 | Load-height sensitivity | Calibration thread tied at the cube's top, centre and bottom | Slope changes ≤ 3 % (tells how much the drag centre matters) | ⬜ |
| D9 | P1 | Model refit repeatability | Take the cube off and refit it 3 times, with a bracket each time | Drag spread ≤ ±5 % | ⬜ |
| D10 | P1 | Overload stops | Paper strip (0.1 mm) at both stops; push the model gently by finger +X and −X | The strip slides; the reading stops rising before about 3 N; back to zero within 10 counts | ⬜ |
| D11 | P2 | Temperature effect on zero | Zero against the BMP temperature over a 30 min log | Drift explained or ≤ 1 mN/°C | ⬜ |

## E. Fan and speed range (no PWM: use the supply voltage)

| ID | P | Test | How | Pass | Status / result |
|---|---|---|---|---|---|
| E1 | P0 | Full-speed RPM | 5 min log | Steady within ±1 %; 2700–3300 RPM | ✅ 3037 ±16 RPM at 11.8 V |
| E2 | P1 | **Speed sweep by voltage** | Lab supply at 12, 11, 10, 9, 8, 7 V (one bracket each). The LM2596 needs ≥ 7 V to keep 5 V. **Check the LCD and HX711 stay alive.** | RPM and v_dp fall smoothly. v/RPM is constant within 5 %. Gives a **speed calibration v(RPM)** and up to 6 test speeds. | ⬜ |
| E3 | P2 | Tach pulses per turn | Phone slow-motion video of a marked blade | Within 3 % of the tach RPM | 🟡 2 PPR is consistent with the 3000 RPM rating |

## F. Temperature (NTC) and vibration (MPU)

| ID | P | Test | How | Pass | Status / result |
|---|---|---|---|---|---|
| F1 | P0 | **NTC placement** | Move the bead into the inlet air, away from the LM2596 and breadboard | Fan on: NTC within 0.5 °C of BMP #1 | ⬜ It reads 2–3 °C high on the breadboard |
| F2 | P1 | NTC 2-point calibration | Bead in a sealed plastic bag in ice water (0 °C) and in warm water (about 40 °C) next to a reference thermometer. Fit R25 and B, then check at room temperature. | ≤ 0.3 °C at the third point | ⬜ |
| F3 | P1 | Vibration levels | Fan off and on | Floor ≤ 12 mg; fan on ≤ 100 mg | ✅ 4.4 / 11.5 mg |

## G. Validation (is the tunnel "right"?)

| ID | P | Test | How | Pass | Status / result |
|---|---|---|---|---|---|
| G1 | P0 | **Cube Cd** | (Total − rod-only drag) / (q × 144 mm²), blockage-corrected | 1.0–1.15 (sharp-edged cube about 1.05) | 🟡 1.14 *including the rod*. Needs D1, D6. |
| G2 | P1 | **Sphere Cd (P05, Ø13.54 mm, same 144 mm² area)** | Swap the cube for the sphere; brackets, minus the rod | About 0.39–0.47 at Re ≈ 6,000. Its ratio to the cube is independent of the force scale. | ⬜ |
| G3 | P1 | Cd against Re | E2 speeds × cube and sphere | Cube Cd roughly flat with Re; sphere follows the textbook curve | ⬜ |
| G4 | P1 | Day-to-day repeatability | Repeat G1 on another day | Within ±5 % | ⬜ |
| G5 | P1 | Uncertainty budget | Combine the force scale, noise, q, area and blockage | Stated ±% on every Cd | ⬜ |

---

## Suggested order (about 3 short sessions)

1. **Fixes first:** C1 capacitor (A3), NTC moved (F1), cube weighed (D1), box sealed (done), firmware auto-tare fix (A5).
2. **Session 1 (fan, lid on):**
   - B1 seal check
   - B2 airspeed
   - B3 flow direction
   - D5 five drag brackets with the cube
   - D6 three brackets with the rod only
3. **Session 2 (lid off):**
   - D2 multi-point calibration
   - D7 cross-axis
   - D8 load height
   - D10 stops
4. **Session 3:**
   - E2 voltage speed sweep with the cube, then the sphere (G2, G3)
   - B4 tufts
   - G1 final Cd with the uncertainty budget (G5)

The rest (A2, A6, A7, C4, C5, F2, A8, C2, D11) can run alongside, or while waiting for the load cell to settle.
