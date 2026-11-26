# 12 Source tools

The scripts behind the drawings and documents, kept so that everything can be rebuilt or changed:

- `tools/`: DXF and nesting generator, print-plate builder, Fusion 360 export helpers, shopping-list builder, two-breadboard wire-list generator, rebuild pipeline.
- `FusionCAD_addin/`: the Fusion 360 add-in that builds the model from `02_cad/parametric_source/tunnel_spec.py`.
- `drawings/`, `manual/`: generators for the drawings and the manuals in `11_manuals_and_design_docs`.
- `Wiring/`: the wiring-guide generator. `Circuit_generator/`: the scripts that build and check the KiCad schematic.
- `Laser_Cutting/`: the per-part DXF sources in acrylic and MDF versions. `build/`: images rendered for the manuals.

Most scripts expect the original project folder layout, so paths may need adjusting.
