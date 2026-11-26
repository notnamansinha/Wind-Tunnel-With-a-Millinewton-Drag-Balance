> **Working notes from the bench, kept as they were written.** Some numbers here are early estimates. The final values are
> in the main README (Steps 26 to 29): (6.1 ± 0.4) m/s at full fan (3037 rpm), 0.00201 (m/s)/rpm, cube drag 3.96 mN,
> calibration −293 800 counts per newton. Paths refer to our original project folder. In this repository:
> `NEW_BringUp_Tests/logs/` is `08_test_data_and_calibration/raw_bench_logs_15-17Nov2026/`; `src/main.cpp` and its
> `platformio.ini` are in `06_firmware/bring_up_test_firmware/`; `bringup.py`, `analyze.py` and the other bench scripts are in
> `07_logger_and_analysis/bench_tools/`; `Logger/` is `07_logger_and_analysis/logger/`; `_firmware_backups/` is
> `06_firmware/history/`; the `NEW_` prefix was dropped from the file names.

# ENR206 wind tunnel: test and calibration results (15 Nov 2026, as built)

**Hardware tested:** ESP32 on two breadboards, lab supply at 11.8 V, LM2596 giving 5 V. This build has no knob (D34 is tied to GND), no INA219, no PWM wire (the fan runs at full speed) and no servo.

**Tools:**
- Bring-up firmware: `src/main.cpp`. It is not the final firmware.
- Serial helper: `bringup.py`.
- Analysis script: `analyze.py`.
- Every raw log is in `logs/`.
- Final-firmware logging: `final_fw_session.py` and `fw_analyze.py`.
- Mass budget: `NEW_mass_budget.md` / `.csv`.

## 0a. Day 3 (17 Nov 2026): sealed tunnel, fresh runs. These supersede the 16 Nov flow numbers.

**What changed since 16 Nov:**
- All 3 lid ports are sealed: Ø12 anemometer port and 2 × Ø6 probe ports. One Ø6 port had been open on 16 Nov.
- The balance box is sealed.
- The NTC bead now sits in its lid port. It reads the BMP temperature within **0.06 °C** (it was 2–3 °C high on the breadboard).

**New fault, found and fixed:**
- After sealing, **the rod touched the edge of the Ø8 floor hole**. The drag came out **−11.4 mN (upstream)**, with 4–5 times the noise.
- The user filed the hole for clearance all round. The drag returned to **+3.98 mN** with normal noise. **Check this gap before every run.**

| Run (logs `*_final_D3R1…`, `D3R2…`, `D3_unattended…`) | Result |
|---|---|
| R1: cube + rod, 5 brackets | **3.90 ±0.28 mN** (4.17 / 4.13 / 3.94 / 3.72 / 3.52) |
| R2: rod only (cube off), 1 bracket (the USB dropped at the 2nd fan plug-in) | **0.98 mN** |
| **Cube alone** = R1 − R2 | **2.92 mN (0.30 g)** |
| **Airspeed from the cube** (Cd 1.05 face-on, A 144 mm², ρ 1.173) | q = **19.3 Pa → v = 5.74 m/s**, Re ≈ 4,400 (cube side) |
| Pressure pair during R1 | dp **8.3 ±3.6 Pa**. That is only **0.43 × q**, so the firmware v_dp (DP_K 1.05) reads about 36 % low. As-built empirical **DP_K ≈ 0.43**, scattered by about ±40 % per bracket. Use the cube-based speed until the pod is fixed. |
| 15 min fan on, unattended (rod only) | RPM **3037 ±1**; load-cell drift **0.013 mN/min**; BMP pair ±4 Pa; T 27.0 ±0.1 °C; vibration 6–9 mg |
| USB | **Dropped again at a fan plug-in (3rd time).** C1 (100 µF) is still needed. |

**R3: sphere P05** (Ø13.54 mm, same 144 mm² frontal area), log `*_D3R3_sphere_v2`:
- **1 valid bracket: sphere + rod = 2.40 mN.** The 2nd fan-on lasted only 22 s, during spin-up, so it is not used.
- **Sphere alone** (− rod 0.98) = **1.42 mN**, so **Cd = 0.51** at Re ≈ 4,900.
  - The textbook value is about 0.40; with this tunnel's blockage (2.9 %) and the screen turbulence, about 0.42–0.45.
