# Design calculations (R3.2; air path unchanged since R3.1) - following the KTH thesis step by step

Source: Baydono & Sleiman, *Portable wind tunnel design*, KTH 2024. Equation numbers are the thesis's. The test section is sized from the 120 mm fan (eq. 20-21 inverted), then the thesis chapter-4 order is followed.

## 1. Test section (thesis 3.2 / 4.1, eq. 20-21)
- Purpose: drag on 12 mm models + flow visualisation. Model width <= 0.8 x tunnel width -> width >= 15 mm.
- Fan rule A_fan / A_ts >= 2, with A_fan on the fan's real Ø117 bore (Arctic's cut-out): largest square = 73.3 mm -> rounded down to 5 mm: **side a = 70 mm**.
- Length = 2 x side (thesis ratio 400/200) -> **140 mm**. Model width ratio 0.17 (limit 0.8).

## 2. Contraction (thesis 3.3 / 4.2, eq. 1-3)
- eq. 1: A_i = A_c x CR = 0.019600 m2 (CR = 4) -> h_tot = 140.0 mm.  (CR 5 / 6 would give 156.5 / 171.5 mm.)
- eq. 2: h1 = (h_tot - sqrt(A_c)) / 2 = 35.00 mm.
- eq. 3: L = h1 / tan(alpha), alpha = 12 deg -> **L = 164.66 mm**.

## 3. Settling chamber (thesis 3.4 / 4.3, eq. 31)
- Side = h_tot = **140 mm**. Length L_s = h_tot / 2 = **70.0 mm** (honeycomb at its start, screen at its end, thesis 5.4).

## 4. Honeycomb with paper straws (thesis 3.5 / 4.4, eq. 4, 14-16)
- Cell = paper straw OD 6.0 / ID 5.4 mm (wall 0.3 assumed), bought 6 x 200 mm; hydraulic diameter of a round cell = its bore = 5.4 mm.
- eq. 4: L / D = 7 -> L = 37.8 mm -> **cut straws to 38 mm** (5 pieces per 200 mm straw).
- The straws fill the whole 140 x 140 settling-chamber section (no frame inside the duct): 23 x 23 = **529 straws** (pack 138 mm wide) -> 106 straws needed (the 200-piece pack gives spares).
- eq. 14-16 on the whole settling-chamber section (thesis Appendix B): solidity 0.145 -> **porosity beta = 0.855** (thesis >= 0.8: PASS). Straw bores alone are 62 % of the section.
- **Measure the straw wall first.** Porosity 0.8 holds up to a 0.42 mm wall. 6 mm straws are kept up to a 0.5 mm wall (team decision R3.1): porosity 0.767 there, below the thesis 0.8 by 4 %; L/D 7.6 stays inside 7-10; the fan check's high-loss case uses this wall. Only above 0.5 mm: use 8 mm straws (289 cells, cut 49 mm, beta 0.83) (set STRAW_OD / STRAW_ID above and regenerate: the straw length, corner stops and drawings follow).
- Position: start of the settling chamber, fine screen at its end (thesis 5.4); held by 4 corner stops.
- Screens: 120 GSM fibreglass net (bought), 18 x 16 mesh per inch, strand ~0.30 mm -> open area **0.639** (needed >= 0.57: PASS; 0.69 / 0.58 for the 0.25 / 0.36 mm strands of the low / high loss cases; the open area reaches 0.57 at a 0.366 mm strand). 120 g/m2 over 1339 m of strand per m2 -> 0.090 g/m of strand -> Ø0.25 mm solid-equivalent at 1.9 g/cm3; a coated yarn of ~0.3 mm (listing) is consistent.

## 5. Diffuser (thesis 3.6 / 4.5, eq. 18-19)
- AR = 2. eq. 18 rearranged, L = D_h1 (sqrt(AR) - 1) / (2 tan theta_e): 5 deg -> 165.71 mm, 6 deg -> 137.93 mm, 7 deg -> 118.07 mm.
- Chosen theta_e = 5 deg (lowest separation risk inside the thesis range; still compact) -> **L = 165.71 mm**. Equivalent-cone half angle 5.64 deg.
- eq. 19: h = sqrt(D_h1^2 x AR) = **98.99 mm** exit side.

