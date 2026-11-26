"""Speaker notes PDF: one block per slide (thumbnail + talking points) and a short viva Q&A page.

Run after make_deck_v2.py and after exporting the deck to PDF with PowerPoint:
    python make_speaker_notes.py <deck.pdf>
Writes speaker_notes/ENR206_Speaker_Notes.pdf (pdflatex from MiKTeX must be on PATH).
"""
import json
import os
import re
import subprocess
import sys

import fitz  # PyMuPDF

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "speaker_notes")
THUMBS = os.path.join(OUT, "thumbs")
os.makedirs(THUMBS, exist_ok=True)

deck_pdf = sys.argv[1]
doc = fitz.open(deck_pdf)
for i, page in enumerate(doc):
    page.get_pixmap(dpi=110).save(os.path.join(THUMBS, "s%02d.png" % (i + 1)))

points = json.load(open(os.path.join(HERE, "speaker_points.json"), encoding="utf-8"))

QA = [
    ("Why a suction tunnel and not a blower?",
     "The fan's swirl and turbulence stay downstream of the model; the inlet takes in calm room air."),
    ("Why paper straws for the honeycomb?",
     "Cells with L/D 7 and porosity 0.855 meet the thesis rule (7-10, about 0.8); cheap and easy to cut."),
    ("Why a 5 degree diffuser?",
     "Lowest risk of flow separation inside the thesis range of 5-7 degrees; the tunnel is still only 690 mm long."),
    ("Why the HX711 at gain 128?",
     "The bridge output is only microvolts for millinewtons; 24 bits at gain 128 give 3.4 uN per count."),
    ("Why two I2C buses?",
     "Both BMP180s have the fixed address 0x77, so they cannot share one bus."),
    ("Why a level shifter?",
     "The HX711 and LCD run at 5 V; the ESP32 pins are 3.3 V and not 5 V tolerant."),
    ("Why the step method instead of a single tare?",
     "The zero creeps up to 0.7 mN in minutes; comparing data under a minute apart cancels the drift."),
    ("How do you get airspeed without an anemometer?",
     "Cube and sphere as two standards with known Cd and equal area: subtracting their drags cancels the sting, giving q, then v."),
    ("Why did the pressure pair fail?",
     "BMP180 #2 reads the balance box, which leaks through its cable hole; the step was only about 0.39 of q and scattered."),
    ("How accurate is the airspeed?",
     "6.1 +/- 0.4 m/s from step scatter and textbook Cd values; up to 12 % higher if the calibration cube is 1.25 g, not 1 g."),
    ("Why is the cube's Cd constant with speed?",
     "Flow separates at the sharp front edges at every speed, so the pressure pattern and Cd do not change with Re."),
    ("What Reynolds number and blockage?",
     "Re about 4,600 for the cube at full fan; the cube blocks 2.9 % of the section (no correction applied)."),
]


def tex(s):
    s = s.replace("\\", "/")
    for a, b in (("&", r"\&"), ("%", r"\%"), ("#", r"\#"), ("_", r"\_"), ("$", r"\$"), ("~", r"\textasciitilde{}")):
        s = s.replace(a, b)
    s = s.replace("+/-", r"$\pm$").replace("^2", r"$^2$").replace("10^5", r"10$^5$")
    s = re.sub(r"(\d) x (\d)", r"\1 $\\times$ \2", s)
    s = s.replace("micronewtons", r"$\mu$N").replace(" uN", r" $\mu$N").replace("uF", r"$\mu$F")
    return s


lines = [r"""\documentclass[10pt,a4paper]{article}
\usepackage[a4paper, margin=15mm, top=14mm, bottom=16mm]{geometry}
\usepackage[T1]{fontenc}
\usepackage{tgheros}
\renewcommand{\familydefault}{\sfdefault}
\usepackage{graphicx, enumitem, xcolor, needspace, fancyhdr}
\definecolor{navy}{HTML}{1F2A44}
\setlist[itemize]{leftmargin=4mm, itemsep=1.5pt, topsep=2pt, parsep=0pt}
\setlength{\parindent}{0pt}
\pagestyle{fancy}\fancyhf{}
\fancyhead[L]{\footnotesize ENR206 wind tunnel -- speaker notes}
\fancyhead[R]{\footnotesize about 30--40 s per slide, 10 min in total}
\fancyfoot[C]{\footnotesize\thepage}
\renewcommand{\headrulewidth}{0.3pt}
\begin{document}
{\Large\bfseries\color{navy} Speaker notes: Desktop Suction Wind Tunnel\par}
\vspace{1mm}{\small Talking points for each slide, in the order to say them. The same points are in the notes pane of the .pptx.\par}
\vspace{3mm}
"""]
for p in points:
    lines.append(r"\Needspace{52mm}")
    lines.append(r"\noindent\begin{minipage}[t]{0.33\textwidth}\vspace{0pt}")
    lines.append(r"\includegraphics[width=\linewidth]{thumbs/s%02d.png}" % p["n"])
    lines.append(r"\end{minipage}\hfill\begin{minipage}[t]{0.64\textwidth}\vspace{0pt}")
    lines.append(r"{\bfseries\color{navy} Slide %d: %s}" % (p["n"], tex(p["title"])))
    lines.append(r"\begin{itemize}\small")
    for pt in p["points"]:
        lines.append(r"\item " + tex(pt))
    lines.append(r"\end{itemize}\end{minipage}\par\vspace{2mm}{\color{black!20}\hrule}\vspace{3mm}")
lines.append(r"\newpage{\Large\bfseries\color{navy} Likely viva questions\par}\vspace{3mm}")
lines.append(r"\begin{itemize}[leftmargin=0pt, label={}, itemsep=5pt]")
for q, a in QA:
    lines.append(r"\item \textbf{%s}\\ %s" % (tex(q), tex(a)))
lines.append(r"\end{itemize}")
lines.append(r"\end{document}")

src = os.path.join(OUT, "ENR206_Speaker_Notes.tex")
open(src, "w", encoding="utf-8").write("\n".join(lines))
for _ in range(2):
    r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "ENR206_Speaker_Notes.tex"],
                       cwd=OUT, capture_output=True, text=True)
print("pdflatex exit", r.returncode)
for ext in (".aux", ".log"):
    f = os.path.join(OUT, "ENR206_Speaker_Notes" + ext)
    if os.path.exists(f) and r.returncode == 0:
        os.remove(f)