- **Sphere / cube drag ratio** = 1.42 / 2.92 = **0.49** (textbook 0.38–0.45). This check does not depend on the load-cell scale.
- **Most likely cause: the rod-only number.** It comes from 1 bracket, and the cube or sphere also shields the top 5 mm of the rod. If the rod's true share is about **1.4 mN** instead of 0.98 mN, both bodies match the textbook: the cube at Cd 1.05 and the sphere at about 0.40, with v ≈ 5.3 m/s.
- **Next:** 3 more rod-only brackets to fix the rod value. Then the airspeed (5.3–5.7 m/s) and both Cd values settle.

**R4: long rod-only run** (1 min off, 9 min on, then off; log `*_D3R4_rod_only_long`):
- The zero jumped about 200 counts (0.7 mN) 3 minutes into the fan-on part (a disturbance), so the full bracket is not used.

**Final analysis method: the step at each fan switch.** Compare the 20 s before each switch with the 20 s after it, allowing 12–15 s for settling. The zero drift and any jumps between switches cancel.

| Configuration | Steps (mN) | Mean |
|---|---|---|
| Cube + rod (R1) | 11 steps, 3.15–4.44 | **4.04 mN** |
| Sphere + rod (R3) | 5 steps, 1.35–2.02 | **1.62 mN** |
| Rod only (R2 / R4) | 1.06, 0.73 / 0.32, 0.25 | 0.9 / 0.3 mN (disagree) |

**Solving with both reference bodies together.** Cube Cd 1.05 and sphere Cd 0.40 are textbook values, both on 144 mm². The difference between the two cancels the rod:
- q = (4.04 − 1.62) mN / ((1.05 − 0.40) × 144 mm²) = **25.9 Pa, so v = 6.6 m/s** (6.45 m/s with a 6 % blockage allowance).
- The **rod's share with a model fitted = 0.13 mN**. That agrees with the long rod-only run (about 0.3 mN for the bare rod) and with the 16 Nov pressure-pair bracket (6.8 m/s).

**Result: test-section airspeed at full fan = 6.5 ± 0.4 m/s** (q ≈ 25 Pa), Re(cube) ≈ 5,000.
- The pressure pair now sees about 9.3 Pa, so the **as-built DP_K is about 0.37** (design 1.05). The firmware v_dp therefore reads about 40 % low.
- Either set DP_K = 0.37 in the firmware, or fix the pod.

**Drag results at 6.5 m/s:**
- **Cube about 3.9 mN, Cd 1.05** (reference).
- **Sphere about 1.5 mN, Cd 0.40** (reference).
- The two together give one consistent airspeed and a physically sensible rod share. This is the airspeed calibration without an anemometer.

**R5: speed sweep by supply voltage, cube on** (log `*_D3R5_speed_sweep_cube_v2`):
- The fan ran at 3 lower speeds; the voltages were not recorded. Zero = 8286 counts, from the fan-off periods.
- Airspeed is taken ∝ RPM (fan law), anchored at 6.5 m/s at 3037 RPM.

| RPM | Drag (cube + rod) | F / F_full | (RPM / 3037)² | v (m/s) | Re (cube) | Cd (cube) |
|---|---|---|---|---|---|---|
| 1970 | 1.61 mN | 0.399 | 0.421 | 4.22 | 3,200 | 1.04 |
| 2209 | 2.06 mN | 0.511 | 0.529 | 4.73 | 3,600 | 1.06 |
| 2247 | 2.22 mN | 0.548 | 0.547 | 4.81 | 3,650 | 1.10 |
| 3037 (full, R1) | 4.04 mN | 1 | 1 | 6.50 | 4,900 | 1.10 |

- **Drag follows RPM² within 0–5 %.** So the force chain is linear and the airspeed scales with fan speed. This gives the **speed calibration v ≈ 0.00214 m/s per RPM** (6.5 m/s at 3037 RPM).
- **Cube Cd is flat at 1.04–1.10 over Re 3,200–4,900**, as expected for a sharp-edged cube.
- The pressure pair is too weak at the lower speeds (dp 2–5 Pa, inside its noise). Use the RPM to set the speed.

