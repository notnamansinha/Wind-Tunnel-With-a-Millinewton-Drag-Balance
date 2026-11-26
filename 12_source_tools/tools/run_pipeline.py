"""Re-run every generator in the order of the R3.1 change request (section 4) and log each step's exit code and last lines.

  python tools/run_pipeline.py [--fusion] [--kicad PATH] [--skip STEP ...]

Order: paper_design -> tunnel_spec -> (Fusion rebuild_all, only with --fusion: needs Fusion + the bridge running)
-> make_dxf -> drawings (source sheets for the part guides) -> build_circuit + kicad-cli ERC / netlist / PDF + check_netlist
-> SPICE run_all -> performance_estimates -> measurement_chain -> firmware compile -> logger tests -> shopping list
-> the 7 PDFs (11 Nov 2026 layout): manual/step_images.py pictures, then report, calculations, 1 assembly,
   2 electronics, 3 test and calibration manuals (01_START_HERE), laser guide (02_Laser_Cutting), print guide (03_3D_Printing).
The old R3.1 report / evidence / build-guide / wiring-guide generators are in _Archive_old_versions.zip.
Log: build/pipeline_log.txt
"""
import argparse
import datetime as dt
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
KICAD_DEFAULT = Path.home() / "Downloads" / "ENR206_tools" / "kicad10" / "bin" / "kicad-cli.exe"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fusion", action="store_true", help="also run tools/rebuild_all.py (Fusion must be running with the FusionCAD bridge)")
    ap.add_argument("--kicad", default=os.environ.get("KICAD_CLI", str(KICAD_DEFAULT)), help="kicad-cli executable (or env KICAD_CLI)")
    ap.add_argument("--skip", nargs="*", default=[], help="step names to skip")
    a = ap.parse_args()
    C = ROOT / "Circuit"
    steps = [("paper_design", [PY, "design/paper_design.py"]), ("tunnel_spec", [PY, "design/tunnel_spec.py"])]
    if a.fusion:
        steps.append(("fusion_rebuild_all", [PY, "tools/rebuild_all.py"]))
    steps += [("make_dxf", [PY, "tools/make_dxf.py"]), ("drawings", [PY, "drawings/make_simple_drawings.py"]),
              ("build_circuit", [PY, "Circuit/build_circuit.py"]),
              ("kicad_erc", [a.kicad, "sch", "erc", "--severity-all", "-o", str(C / "ENR206_ERC.rpt"), str(C / "ENR206_Circuit.kicad_sch")]),
              ("kicad_netlist", [a.kicad, "sch", "export", "netlist", "-o", str(C / "ENR206_Netlist.net"), str(C / "ENR206_Circuit.kicad_sch")]),
              ("kicad_pdf", [a.kicad, "sch", "export", "pdf", "-o", str(C / "ENR206_Schematic.pdf"), str(C / "ENR206_Circuit.kicad_sch")]),
              ("check_netlist", [PY, "Circuit/check_netlist.py"]),
              ("spice_run_all", [PY, "Simulation/SPICE/run_all.py"]),
              ("performance_estimates", [PY, "Calibration_and_Data/performance_estimates.py"]),
              ("measurement_chain", [PY, "Calibration_and_Data/measurement_chain.py"]),
              ("firmware_compile", [PY, "Firmware/compile_firmware.py"]),
              ("logger_tests", [PY, "Logger/test_logger.py"]),
              ("shopping_list", [PY, "tools/make_shopping_list.py"]),
              ("manual_pictures", [PY, "manual/step_images.py"]),
              ("project_report", [PY, "manual/make_report.py"]), ("calculations", [PY, "manual/make_calcs.py"]),
              ("assembly_manual", [PY, "manual/make_assembly_manual.py", "--render"]),
              ("electronics_manual", [PY, "manual/make_electronics_manual.py", "--render"]),
              ("electronics_manual_pdf", [PY, "manual/make_electronics_manual.py"]),
              ("electronics_manual_new", [PY, "manual/make_electronics_manual_new.py", "--render"]),
              ("electronics_manual_new_pdf", [PY, "manual/make_electronics_manual_new.py"]),
              ("test_manual", [PY, "manual/make_test_manual.py", "--render"]),
              ("laser_guide", [PY, "manual/make_laser_parts_guide.py"]), ("print_guide", [PY, "manual/make_print_parts_id.py"])]
    log = ["# R3.2 pipeline run %s" % dt.datetime.now().isoformat(timespec="seconds")]
    bad = 0
    for name, cmd in steps:
        if name in a.skip:
            log.append("\n## %s: SKIPPED" % name)
            continue
        t0 = dt.datetime.now()
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
        out = ((p.stdout or "") + (p.stderr or "")).strip().splitlines()
        bad += p.returncode != 0
        log.append("\n## %s: exit %d (%.0f s)\n$ %s\n%s" % (name, p.returncode, (dt.datetime.now() - t0).total_seconds(),
                                                         " ".join(str(c) for c in cmd[1:]), "\n".join(out[-12:])))
        print("%-22s exit %d" % (name, p.returncode), flush=True)
    log.append("\n# steps with a non-zero exit: %d" % bad)
    (ROOT / "build" / "pipeline_log.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
