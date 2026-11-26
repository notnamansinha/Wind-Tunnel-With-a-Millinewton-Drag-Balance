# Source files (to change the design)

Never edit a generated PDF / DXF by hand. Change the source and regenerate. This folder is a working copy: run the scripts from inside it and the
outputs appear next to them (`Laser_Cutting/`, `Drawings_PDF/`, `Simulation/` ...); copy the new files into the numbered folders afterwards.
Needs Python 3.11+ with numpy, matplotlib, reportlab, pymupdf, ezdxf, rectpack, trimesh, shapely, pillow.

1. `python design/paper_design.py` - every thesis equation and the fan check -> `paper_design.json`, plots, report (reads `build/fan/pq_raw.json`).
2. `python design/tunnel_spec.py` - all geometry (reads paper_design.json) -> `tunnel_spec.json`. HOLD parts are edited here (the load cell: CELL).
3. Fusion steps need Autodesk Fusion with the bridge add-in: copy `FusionCAD_addin/` to `%APPDATA%/Autodesk/Autodesk Fusion 360/API/AddIns/FusionCAD`,
   enable it in Fusion (Utilities -> Add-Ins), then `python tools/rebuild_all.py` builds the model, exports f3d / STEP / meshes / renders and takes the screenshots.
4. `python tools/make_dxf.py` (laser + re-open check of every part and nest), `python drawings/make_simple_drawings.py` (drawings),
   `python Wiring/make_wiring_guide.py`, `python Circuit/build_circuit.py` (+ kicad-cli ERC, `Circuit/check_netlist.py`),
   `python Calibration_and_Data/performance_estimates.py`, `python Calibration_and_Data/measurement_chain.py`, `python tools/make_report.py`,
   `python tools/make_evidence_pdf.py`, `python tools/make_shopping_list.py` (reads `tools/order/order_31oct.csv`, writes the order PDF too).
5. SPICE: `06_Simulations/2_SPICE_circuit/run_all.py` (`--ngspice PATH` or env `NGSPICE_CON`). CFD: `CFD/run_cfd.py`. Firmware: `05_Firmware_and_Logger/compile_firmware.py`.
`drawings/asm_sheets.py`: R3.1 uses only its Render / exploded helpers; its other sheet functions are the superseded R2 versions.
