# Calibration, bench tests, test matrix and uncertainty (R3.2)

R3.2: no anemometer is available. The airspeed comes from the BMP280 pair: U5 (0x76) in the sealed P10 pod over the Ø2 mm
static tap in the settling-chamber +Y wall (tap X 57 mm, Z 120 mm; pod X 32-66 mm), U10 (0x77) in the sealed balance box
(test-section static through the Ø8 mm sting hole). `dp = p_U5 - p_U10 = DP_K q`, DP_K = 1.05; `v_dp_mps` in the CSV and on the
live plot, bracketed by `reduce_bracketed.py`. Prediction and uncertainty: `airspeed_pair.md`, `measurement_chain.md`.
R3.2 build: no wire fan guard, no gasket tape (flanges bolted dry with M3 x 12, every joint's outside seam taped), fan on 4 x M4 x 35.

No measured data exists yet. The pass limits below come from the measurement-chain model
(`Calibration_and_Data/measurement_chain.py` -> `measurement_chain.md`) for the frozen parts: the owned 1 kg bar cell on
the green HX711 (gain 128, 10 SPS), Arctic P12 Pro, INA219 CJMCU-219, MF58 10 kΩ B 3950 NTC, 2 x GY-BMP280 (U5, U10), GY-521.
Numbers marked *model* are predictions; the bench tests replace them with measurements.

Key numbers (model): **219 000 counts per newton** (1.0 mV/V until the cell label is read; one count = 4.6 uN = 0.47 mg-force);
noise with the fan off **25 counts rms per 10 Hz sample** (0.012 g-force); cube drag 307 counts at 4 m/s, 755 counts at
6.27 m/s (100 %). Airspeed pair: dp 1.3 Pa at 10 % duty to 24.5 Pa at 100 %, every 10 % step resolved (noise ASSUMED until B6);
u(v) about 4.5 % (1 sigma); cube Cd about +/-19 % (k = 2) at 4-6.3 m/s with the pair as the speed reference.

## 0. Order of work
B6 pressure-pair bench check (before gluing the pod) -> B4 air acceptance as soon as the air path, the balance box and the fan are assembled (drawing sheet 8 step 6) -> B1 noise -> B2 force
calibration -> B3 PWM sweep -> B5 NTC -> instrument checks (INA219, BMP280, tach PPR) -> test matrix. Warm the electronics up for 15 min (SW1 on, USB on) before B1, B2 and any drag run.

## 1. Bench tests with numeric pass limits

### B1 - HX711 + 1 kg cell noise and drift, fan off vs fan on
Setup: balance assembled and closed (lid on, lid end gaps taped, cable hole sealed), model on the sting, `cal` not needed (counts).
1. Fan off, 10 min logging (`python Logger/wind_tunnel_logger.py --plot`).
2. Fan at 100 % (`duty 100` over serial) for 2 min, then off for 2 min; repeat at 50 %.

| Quantity (from the CSV `hx_raw`, 10 Hz rows) | Model | PASS | Action if it fails |
|---|---|---|---|
| sigma of single samples, fan off | 25 counts | <= 40 counts | check the HX711 5 V supply (LM2596 ripple), twist the cell leads, keep the HX711 away from the 12 V wires |
| sigma of single samples, fan on 100 % (after removing the slow trend) | 26 counts | <= 60 counts (cube at 4 m/s then still SNR >= 5 per sample) | 60-300 counts: use the 2.5 s rolling mean of the live plot (SNR >= 5 up to 307 counts); > 300: foam under P03 / P13, check the fan screws, rubber washers |
| zero wander: rms (over the 10 values) of the ten 1 min means about their straight-line fit, fan off (10 min) | 6 counts median, 95 % below 11.4 | <= 15 counts | longer warm-up; shield the box from draughts; shorter off/on/off steps |
| zero shift fan on -> off (mean of the 2 min off after a 2 min run minus the 2 min before) | 15 +/- 18 counts (thermal drift + random walk), 95 % below 45 | <= 50 counts | box leak (air jet at the sting hole): reseal seams, cable hole, saddle access holes |
| noise during the whole B3 sweep (model on, `hx_raw` logged at every step) | 25-26 counts | <= 60 counts at every step from 4 m/s (~58 % duty) up | a step that is worse: a resonance (sting / model ~200-300 Hz, fan blade pass) - add damping foam under P03 / P13, check the sting is glued |
| paper strip (0.1 mm) at both stop screws, before and after | slides | slides freely both sides | re-set the stops (section 2) |

### B2 - force calibration in place, 0.1-5 g (expected resolution ~0.02 g)
Setup: lid OFF, P14 bracket across the side walls at X ~355 mm with the P15 pulley on its Ø2 mm axle; pulley groove top at the model
height (Z 120 mm). Tie a thin thread (sewing thread) to the model at its centre, run it straight downstream (+X) over the pulley,
hang a light hook. Masses: 0.1, 0.2, 0.5, 1, 2, 5 g (calibration masses, or wire / washers weighed on a 0.01 g scale).
Fan OFF. Load in the drag direction at the model height, so the moment and the torsion of the cell are part of the calibration.
1. `tare` with the hook hanging (hook = zero).
2. Ascending 0 -> 5 g, then descending 5 g -> 0; 10 s per point after 3 s settling; 3 cycles.
3. Fit counts = k F + c with F = m g. Average each ascending / descending pair first: that cancels the pulley friction.
4. `cal <k>` (counts per N); the firmware stores it and prints force in N with 6 decimals.

| Quantity | Model | PASS |
|---|---|---|
| slope k | 219 000 counts/N at 1.0 mV/V (label value x 219 000) | within +/-15 % of the label value (typical cell tolerance) |
| residual of every point from the line | 1 s mean sigma 8 counts = 0.004 g | <= 45 counts (0.02 g) |
| up / down difference / 2 (pulley friction; the average of up and down cancels it) | friction ~ mu 0.3 x axle r 1 / groove r 10 x (2 x load + ~1 g pulley) = 0.06 x load + 0.03 g | <= 0.06 g + 12 % of the load at every point (2 x the model, mu up to ~0.6) |
| smallest step (0.1 g = 215 counts) | SNR 27 on 1 s means | resolved, SNR >= 8 |
| repeatability of k over 3 cycles | - | <= 1 % |

### B3 - PWM sweep 6-100 % (rpm, mA, vibration)
Serial `duty 6`, then 10, 20 ... 100 and back down; 30 s per step; logger running. Use `Logger/reduce_bracketed.py` only for
the drag runs; for this sweep average the last 27 s of each step.

| Quantity | Model (nominal) | PASS |
|---|---|---|
| rpm at 6 % / 100 % | 625 / 3000 (Arctic PWM map; +/-10 % fan tolerance) | 560-690 / 2700-3300, rising at every step, up and down within 2 % |
| rpm change between steps | 253 rpm per 10 % | >= 3 x the 1 s rpm scatter at every step |
| fan current (INA219 `fan_mA`) | 8 mA stopped, 19 mA at 10 %, 300 mA at 100 % | rising at every step; <= 330 mA at 100 % (rating); step change >= 0.3 mA (3 LSB) |
| fan power `fan_mW` (bus V x I) | 3.45 W at 100 % (0.30 A x 11.5 V) | step change >= 6 mW (3 LSB) |
| bus voltage `fan_V` at 100 % | 11.5 V (after the 1N5822) | >= 10.6 V (SPICE worst case), never NO_12V |
| vibration `acc_rms_g` at 0 % (noise floor) / 100 % | 7.4 mg / 31 mg (fan level assumed) | floor <= 12 mg; 100 % <= 100 mg (else check the fan screws / blade damage) |
| rpm at duty 0 and spin-down | 0 rpm (P12 Pro stops below ~5 %: assumed) | rpm reads 0 at duty 0; note the spin-down time from 100 % to 0 rpm - the fan-off segments of every bracket start only after it (`reduce_bracketed.py --off-rpm0-s`) |

The model expects the MPU6050 to stay at its noise floor below ~1500 rpm (40 % duty): small steps there are not a fault. The firmware samples it at 100 Hz, so at
3000 rpm the fan's 1x frequency (50 Hz) is at Nyquist and single 1 s values scatter; compare 30 s averages.

### B4 - air acceptance test (do it first after the air path is glued)
Straws, both fibreglass screens and the fan plate fitted (fan on M25 with 4 x M4 x 35, no guard); every joint bolted dry with
M3 x 12 (no gasket tape) and its outside seam taped, lid on and its end gaps taped, the balance box closed, P12 plug in, the P10 pod
glued airtight over the tap (B6 step 2). ESP32 running with both BMP280s: 30 s fan off, 30 s at `duty 100`, 30 s off (an off / on / off bracket).
Read `v_dp_mps` (live plot / `reduce_bracketed.py` column v_dp_mps) and the rpm. No anemometer is needed (R3.2); if one can be
borrowed after all, put it through the Ø12 mm lid port at the model station (model removed) and compare - that also calibrates DP_K.

- **PASS: v_dp >= 5.25 m/s** (dp ~24 Pa; model: 6.27 m/s best estimate, 5.32-6.56 m/s over the loss cases; 3-D CFD 6.19 m/s). The
  pair itself is uncertain by ~+-4.5 % (1 sigma, mostly DP_K), so a reading between 5.0 and 5.5 m/s is 'marginal', not a fail.
- If it fails: leaks first (tissue at every joint, lid gaps, probe ports, balance box), tach ~3000 rpm; then remove the inlet mesh
  (keep the turbulence screen). Still short: run at the speed reached (the force chain still resolves the cube above ~2.6 m/s).

### B6 - BMP280 airspeed pair (R3.2)
1. Bench, before gluing: both modules side by side on the desk, ESP32 logging, 5 min. `p_Pa` and `p_test_Pa` both read; the firmware
   learns dp_zero after ~10 s (status DP_NOZERO clears). PASS: SD of `dp_Pa` over 1 s blocks <= 0.6 Pa; drift over 5 min <= 0.5 Pa.
2. Leak check, installed: pod glued airtight over the Ø2 mm tap with its upstream end at X 32 mm and its downstream end at X 66 mm,
   7 mm short of the J1 flange (the cavity, X 35-63 mm, covers the tap at X 57 mm; fit the J1 +Y mid-side bolt head-upstream:
   3.5 mm clear of the pod, see `Design_Checks.md`); U10 on the +Y balance-box wall above the cable hole; balance box closed and
   taped, lid on. Fan at 100 %: dp ~24 Pa (model). Press a finger over the Ø12 mm lid-port plug / a seam: dp must not change by
   more than 0.5 Pa (a leak into the box or the pod shows as a lower, drifting dp). Then fan off: dp returns to 0 +- 0.3 Pa within
   10 s of the rotor stopping.
3. Steps: 30 / 60 / 100 % brackets. PASS: v_dp rises with rpm and v_dp / rpm is constant within 5 % above 30 % duty (the flow
   speed is proportional to the fan speed).
If a reference becomes available (borrowed anemometer, Pitot + manometer): fit DP_K = dp / (0.5 rho v_ref^2) and set it in the
firmware (DP_K) and the logger (wind_tunnel_logger.DP_K).

### B5 - NTC 2-point calibration (MF58, B 3950)
Bead in its P06 collar position, next to a reference thermometer (+/-0.2 C or better), out of direct sunlight.
1. Point 1: room air, fan at 50 %, 2 min after it settles. Point 2: ~40 C (warm air from a hair dryer at a distance, or the bead in a
   sealed plastic bag in warm water with the reference), 2 min after it settles.
2. Fit the firmware's beta equation to the two points: adjust NTC_R25 (offset) and NTC_BETA (slope) in the sketch, re-flash.
3. Check at a third temperature.

| Quantity | Model | PASS |
|---|---|---|
| uncalibrated error | worst tolerance corner +/-4.9 C, 95 % of Monte Carlo runs within +/-3.0 C (R25 5 %, B 1 %, R6, 3V3 rail; SPICE deck 03) | - (that is why it is calibrated) |
| error at the third point after the fit | - | <= 0.3 C |
| reading change between fan off and fan on (self-heating, 0.27 mW in the bead) | -0.075 C from still air to 1.4 m/s, then < 0.01 C per step | |change| <= 0.15 C |

The NTC is the air-temperature / density sensor. It is not expected to follow the duty (measurement chain: flagged as "not a
speed sensor" on purpose).

### Instrument checks
| What | How | PASS |
|---|---|---|
| INA219 | multimeter in series with the fan (+) and across the fan, at 20 / 60 / 100 % | current within 2 % + 1 mA, voltage within 0.05 V |
| BMP280 U5 (`p_Pa`, density) | compare with the airport METAR / a second barometer (station pressure, not sea-level); U10 (`p_test_Pa`) is checked against U5 in B6 | within 1.5 hPa; T within 1.5 C of the reference thermometer |
| Tach PPR | phone slow-motion video or strobe of a marked blade at 50 % | rpm(tach, 2 PPR) within 3 % of the video; otherwise set TACH_PPR |
| Overload stops | paper strip 0.1 mm, both sides; push the model gently +X and -X with a finger | strip slides; the reading stops rising (stop engaged) before ~3 N, returns to zero +/-10 counts |

## 2. Setting the overload stops (assembly)
With the cell, P03, P08 and P13 on the base and BEFORE saddles S2 / S3 go in: press the M3 x 6 heat-set insert into each P13
post, screw an M3 x 12 socket-head stop screw in from the outside (head out) until its tip touches a strip of 80 gsm paper (~0.1 mm)
held against the P08 cheek; pull the paper out and lock the screw with a drop of nail varnish / threadlocker; check that the
paper slides on both sides. Later re-setting: 2.5 mm hex key through the Ø6 mm hole in saddle S2 or S3 (tape it shut again).
The stops limit the free end to ~0.1 mm, a fraction of the cell's rated deflection, so a finger on the model cannot overload
the 1 kg cell; drag (<= 4 mN) moves it only micrometres, far from the stops. Check by hand: pushing the model with a finger must
pinch the paper before the reading reaches ~3 N.

## 3. Test matrix (minimum)

Every data point is an **off / on / off bracket: 30 s fan off, 30 s at the duty, 30 s fan off** (the next step's "off before"
can be the previous step's "off after"). Log at 10 Hz; `reduce_bracketed.py` drops the first 3 s of each segment.

| Run | Model | Duty steps | Repeats | Purpose |
|---|---|---|---|---|
| A | none (sting alone, 34 mm in the flow) | 30, 40, 50, 60, 70, 80, 90, 100 % | 3 | sting tare vs speed |
| B | cube 12 mm | same | 3 | drag vs speed |
| C | sphere Ø13.54 mm | same | 3 | same frontal area, different shape |
| D | empty (sting alone counts), BMP280 pair | same | 3 | v_dp vs rpm (optional `Logger/speed_cal.csv` from the v_dp means) |

Below 30 % (about 2.5 m/s) the cube's drag is under ~120 counts and even its force precision is worse than +/-10 % (model). The full
+/-10 % budget for the cube needs about 3.4 m/s (~47 % duty nominal, ~59 % in the high-loss case) and a good speed reference (section 5);
with the BMP280 pair as the speed reference (R3.2) the cube reaches +/-25 % from about 2.25 m/s and about +/-19 % at 4-6.3 m/s. Log every
step but report Cd only where its uncertainty is stated. The sphere has ~0.43 x the cube's drag: use 60 s segments below ~2.5 m/s.

## 4. Data reduction
1. `python Logger/reduce_bracketed.py raw_*.csv --speed-cal Logger/speed_cal.csv` -> one row per step: on mean minus the zero
   interpolated between the two fan-off segments (removes linear zero drift), SD, standard error (from 3 s block means, so drift and
   correlated samples are included), mean duty / rpm / fan mW / rho, V. Report the larger of that SE and the scatter of the 3 repeats.
2. Force on the model: `F_model = F(model + sting) - (29 / 34) x F(sting alone)` at the same duty. With a model on it, 29 mm of the sting
   is in the flow (floor Z 85 mm to the model underside Z 114 mm); alone, 34 mm (to its tip at Z 119 mm). Give the sting-tare term a 5 % uncertainty
   (interference).
3. Air density `rho = p / (287.05 T_K)`: p from U5 (`p_Pa`; in the pod it reads the settling-chamber static, ~7 Pa below room at 100 % -
   negligible for rho), T from the calibrated ambient NTC (B5, +/-0.3 C) - better than the BMP280's own +/-1 C.
   (The firmware's `rho` column uses the BMP280 temperature; recompute it in the analysis.)
4. Speed `V` = the bracketed `v_dp_mps` of the same step (BMP280 pair, R3.2). The rpm calibration file (`--speed-cal`) is only a
   fallback (e.g. if U10 fails): build it from run D's v_dp means.
5. `Cd = 2 F_model / (rho V^2 A)`, A = 144 mm^2 for both models (measure the printed parts).

## 5. Uncertainty (first-order, independent terms)

`u_Cd / Cd = sqrt( (u_F/F)^2 + (u_rho/rho)^2 + (2 u_V/V)^2 + (u_A/A)^2 + (u_k/k)^2 )`

| Term | Model value (1 sigma) | Source |
|---|---|---|
| u_F/F (precision, 2 bracketed runs) | 2.0 % at 4 m/s, 0.9 % at 6 m/s (cube); 4.6 % / 2.1 % (sphere) | HX711 noise + drift, bracketed (measurement_chain.py) |
| sting tare | 5 % of the subtracted sting drag (~2.2 % of cube drag; ~5 % of sphere drag) | assumed interference |
| u_V/V | ~4.5 % (counts twice) from the BMP280 pair (DP_K +-4 %, floor-tap 1.5 %, noise < 1 % at 4-6 m/s); 1.5 % if a hot-wire / Pitot is borrowed to calibrate DP_K | `airspeed_pair.md` (no anemometer in the frozen BOM) |
| blockage | Cd reads ~2.4 % high (solid ~0.45 % + wake ~0.8 % on V): correct it, keep 1.2 % | cube + sting 4.12 % of the section |
| u_rho/rho | 0.2 % | BMP280 +/-1 hPa, +/-1 C |
| u_A/A | 1.0 % | 12 +/- 0.1 mm print |
| u_k/k | 0.7 % | B2 calibration |

Model result (expanded, k = 2), see `measurement_chain.md`: with a good speed reference the cube's Cd is known to +/-10 % from about
3.4 m/s up and to +/-25 % from about 1.7 m/s; with a typical handheld anemometer it never reaches +/-10 % (best ~12 %) and reaches +/-25 %
from about 2 m/s. The sphere has ~0.43 x the cube's drag and about the same drag as the sting itself: +/-25 % from ~2.7 m/s, never +/-10 %.
So the +/-10 % claim is conditional on the speed reference; report Cd with its stated uncertainty. Use the real numbers from B1-B4.
**R3.2, BMP280 pair as the speed reference (no anemometer):** u_V/V ~4.5 % -> about +-9 % on Cd from speed alone; with the cube's force
terms the cube's Cd is known to about +-19 % (k = 2) at 4-6.3 m/s (`measurement_chain.md`: 18.8-19.1 %; +/-25 % from about 2.25 m/s;
sphere about +-21-23 %), dominated by DP_K. Comparisons at the SAME duty (cube vs sphere, Cd ratio) do not depend on DP_K at all,
so those are known much better (force terms only, ~+-5-10 %).
The force calibration (B2) is done at the model height (Z 120 mm); the sting-alone tare acts lower (~Z 100 mm). If the cell's reading depends
on the load height (torsion), the tare is slightly mis-scaled - that is inside the 5 % sting-tare allowance.

**Go / no-go:** if B1 fails badly (fan-on noise > 300 counts after the fixes), the allowed changes are: the 13.7 mm cube or a
13.7 mm flat plate (blockage 5.0 % with the sting; 1.3x / 1.45x more drag), 60 s segments (1.4x lower standard error), or a
firmware moving average for the LCD. The air path is not changed.
