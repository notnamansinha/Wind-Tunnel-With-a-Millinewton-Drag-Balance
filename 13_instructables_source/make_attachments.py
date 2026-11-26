"""Build the downloadable files attached to the Instructable steps, in ../attachments/.

Nothing in the repo is changed: files are copied into zips. Text files have local Windows home paths replaced by
<home> so no personal folder names are published. Run: python make_attachments.py
"""
import csv
import io
import re
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE.parent / "attachments"
OUT.mkdir(exist_ok=True)

TEXT_EXT = {".ino", ".h", ".cpp", ".py", ".ini", ".txt", ".md", ".csv", ".json", ".cir", ".lib", ".log", ".toml",
            ".c", ".kicad_sch", ".kicad_pro", ".kicad_prl", ".kicad_sym", ".kicad_wks", ".net", ".rpt", ".tex"}
HOME = re.compile(r"[A-Za-z]:\\\\?Users\\\\?[^\\\"'\r\n]+?\\\\?(?=[^\\\"'\r\n]*)", re.I)
PAT = re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+[^\\/\"\r\n]+", re.I)  # whole user-folder name, spaces and apostrophes included



def clean(data: bytes, suffix: str) -> bytes:
    if suffix.lower() not in TEXT_EXT:
        return data
    try:
        s = data.decode("utf-8")
    except UnicodeDecodeError:
        return data
    s = PAT.sub(lambda m: "<home>", s)
    return s.encode("utf-8")


def add_tree(z, src: Path, arc: str, skip=("__pycache__", ".pio", ".aux", ".toc", ".out", "ENR206_Schematic.pdf")):
    files = [src] if src.is_file() else sorted(p for p in src.rglob("*") if p.is_file())
    for p in files:
        if any(s in p.parts or p.name.endswith(s) for s in skip):
            continue
        rel = p.name if src.is_file() else p.relative_to(src).as_posix()
        data = clean(p.read_bytes(), p.suffix)
        if p.name == "PRINT_SETTINGS.csv":   # as printed: every part PLA, two pressure pods
            txt = data.decode("utf-8").replace(",PETG,", ",PLA,").replace("P10,BMP280 tap pod (sealed),1,", "P10,Pressure pod (sealed),2,")
            data = txt.encode("utf-8")
        z.writestr(f"{arc}/{rel}" if arc else rel, data)


def readme(z, text):
    z.writestr("README.txt", text.strip() + "\n")


LIC_CC = """Copyright (c) 2026 Naman Kumar Sinha

Design files, drawings, images, data and documentation in this archive are licensed under the
Creative Commons Attribution-ShareAlike 4.0 International licence (CC BY-SA 4.0).
You may copy, adapt, share and build on them for any purpose, including commercially, provided you give
appropriate credit, indicate changes, and distribute your contributions under the same licence.
Full text: https://creativecommons.org/licenses/by-sa/4.0/legalcode
"""
LIC_MIT = """MIT License (applies to the source code in this archive: .ino, .h, .cpp, .py, .c, .ini, .cir)

Copyright (c) 2026 Naman Kumar Sinha

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to
permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of
the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
"""
CODE_ZIPS = ("03_", "04_", "07_")


def build(name, parts, text):
    path = OUT / name
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        readme(z, text)
        z.writestr("LICENSE.txt", (LIC_MIT + "\n" + LIC_CC) if name.startswith(CODE_ZIPS) else LIC_CC)
        for src, arc in parts:
            add_tree(z, ROOT / src, arc)
    print(f"{name:55s} {path.stat().st_size / 1e6:6.2f} MB")


LICENCE = ("Desktop suction wind tunnel - Naman Kumar Sinha, ENR206, Ahmedabad University, November 2026. As built 17 Nov 2026.\n"
           "Licence: see LICENSE.txt (designs and data CC BY-SA 4.0; source code MIT).")

