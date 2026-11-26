# 02 CAD

**Read this first.** The Fusion 360 model, the assembly STEP and the full part drawings are the earlier R3.1 model. They still show the round-hole P03 and P08, the open P10 holder and the P09 "HOLD" part, and some files are marked `HOLD_do_not_print`. For making parts, always use `03_laser_cutting` (DXF) and `04_3d_printing` (STL and 3MF); those were generated from `parametric_source/tunnel_spec.py` and match the tunnel we built.

- `ENR206_Wind_Tunnel_R3.1.f3d`: the Fusion 360 model of the whole tunnel (R3.1).
- `STEP/`: the assembly as one STEP file, and the printed parts as STEP files (R3.1; ignore the `HOLD_do_not_print` ones and `P10_BMP280_holder.step`).
- `parametric_source/`: `tunnel_spec.py` holds every dimension (run it to write `tunnel_spec.json`); `paper_design.py` holds the KTH thesis equations and our loss model (Steps 3 and 4 of the guide) and reads the digitised fan curve from `build/fan/`. `ELECTRICAL_NOTES.md` and `electrical_connections.csv` describe the design-stage electronics (12 V adapter, BMP280s); for the build, follow the guide.
- `drawings/`: the simple drawings, generated from the spec, and the full 52-sheet part drawings (mostly R3.1; parts marked HOLD there were changed or never made).
- `R3.2_CHANGE_REQUEST.md` and `NOTES_from_project_folder.md`: our internal design notes from that stage, kept for the record. Some paths in them point to folders of our project that are not in this repository.

All dimensions in millimetres.
