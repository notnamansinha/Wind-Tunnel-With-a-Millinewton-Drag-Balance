# 03 Laser cutting

All parts are 3 mm sheet, drawn 1:1 in millimetres. 26 part types, 45 pieces.

- `ready_to_cut_nested_sheets/`: the exact job we gave the laser. `1_MDF_3mm/` holds the eight body sheets (we cut them in red cast acrylic; "MDF" in the names is left over from an MDF version) and the test coupon, `2_CLEAR_ACRYLIC_3mm/` the clear test-section sheet, and `CUT_LIST.csv` says which part is on which sheet. Cut the coupon first.
- `one_dxf_per_part/`: one DXF per part for re-cuts or your own nesting, with `CUTTING_LIST.csv` (quantity and size) and the kerf coupon.
- `older_nesting_R3.1/`: an earlier nesting of the same parts, kept for reference.
- `not_cut_M23_control_panel/`: a control-panel plate we designed and never cut.
- `Laser_Cut_Parts_Guide.pdf`: every part with its number, size and where it goes (design stage R3.2).

Layers: CUT (cut through), ENGRAVE (light score: flow arrows and foot marks), LABEL_DO_NOT_CUT (part numbers, never send to the laser). Step 10 of the guide has the labelled sheet maps.
