# Laser-Cut Parts Guide - coverage checklist

PDF: `02_Laser_Cutting/ENR206_R3.2_Laser_Cut_Parts_Guide.pdf` (81 pages). Made by `99_Source_Files/manual/make_laser_parts_guide.py`.

## 1. Sheets in READY_TO_CUT_R3.2/CUT_LIST.csv

| File | Pieces | Parts | Page |
|---|---|---|---|
| 1_MDF_3mm/MDF_00_TEST_COUPON_cut_first.dxf | 1 | test coupon | 77 (re-cut), 4 (overview) |
| 1_MDF_3mm/MDF_sheet_01_of_08.dxf | 3 | M02x1 M04x1 M30x1 | 5 |
| 1_MDF_3mm/MDF_sheet_02_of_08.dxf | 2 | M01x1 M03x1 | 6 |
| 1_MDF_3mm/MDF_sheet_03_of_08.dxf | 4 | M05x2 M19x1 M22x1 | 7 |
| 1_MDF_3mm/MDF_sheet_04_of_08.dxf | 4 | M05x1 M06x1 M08x1 M28x1 | 8 |
| 1_MDF_3mm/MDF_sheet_05_of_08.dxf | 6 | M04x1 M10x2 M16x1 M21x1 M29x1 | 9 |
| 1_MDF_3mm/MDF_sheet_06_of_08.dxf | 9 | M09x4 M11x2 M12x1 M17x1 M20x1 | 10 |
| 1_MDF_3mm/MDF_sheet_07_of_08.dxf | 6 | M08x1 M16x1 M17x1 M18x1 M25x1 M30x1 | 11 |
| 1_MDF_3mm/MDF_sheet_08_of_08.dxf | 7 | M07x2 M12x3 M20x1 M28x1 | 12 |
| 2_CLEAR_ACRYLIC_3mm/ACRYLIC_sheet_01_of_01.dxf | 4 | M13x1 M14x2 M15x1 | 13 |

Every sheet map is drawn from its DXF; the script asserts that the pieces found on each sheet equal CUT_LIST.csv.

## 2. Parts (CUTTING_LIST.csv, MDF + acrylic windows) and their instances (tunnel_spec.json)

| ID | Name | Qty | Sheets | Part page | Drawing page | Instances (red rings on the where-picture) |
|---|---|---|---|---|---|---|
| M01 | Base segment A | 1 | MDF 2 | 23 | 24 | M01 Base segment A |
| M02 | Base segment B | 1 | MDF 1 | 25 | 26 | M02 Base segment B |
| M03 | Base segment C | 1 | MDF 2 | 27 | 28 | M03 Base segment C |
| M04 | Base splice plate | 2 | MDF 1, MDF 5 | 29 | 30 | M04 Splice X200; M04 Splice X520 |
| M05 | Flange 140 (settling / contraction) | 3 | MDF 3, MDF 4 | 31 | 32 | M05 settling inlet; M05 settling outlet; M05 contraction inlet |
| M06 | Inlet retainer frame | 1 | MDF 4 | 33 | 34 | M06 Inlet retainer |
| M07 | Settling chamber top / bottom | 2 | MDF 8 | 35 | 36 | M07 Settling top; M07 Settling bottom |
| M08 | Settling chamber side | 2 | MDF 4, MDF 7 | 37 | 38 | M08 Settling side +Y; M08 Settling side -Y |
| M09 | Straw corner stop | 4 | MDF 6 | 39 | 40 | M09 Corner stop -B; M09 Corner stop -T; M09 Corner stop +B; M09 Corner stop +T |
| M10 | Contraction top / bottom | 2 | MDF 5 | 41 | 42 | M10 top; M10 bottom |
| M11 | Contraction side | 2 | MDF 6 | 43 | 44 | M11 side +Y; M11 side -Y |
| M12 | Flange 70 (test section joints) | 4 | MDF 6, MDF 8 | 45 | 46 | M12 contraction outlet; M12 test inlet; M12 test outlet; M12 diffuser inlet |
| M13 | Test section floor | 1 | acrylic | 47 | 48 | M13 Test floor |
| M14 | Test section side wall | 2 | acrylic | 49 | 50 | M14 Test side +Y (window); M14 Test side -Y |
| M15 | Test section removable lid (window) | 1 | acrylic | 51 | 52 | M15 Test lid |
| M16 | Diffuser top / bottom | 2 | MDF 5, MDF 7 | 53 | 54 | M16 top; M16 bottom |
| M17 | Diffuser side | 2 | MDF 6, MDF 7 | 55 | 56 | M17 side +Y; M17 side -Y |
| M18 | Flange 98.99 (diffuser exit) | 1 | MDF 7 | 57 | 58 | M18 diffuser exit |
| M19 | Saddle - settling chamber (S1) | 1 | MDF 3 | 59 | 60 | M19 Saddle S1 |
| M20 | Saddle - test section (S2 / S3) | 2 | MDF 6, MDF 8 | 61 | 62 | M20 Saddle S2; M20 Saddle S3 |
| M21 | Saddle - diffuser (S4) | 1 | MDF 5 | 63 | 64 | M21 Saddle S4 |
| M22 | Saddle - fan (S5) | 1 | MDF 3 | 65 | 66 | M22 Saddle S5 |
| M25 | Fan mounting plate | 1 | MDF 7 | 67 | 68 | M25 Fan plate |
| M28 | Balance box side | 2 | MDF 4, MDF 8 | 69 | 70 | M28 Balance box side +Y; M28 Balance box side -Y (moved) |
| M29 | Balance box cover (-Y extension) | 1 | MDF 5 | 71 | 72 | M29 Balance box cover |
| M30 | Balance box end plate | 2 | MDF 1, MDF 7 | 73 | 74 | M30 Box end plate S2 side; M30 Box end plate S3 side |
| M23 | Control panel - NOT CUT YET (HOLD) | 1 | HOLD (not in the job) | 75 | 76 | M23 Control panel |

