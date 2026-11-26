> **Working notes from the bench, kept as they were written.** Some numbers here are early estimates. The final values are
> in the main README (Steps 26 to 29): (6.1 ± 0.4) m/s at full fan (3037 rpm), 0.00201 (m/s)/rpm, cube drag 3.96 mN,
> calibration −293 800 counts per newton. Paths refer to our original project folder. In this repository:
> `NEW_BringUp_Tests/logs/` is `08_test_data_and_calibration/raw_bench_logs_15-17Nov2026/`; `src/main.cpp` and its
> `platformio.ini` are in `06_firmware/bring_up_test_firmware/`; `bringup.py`, `analyze.py` and the other bench scripts are in
> `07_logger_and_analysis/bench_tools/`; `Logger/` is `07_logger_and_analysis/logger/`; `_firmware_backups/` is
> `06_firmware/history/`; the `NEW_` prefix was dropped from the file names.

# Mass budget - ENR206 desktop wind tunnel (as built)

16 Nov 2026. Data: `NEW_mass_budget.csv` (one row per part, with the basis of every number).

## Method

- **Laser parts:** each DXF is read with ezdxf; arcs (bulges) are flattened to 0.002 mm. Part area = outer closed CUT contour minus the closed contours inside it (holes, windows, the fan bore). Mass = area x 3 mm x density.
  - The 45 pieces on the 9 READY_TO_CUT_R3.2 sheets (8 "MDF" sheets + 1 acrylic sheet) were split into pieces and matched one by one to the per-part DXFs.
  - The counts equal `CUT_LIST.csv` and the spec quantities. The sheet totals agree to under 1 mm2.
  - All 45 pieces are taken as 3 mm cast acrylic (user statement).
- **Printed parts:** STL volume from trimesh (all 13 Released STLs are watertight and identical to the parts on the two Kobra plates). Solid mass = volume x 1.24.
  - "As printed" is a slicer-style estimate on the plate geometry in its print orientation. Each layer is cut and rasterised at 0.04-0.09 mm. Perimeters = walls x 0.40 mm line, top / bottom skin = 0.8 mm, the rest = infill %.
  - Walls, infill and layer height come from `PRINT_SETTINGS.csv`. Top / bottom is not in the CSV, so 0.8 mm is assumed. The sliced volume matches the STL volume within 1 %.
  - Expect about +/-10 % against a real slicer (line width, overlap, extrusion multiplier). Supports are not counted.
- **Print material:** `PRINT_SETTINGS.csv` still says PETG for most parts, but the team printed everything in PLA (both Kobra plates are PLA plates), so PLA is used throughout.
- **Bought parts:** datasheet or listing values, or simple geometry. All are marked "estimate" in the CSV.
- **Not counted:** glue and tape (the build is fully glued, no screws), wiring to the bench, the breadboards and ESP32, the LCD and the lab supply.

| Material | Density (g/cm3) |
|---|---|
| Cast acrylic (PMMA), 3 mm | 1.19 |
| PLA | 1.24 |
| MDF, 3 mm (side note only) | 0.75 |
| Steel rod / aluminium cell body | 7.85 / 2.70 |

## Group totals

| Group | Items | Mass (g) |
|---|---|---|
| Acrylic laser-cut parts, built | 45 pieces (26 part types), 0.554 m2 net | **1,980** |
| PLA printed, fitted, as printed (`PRINT_SETTINGS.csv`) | P03, P06 x2, P07 x4, P08, P09, P10 x2 (second pod for BMP #2, as built), P12, P13 | **91.7** |
| PLA printed, fitted, as printed (plate-file settings: 4 walls, 60 %) | same | 94.3 |
| PLA printed, fitted, solid | same | 116.4 |
| Bought parts on the tunnel (estimate) | fan (183 g), load cell, sting, 2 screens, straw honeycomb, 12 feet, sensor modules | **356** |
| **Grand total, built tunnel** (acrylic + PLA as printed + bought) | | **2,427** (about 2.4 kg) |

- With solid PLA, the grand total is 2,452 g. With the plate-file settings it is 2,430 g.
- Uncertainty is about +/-10 % (+/-243 g). Most of it comes from the cast-acrylic thickness tolerance (typically +/-10 % on 3 mm), the straw honeycomb (+/-20 g) and the fan listing.
- Laser kerf removes about 0.4 % of the area (the DXFs are nominal), which is negligible.
- The base plates M01-M03 and the two M04 splice plates make up 653 g, a third of the acrylic.

Not in the total:

| Item | Mass (g) |
|---|---|
| Test model on the sting: P04 cube / P05 sphere, as printed | 1.25 / 0.86 |
| Loose accessories: P14 pulley bracket, P15 pulley, P11 brackets x2 (panel not built), 20 mm axle, as printed | 12.3 |
| M23 control panel (HOLD_not_cut_yet, not cut) | 50.6 |
| Kerf test coupon (cut first, not part of the tunnel) | 12.8 |

- **MDF_3mm folder:** this is the per-part DXF library and the 8 A3 nests for the alternative MDF build (41 pieces), plus an `acrylic_windows` subfolder (M13, M14 x2, M15) and the MDF kerf coupon.
  - The geometry is identical to READY_TO_CUT_R3.2, which was made from these nests.
  - In MDF at 0.75 g/cm3, the 41 pieces would be 1,148 g instead of 1,821 g in acrylic.
- **Check this:** `READY_TO_CUT_R3.2/CUT_LIST.csv` lists sheets 1-8 as "3 mm MDF" (folder `1_MDF_3mm`) and only the test-section sheet as clear acrylic. If those 41 pieces were in fact cut from MDF, the grand total drops to about 1,754 g.

## P04 cube mass

The cube is a 12 mm PLA cube with a 2.2 mm x 5 mm socket for the sting. Its STL volume is 1.709 cm3, the same as by hand (1728 - 19.0 mm3).

| Case | Mass (g) |
|---|---|
| **Solid** (100 % PLA) | **2.12** |
| As printed, `PRINT_SETTINGS.csv`: 0.12 mm layers, 3 walls, 20 %, top / bottom 0.8 mm | **1.25** (line 0.45 mm: 1.31) |
| As printed, plate-2 settings in the Assembly Manual: 0.16 mm, 4 walls, 60 %, top / bottom 7 / 6 layers | 1.79 (line 0.45 mm: 1.83) |
| As printed, typical slicer defaults: 2 walls, 15 % | 0.99 |
| As printed, light: 2 walls, 10 %, 0.6 mm skins | 0.87 |
| Range over 216 setting combinations (0.12-0.20 mm layers, 2-4 walls, 15-60 % infill, 0.6-1.0 mm skins, 0.40-0.45 mm line) | 0.94 - 1.83 |

**How sure:**
- The solid value is firm, within about +/-1 % (geometry plus the PLA density).
- The as-printed value depends on the slicer settings actually used, and the repo does not record them: the 3MF files carry no slicer settings.
  - With the documented settings the cube is 1.25-1.79 g, which is 25-79 % above the 1.0 g used for the calibration.
  - A 1.0 g cube is plausible only with default or light settings (2 walls, 10-15 %).
- For a known setting, the estimate is good to about +/-10 %.
- **Weigh it on a 0.01 g scale.**

**Effect on the load-cell calibration:**
- The one-point calibration (2881 counts = 1.0 g x g) scales as 1 / m. The true value is `cal = -293800 x (1.0 g / m)`, and every force and Cd scales by m / 1.0 g.
- For example, at 1.25 g the forces are 25 % higher, and at 1.79 g they are 79 % higher.
