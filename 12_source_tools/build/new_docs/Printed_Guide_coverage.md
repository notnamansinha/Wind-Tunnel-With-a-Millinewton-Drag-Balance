# Coverage: ENR206_R3.2_3D_Printed_Parts_Guide.pdf (37 pages)

Built by `99_Source_Files/manual/make_print_parts_id.py` (`--pdf` reuses the renders in `build/print_id_img/`).
Every page was rendered to `build/print_id_img/check/new_XX.png` (80 dpi) and looked at.

## Page list

| Page | Content |
|---|---|
| 1 | Start here: Print / Sort / Fit with page refs, files in 05_3D_Printing |
| 2 | All parts at a glance (same scale) + count check (kept from the ID guide) |
| 3 | Print plate 1: top view of the STL, every piece labelled with ID + printed height, 3D view, slicer settings, notes |
| 4 | Print plate 2: same layout |
| 5 | Print settings for each part (PRINT_SETTINGS.csv) with thumbnails and page refs |
| 6 | Printing in PLA: tips + the after-printing fit-tip index |
| 7 | Universal load-cell parts P03 / P08 (+ P09) |
| 8 | What was checked (4 Nov 2026) |
| 9 | Where every print goes (kept) |
| 10-11 | Actual-size outlines (kept) |
| 12-37 | One page per part, each followed by its dimensioned drawing: P03 12/13, P13 14/15, P08 16/17, P04 18/19, P05 20/21, P06 22/23, P07 24/25, P09 26/27, P10 28/29, P11 30/31, P12 32/33, P14 34/35, P15 36/37 |

Part pages keep the old ID-guide layout; the right column now also has PRINT IT (plate + per-part settings) and AFTER PRINTING (fit tips).

## Drawing sheets embedded (vector, `show_pdf_page`, clipped to the sheet frame)

Source: `99_Source_Files/Drawings_PDF/ENR206_R3.2_Simple_Drawings.pdf` (52 sheets). All 13 printed-part sheets:

| Sheet | Part | Guide page |
|---|---|---|
| 37 | P03 | 13 |
| 38 | P04 | 19 |
| 39 | P05 | 21 |
| 40 | P06 | 23 |
| 41 | P07 | 25 |
| 42 | P08 | 17 |
| 43 | P09 | 27 |
| 44 | P10 | 29 |
| 45 | P11 | 31 |
| 46 | P12 | 33 |
| 47 | P13 | 15 |
| 48 | P14 | 35 |
| 49 | P15 | 37 |

Checked by script: every text line of each sheet is present on its page (none clipped), no raster images, every dimension label keeps its "mm".
Not taken (non-P sheets, other agent): 1-36 and 50-52, including sheet 5 (force balance assembly, shows P03 / P08 / P13 in context).

## 05_3D_Printing/README.md

| Line(s) | Content | Page(s) |
|---|---|---|
| 1 | heading | - |
| 3 | fastest way: 2 PLA plates on the Kobra 2 Neo | 1, 3, 4 |
| 4 | plate 1 contents | 3 (also 2, legend) |
| 5 | plate 2 contents | 4 (also 2) |
| 7 | "settings and fit tips are in that folder's README" | replaced by 3-8 and the part pages |
| 9 | print Released/ files 1:1 mm; settings from PRINT_SETTINGS.csv / tunnel_spec.json | 1 (files), 5 |
| 11-25 | per-part table (what, qty, material, orientation, layer, infill, fit check) | 5; each part page, PRINT IT |
| 27 | everything released 4 Nov 2026 | 1 |
| 28-29 | P10 has no Fusion export; made by make_spec_stls.py; glued at X 32-66 mm on +Y wall | 1 (files), 28 |
| 30-31 | P03 / P08 universal: Ø5.5 mm slots, 4.5-20.5 mm, P08 -X cheek only, M4 + Ø9 mm washer, 0.35 mm to P13, 13.5 mm U | 7, 12, 16 |
| 32 | push each cell end flush | 7, 12, 16 |
| 33 | tape-shim / sand / CA or hot glue | 7, 12 |
| 34-35 | base holes, P13 stops, sting unchanged; old round-hole files: do not print | 7 |
| 36 | P09 plain plate, hot-glue the GY-521 | 7, 26 |
| 37 | drawing sheet for each part | the page after each part page (13-37) |

## 05_3D_Printing/Print_Plates_Kobra_Neo_2/README.md

