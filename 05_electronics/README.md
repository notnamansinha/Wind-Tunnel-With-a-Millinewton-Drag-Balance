# 05 Electronics

- `as_built_circuit/`: the circuit as built (`circuit.pdf`), the ESP32 pin-out (`pinout.pdf`), the block diagram and the firmware flowchart, with their LaTeX/CircuiTikZ sources.
- `wiring/as_built_wire_list_two_breadboards.csv`: every wire of the finished tunnel with its breadboard holes. Our top breadboard is turned round, so its columns count from right to left (Step 23 of the guide explains). If your boards sit differently, wire by pin name.
- `wiring/full_design_one_breadboard/`: the wire lists of the full design (one breadboard, with the parts we left out).
- `kicad_project/`: the KiCad project of the full design, five sheets, with the netlist, ERC report and the schematic as colour and greyscale PDFs. It includes the parts we left out (fuse, switch, PWM driver, INA219, servo); the as-built circuit above is what we wired.
- `Electronics_Manual.pdf`: the step-by-step electronics manual (design stage R3.2).
