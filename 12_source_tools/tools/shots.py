import json, subprocess, sys
from pathlib import Path
from fc import call
ROOT = Path(__file__).resolve().parents[1]
SS = ROOT / "Screenshots"
def ui(mode, **kw):
    return call("run_script", {"script": str(Path(__file__).with_name("ui_fc.py")), "args": {"mode": mode, "root": str(ROOT), **kw}})
def cap(name):
    out = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(Path(__file__).with_name("capture_window.ps1")),
                          "-out", str(SS / (name + ".png"))], capture_output=True, text=True)
    print(out.stdout.strip() or out.stderr.strip())
ui("view"); cap("01_Fusion_assembly_browser")
ui("params"); cap("02_Fusion_user_parameters"); ui("end_cmd")
ui("sensors"); cap("03_Fusion_sensor_placement_transparent")
ui("explode_on"); cap("04_Fusion_exploded_view"); print(ui("explode_off"))
ui("isolate", comp="M25 "); cap("05_Fusion_isolated_M25_fan_plate"); ui("unisolate")
ui("view"); cap("06_Fusion_assembly_final")
