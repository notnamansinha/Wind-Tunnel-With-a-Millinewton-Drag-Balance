"""Monochrome copies of the report's LaTeX diagrams (block diagram, circuit, flowchart, ESP32 pin-out) -> images/.

The report sources in 11_Final_Report_and_Presentation/report/diagrams are only read. Each copy gets
\\PassOptionsToPackage{gray}{xcolor} on line 1 and its accent colours redefined as black, is compiled with
pdflatex (MiKTeX) and rendered to PNG at 200 dpi.  Run:  python make_bw_diagrams.py
"""
import re
import subprocess
from pathlib import Path

import fitz

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / "11_Final_Report_and_Presentation/report/diagrams"
WORK = HERE / "diagrams_bw"
WORK.mkdir(exist_ok=True)
NAMES = {"block_diagram": "S01_02_block_diagram.png", "circuit": "S17_01_circuit_as_built.png",
         "flowchart": "S19_01_firmware_flowchart.png", "pinout": "S18_02_esp32_pinout.png"}

for stem, png in NAMES.items():
    s = (SRC / (stem + ".tex")).read_text(encoding="utf-8")
    s = re.sub(r"\\definecolor\{(cB|cO|cA|ink|ink2)\}\{HTML\}\{[0-9A-Fa-f]{6}\}", r"\\definecolor{\1}{HTML}{000000}", s)
    s = "\\PassOptionsToPackage{gray}{xcolor}\n" + s
    (WORK / (stem + ".tex")).write_text(s, encoding="utf-8")
    r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", stem + ".tex"], cwd=WORK,
                       capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        print(stem, "FAILED")
        print("\n".join(l for l in r.stdout.splitlines() if l.startswith("!"))[:800])
        continue
    d = fitz.open(WORK / (stem + ".pdf"))
    pix = d[0].get_pixmap(dpi=200, alpha=False)
    pix.save(HERE / "images" / png)
    d.close()
    for ext in (".aux", ".log"):
        (WORK / (stem + ext)).unlink(missing_ok=True)
    print(png, pix.width, "x", pix.height)