build("01_Laser_Cut_Files_DXF.zip", [
    ("02_Laser_Cutting/READY_TO_CUT_R3.2", "READY_TO_CUT_nested_sheets"),
    ("02_Laser_Cutting/MDF_3mm/individual", "one_DXF_per_part/body_3mm"),
    ("02_Laser_Cutting/MDF_3mm/acrylic_windows/individual", "one_DXF_per_part/clear_test_section_3mm"),
    ("02_Laser_Cutting/MDF_3mm/CUTTING_LIST.csv", "one_DXF_per_part"),
    ("02_Laser_Cutting/MDF_3mm/acrylic_windows/CUTTING_LIST.csv", "one_DXF_per_part/clear_test_section_3mm"),
    ("02_Laser_Cutting/MDF_3mm/00_KERF_FIT_COUPON_MDF_3mm.dxf", "one_DXF_per_part"),
], f"""
{LICENCE}
LASER-CUT PARTS: 26 part types, 45 pieces, all 3 mm thick. Units: millimetres, 1:1.

READY_TO_CUT_nested_sheets/   the exact job we gave the laser: 8 body sheets + 1 clear sheet + a test coupon
  1_MDF_3mm/                  41 body pieces on 8 A3 sheets (we cut these in 3 mm RED cast acrylic; 3 mm MDF also works)
  2_CLEAR_ACRYLIC_3mm/        test-section floor M13, side walls M14 x2, lid M15 (3 mm CLEAR cast acrylic)
  CUT_LIST.csv                which parts are on which sheet
one_DXF_per_part/             one DXF per part for re-cuts or your own nesting (CUTTING_LIST.csv = qty and size)
Part numbers are NOT engraved: the Instructable (Step 10) has labelled sheet maps to name each piece.

Layers: CUT (cut through), ENGRAVE (light score: FLOW arrows, foot marks), LABEL_DO_NOT_CUT (part ID, do not send to the laser).
Cut MDF_00_TEST_COUPON_cut_first.dxf first and check the slot fit (12.2 x 3.2 mm slots take 12 x 3 mm tabs).
""")

build("02_3D_Print_Files_STL_3MF.zip", [
    ("03_3D_Printing/Print_Plates_Kobra_Neo_2", "print_plates_220x220"),
    ("03_3D_Printing/Released", "single_parts"),
    ("03_3D_Printing/PRINT_SETTINGS.csv", ""),
], f"""
{LICENCE}
3D-PRINTED PARTS: 13 designs, all printed in PLA on an Anycubic Kobra 2 Neo (220 x 220 mm bed). Units: mm, do not scale.

print_plates_220x220/PLATE_1_PLA_12_parts  P06 x2, P07 x4, P10, P11 x2, P12, P13, P14  - 0.20 mm layers, 4 walls, 60 % infill, no supports
print_plates_220x220/PLATE_2_PLA_6_parts   P03, P08, P09, P04, P05, P15                - 0.16 mm layers, 4 walls, 60 % infill, tree support (sphere only)
Both plates: 205 C nozzle, 60 C bed, 5 mm brim, fan 100 % from layer 3. In the .3mf set P08 / P15 to 100 % infill, P04 / P05 to 20 %.
single_parts/   one STL + 3MF per part.
PRINT the pressure pod P10 TWICE (one for each pressure sensor). P11 is not needed (control panel was never built).
PRINT_SETTINGS.csv lists the settings we used (everything PLA).
""")

build("03_ESP32_Firmware.zip", [
    ("05_Firmware_and_Logger/NEW_ENR206_WindTunnel", "NEW_ENR206_WindTunnel"),
    ("05_Firmware_and_Logger/NEW_ENR206_WindTunnel_PlatformIO", "NEW_ENR206_WindTunnel_PlatformIO"),
    ("05_Firmware_and_Logger/NEW_compiled_binaries/NEW_ENR206_WindTunnel.ino.merged.bin", "compiled_binary"),
], f"""
{LICENCE}
ESP32 FIRMWARE (as built). Board: ESP32 DevKit V1 (ESP32-WROOM-32, 30 pin). Serial 115200 baud.

Option A - PlatformIO (what we used):  cd NEW_ENR206_WindTunnel_PlatformIO ; pio run -t upload --upload-port <your COM port>
           (platformio.ini points src_dir at ../NEW_ENR206_WindTunnel, so keep both folders side by side)
Option B - Arduino IDE 2: open NEW_ENR206_WindTunnel/NEW_ENR206_WindTunnel.ino, board 'ESP32 Dev Module',
           libraries 'LiquidCrystal I2C' and 'Adafruit MPU6050' (the BMP180 driver bmp180.h is in the sketch folder).
Option C - no compiler: pip install esptool ; python -m esptool --chip esp32 --port <COM> write_flash 0x0 compiled_binary/NEW_ENR206_WindTunnel.ino.merged.bin
           (the binary is the 15 Nov build; the .ino has the 17 Nov fixes - prefer A or B)

SWITCH THE 12 V SUPPLY OFF before uploading or resetting: the fan runs at full speed while the ESP32 boots.
Commands: help, tare, cal <counts_per_N>, duty <pct>, stop, i2cscan, pzero, header, view csv | dash | plot
Pins: HX711 DT 33 / SCK 26 (via level converter), BMP180 #1 SDA 21 / SCL 22, BMP180 #2 SDA 16 / SCL 17,
      MPU6050 + LCD on 21/22, NTC on 35, fan tach on 27 (10 k pull-up to 3V3), GPIO34 tied to GND.
""")

