# Coverage: 1 Assembly Manual + 3 Test and Calibration Manual (R3.2, 11 Nov 2026)

Outputs (A4 landscape, docstyle.py family):

| PDF | Pages | Script |
|---|---|---|
| `99_Source_Files/build/new_docs/ENR206_R3.2_1_Assembly_Manual.pdf` | 38 | `manual/make_assembly_manual.py` (`--render` re-renders its pictures) |
| `99_Source_Files/build/new_docs/ENR206_R3.2_3_Test_and_Calibration_Manual.pdf` | 20 | `manual/make_test_manual.py` (`--render` re-renders its pictures + chart) |

Pictures: the assembly step pictures are re-rendered by `make_assembly_manual.py --render` with the unchanged `step_images.py`
functions, 1.45x bigger labels and "mm" added to every screw / Ø label (`build/test_img/asm/`; `a04` and `map_sections` have
their own copies in the script because two labels collided). Test pictures: `build/test_img/t_*.png`, `t3_model.png` (from
`measurement_chain.json`). The logger plot is `08_Simulations/3_Wokwi_firmware/drag_steps_plot.png` (replay of the Wokwi run).
`step_images.py`, `raster.py`, `scene.py`, `annot.py`, `docstyle.py`, `make_print_parts_id.py` were not edited. The copy in
`01_START_HERE` was not overwritten (the assembly script's default output is now `build/new_docs/`; `MANUAL_OUT` still works).

Short names below: **AM n** = Assembly Manual page n, **TM n** = Test and Calibration Manual page n. T1-T6 = B1-B6.

## 1. New page lists

**Assembly Manual (38):** 1 cover - 2 how to read + golden rules + page anatomy - 3 tools, glue, flange bolt - 4 what you are
building - 5 hardware bag + consumables - 6 where every laser part goes - 7-8 laser parts inventory - 9-22 A1-A14 - 23 Part A done -
24 B1 print - 25 B2 where prints go - 26 B3 inserts - 27-36 C1-C10 - 37 parts index - 38 structure done / next: Electronics, then Tests.

**Test and Calibration Manual (20):** 1 cover - 2 order of work (+ T1-T6 = B1-B6, key model numbers) - 3 the 1.5-week plan
(timeline) - 4 F1 flash firmware - 5 F2 live logger + serial commands - 6 F3 first start: firmware checks - 7 T6.1 BMP280 pair on
the bench - 8 R0 before every run - 9 LEAK tissue test - 10 T4 air acceptance - 11 T6 pair installed (steps 2-3) - 12 T1 HX711 noise -
13 T2 force calibration - 14 T3 PWM sweep - 15 T5 NTC 2-point - 16 IC instrument checks - 17 R1 test matrix - 18 R2 from the log
to Cd - 19 R3 uncertainty + what to report - 20 tests done.

Step IDs A1-A14, B1-B3, C1-C10 are unchanged, so references from other documents (Printed Parts ID guide "Manual C4" etc.) still hold.

## 2. Old assembly manual (01_START_HERE/ENR206_R3.2_Assembly_Manual_LEGO_style.pdf, 64 pages) -> new

| Old page | Content | New |
|---|---|---|
| 1 | cover, 5 part boxes A-E | AM 1 (boxes A, B, C + "then 2 Electronics, 3 Test") |
| 2 | how to read: legend, icons, tools, glue table, golden rules | legend + icons + golden rules AM 2; tools + glue table AM 3 ("multimeter" removed: electronics) |
| 3 | what you are building: map, section table, order, sizes, sides | AM 4 (electronics modules removed from the table, see section 3) |
| 4 | hardware bag, consumables, one flange bolt | hardware + consumables AM 5 (M3 x 12 now 40x, M3 nuts 46x: standoffs moved out); flange bolt AM 3 (with the guide_img flange picture) |
| 5 | where every laser part goes | AM 6 |
| 6-7 | laser parts inventory 1/2, 2/2 | AM 7-8 |
| 8-21 | A1-A14 | AM 9-22, every fact kept, text cut |
| 22 | Part A done (+ 12 V fan-only check wiring chain) | AM 23 (wiring chain -> pointer to Electronics Manual; check itself also TM 6 F3) |
| 23 | B1 print table, plates, settings | AM 24 |
| 24 | B2 where prints go | AM 25 |
| 25 | B3 heat-set inserts | AM 26 |
| 26-35 | C1-C10 | AM 27-36 (C2 / C7 / C9 electrical details moved out, pointers kept; see section 3) |
| 36 | D1 where the electronics sit | moved out (Electronics Manual) - section 3 |
| 37 | D2 power and switch-on rules | moved out; switch-on order + "ESP32 reset = full speed" also TM 6, TM 8 |
| 38-58 | D3-D23 embedded wiring-guide pages | moved out - section 3 |
| 59 | E1 firmware + live logger, serial commands, airspeed, warm-up, off/on/off | TM 4 (F1), TM 5 (F2), TM 2 (rules), TM 11 (pair) |
| 60 | E2 leak / bench-test table, order, if T4 fails, if T1 noisy, paper test | TM 2 (order), TM 9 (leak), TM 7 + 11 (T6), TM 10 (T4), TM 12 (T1), TM 13 (T2), TM 14 (T3), TM 15 (T5) |
| 61 | E3 force calibration in place (picture c11) | TM 13 (own render t_cal with bigger labels) |
| 62 | E4 test runs: runs A-D, brackets, reduction, Cd, expected values, uncertainty, store parts | TM 17 (R1), TM 18 (R2), TM 19 (R3), TM 20 |
| 63 | finished: before-every-run checklist, switch-on order, references | TM 8 (R0), TM 6 (F3), TM 20 |
| 64 | parts index | AM 37 (P14 / P15 step now "Test manual T2"; "bought / owned / hand-made" -> "bought / owned") |

Small additions to the assembly text from the Build Guide / Design_Checks audit: base joints at 220 / 540 mm from the M01 end (A2),
saddle centres 38 / 478.5 / 579.9 mm from the inlet face (A4), +Y wall gets the pod (A5), J1 bolt 3.5 mm vs 1.8 mm with the nut (A13),
cradles 0.5 mm per side, no liner (A14), U5 centred in the pod (C2), M4 screw >= 6 mm into the 12.7 mm tapped hole (C5), drag moves
the free end only micrometres (C6), U10 6.5 mm above the cable hole, 2.2 mm from the S3 end (C7), P08 top 6.0 mm under the floor (C8).

## 3. Electronics content moved OUT of the assembly manual (for the Electronics Manual cross-check)

From old D1 (p36):
- Placement map d01 (every module where it sits, +Y view).
- 12 V side first on the perfboard: jack J1 -> fuse F1 (1 A) -> diode D1 (1N5822) -> switch SW1 -> INA219 VIN+ / VIN- (W05, W07: the
  shunt carries the fan current) -> fan header J2; C1 100 µF.
- Perfboard on 4 standoffs (M3 x 12 + 3 nuts each, 8 mm); the base has no holes - CA / hot-glue each one to M03. (Hardware: 4x M3 x 12 +
  12x M3 nut; AM 5 now says "not in this bag".)
- Adapter centre-positive check with the meter before the first plug-in; LM2596 set to 5.00 V before anything is connected.
- Breadboard order: flat wires, ESP32, level converter U3, Q1 / R1-R3, then one module at a time.
- Sensor leads: HX711 + U10 (8 wires) out through the Ø6 mm M28 hole; U5 (4 wires) from the pod; MPU6050 from S5; fan lead to J2.
- ESP32 powered ONLY by the laptop USB, never 5 V or 12 V on VIN.
- I2C bus check, nothing powered: 3V3 rail -> SDA and -> SCL = 2.2-4.0 kΩ OK; < 2.2 kΩ: U5 pull-ups not lifted (pod must come off);
  > 4.0 kΩ: a wire is missing.
- i2cscan addresses (also kept in TM 6 F3); seal the M28 cable hole with Blu-Tack after the 8 leads (also kept in AM C7).

From old D2 (p37): power picture (guide_img/power.png: red 12 V, amber 5 V, green USB / 3.3 V, all grounds joined); F1 1 A with 2
spares; fan 0.30 A at full speed (INA219 fan_mA); optional SG90 servo on its own LM2596 #2 (U9) on the M04 splice plate; tidy wires
along the base edges, HX711 leads away from 12 V wires; module list with designators (ESP32 DevKit V1 U1, BSS138 U3, HX711 U4,
BMP280 x2 U5 / U10, MPU6050 GY-521 U6, INA219 U7, LM2596 U2 / U9, LCD 16x2 + PCF8574 DS1, 10 kΩ knob RV1, KCD1-101 SW1, 2N2222A Q1,
NTC 10 kΩ RT1). (Switch-on order, "reset = full speed", 12 V-only air test: also kept in TM 6 / TM 8.)

From old D3-D23 (p38-58): the 21 embedded vector pages of `06_Electronics/ENR206_Wiring_Guide.pdf` - WG p2 system block diagram,
p18 12 V perfboard layout (count holes 24 x 18; F1, D1, C1, J2; standoffs), p3 power entry (adapter centre-positive), p4 LM2596 +
INA219 (5.00 V first), p5 fan header J2 (key toward pin 1), p6 Q1 + tach pull-up (2N2222A E-B-C, check with the meter), p17 breadboard
layout (logic only, flat wires FJ1-FJ4 first, then ESP32, U3, parts), p7 ESP32 pins (laptop USB only), p8 U3 + I2C pull-ups (measure
row spacing; bus check 2.2-4.0 kΩ), p9 LCD (0x27 / 0x3F; own pull-ups stay, 4.7 kΩ DNP unfitted), p10 speed knob (0-3.3 V GPIO34;
interlock), p11 U5 + MPU6050, p12 U10 0x77 (lift pull-ups before C7; CSB -> VCC, SDO -> VCC), p13 HX711 + load cell (red E+, black E-,
green A+, white A-; HX711 on +Y M28; 4 leads out through Ø6 mm), p14 ambient NTC (R6 10 kΩ + NTC + C4 100 nF to GPIO35; heated probe
p15 HOLD, servo p16 optional), p19-23 wire tables W01-W95 (W95 link a26-a28), p27 bring-up checklist.

From old C2 (detail now only a pointer): U5 links CSB -> VCC and SDO -> GND (0x76; the links cross - raise or insulate one); lift U5's
SDA / SCL pull-ups (with the MPU6050 the bus would be ~1.95 kΩ; U5 unreachable once sealed); U10 links CSB -> VCC, SDO -> VCC (0x77),
lift its pull-ups. KEPT in AM C2: thread the 4 thin wires (1.66 mm OD max) through the Ø4 mm pod hole before soldering, foam tape,
chip facing the tap, gluing / sealing; gate "both BMP280s prepared + T6 step 1 passed".

From old C7: load-cell wire colours to the HX711 (red E+, black E-, green A+, white A-) - AM C7 now says "connect the cell to the HX711
now (Electronics Manual): no access later". KEPT: HX711 + U10 foam-taped inside +Y M28, 8 leads out, Blu-Tack seal.

From old C9: GY-521 wiring (4 jumper wires) - pointer only. KEPT: P09 + GY-521 mounting.

From old p3 (overview table): "BMP280 #1" (inlet row), "HX711, BMP280 #2" (balance box row), "LCD, knob, switch" (control panel row).
From old p2: multimeter in the tool list; "soldering iron ... electronics" (iron kept for the inserts).
From old p22 (Part A done): the 12 V-only wiring chain for the early fan check (pointer kept; the check is also TM 6).
From old p63: reference to `06_Electronics/ENR206_Wiring_Guide.pdf`.

## 4. Markdown sources -> pages

**09_Build_Test_Calibrate/Calibration_and_Uncertainty.md**

| Section | New |
|---|---|
| intro (pair U5 / U10, dp = DP_K q, DP_K 1.05, R3.2 build) | TM 11 (T6), TM 10 (T4), TM 2 |
| no measured data; key numbers (219 000 counts/N, 25 counts, 307 / 755 counts, dp 1.3-24.5 Pa, u(v) 4.5 %, ±19 %) | TM 2 "key model numbers" |
| 0 order of work + 15 min warm-up | TM 2 (flow chart + rules) |
| B1 table (6 rows, model / PASS / action) + setup + steps | TM 12 (T1) table + actions |
| B2 setup, steps 1-4, table (k, residual, friction, 0.1 g step, repeatability) | TM 13 (T2) |
| B3 steps, table (rpm, step change, mA, mW, V, acc_rms, duty 0 + spin-down), MPU note | TM 14 (T3) table + chart + notes |
| B4 setup, PASS 5.25 m/s, marginal band, if it fails, borrowed anemometer | TM 10 (T4) |
| B6 steps 1-3, DP_K fit from a reference | TM 7 (T6.1), TM 11 (T6) |
| B5 steps 1-3, table (uncalibrated error, 3rd point, self-heating), "not a speed sensor" | TM 15 (T5) |
| instrument checks (INA219, BMP280 U5 vs METAR, tach PPR, overload stops) | TM 16 (IC) |
| 2 setting the overload stops (+ re-set through S2 / S3, ~3 N finger check) | AM 32 (C6), TM 8 (R0 re-set), TM 16 (finger check) |
| 3 test matrix (runs A-D, brackets, < 30 % note, ±10 % needs 3.4 m/s, sphere 60 s segments) | TM 17 (R1) |
| 4 data reduction 1-5 | TM 18 (R2) |
| 5 uncertainty table + R3.2 result + same-duty ratio + torsion note | TM 19 (R3) |
| go / no-go | TM 12 (T1 "if it fails"), TM 3 footer |

**Build_Roadmap_1.5_weeks.md** -> TM 3 (one timeline: 8 day columns x mechanical / electronics-software / gate, plus the pages to use);
parts-ordered date, "each gate must pass", go / no-go footnote -> TM 3.

**airspeed_pair.md** -> TM 11 (DP_K 1.05, 1.023 / 1.044 / 1.130, high case +3.8 %, low -1.3 %; dp / v table 10-100 %), TM 7 (assumed
noise 0.3 Pa / 0.42 Pa), TM 2 + TM 19 (u(v) ~4.5 %, Cd ±19 %), TM 10 (bench checks). The full 10-row u(v) breakdown is not repeated
(reference only).

**measurement_chain.md (procedure parts)** -> force-chain target and per-step expected values -> TM 19 table + TM 17 note;
"flags and what they mean": sphere 60 s segments (TM 17), MPU6050 floor (TM 14), NTC not a speed sensor (TM 15), U5 in the pod
reads ~7 Pa under room - density only (TM 18); "if the force had missed" -> TM 12 / TM 3 (allowed changes). The HX711 80 SPS option
(hardware change) and the Assumptions table are not procedures - not carried (see section 6).

**Design_Checks.md (build-time checks)** -> clearances: straw bundle 1 mm per side (AM A12 "snug"), sting 3 mm radial (AM C8, TM 12),
lid 0.5 mm each end (AM C1, TM 8), cradles 0.5 mm (AM A14), -Y wall at Y -85 mm (AM C7), P08 top 6.0 mm under the floor (AM C8), stops
0.1 mm (AM C6); airspeed-pair geometry: tap X 57 mm / Z 120 mm, pod X 32-66 mm, cavity X 35-63 mm, 7 mm to J1, bolt 3.5 / 1.8 mm,
U10 position (AM C2, C7; TM 11); fastener stack-ups: thread out 2.3 / 2.6 mm (AM 3), upper J2 / J3 heads to the lid (AM A13, C1),
M4 x 35 or M4 x 40 + 2 washers (AM 5), cell screw >= 6 mm into 12.7 mm (AM C5), splices M3 x 10 (AM A2); "measure it: B4" (TM 10).
Base stiffness numbers and flow numbers are design results, not build instructions (not carried).

**09_Build_Test_Calibrate/README.md** -> TM 2 (T1-T6 = B1-B6, what each file is), TM 20 (where the full method is). The note that these
files are copies of `Calibration_and_Data/` is not a procedure (not carried).

**07_Firmware_and_Logger/README.md**

| Item | New |
|---|---|
| 1 Boards Manager esp32 3.3.12, ESP32 Dev Module, data cable, CP210x / CH340 driver, hold BOOT | TM 4 (F1) (text + picture) |
| 2 libraries + versions, HX711 needs none, open the .ino and upload | TM 4 |
| R3.2 firmware: U10 0x77, dp zero learnt 8 s after the fan stops or `pzero`, CSV p_test_Pa / dp_Pa / v_dp_mps, flags 0x2000 / 0x4000 | TM 5, TM 6, TM 7 |
| R3.1 notes: NTC_BETA 3950, fan stop below 6 %, force N with 6 decimals | TM 15, TM 6, TM 13 |
| compile log build 1 (354,743 B / 27 %, 25,248 B / 7 %), build 2 servo not compiled (ESP32Servo 3.1.3) | TM 4 "good to know" |
| esptool command | TM 4 |
| 3 logger: pip line (with numpy), --port --plot --speed-cal, panels, 2.5 s rolling mean, --replay --plot-out, reduce_bracketed, speed_cal_example is an example, test_logger 58 tests OK | TM 5, TM 18 |
| 4 Wokwi simulation (R3.1 ran; R3.2 mocks not run yet) | TM 20 |

**Plots** (`09_Build_Test_Calibrate/plots/measurement_chain_*.png`): not placed - at page size their text is unreadable; their
content is in the TM 19 table and the TM 14 chart (made from `measurement_chain.json`).

## 5. Build Guide audit (01_START_HERE/ENR206_R3.2_Build_Guide.pdf, 53 pages)

In scope (structure, print fitting, tests, firmware, calibration) -> where it is now:

| BG page | Item | New |
|---|---|---|
| 1 | progress table; "CAD pictures are R3.1 (guard, old holder)" note | not carried: the new pictures are rendered from the R3.2 spec |
| 2 | tunnel at a glance: air path, sections, laser / printed parts, joined-with | AM 4 + steps A2-A14 |
| 18 | glue rules (wood glue, CA / acrylic cement, hot glue where stated) | AM 3 |
| 18 | fastener table F01-F08, C08 tape | AM 5 (F09 standoffs -> electronics, pointer on AM 5) |
| 18 | every flange joint: net at inlet + J1, washer / nut, ~2.3 mm out, no gasket, tape seam, corner to corner, finger-tight + quarter | AM 3, AM 21 (A13) - "trim the edges" conflicts, see 7 |
| 19 | 4.1 base: order, joints 200 / 520 mm from the inlet end, splice, 4x M3 x 10, flat + straight (string / ruler), feet on + marks copied to the underside | AM 10 (A2), AM 11 (A3) - "splice underneath" conflicts, see 7 |
| 20 | 4.2 saddles: tabs / slots, square, glue, S1 38 / S4 478.5 / S5 579.9 mm, M20 later | AM 12 (A4) |
| 21 | 4.3 settling chamber: M07 covers M08 edges, M08 arrow away from the inlet, tap 54 / 16 mm, +Y gets the pod, second M05, 140 x 140 mm, corner stops 38 mm, -Y tap taped | AM 13 (A5), AM 14 (A6), AM 28 (C2) |
| 22 | 4.4 straws (5 x 38 mm, jig, 529, 23 x 23, one tape wrap, 138 mm, onto the stops), screen 1 / 2 | AM 20 (A12), AM 21 (A13) |
| 23 | 4.5 contraction | AM 15 (A7) |
| 24 | 4.6 test section: thin CA, clamp lightly, glue off inside faces, Ø8 mm hole 70 mm from each end, all clear, peel film after gluing, lid not glued, P07 blocks outside flush, inserts, 4x M3 x 8 mm, lifts straight off | AM 16 (A8), AM 26 (B3), AM 27 (C1); "black card behind one wall for photos" -> TM 20 |
| 25 | 4.7 diffuser | AM 17 (A9) |
| 26 | 4.8 balance: P03 4x / P13 2x M3 x 12, cell on its side along Y, ends flush, slots, shim / sand, arrow +X, inserts, stops 0.1 mm + varnish, HX711 + U10 inside +Y M28, S2 / S3, M28 x2, M30 x2, M29 loose, UNIVERSAL note | AM 30-34 (C4-C8); "lift U10 pull-ups (5.22)" -> electronics |
| 27 | 4.9 join: inlet 8, J1 8 + net 2, J2 / J3 4, J4 8; upper J2 / J3 heads to the lid; J1 +Y middle head upstream (3.5 / 1.8 mm); even tightening; duct into saddles + hot-glue dots; tape seams; tissue test later; sting 48 mm, CA bottom 5 mm, 3 mm gap | AM 21 (A13), AM 22 (A14), AM 34 (C8), TM 9 |
| 28 | 4.10 fan on M25: M4 from the upstream face, rubber washer + nyloc, arrow away, M25 to M18 with 8x M3 x 12, heads in Ø9 mm reliefs, tape, no guard | AM 18 (A10), AM 21 (A13) |
| 29 | 4.11 pod position 32-66 mm, airtight bead, U5 on foam tape centred, seal wire hole; lid 4x M3 x 8 mm + tape seams and end gaps before every run; P06 collars, P12; M29 on M30 / M28 + tape; Blu-Tack the M28 hole; box + pod airtight | AM 28 (C2), AM 27 (C1), AM 29 (C3), AM 33-34 (C7-C8), TM 8 |
| 30 | 5 intro: switch-on order every time; reset with SW1 on = full speed | TM 6 (F3), TM 8 (R0) |
| 51 | bring-up section C (firmware checks): i2cscan, dp zero after 10 s with no 0x2000 / 0x4000, knob 0 / 3.3 V + interlock, fan speed + INA219 <= 0.33 A, tach 60 f / PPR, NTC ~1.65 V at 25 °C, HX711 press, SW1 off status, knob 5-10 % slow, unplug USB = full speed | TM 6 (F3) table + warning |
| 51 | calibration note: NTC uncalibrated ±4.9 °C, 2-point calibration | TM 15 (T5) |
| 52 | i2cscan addresses after wiring | TM 6 |
| 53 | 6.1 flash, 6.2 live graph, 6.3 bench tests B6 / B4 / B1 / B2 / B3 / B5 / leak, 6.4 test matrix | TM 4, TM 5, TM 7-16, TM 17 |

Listed for the other agents (not in my PDFs):

| BG page | Item | Owner |
|---|---|---|
| 3 | 2. laser cutting: what to take to the lab (zip, MDF files, acrylic file, extras), sheets, tools, laser settings (1:1 mm, CUT / ENGRAVE layers, IDs not in files, cut order, keep film) | laser-sheet identification |
| 4 | 2.1 kerf / fit coupon: thickness, 3.2 mm slot, 3.4 / 4.3 mm holes, kerf offset in the software | laser (A1 keeps "cut the kerf coupon first") |
| 5-12 | 2.2-2.9 MDF sheets 1-8: file, parts per sheet, tick boxes | laser-sheet identification |
| 13 | 2.10 clear acrylic sheet 1 (M13, M14 x2, M15; ~340 x 240 mm used) | laser-sheet identification |
| 14-16 | 2.11 every laser part: size, qty, material (catalogue) | laser-sheet identification (AM 7-8 inventory has the same data) |
| 16 | 2.12 after cutting: count 41 + 4, ID in pencil, 8 bags, M08 arrow / hole, M28 cable hole, M23 not cut | laser; the structural facts are also in AM 9 (A1), 13 (A5), 19 (A11), 36 (C10) |
| 17 | 3. 3D printing table (material, layers, status per part) | print settings (material conflicts with B1, see 7) |
| 18 | F09 perfboard standoffs (M3 x 12 + 3 nuts each) | electronics |
| 26 | 4.8 step 4: lift U10's I2C pull-ups first (section 5.22) | electronics |
| 30 | 5 intro: 12 V side first, then breadboard, modules one at a time with i2cscan; LM2596 5.00 V before load; adapter centre-positive; ESP32 USB only, never VIN; I2C bus check 2.2-4.0 kΩ | electronics |
| 31-50 | 5.1-5.20 wiring-guide pages 2-14, 17-23 (block diagram, power entry, LM2596 + INA219, J2, Q1, ESP32 pins, U3 + pull-ups, LCD, knob, U5 + MPU6050, U10, HX711 + cell, NTC, breadboard, perfboard, wire tables W01-W95) | electronics |
| 51 | 5.21 bring-up sections A (power off, continuity, Q1 / D1 diode tests, U3 row spacing, perfboard holes, I2C pull-ups) and B (first power: 12 V, LM2596 5.00 V, tach <= 3.3 V, 5 V / 3.3 V rails, ESP32 pins <= 3.3 V, U3 LV / HV, servo U9) | electronics |
| 51 | section C items that need a scope or are wiring checks: HX711 clock 6 µs high / low (>= 5 µs, < 50 µs); U3 LV pins no back-feed with SW1 off; servo sweep on GPIO18; "R4 / R5, R10 / R11 stay off" | electronics |
| 52 | 5.22 U10 on the breadboard: W95, W34, W35, W89-W94; lifting U10 (and maybe U5) pull-ups; bus check; why (3.22 mA vs 3 mA limit); seal the M28 hole after the 8 leads | electronics (the seal is also AM C7) |

## 6. Dropped (with reason)

- Old manual "Reference" line to `01_START_HERE` build guide - the build guide is retired.
- Build Guide p1 progress table / "R3.1 CAD pictures" warning - obsolete with the rendered pictures.
- Calibration doc "(drawing sheet 8 step 6)" pointer for B4 timing - replaced by "as soon as the air path, the box and the fan are assembled".
- Calibration doc handheld-anemometer comparison numbers (best ~12 %, ±25 % from ~2 m/s; sphere ±25 % from ~2.7 m/s) - comparison case only; R3.2 has no anemometer.
- measurement_chain.md assumptions table, base-stiffness and flow numbers in Design_Checks.md, HX711 80 SPS option - design basis, not an instruction (80 SPS is a hardware change, not on the allowed list).
- airspeed_pair.md per-step u(v) breakdown (4 columns) - the total is used; the table stays in the source file.
- `09_Build_Test_Calibrate/plots/*.png` - unreadable at page size; same content as TM 19 / TM 14.

## 7. Conflicts between sources (what I used)

1. **Splice plates M04:** Build Guide 4.1 says "underneath"; the old manual and the spec (M04 origin Z = 3 mm, on top of the 3 mm base) say ON TOP. Used ON TOP (A2).
2. **Screen edges:** Build Guide p18 "trim the edges after tightening"; old manual A13 "each 150 x 150 mm net lies inside the bolt holes - nothing to trim". Kept the manual.
3. **Cell screws:** Build Guide F07 "cell's thread, likely M4; M3 / M4 / M5 all pass the Ø5.5 slots"; manual "M4 x 12 + standard Ø9 washer; a bigger washer or an M5 head can touch P13"; spec thread M4. Kept the manual.
4. **Print material:** Build Guide section 3 table says PETG for P03, P06-P14 (P10 PETG, 4 walls, 100 % infill) and PLA only for P04 (0.12 mm layers), P05, P15; manual B1 + the print plates are PLA only (the team has only PLA). Kept PLA - the print-settings owner should confirm.
5. **Number of print plates:** Build_Roadmap Day 2 "print the 3 plates"; `Print_Plates_Kobra_Neo_2` and B1 have 2 plates. Used 2 (TM 3).
6. **Cd uncertainty:** old manual E4 "about ±20 % (k = 2)"; Calibration doc / measurement_chain "±19 % (18.8-19.1 %)". Used ±19 %.
7. **P07 inserts order:** Build Guide 4.6 presses them after gluing the blocks to the walls; manual B3 presses them first, on the bench. Kept B3.
8. **Hot-gluing the duct to the saddles:** Build Guide 4.9 does it while joining the sections (before the balance); manual A14 says not yet (the duct comes off for C4-C7), tacked in C8. Kept the manual order.
9. **Bags:** Build Guide 2.12 sorts into 8 bags, manual A1 into 6 (same pieces). Kept 6.
10. **pip line:** old manual E1 / Build Guide 6.2 `pip install pyserial matplotlib`; 07 README adds numpy. Used the README.
11. **B3 PASS:** Build Guide 6.3 "smooth rise, no stalls"; Calibration doc has numeric limits. Used the numeric limits (TM 14).
12. **Thread past the nut:** old manual "about 2 mm"; Design_Checks 2.3 mm (inlet / J1) and 2.6 mm (J2-J4). AM 3 now says "about 2 mm (2.3-2.6 mm)".
13. **Saddle positions** "from the inlet end" (Build Guide) = from the inlet face X = 0 in the spec (the M01 end is at X -20 mm). AM A4 states both.
14. **Sequence T6.1 vs C2:** U5's wires must be threaded through the pod before soldering, and T6 step 1 needs U5 soldered - TM 7 now says: thread, solder, test, then glue (pod not glued yet).
15. **Outside my files:** `make_print_parts_id.py` / the Printed Parts ID guide sends P14 / P15 to "Manual E3"; in the new set that is Test and Calibration Manual T2 (page 13). Its other references (C1-C10) are unchanged.
