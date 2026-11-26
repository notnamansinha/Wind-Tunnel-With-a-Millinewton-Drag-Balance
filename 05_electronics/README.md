# 05 Electronics

- `as_built_circuit/`: the circuit as built (`circuit.pdf`), the ESP32 pin-out (`pinout.pdf`), the block diagram and the firmware flowchart, with their LaTeX/CircuiTikZ sources.
- `wiring/as_built_wire_list_two_breadboards.csv`: every wire of the finished tunnel (W1 to W45, plus C1, R3, R6, C4, the NTC and the load-cell solder joints) with its breadboard holes, the same rows as the wire table in Step 23 of the guide. Our top breadboard is turned round, so its columns count from right to left (Step 23 explains). If your boards sit differently, wire by pin name using the From and To columns.
- `wiring/older_design_lists/`: wire lists from the design stage, for reference only. They include the parts we left out (DC jack, perfboard, INA219, PWM driver, speed knob) and use another wire numbering, so don't wire from them.
- `kicad_project/`: the KiCad project of the full design, five sheets, with the netlist, ERC report and the schematic as colour and greyscale PDFs. It includes the parts we left out (fuse, switch, PWM driver, INA219, servo); the as-built circuit above is what we wired.
- `Electronics_Manual.pdf`: the step-by-step electronics manual (design stage R3.2).
