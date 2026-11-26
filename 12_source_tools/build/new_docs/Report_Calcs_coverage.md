# Coverage: Project Report (10 p) + Calculations and Simulations (60 p), R3.2, rebuilt 11 Nov 2026
Scripts: 99_Source_Files/manual/make_report.py, make_calcs.py, report_common.py. Evidence images: 99_Source_Files/evidence_images.zip (46 files).
R n = report page n. C <ID> = calculations page ID (contents on page 2): summary 1, contents 2, R3.2 3, A1-A6 4-9, B1-B4 10-13, C1-C9 14-22, D1-D7 23-29, E1-E3 30-32, F1-F12 33-44, G1-G2 45-46, H1-H8 47-54, I1-I2 55-56, J1-J3 57-59, K1 60.

## Old Project Report (6 p)
p1 title/what it is -> R1 | size table -> R2, C A1 | R3.1-render caveat -> replaced by R3.2 spec renders; CAD-still-R3.1 in R8, C R3.2
p2 fan check -> R5, C B2/B4 | CFD paragraph -> R5, C C1-C9 | sensor table -> R3
p3 airspeed + table -> R6, C E1-E3 (full table E2) | tests B6/B4 -> R6, C E3, B4
p4 block diagram -> R4 (redrawn) | R3.2 SPICE note -> C F1-F3, R8 | measurement-chain table -> R7, C D1-D5
p5 HOLD list -> R8 (+ how to close) | p6 what changed -> C R3.2, R9 | evidence status -> C R3.2, R8 | 1.5-week plan -> R10

## Old Calculations PDF (24 p)
p1 summary -> C summary | 0 -> C R3.2 | 1 + footnote -> C A1, A6 | 1.1 plot 06 -> A2 | 1.2 plot 05 -> A4
2.1 plot 00 -> B1 | 2.2 plots 01/04 + loss table -> B2, B3 | 2.3 cases/sensitivity/plot 02/acceptance -> B4 | 3 plot 03 + thesis slip -> A6
4 CFD -> C1-C9 | 5 measurement chain + 2 plots -> D1-D7, E2 | 6 airspeed + 6.1 -> E1-E3 | 7.1 -> F2, F3 | 7.2 + plots 01/11 -> F1, F4, F11
7.3 Wokwi -> H1-H8 | 8 structure -> I1, I2 | 9 verification + closure -> J1, J2 | 10 not proven -> K1

## 08_Simulations
README -> F1, H1, C1, C9, K1
paper_design_report.md s1 -> A2; s2-3 -> A3; s4 -> A4; s5 -> A5; s6 -> A2, A5; s7 -> A6; s8 -> B1-B4, summary
CFD_results.md: verdict -> C2, C3, C6; what was simulated + grids -> C1; key numbers + grid sensitivity -> C2; loss breakdown -> C3; pass/fail -> C5; Cs sensitivity -> C8; runs not used, limitations, files -> C9
CFD figures: fig01 C1, fig02 C7, fig03 C4, fig04 C5, fig05 C6, fig06+fig08 C8, fig07 redrawn in C2
SPICE_results.md: header/models/how to run -> F1; R3.2 note -> F2, F3; s1 -> F4; s2 -> F5; s3 -> F7; s4 -> F8; s5 -> F6; s6 -> F9; s7 -> F10; s8 -> G1, R4; s11 -> F11; s9-10, assumptions, open items, limitations -> F12 (+F1); all 11 plots on F4-F12 (08 redrawn on G1)
06_i2c_rise_R3.2_hand_calc.md: status/decision/why/method/results/other deck-07 cases -> F2; acceptance window, how to lift -> F3; still to do -> F3, K1
Wokwi README -> H1 (circuit, not simulated, runs, hashes, limits), H3, H4, H8 (R3 history)
TEST_MATRIX_RESULTS.md: section 12 -> H2; 15a-e, 16a-d, ADC transfer -> H3; 17a-f + why + logger notes -> H4; 18a-g + host check -> H5; 19a-j -> H6; not covered -> H1
host_check txt -> H5 | logic_analyzer_summary -> H8 | drag CSVs -> H4 chart | screenshots R31_* (11) -> H7 | 01-08, T01-T09 (17) -> H8

## 09_Build_Test_Calibrate
measurement_chain.md: force chain D1; Cd tables D2; per step D3; pair per step E2; step-to-step + flags by case D4; flags explained + U5 D5; fallbacks + flow quality + air path D6; assumptions (38) D7; plots redrawn D1, D2, D5, R7
airspeed_pair.md -> E1-E3, R6 | Design_Checks.md: base, clearances I1; pair table E3; stack-ups I2; flow numbers D6
Calibration_and_Uncertainty.md (uncertainty parts): key numbers D1, D2, E2; B4 -> B4, R5, R10; B6 -> E3, R6; reduction -> D1, D3; budget + R3.2 note -> D2; go/no-go -> D6
Build_Roadmap -> R10

## Electrical, checks, history
ELECTRICAL_NOTES.md -> R4, R3, C G2, E1, E3, F2, F3, F4, F10 | 12_Checks README HOLD list -> R8
R32_Verification_3Nov.md -> J3, J2, E3 | R31 rounds 1-2 -> J3 | Independent_Paper_and_Fan_Check.md -> J1, J2, A6, B1
Independent_Electrical_Check, Final_R3_Mechanical_and_Drawing_Check, Final_Package_Usability_Check -> J3 (+J2)
CHANGELOG_R3.1/3.2 -> R9, R8, C R3.2, K1, J3 | README Honest status -> R8; key numbers -> R1, R2
R3.2_CHANGE_REQUEST -> K1 | PENDING_CHANGES rows 1-7 -> C R3.2, F2, E3, I2, R9
KTH thesis -> cited by printed page in A1-A6 (eq 1-3 p.6, 4 p.7, 14-18 p.9, 19-21 p.10, 22-26 p.10-11, 27-30 p.12, 31 p.13, 32-37 p.14-15, 38-39 p.15-16, App. A p.21); thesis photos were not used before, so nothing to re-create

## Dropped (why)
SPICE tool-lookup paths and CLI options (setup only; lookup order kept on F1) | file/directory listings (source lines name the files) | Wokwi manual-import steps (UI procedure)
logic-analyser buffer size and VCD download method (tool detail) | R3.1 compile sizes and the 50-test logger count (superseded) | order prices (purchasing)
minor verification findings (condensed to counts; all majors kept) | "R3.1 render" caveats (pictures now from the R3.2 spec)
old "acceptance text names the guard" line (obsolete) | bench tests B1/B2/B3/B5 procedures (not uncertainty; in the Test and Calibration Manual)