## 6. Fan section (thesis 3.7 / 4.6, eq. 20-21)
- eq. 20: A_fan = delta x A_ts = 2 x 0.004900 = 0.009800 m2; eq. 21: D_fan = 111.7 mm -> a 120 mm PC fan.
- Chosen: Arctic P12 Pro, 120 mm frame, Ø117 bore, Ø42 hub. delta = **2.19 on the bore** (2.31 on the frame size) -> inside the thesis range 2-3. (On the blade annulus only, bore minus hub: 1.91 - for information.)
- the fan sits on its own plate (M25, Ø117 opening) bolted to the diffuser exit flange (thesis 4.6).

## 7. Flow (thesis 3.8 / 4.7, eq. 22-26)
- v3 = 5 m/s (thesis). eq. 23: v2 = 1.250 m/s; eq. 25: v1 = 1.250 m/s; eq. 24: v4 = 2.500 m/s.
- eq. 22: flow needed Q = A3 v3 = 0.02450 m3/s = **51.9 cfm**.
- eq. 26 boundary layer: 2.31 mm at the model, 3.26 mm at the end of the test section (4.7 % of the height) - small.
- Note on the thesis's own value: its Appendix A code returns 0.0551, which the thesis reports as cm, because x is entered in cm while U and nu are SI; in consistent SI units the same formula gives 5.51 mm for its 40 cm section.
- Duct Reynolds number (test section, D_h) 23026; model Reynolds number 3947.

## 8. Does the chosen fan really work? (added check)
- Fan: Arctic P12 Pro ACFAN00305A, 120 x 120 x 25, Ø117 bore, 12 V 0.33 A, 600-3000 rpm (PWM 5-100 %). Curve: vector P/Q curve in Arctic spec sheet p.2 (6.86 mmH2O at 0 cfm ... 0 at 77.8 cfm), re-digitised independently.
- Needed: 51.9 cfm. Tunnel loss at that flow: **9.3 Pa best estimate (range 7.9-19.1 Pa)**; the fan gives 30.6 Pa there (pressure ratio 3.3).

| Loss case | Loss at 5 m/s (Pa) | Leakage / fan-inlet penalty | Full speed -> test speed | Speed margin | 5 m/s needs | Fan 10 % slow |
|---|---|---|---|---|---|---|
| low | 7.9 | 0 % / 0 % | 6.56 m/s | +31 % | 2307 rpm, 73 % PWM | 5.88 m/s |
| nominal | 9.3 | 2 % / 5 % | 6.27 m/s | +25 % | 2410 rpm, 77 % PWM | 5.62 m/s |
| high | 19.1 | 5 % / 15 % | 5.32 m/s | +6 % | 2828 rpm, 93 % PWM | 4.76 m/s |

- Slowest stable speed (600 rpm, 5 % PWM) gives about 1.16 m/s.
- Loss breakdown, best estimate (Pa): inlet edge 0.47; inlet mesh 0.94; straw honeycomb 2.54; corner stops 0.03; turbulence screen 0.94; contraction 0.29; test-section walls 0.74; model + sting 0.68; diffuser 1.17; fan plate 0.26; exhaust finger guard 1.28.
- Robustness: if the real losses were 1.5 / 2 / 3 x the best estimate, full speed would still give 5.88 / 5.58 / 5.02 m/s.
- Worst stack-up (high losses + 5 % leakage + 15 % inlet penalty + fan 10 % slow): 4.76 m/s.
- **PREDICTED PASS (model, all three loss cases): full speed gives 6.27 m/s (best estimate; range 5.32-6.56), +25 % speed margin; 5 m/s needs ~2410 rpm (~77 % PWM). Confirm with the acceptance test.**
- Acceptance test (first thing after the air path is glued): assemble the air path (straws, both screens, fan plate; R3.2 has no fan guard - its loss stays in the model as margin); at 100 % PWM read rpm (tach) and v_dp from the BMP280 pair (no anemometer); PASS if v >= 5.25 m/s.
