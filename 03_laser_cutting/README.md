# 03 Laser cutting

All parts are 3 mm sheet, drawn 1:1 in millimetres. 26 part types, 45 pieces.

- `ready_to_cut_nested_sheets/`: the exact job we gave the laser. `1_MDF_3mm/` holds the eight body sheets (we cut them in red cast acrylic; "MDF" in the names is left over from an MDF version) and the test coupon, `2_CLEAR_ACRYLIC_3mm/` the clear test-section sheet, and `CUT_LIST.csv` says which part is on which sheet. Cut the coupon first.
- `one_dxf_per_part/`: one DXF per part for re-cuts or your own nesting, with `CUTTING_LIST.csv` (quantity, size and file of each part) and the kerf coupon. `clear_test_section_3mm/` has the three clear parts on their own and nested on one sheet (the same layout as `ACRYLIC_sheet_01_of_01`). In these single-part files the "FLOW ->" arrows and foot "+" marks are text, which some laser programs drop on import; the nested sheets above draw them as lines.
- `labelled_nesting_with_sheet_edges/`: the same eight body sheets as above, with the part numbers and the sheet outline added on extra layers. Handy as a printed map; don't send the label or sheet-edge layers to the laser.
- `not_cut_M23_control_panel/`: a control-panel plate we designed and never cut.
- `Laser_Cut_Parts_Guide.pdf`: every part with its number, size and where it goes (design stage R3.2).

Layers: CUT (cut through), ENGRAVE (light score: flow arrows and foot marks), LABEL_DO_NOT_CUT (part numbers, never send to the laser). Step 10 of the guide has the labelled sheet maps.