## 3. Drawing set `99_Source_Files/Drawings_PDF/ENR206_R3.2_Simple_Drawings.pdf` (52 sheets)

| Sheet | DWG | Title | Page in this guide |
|---|---|---|---|
| 1 | ENR206-R32-000 | Cover - how to use these drawings | 15 |
| 2 | ENR206-R32-GA | Whole tunnel - side and top views | 16 |
| 3 | ENR206-R32-EX | Exploded assembly with item balloons | 17 |
| 4 | ENR206-R32-SN | Where the sensors go | 18 |
| 5 | ENR206-R32-DT | Close-ups: balance, lid, inlet, fan, pressure pod | 19 |
| 6 | ENR206-R32-BOM | Parts list (1/2) | 20 |
| 7 | ENR206-R32-BOM | Parts list (2/2) | 21 |
| 8 | ENR206-R32-SEQ | Build order | 22 |
| 9 | M01 | Base segment A | 24 |
| 10 | M02 | Base segment B | 26 |
| 11 | M03 | Base segment C | 28 |
| 12 | M04 | Base splice plate | 30 |
| 13 | M05 | Flange 140 (settling / contraction) | 32 |
| 14 | M06 | Inlet retainer frame | 34 |
| 15 | M07 | Settling chamber top / bottom | 36 |
| 16 | M08 | Settling chamber side | 38 |
| 17 | M09 | Straw corner stop | 40 |
| 18 | M10 | Contraction top / bottom | 42 |
| 19 | M11 | Contraction side | 44 |
| 20 | M12 | Flange 70 (test section joints) | 46 |
| 21 | M13 | Test section floor | 48 |
| 22 | M14 | Test section side wall | 50 |
| 23 | M15 | Test section removable lid (window) | 52 |
| 24 | M16 | Diffuser top / bottom | 54 |
| 25 | M17 | Diffuser side | 56 |
| 26 | M18 | Flange 98.99 (diffuser exit) | 58 |
| 27 | M19 | Saddle - settling chamber | 60 |
| 28 | M20 | Saddle - test section | 62 |
| 29 | M21 | Saddle - diffuser | 64 |
| 30 | M22 | Saddle - fan | 66 |
| 31 | M23 | Control panel | 76 |
| 32 | M24 | Sting rod Ø2 x 48 | 78 |
| 33 | M25 | Fan mounting plate | 68 |
| 34 | M28 | Balance box side | 70 |
| 35 | M29 | Balance box cover (-Y extension) | 72 |
| 36 | M30 | Balance box end plate | 74 |
| 37 | P03 | Load-cell pedestal (fixed end) | not here: P-part sheet, folded into the Printed Parts ID Guide by the other agent |
| 38 | P04 | Model A - cube 12 mm | not here: P-part sheet, folded into the Printed Parts ID Guide by the other agent |
| 39 | P05 | Model B - sphere Ø13.541 | not here: P-part sheet, folded into the Printed Parts ID Guide by the other agent |
| 40 | P06 | Probe port collar | not here: P-part sheet, folded into the Printed Parts ID Guide by the other agent |
| 41 | P07 | Lid screw block | not here: P-part sheet, folded into the Printed Parts ID Guide by the other agent |
| 42 | P08 | Sting clamp (cell free end) | not here: P-part sheet, folded into the Printed Parts ID Guide by the other agent |
| 43 | P09 | MPU6050 mount plate | not here: P-part sheet, folded into the Printed Parts ID Guide by the other agent |
| 44 | P10 | BMP280 tap pod (sealed) | not here: P-part sheet, folded into the Printed Parts ID Guide by the other agent |
| 45 | P11 | Control panel bracket | not here: P-part sheet, folded into the Printed Parts ID Guide by the other agent |
| 46 | P12 | Anemometer port plug | not here: P-part sheet, folded into the Printed Parts ID Guide by the other agent |
| 47 | P13 | Overload-stop frame | not here: P-part sheet, folded into the Printed Parts ID Guide by the other agent |
| 48 | P14 | Calibration pulley bracket | not here: P-part sheet, folded into the Printed Parts ID Guide by the other agent |
| 49 | P15 | Calibration pulley Ø24 | not here: P-part sheet, folded into the Printed Parts ID Guide by the other agent |
| 50 | R01 | Arctic P12 Pro fan (envelope) | 79 |
| 51 | R03 | Load cell 1 kg bar 80 x 12.7 x 12.7 (owned) | 80 |
| 52 | R07 | LCD 1602 + I2C backpack (owned) envelope | 81 |

