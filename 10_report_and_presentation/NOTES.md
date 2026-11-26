# 11 Final report and presentation (18 Nov 2026)

| File | What it is |
|---|---|
| `report/ENR206_Wind_Tunnel_Report.pdf` | the report, 25 pages (LaTeX source: `report/ENR206_Wind_Tunnel_Report.tex`) |
| `presentation/NEW_ENR206_Wind_Tunnel_Presentation.pptx` | **use this one** (20 Nov): 18 slides, plain academic style, talking points in the notes pane. Built by `make_deck_v2.py` |
| `presentation/speaker_notes/ENR206_Speaker_Notes.pdf` | 5 pages: slide thumbnail + talking points for every slide, then likely viva questions. Built by `make_speaker_notes.py <deck exported as PDF>` |
| `presentation/ENR206_Wind_Tunnel_Presentation.pptx` | the first deck (18 Nov), kept |
| `analysis/make_figures.py` | recomputes every number and graph from the raw logs in `05_Firmware_and_Logger/NEW_BringUp_Tests/logs/` |
| `analysis/results_computed.json` | every value quoted in the report and slides |

## Status (20 Nov 2026)
- This public copy names only the author (no student IDs).
- Team's 4 photos used (report Fig. 5, 17, 18 and title page; slide 1 and 15): `report/photos/test_section_overview.jpg`,
  `test_section_cube.jpg`, `esp32_lcd.jpg`, `force_balance.jpg` (resized, EXIF stripped). No team photo (dropped at the user's request, 20 Nov).
- Appendix A is a spec list only; no internet part images (no clear free-licence ones found).

## Rebuild
```
cd analysis && python make_figures.py                     # graphs + results_computed.json
cd report/diagrams && pdflatex block_diagram.tex && pdflatex circuit.tex && pdflatex flowchart.tex && pdflatex pinout.tex
cd report && pdflatex ENR206_Wind_Tunnel_Report.tex && pdflatex ENR206_Wind_Tunnel_Report.tex
cd presentation && python make_deck.py                    # uses img/*.png (diagram PNGs are rendered from report/diagrams/*.pdf)
```
LaTeX here is MiKTeX (installed 18 Nov 2026, per user). The `report/` folder also compiles on Overleaf as it is.

## Numbers that differ from the bench notes
The bench notes (`NEW_test_and_calibration_results_15Nov.md`) quote 6.5 m/s at full fan. Re-analysing the same logs with a fixed
step window (20 s before / 20 s after, 15 s settling, plug-in bounce merged) gives cube + sting 3.96 mN (11 steps) and
sphere + sting 1.91 mN (2 clean steps), so the two-body airspeed is **6.1 +- 0.4 m/s**. The firmware LCD constant
(V_PER_RPM = 6.5 / 3037) was left unchanged; the report explains the difference.