| Line(s) | Content | Page(s) |
|---|---|---|
| 1 | Kobra 2 Neo bed 220 x 220 mm, height 250 mm | 3, 4 (bed dims), 6 |
| 3-5 | 2 jobs, both PLA; parts pre-oriented, 15 mm apart; load, slice, print; no rotate / scale; 1:1 mm | 1, 6 |
| 7-10 | plate settings table (layers, walls, top / bottom, infill, supports, brim, temps, fan) | 3, 4 (settings tables) |
| 12 | plate 1 = old PLATE_1_PETG geometry | 3 |
| 13 | plate 2 = old plates 2 + 3 | 4 |
| 15 | every part works in PLA | 5, 6 |
| 16 | heat-set inserts 190-200 °C, slow and square, PLA melts sooner | 6, 14 (P13), 24 (P07) |
| 17 | PLA softens 55-60 °C: no hot car / sun | 6 |
| 18 | glue CA or epoxy | 6 |
| 20 | merged STL = one setting | 6 |
| 21 | 4 walls fill P10 walls solid (airtight) | 6, 28 |
| 22 | 60 % infill; P08 / P15 want 100 % | 6, 16, 36 |
| 23 | 0.16 mm compromise on plate 2 | 4, 6 |
| 24 | per-part settings via .3mf (P08 / P15 100 %, P04 / P05 20 %) | 4, 6 |
| 26-27 | printability checked: flat on Z 0, 15 mm gaps, 67 mm max | 6 |
| 28 | plate 1 supports off, bridges (P10 roof 22 mm, P13 / P14 holes) | 3, 6 |
| 29 | brim 7 mm max; 5 mm on P14; P13 optional | 3, 6, 34 |
| 30 | min layer time ~8 s for P14 arms | 3, 6, 34 |
| 31-32 | P05 tree supports; blocker or 2.2 mm drill for P04 / P05 sockets | 4, 6, 18, 20 |
| 33 | P03 / P08 slots bridge 5.5 mm, no support | 4 |
| 34 | bed 220 x 220 mm (or 250 x 220 mm listed): both fit | 6 |
| 36-37 | .3mf per-object; split commands in Anycubic Slicer Next / Orca / PrusaSlicer | 1, 6 |
| 39 | layout PNGs: top view with names and heights | 3, 4 (replace the PNGs) |
| 41 | what was checked, 4 Nov, against READY_TO_CUT_R3.2 | 8 |
| 42-43 | all parts match the spec within 0.005 mm; plates only rotated / moved | 8 |
| 44-45 | P07 vs lid M15 / wall M14 | 8 |
| 46-47 | P06 / P12 vs lid ports | 8 |
| 48-49 | P13 vs M02, saddles, hex-key holes Z 53.3 mm | 8 |
| 50-54 | P14 / P15 / P04 / P05: 70 mm, Z 155 / 120 mm, 0.75 mm, 21 mm, 28 mm | 8 |
| 55-59 | P10 vs M08 tap, cavity, glue rim, J1 flange, BMP280 fit | 8 |
| 61 | after printing heading | 6 (index) |
| 62-63 | P12 tape wrap, Ø18 mm cap seals | 32, 6 |
| 64 | P06 centring with a Ø6 mm drill shank | 22, 6 |
| 65 | glue CA / epoxy; acrylic cement does not bond PETG | 6 |
| 66 | measure lid; sand P12 stem if under 3.0 mm | 32, 6 |
| 67 | P13 inserts gently; 2.9 mm wall | 14, 6 |
| 68-70 | P14 lips tight; file the outer faces | 34, 6 |
| 71-73 | P10: J1 +Y middle bolt before gluing (7 mm of room) | 28, 6 |
| 74 | wires 1.66 mm OD or less, soldered, no Dupont | 28, 6 |
| 75 | foam tape on the board's back, chip facing the tap | 28, 6 |
| 76 | calibration mass under ~20 mm tall | 34, 6 |
| 77-78 | models fitted with the lid off; sting through the Ø8 mm floor hole | 18, 20, 6 |
| 80-81 | universal parts fit any 1 kg bar cell 80 x 12.7 x 12.7 mm | 7 |
| 82-83 | slots, not holes | 7, 12, 16 |
| 84-85 | M4 + Ø9 mm washer; see light between head and post | 7, 16 |
| 86-87 | cell ends flush (P03 cable end, P08 free end) | 7, 12, 16 |
| 88-89 | looser U: tape / sand / CA | 7, 12 |
| 90-91 | unchanged items; DXFs identical 72 / 72 | 7 |
| 92 | P09 plain plate | 7, 26 |
| 94-97 | P10 STL from spec CSG (box minus cavity minus Ø4 mm hole); single_parts copy | 1 |
| 99 | generator make_print_plates.py | 1 |

## PRINT_SETTINGS.csv