**LCD:** it showed random symbols after the fan plug-in glitches. An ESP32 reset cures it. **Firmware fix needed:** re-initialise the LCD periodically (for example every 30 s), or after any I2C error.

## 0b. Final status after 17 Nov

| Quantity | Value |
|---|---|
| Airspeed at full fan | **6.5 ± 0.4 m/s** (q ≈ 25 Pa), from the cube and sphere together. It agrees with the 16 Nov pressure bracket (6.8 m/s). |
| Lower test speeds | Set by the supply voltage. **v ≈ 0.00214 × RPM m/s** (4.2–6.5 m/s seen). |
| Cube Cd | 1.04–1.10 at Re 3,200–4,900 (the reference value of 1.05 is reproduced) |
| Sphere Cd | 0.40 by construction of the two-body solve. A direct value with the bare-rod subtraction is 0.45–0.51 (the rod value is uncertain). |
| Force repeatability | ±7 % per bracket (cube); 15 min drift 0.013 mN/min |
| Force scale | `cal -293800`. All drags and Cds share the ±25 % cube-mass uncertainty. **The airspeed from the two-body method does too:** the solved q scales with the force scale. **Weigh the cube.** |
| Pressure pair | As-built DP_K ≈ 0.37 (design 1.05). Useful only at full speed. |
| Open items | C1 capacitor (USB drops at fan plug-in; the user can't fit it now); keep the rod-to-floor-hole gap; keep all lid ports sealed; weigh the cube (the user can't for now) |

## 0c. Firmware fixes (17 Nov 2026, flashed and retested with the fan on at 12 V)

**File:** `NEW_ENR206_WindTunnel/NEW_ENR206_WindTunnel.ino`.
- The pre-fix copy is in `_firmware_backups/NEW_ENR206_WindTunnel_before_17Nov_fixes.ino.txt`.
- Built with `NEW_ENR206_WindTunnel_PlatformIO` (no new warnings). CSV columns are unchanged.

| Fix | What changed | Retest (fan on, 3037 RPM) |
|---|---|---|
| **Auto-tare only when the fan has really stopped** | "Stopped" now means **no tach pulse for 3 s**, after at least 2 RPM windows since boot. It used to be duty 0 and RPM 0, which was true at boot even with the fan spinning. The dp-zero learning uses the same test (8 s). | Boot with the fan running: **no tare**; status 0x5000 (tare pending + no dp zero) ✅ |
| **Manual `tare` refused while the fan turns** | The message gives the RPM. `tare force` overrides. | "tare refused: the fan is turning (3037 rpm)" ✅ |
| **LCD self-recovery** | Every 30 s the HD44780 is put back into 4-bit mode with the standard reset sequence and redrawn (~15 ms). This clears the random symbols after glitches. It does not use the library's 1.1 s `init()`. | No CSV gap > 101 ms over 53 s including a resync ✅. The LCD itself still needs checking by eye. |
| **DP_K = 0.37** | The as-built value (design 1.05), also set in `Logger/wind_tunnel_logger.py` | Boot line `v_dp = sqrt(2 dp / (rho * 0.370))` ✅ |
| **Airspeed fallback on the LCD** | With no dp zero yet, the airspeed page shows **`v~ x.x m/s (rpm)`** = RPM × 0.00214 | It should show "v~ 6.5m/s (rpm)" at 12 V (check on the LCD) |
| **Texts** | Boot lines: no PWM wire, stop by unplugging the fan lead, tach PPR verified | ✅ |

**Stop/start check (done, 17 Nov):**
- **Fan unplugged:** the firmware auto-tared within a few seconds and learnt the dp zero. Status went to 0x0000 ✅.
- **Fan back on (45 s at 3036 RPM):**
  - force **3.57 ±0.20 mN** (cube + rod, as expected) ✅
  - **v~ (RPM) 6.50 m/s**
  - v_dp 4.71 ±1.87 m/s (dp 5.5 ±3.3 Pa). The pair read lower than in the morning, and with DP_K 0.37 it jitters up to about 3.7 m/s at zero flow.
  - **So the pressure pair is a rough cross-check only. The fan-speed airspeed is the working value.**