All embedded sheets are vector (pymupdf show_pdf_page, clipped to the drawing frame, about 67 % of A3).

## 4. READ_ME_FIRST, 04 README, DXF check, part maps, Build Guide laser sections, assembly manual

| Source item | Where in this guide |
|---|---|
| README / READ_ME: give the shop only READY_TO_CUT_R3.2 (zip) | p. 77 |
| README: build choice table (all-acrylic 26 parts / 45 pieces / 9 sheets vs MDF 23 / 41 + 3 / 4 acrylic) | p. 1 (counts), p. 77 (Acrylic_3mm = alternative build) |
| README / READ_ME: nests use 400 x 297 of A3, fit a 400 x 300 bed | p. 77, every sheet page |
| README step 1 / READ_ME ORDER 1 / Build Guide 2.1: kerf coupon, 3.2 slot, 3.4 hole (M3), 4.3 hole (M4), change kerf offset not DXF | p. 77 |
| README step 2 / READ_ME layers: CUT red, ENGRAVE blue, never LABEL_DO_NOT_CUT / SHEET_EDGE_DO_NOT_CUT | p. 77 |
| README: ENGRAVE text may be ignored by laser software -> mark by hand; foot + marks transferred to the underside | p. 77, p. 23 |
| README step 3: individual/ = 1:1 DXF per part for re-cuts; CUTTING_LIST says qty + nest sheet | p. 77, each part page (file + sheet) |
| README step 4 / DXF_REOPEN_CHECK.txt: all DXFs re-opened and OK | p. 77 |
| README step 5 (R3.1): M02 carries 4 + 2 holes for P03 / P13; M29 / M30 new; M23 HOLD not in nests | p. 25, p. 71, p. 73, p. 75 |
| README: straws not laser cut (529 straws 6 x 200, cut to 38 mm, 5 per straw, 106 straws, 23 x 23, tape) | p. 77 |
| READ_ME: all dimensions mm, files 1:1, do not scale; cut each sheet once; PDF copies only if the DXF fails; part maps not for cutting | p. 77, p. 4 |
| READ_ME MATERIAL: 8 MDF A3 + coupon offcut 100 x 60; acrylic A3 or offcut 340 x 240; 41 + 4 (+1 coupon) | p. 1, p. 77, sheet pages |
| READ_ME: do the engrave on MDF (arrows for M08, base plates, lid), else pencil FLOW -> | p. 77 |
| READ_ME: order inside every file engrave -> holes -> outlines | p. 77 |
| READ_ME ORDER 2-3: MDF sheets 1-8, acrylic sheet (film on) | p. 77, sheet pages |
| READ_ME CHECK AFTER IMPORT: coupon 90 x 45, sheet 1 M02 320 x 240, parts inside x 0-400 / y 0-297 | p. 77, sheet pages |
| READ_ME AFTER CUTTING: write ID in pencil + count (part maps) | p. 1, sheet pages (tick boxes) |
| READ_ME look-alikes: M07 vs M08, M10 vs M11, M16 vs M17, M05 = M06; acrylic M14 / M13 / M15 | p. 2, part pages M05-M17, sheet notes |
| READ_ME SHEET BY SHEET table (file, material, offcut, parts) | p. 1 (parts per sheet), each sheet page (CUT JOB: material, shapes) |
| READ_ME: NOT IN THIS JOB M23; straws, net, prints not laser cut | p. 75, p. 77 |
| READ_ME page 2: what each sheet looks like | p. 4 |
| PART_MAPS_all_sheets.pdf (10 pages: coupon + 9 sheets with IDs) | p. 4 + sheet pages 5-13 |
| Build Guide p3: build choice MDF + all-acrylic test section (4 Nov); 41 MDF on 8 sheets + 4 acrylic on 1 | p. 1 |
| Build Guide p3: what to take to the lab (zip only, MDF files, acrylic file, read-me, part maps, PDF copies, re-cut from MDF_3mm/individual) | p. 77 |
| Build Guide p3: sheets from the lab (8 MDF A3 + 1 spare; 1 acrylic A3 + spare) | p. 77 |
| Build Guide p3: tools (calipers, pencil, bag per section) | p. 77 (calipers), p. 1 (pencil), p. 14 (bags) |
| Build Guide p3: laser settings (1:1 mm, left 400 x 297, CUT / ENGRAVE, IDs not in cut files, order, film on acrylic) | p. 77, p. 1 |
| Build Guide p4 (step 2.1): coupon, slots 3.0-3.4, holes 3.2-8.0, thickness, kerf offset | p. 77 |
| Build Guide p5-13 (steps 2.2-2.10): one page per sheet with parts table + 3 tick boxes | sheet pages 5-13 |
| Build Guide p14-16 (step 2.11): every laser part, size, qty, material | p. 2, part pages |
| Build Guide p16 (step 2.12): count 41 + 4; ID in pencil on hidden face; sort into bags | p. 1, p. 14 |
| Build Guide p16: M08 hole + FLOW arrow downstream, hole 16 mm from J1 end, do not sand | p. 37 |
| Build Guide p16: M28 cable hole: +Y used, tape the -Y one | p. 69 |
| Build Guide p16: M23 not cut yet, HOLD file path, cut from spare MDF later | p. 75 |
| Assembly manual parts index (step per part) + A1 six bags | each part page (step), p. 14 |

