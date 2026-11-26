# CAD (Autodesk Fusion)

> **Status 3 Nov 2026: this folder is still the R3.1 model.** The R3.2 design is in `99_Source_Files/design/tunnel_spec.json` and the
> laser files are already R3.2. Still to rebuild in Fusion (see `R3.2_CHANGE_REQUEST.md`): the sealed P10 pod at X 32-66 mm (was the
> open holder), the M08 Ø2 mm tap, the second BMP280 (U10) in the balance box, no wire fan guard (R02), the new cable route; then STEP,
> renders and screenshots (the P10 / P03 / P08 / P09 STLs are already released, made from the spec on 4 Nov; re-export optional).

- `ENR206_Wind_Tunnel_R3.1.f3d` - the native Fusion model, rebuilt for R3.1 from the spec. Fusion: File -> Open -> *Open from my computer*.
  One sub-assembly per tunnel group; the user parameter `t_sheet` drives every panel thickness.
- `STEP/` - the whole assembly as STEP (any CAD program) + STEP of each printed part (the P03 / P08 / P09 STEPs here are the OLD round-hole HOLD versions - print from `03_3D_Printing/Released`).
- `Fusion_screenshots/` - genuine full-window captures of Fusion with this model open (nothing retouched).
- `Renders/` - assembly views (front, top, right, iso, exploded, close-ups incl. the force balance) and `parts/` - a 3D view of every part.
Units mm. +X = air-flow direction (inlet face at X 0), Z up, tunnel centreline at Z 120.
R3.1 balance: the 1 kg bar cell lies along Y on its side under the test section (axis Z 63.65), free end under the sting at X 319.66, fixed
end on P03 toward -Y; P13 overload stops; the sealed box is extended to Y -85 (M29 cover, M30 end plates, moved -Y M28).
