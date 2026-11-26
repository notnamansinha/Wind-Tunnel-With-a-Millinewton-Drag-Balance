# 04 3D printing

13 different parts, P03 to P15, 19 pieces in all (17 without the optional P11). All PLA.

- `print_plates_220x220/`: the two plates we printed on an Anycubic Kobra 2 Neo. Use the 3MF files: each part is a separate object, so you can give P08, P10 and P15 100 % infill. The plate STLs are single merged meshes. The `single_parts/` folder inside holds only the plate manifest and a duplicate of the P10 pod.
- `single_parts/`: every part on its own, as STL and 3MF, in the position it sits in the tunnel, not the print position. If you print from these, lay each part as it lies on the plates: P08 and P14 bridge-down, P12 cap-down, P10 open side down. Print the pressure pod P10 twice.
- `PRINT_SETTINGS.csv`: our per-part design settings (layer height, walls and infill differ in places). The plate settings in Step 11 of the guide, and the table in its first picture, are what we actually printed.
- `3D_Printed_Parts_Guide.pdf`: what each part is and where it goes (design stage R3.2).