## 5. Dropped or changed (with reason)

- Build Guide p13 'an A4 sheet ... is enough' for the acrylic: dropped, it is wrong (the acrylic nest spans 7-334 x 12-231 mm, A4 is 297 x 210 mm). The guide says: A3 or an offcut of at least 340 x 240 mm (READ_ME_FIRST value).
- Build Guide 'sort into 8 bags' replaced by the assembly manual's 6 bags (A1, 5 Nov, newer); same pieces.
- Drawing title-block 'SCALE' values no longer apply (sheets reduced from A3 to about 67 %): stated on every drawing page.
- Laser power / speed values: none in any source (they depend on the lab's laser), so none given.
- Acrylic_3mm/ (all-acrylic alternative build) nests and cutting list: not drawn (not the chosen build); one line on the re-cut page.
- P-part drawing sheets 37-49: not here by design (other agent's printed-parts guide).

## 6. Conflicts found between sources

- Acrylic material: Build Guide p13 says an A4 sheet is enough; READ_ME_FIRST says A3 or an offcut 340 x 240 mm; the DXF needs 334 x 231 mm. A4 is too small.
- Drawing sheets 9-36 title blocks give MATERIAL '3 mm clear cast acrylic' for every M part (acrylic build); the chosen build cuts all but M13-M15 from 3 mm MDF (CUTTING_LIST.csv). Flagged on every M-part drawing page.
- ENGRAVE layer: 04 README says 'ENGRAVE is optional'; READ_ME_FIRST says 'Please DO it on the MDF'. Guide follows READ_ME_FIRST (engrave, or pencil FLOW -> before removing the pieces).
- M29 narrow tongue: drawing sheet 35 dimension says 67 mm (spec simple_dims label), the outline / DXF is 66.4 mm (x 3.3 to 69.7). Guide uses 66.4 mm.
- Printed parts: drawing sheets 37-48 say PETG; the team has only PLA (assembly manual says PLA). Not a laser item; noted for the other agent.
- M20 step: assembly-manual parts index says C7, the Part A pages also fit it dry in A11; guide gives 'A11 (dry fit), C7'.