build("04_Logger_Analysis_and_Raw_Data.zip", [
    ("05_Firmware_and_Logger/Logger", "logger"),
    ("12_Instructables/source/step_analysis.py", "logger"),
    ("11_Final_Report_and_Presentation/analysis/make_figures.py", "analysis"),
    ("11_Final_Report_and_Presentation/analysis/logdata.py", "analysis"),
    ("11_Final_Report_and_Presentation/analysis/results_computed.json", "analysis"),
    ("05_Firmware_and_Logger/NEW_BringUp_Tests/logs", "raw_bench_logs_15-17Nov2026"),
    ("05_Firmware_and_Logger/NEW_BringUp_Tests/NEW_test_and_calibration_results_15Nov.md", ""),
    ("05_Firmware_and_Logger/NEW_BringUp_Tests/brackets.py", "bench_tools"),
    ("05_Firmware_and_Logger/NEW_BringUp_Tests/long_log.py", "bench_tools"),
    ("05_Firmware_and_Logger/NEW_BringUp_Tests/fw_analyze.py", "bench_tools"),
    ("05_Firmware_and_Logger/NEW_BringUp_Tests/final_fw_session.py", "bench_tools"),
], f"""
{LICENCE}
LAPTOP SIDE: logger, analysis and every raw log from the bench (15-17 Nov 2026).

logger/wind_tunnel_logger.py   pip install pyserial matplotlib numpy ; python wind_tunnel_logger.py --port COM3 --plot
                               saves the 10 Hz CSV from the ESP32 and shows a live plot (close the serial monitor first)
logger/step_analysis.py        DRAG FROM YOUR OWN RUNS: python step_analysis.py data/raw_*.csv --cal <your counts per N>
                               (finds fan switches from rpm, works with the PWM pin unconnected)
logger/reduce_bracketed.py     older tool: splits by the duty column, so it needs the PWM wire
analysis/make_figures.py       recomputes every number and graph in our results from the raw logs (step method:
                               20 s before each fan switch vs 20 s starting 15 s after it). Set LOGS in analysis/logdata.py (line 17)
                               to the raw_bench_logs_15-17Nov2026 folder first.
analysis/results_computed.json every value we quote
raw_bench_logs_15-17Nov2026/   the runs used: *D3R1* (cube, 11 steps), *D3R2* + *D3R4* (sting only), *D3R3_sphere_v2*,
                               *D3R5_speed_sweep_cube_v2*, *D3_unattended_fan_on_15min*, *wiggle_CAL_state1/2* (calibration)
NEW_test_and_calibration_results_15Nov.md   our bench notebook: every fault, fix and number in order
""")

build("05_Electronics_KiCad_and_Wiring.zip", [
    ("04_Electronics/KiCad_Schematic", "KiCad_design_schematic"),
    ("12_Instructables/source/kicad_gray/ENR206_Schematic_greyscale.pdf", "KiCad_design_schematic"),
    ("12_Instructables/source/diagrams_bw/circuit.pdf", "as_built_circuit"),
    ("12_Instructables/source/diagrams_bw/circuit.tex", "as_built_circuit"),
    ("12_Instructables/source/diagrams_bw/pinout.pdf", "as_built_circuit"),
    ("12_Instructables/source/diagrams_bw/block_diagram.pdf", "as_built_circuit"),
], f"""
{LICENCE}
ELECTRONICS.
as_built_circuit/circuit.pdf     THE CIRCUIT THAT IS IN THE WORKING TUNNEL (drawn in CircuitikZ). Start here.
as_built_circuit/pinout.pdf      ESP32 DevKit V1 pins used.
as_built_circuit/block_diagram.pdf  the measurement system as blocks.
KiCad_design_schematic/          KiCad project of the full original design (4 sheets, ERC report, netlist). It also
                                 contains parts we later left out: speed knob, INA219, 2N2222 PWM driver, fuse, switch,
                                 servo, perfboard. Use it to add those features back.
""")

