"""Call the FusionCAD bridge directly: python fc.py <method> [json-args]. run_script copies the script into the add-in scripts folder first."""
import json, os, shutil, sys, urllib.request
from pathlib import Path

root = Path(os.environ["LOCALAPPDATA"]) / "FusionCAD"

def call(method, args=None, timeout=650):
    conn = json.loads((root / "connection.json").read_text(encoding="utf-8"))
    if method == "run_script" and os.path.isfile(args["script"]):
        src = Path(args["script"])
        (root / "scripts").mkdir(parents=True, exist_ok=True)
        shutil.copy(src, root / "scripts" / src.name)
        args = {**args, "script": src.name}
    req = urllib.request.Request("http://127.0.0.1:%d/call" % conn["port"], data=json.dumps({"method": method, "args": args or {}}).encode(),
                                 headers={"Authorization": "Bearer " + conn["token"], "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())

if __name__ == "__main__":
    args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    out = call(sys.argv[1], args)
    text = json.dumps(out, indent=1)
    print(text if len(text) < 20000 else text[:20000] + "\n...[truncated]")