All 13 rows, page 5 (one table row each) and the PRINT IT box of each part page.
Columns: part, name, qty, orientation, layer_mm, walls, infill, supports, fit -> page 5 (fit text with mm added).
status (MAKE for all) -> page 1 "all 13 released". material (PETG / PLA) -> page 5 note: PLA for every part.

## Plate layout PNGs

Title, bed 220 x 220 mm outline, top view, every part's ID and height -> pages 3 and 4 (rendered from the plate STLs with trimesh,
each piece matched to `single_parts/plate_manifest.json` by its bounding box, max error 0.05 mm).

## Build Guide (01_START_HERE/ENR206_R3.2_Build_Guide.pdf), printing content

| Build Guide | Content | Page(s) |
|---|---|---|
| p1, progress row 3 | 3D print: released, 2 PLA plates, P03 / P08 universal | 1, 3, 4, 7 |
| p2, "Printed parts" column | which prints go in which section | 9 and each part page (WHERE IT GOES) |
| p17, section 3 table | part, what, qty, material, status | 5 and part pages |
| p18, fasteners F04, F06, F07, F08 | M3 x 8 mm + M3 x 6 mm inserts (P07); M3 x 12 mm to M02 (P03 x4, P13 x2); cell screws through the slots; stop screws + inserts (P13) | 24, 12, 14, 16, 6 |
| p24, 4.6 step 3 | P07 glued flush; inserts with a soldering iron | 24 |
| p26, 4.8 steps 1-3 + note | P03 / P13 to M02; cell flush; stop screws 0.1 mm with 80 gsm paper; universal note | 12, 14, 16, 7 |
| p27, 4.9 step 3 | J1 +Y middle screw head upstream | 28 |
| p27, 4.9 step 7 | sting Ø2 mm x 48 mm, CA on its bottom 5 mm in P08 | 16 |
| p29, 4.11 steps 1, 3 | P10 at X 32-66 mm, airtight bead, foam tape, seal wire hole; P06 / P12 on the lid | 28, 22, 32 |
| p53, test B2 | force calibration with P14 / P15, 0.1-5 g masses | 34 |

## Dropped, and why

- Layout PNG part colours and X / Y axis tick numbers: the new top views are to scale with the bed outline, 220 mm dims and the X 0, Y 0 corner; positions read the same.
- README pointers ("settings and fit tips are in that folder's README", "drawing sheet in 03_Drawings/ ... sheet index on its cover"): obsolete once everything is in this PDF.
- CSV / Build Guide per-row status column: every part is MAKE / print, so page 1 says "all 13 released" once.
- Build Guide caveat that its CAD pictures come from the R3.1 model (old BMP280 holder): not true of this guide, whose pictures come from the R3.2 spec.
- Build Guide assembly-only details (cell label arrow toward +X, saddle glue order, re-setting the stops with a 2.5 mm hex key): assembly manual steps C4 / C5, and the hex-key note is on the embedded P13 sheet (page 15).
- `plate_manifest.json`: a generator data file; used by the script, not described to the reader.

## Conflicts found (not resolved in the design files)

1. Material: PRINT_SETTINGS.csv, the 05_3D_Printing README table, Build Guide section 3 ("PETG unless noted") and the drawing sheets (MATERIAL PETG, "3D print in PETG") say PETG for 10 parts. The plates README says PLA only (team has only PLA, 4 Nov 2026). The guide follows PLA. Page 5 and each drawing page header say so.
2. P10 BMP280 orientation: plates README says foam tape on the board's back, chip FACING the tap. Drawing sheet 44 (spec text) says chip AWAY from the tap. Build Guide 4.11 says "centred in the pod". The guide follows the README (the later fit-check note), but the embedded sheet on page 29 still says the opposite.
3. J1 +Y middle bolt: README offers "head downstream, nut upstream" as an equal alternative. Build Guide 4.9 says head upstream leaves 3.5 mm to the pod but only 1.8 mm with the nut there. The guide gives head upstream first and the README alternative in brackets.
4. Note text inside the drawing sheets lacks mm in places (titles "Model B - sphere Ø13.541", "Calibration pulley Ø24"; notes like "Ø2 rod", "socket Ø2.2 x 5", "Ø11.8 in a Ø12 hole", "Groove Ø20", "Z 120"). Every dimension label on the sheets has mm. The sheets are embedded unchanged.
5. README says the drawings are in `03_Drawings/`; the sheets come from `99_Source_Files/Drawings_PDF/`.
6. Names: P12 is "Anemometer port plug" (CSV, drawing), "Port plug" (old ID guide), "Lid port plug" (Build Guide). The guide now uses "Anemometer port plug" everywhere. P05 is Ø13.541 (CSV) / Ø13.54 mm (drawing) / Ø13.5 mm (guide): rounding only.
