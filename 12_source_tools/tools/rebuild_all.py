"""Rebuild the Fusion model from the spec and regenerate every Fusion-derived output."""
import shutil, subprocess, sys, time
from pathlib import Path
from fc import call
ROOT = Path(__file__).resolve().parents[1]
T = Path(__file__).resolve().parent
spec = str(ROOT / "design" / "tunnel_spec.json")
def run(script, **args):
    t = time.time()
    r = call("run_script", {"script": str(T / script), "args": args})
    print(script, round(time.time() - t), "s ->", {k: (v if k != "maps" else "...") for k, v in r.items()} if isinstance(r, dict) else r, flush=True)
    return r
import os
if not (Path(os.environ["LOCALAPPDATA"]) / "FusionCAD" / "connection.json").exists():
    sys.exit("Fusion / FusionCAD bridge is not running - start Fusion first (nothing was deleted).")
for d in ("build/mesh", "build/part_iso", "build/part_iso_white", "build/assembly", "STEP", "Print_Released", "Native_Fusion", "Holds_and_Validation/Print_HOLD", "Screenshots"):
    shutil.rmtree(ROOT / d, ignore_errors=True)
r = run("build_fusion.py", spec=spec, skip_straws=False, close_docs=["Untitled"])
run("addpipes_fc.py", spec=spec)
run("export_fc.py", root=str(ROOT), do=["native", "step", "mesh", "print"])
run("export_fc.py", root=str(ROOT), do=["parts_iso", "assembly"])
run("details_fc.py", root=str(ROOT))
(ROOT / "Screenshots").mkdir(exist_ok=True)
subprocess.run([sys.executable, str(T / "shots.py")])
subprocess.run([sys.executable, str(T / "crop_iso.py")])