- **Final LCD airspeed page** while the fan runs: **`v~ 6.5 dp 4.7m/s`** (RPM value first, pair value second).
- After any reboot with the fan running, the firmware waits ("TARE PENDING") until the fan lead is unplugged once. This is correct.

## 0. Final summary (16 Nov 2026)

| What | Value | Basis | Uncertainty |
|---|---|---|---|
| **Load-cell scale** | **`cal -293800` counts/N** (saved in the ESP32's NVS) | One point: 1 g cube on a thread over the pulley. The cube mass is the user's slicer estimate. | **±25 %**, set by the cube mass. The as-printed estimate from the planned settings is 1.25 g; if so, use `cal -235000`. Weigh the cube on a 0.01 g scale, then `cal = -293800 / mass_g`. |
| Force noise, fan off | ±0.29 mN per reading (0.03 g); 20 s means ±0.1 mN | 2 min baseline | — |
| Zero drift, fan off | about +0.1 mN per minute | baseline, then fan-off check 4 min later | Tare right before each run |
| **Cube + rod drag at full fan** | **4.48 mN (0.46 g)** | Three fan on/off brackets: 4.49, 4.13 and 4.83 mN | ±0.35 mN (±8 %) repeatability, plus the ±25 % scale |
| **Airspeed at full fan** | **6.8 m/s** (q 27.3 Pa) | Pressure-pair bracket on 16 Nov while the balance box was still sealed: dp +28.7 Pa | ±0.3 m/s. The fan only runs at full speed, so this is the tunnel's one test speed. |
| Drag coefficient (cube + rod, on the cube's 144 mm²) | **1.14** | 4.48 mN / (27.3 Pa × 144 mm²) | ±25 % (mostly the cube mass). A cube alone is 1.05; the rod adds the rest. |
| Fan | 3037 ± 16 RPM at 11.8 V; 2 pulses per turn (verified) | 5 min run | — |
| Vibration (MPU6050) | 4.4 mg fan off, 11.5 mg fan on | baseline and 5 min run | Low |
| Air density | 1.168–1.170 kg/m³ (BMP #1, 1007–1008 hPa, 27–28 °C) | — | ±0.5 % |
| Thermistor | Reads the BMPs' temperature ±0.4 °C when away from the electronics. On 16 Nov it read **2–3 °C high**, warmed by the LM2596 or breadboard. | — | Move the bead into the inlet air |
| Tunnel mass | **about 2.43 kg** (acrylic 1,980 g, PLA 92 g, bought parts 356 g) | `NEW_mass_budget.md` | ±10 % (about 1.75 kg if the 8 sheets are MDF) |

**Problems still open:**
1. **The balance box leaks to the room.** BMP #2's pod reads the box pressure, so the firmware airspeed (v_dp) reads low or 0. **Seal the cable hole** (tape, Blu-Tack or hot glue), and keep the load-cell cable slack inside.
2. **The final firmware auto-tares at boot even with the fan spinning.** This happened again after a USB replug on 16 Nov: the force read 0 with the fan on. Always `tare` with the fan unplugged. This needs a firmware fix (section 3b).
3. **Plugging the fan in twice upset the ESP32's USB:** it froze once and dropped COM3 once. Fit **C1 (100 µF, 25 V) across the fan's 12 V**, and plug the fan in firmly in one go.
4. **The D33 (HX711 DT) contact is intermittent** at the ESP32's top-board pin. The fallback is D4 (bottom C28) and HX711 DT = GPIO4 in the firmware.

**Run procedure with the final firmware:**
1. Unplug the fan's +12 V wire and wait 10 s.
2. Type `tare`.
3. Plug the fan in firmly and wait 10 s.
4. Log 30–60 s and average the force.
5. Unplug the fan and check that the force returns to about 0 (that's the drift check).

## 1. Wiring faults found and fixed

| # | Symptom | Cause | Fix |
|---|---|---|---|
| 1 | BMP #2 missing; BMP #1 20 times too noisy (65 Pa) | Both BMP180s were on D21/D22. Their address is fixed at 0x77, so they answered together. | BMP #2 SDA moved to RX2 (D16), SCL to TX2 (D17) |
| 2 | Board reset about 60 times at boot; LCD lit with the supply off | LCD VCC/GND were on the 3V3 rail, so the backlight drew from the ESP32's 3.3 V regulator | LCD VCC/GND moved to the 5 V row (LM2596) |
| 3 | 0 RPM while the fan spun | The fan tach wire and R3 were in the GPIO14 column, one column off | Moved to the D27 column |
| 4 | HX711 gave 0 / −1 / garbage | D33 jumper contact was intermittent | Re-seated |
| 5 | HX711 stuck at −8,388,608 (input off scale) | A load-cell wire at the HX711 was intermittent | Pressed and re-seated. Recommended: tape the cable down and put hot glue over the 4 pads. |
| 6 | Thermistor read open (3.17 V) once | Knocked loose during rewiring | Re-seated |
| 7 | HX711 invalid again; D33 floating 3 times (late on 15 Nov) | The D33 contact drops whenever nearby wires (the fan lead) are handled. A new jumper alone did not fix it; re-seating did. | Working at the end of the session. **If it drops again:** move the jumper's ESP32 end to **D4 (bottom board C28)** and set HX711 DT = GPIO4 in the firmware (the test firmware has `hxdt 4`). |

## 2. Module checks (all pass)

| Module | Pins | Result |
|---|---|---|
| BMP180 #1 (settling chamber) | D21/D22 | 1011.3 hPa, 29.7 °C, 2.7 Pa noise per reading |
| BMP180 #2 (balance-box pod) | D16/D17 | 1024.0 hPa, 29.0 °C, 2.6 Pa noise per reading |
| MPU6050 | D21/D22 (0x68) | 1.02 g at rest, 1.6 mg rms with the fan off and on |
| LCD PCF8574 | D21/D22 via level converter (0x27) | Text OK; contrast set with the blue screw |
| Thermistor (MF58 10k) | D35 | 29.4 °C |
| D34 (knob input, tied to GND) | D34 | Reads 0 |
| Fan tach | D27 | 3128 ± 54 RPM at 11.8 V (10 min run) |
| HX711 + 1 kg cell | D33 DT / D26 SCK via level converter | Valid readings at 11.4 Hz |

## 3. Calibration values

| Quantity | Value | How it was found | Uncertainty |
|---|---|---|---|
| **Load-cell scale** | **−293,800 counts per N** (a downstream push lowers the count). Firmware: **`cal -293800`** | One-point method: the 1 g cube (user value) hung on a level thread over the pulley (state 1: 3298 counts), then the cube back on the rod (state 2: 6179 counts). The difference of 2881 counts equals 0.00981 N. | About ±15 % (cube mass, pulley friction, one point, cube weight now on the rod). The design's nominal value is 219,000 at 1.0 mV/V, so this cell is about 1.3 mV/V. |
| Load-cell zero (cube on the rod, fan off) | About 6180 counts | Drifts after every time the cell is handled | The firmware re-tares with the fan stopped (`tare`) |
| Force resolution | Single reading ±60–80 counts = 0.2–0.3 mN (0.02–0.03 g); 10 s mean about 0.02 mN | State 1 and 2 data | The design limit is 40 counts; this is usable |
| **Pressure-pair zero** | **dp0 = p1 − p2 = −1276.7 Pa** (fan off, 29 °C) | Two 1-minute fan-off blocks around a fan-on block | ±1 Pa; it drifts about ±3 Pa over 10 min, so the firmware re-learns it with the fan stopped (RPM 0 for 8 s) |
| Airflow at full fan (11.8 V, 3128 RPM) | **dp rises 8.5 Pa, so v is about 3.7 m/s** (ρ 1.163 kg/m³, DP_K 1.05). With the lid properly back on (late run): **dp rises 11.5 Pa, about 4.3 m/s** | Off, on, off, 1 minute each; then off and on, 30 s each, with the lid on | ±0.3 m/s. **Below the 5.25 m/s design pass.** The lid seal matters (lid off gave only +5.5 Pa). Check for leaks at the lid, the glued joints and the pods, and the fan direction. |
| Tach pulses per turn | **2 (confirmed)** | 3128 RPM against the fan's 3000 RPM ±10 % rating | — |
| Thermistor | Agrees with the BMP average within 0.1 °C | Fan-off and 10-minute runs | No correction needed |
| BMP absolute pressure | #1 1011.3 hPa, #2 1024.0 hPa (12.8 hPa apart) | — | Check #1 against the local weather-station pressure (#1 is used for air density) |

## 3b. Day 2 (16 Nov 2026)

**Re-check:** every module passes. D33 lost contact once more and was re-pushed. The board froze once during a log; a reset fixed it, and `bringup.py` now has a 2 s write timeout.

**Cube drag, clean bracket (lid on).** The sequence was fan on, off, on, 40 s each (`logs/*_D3_on2`, `*_D4_off`, `*_D4_on`):

| Quantity | Value |
|---|---|
| Fan | 3093 / 3098 RPM |
| Load cell | on 6632 / 6686, off 7979 counts: **change −1320 counts = drag 4.49 mN (0.458 g), downstream** |
| Pressure pair | change **+28.7 Pa**, ρ 1.170, so **v = 6.83 m/s**, q 27.3 Pa |
| Drag coefficient (cube and rod together, on the cube's 144 mm²) | **1.14**. A cube alone is 1.05; the remainder is the rod. |
| Pressures | p2 (balance-box pod) drops 24 Pa with the fan on; p1 (settling chamber) drops 2 Pa |

**Final firmware flashed** on 16 Nov at 17:18 (the `NEW_ENR206_WindTunnel` build of 15 Nov, 20:37):
- `cal -293800` is set and saved to NVS.
- It found every module. Status 0x0000.

**Fan-on check with the final firmware:** force **4.19 mN** ✅, matching the bracket.

**But its airspeed showed only 4.76 m/s.** In that run the raw pressure difference rose only 6.8 Pa (the pod dropped 5 Pa, against 24 Pa in the bracket), while the drag was unchanged. So the airflow was the same, and the **pressure pair is unreliable**. The pod reads the balance-box pressure, and the box probably leaks to the room through the cable hole; that leak changes when cables are handled.
- **Fix:** seal the balance-box cable hole (tape, putty or hot glue).

**Final-firmware issues found (for the firmware chat):**
1. **The auto-tare at boot ran with the fan spinning.** With no PWM wire, the duty is always 0 and RPM reads 0 until the first tach window. Only tare after a *measured* RPM of 0 for 2 s or more (wait at least 1.5 s after boot), or tare only on the `tare` command.
2. **The boot text "fan: OFF - set the speed with duty"** is wrong for this build: the fan runs at full speed whenever its +12 V wire is plugged in.
3. **"tach PPR = 2 (UNVERIFIED)"** can say verified: 3000–3130 RPM against the fan's 3000 RPM rating.
4. **The dp zero is learnt with the fan off, but drifts ±5 Pa within minutes** (BMP180 offset drift, warm hands near the pods). Re-learn it before every run: fan off for at least 10 s.

## 4. Not done (left open)
- **Multi-point force calibration** (0.1–5 g, loading up then down). The user chose the one-point method.
- **An airspeed reference** (anemometer) to calibrate DP_K.
- **BMP #1 against the local weather-station pressure.**
- **A two-point thermistor calibration.**
- **A drag measurement of the cube with the fan on (do it first tomorrow).**
  - Fan on, lid on: 5112 counts, steady.
  - The last "fan off" block was recorded with the fan still running (3120 RPM), and the earlier off block was still settling (6804 → 6499 counts). So there is no valid result yet.
  - About 250–300 counts (0.9 mN, about 0.09 g) is expected at 4.3 m/s.
  - Method: off, on, off, 30 s each. Unplug only the fan +12 V wire with the supply ON. Wait about 2 min after any handling so the load cell stops creeping.

## 5. For the final firmware
- **Pins:** every pin matches `NEW_ENR206_WindTunnel` (D21/D22, D16/D17, D33/D26, D27, D35, D34 tied to GND). The pins were verified on the hardware.
- **Calibration:** set `cal -293800` once; it is saved to NVS.
- **Suggestion: check each HX711 reading before accepting it.** Reject a reading when either is true:
  - DT shows "ready" less than 50 ms after the previous reading;
  - it returns 0, −1, 0x7FFFFF or 0x800000.

  Before this check was added, readings from a loose contact looked like real numbers.