build("06_CAD_Fusion360_and_STEP.zip", [
    ("09_CAD_Fusion", ""),
    ("99_Source_Files/design/tunnel_spec.py", "parametric_source"),
    ("99_Source_Files/design/tunnel_spec.json", "parametric_source"),
    ("99_Source_Files/design/paper_design.py", "parametric_source"),
    ("99_Source_Files/design/paper_design.json", "parametric_source"),
    ("99_Source_Files/design/paper_design_report.md", "parametric_source"),
], f"""
{LICENCE}
CAD.
ENR206_Wind_Tunnel_R3.1.f3d   Fusion 360 assembly (File > Open > Open from my computer). It is revision R3.1: the air path
                              and every laser part are the same as built; R3.2_CHANGE_REQUEST.md lists the small R3.2 changes
                              (pressure-tap hole, FLOW arrows, pod position, clear test section, universal load-cell parts).
STEP/                         full assembly + printed parts as STEP for any CAD program.
parametric_source/            the single source of truth: tunnel_spec.py holds every dimension in mm and generated the DXF,
                              STL and drawings; paper_design.py applies the KTH thesis equations (test section -> every section).
""")

build("07_Simulations_CFD_SPICE_Wokwi.zip", [
    ("06_Simulations", ""),
], f"""
{LICENCE}
SIMULATIONS run before building.
1_Airflow_and_Fan/CFD/   our 3-D lattice-Boltzmann LES solver (Python + OpenCL, GPU), case setup and results
                         (CFD_results.json: 6.19 m/s at full fan on the 1.0 mm grid, 11.6 M cells; core uniform to 0.8 %)
2_SPICE_circuit/         ngspice / LTspice decks: fan PWM driver, tach input, NTC divider, RC filters, I2C rise times,
                         BSS138 level shifter, power inrush; out/key_numbers.txt lists every PASS / FAIL check
3_Wokwi_firmware/        Wokwi ESP32 simulation with custom mock chips (HX711 drag steps, fan tach, BMP280, INA219)
                         - written for the earlier R3.1 firmware (BMP280, knob, INA219), kept as evidence
""")


# ---------------------------------------------------------------- manuals and PDFs as single files (no zip)
def copy(src, name):
    data = (ROOT / src).read_bytes()
    (OUT / name).write_bytes(data)
    print(f"{name:55s} {len(data) / 1e6:6.2f} MB")



# ---------------------------------------------------------------- BOM with vendors (CSV)
rows = [["section", "item", "qty", "vendor", "vendor_id_or_SKU", "price_inr_31Oct2026", "link", "in_final_build", "used_for"]]
used = {"A01": "yes", "A02": "no (plastic straws used: paper swells with moisture)", "A03": "yes", "A06": "no (bench supply used)", "A07": "yes (1 of 2)", "A08": "yes (BMP180 boards received)",
        "R01": "no", "R02": "no", "R03": "no", "R04": "no", "R05": "no", "R06": "yes", "R07": "no", "R08": "no", "R09": "yes (2 of 4)",
        "R10": "no", "R11": "no", "R12": "yes (1 of 3)", "R13": "recommended (not fitted yet)", "R14": "no", "R15": "yes", "R16": "no",
        "R17": "no", "R18": "no", "R19": "yes", "R20": "yes", "R21": "yes", "R22": "yes", "R23": "yes", "R24": "yes"}
for r in csv.DictReader(open(ROOT / "99_Source_Files/tools/order/order_31oct.csv", encoding="utf-8")):
    if r["status"] == "DROPPED":
        continue
    sku = re.search(r"SKU (\w+)", r["note"])
    vid = sku.group(1) if sku else (r["link"].rsplit("/dp/", 1)[-1] if "/dp/" in r["link"] else "")
    rows.append([r["list_section"], r["item"], f'{r["qty"]} {r["unit"]}'.strip(), r["vendor"], vid,
                 r["line_total_inr"], r["link"], used.get(r["id"], "yes"), r["note"][:120]])
rows += [
    ["1 Sheet stock", "3 mm cast acrylic A3 (red body, 8 sheets + clear, 1 sheet)", "9 sheets", "University Tinkering Lab", "", "", "", "yes", "laser-cut structure"],
    ["1 Sheet stock", "PLA filament", "~150 g", "University Tinkering Lab", "", "", "", "yes", "printed parts"],
    ["2 Mechanical parts", "Plastic drinking straws, 6 mm x 200 mm", "106 (pack of 200)", "local shop", "", "", "", "yes", "honeycomb, 529 cells of 38 mm"],
    ["Equipment", "Bench DC power supply 12.0 V, 1 A limit", "1", "University lab", "", "", "", "yes", "fan + LM2596"],
]
from bom_fixes import fix as _fix_bom  # noqa: E402
rows = _fix_bom(rows)
buf = io.StringIO()
csv.writer(buf).writerows(rows)
(OUT / "00_BOM_with_vendors.csv").write_bytes(buf.getvalue().encode("utf-8"))  # csv ends lines with CR LF already
print("00_BOM_with_vendors.csv", len(rows) - 1, "rows")
