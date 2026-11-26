"""STL + 3MF of printed parts straight from the spec CSG (tunnel_spec.json), for parts the Fusion PC has not exported yet.
Same CSG as the Fusion builder: box / Z-cylinder / sphere / X-hole through all, applied in order (new, join, cut). Part frame, mm.

  python tools/make_spec_stls.py P03 P08 P09 P10      -> 03_3D_Printing/Released/<pid>_<name>.stl / .3mf
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import trimesh
import manifold3d as m3d

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT.parent
REL = PKG / "03_3D_Printing" / "Released"
SPEC = json.loads((ROOT / "design" / "tunnel_spec.json").read_text(encoding="utf-8"))
SEG = 128


def solid(features):
    acc = None
    for f in features:
        if f["op"] == "box":
            s = m3d.Manifold.cube(f["d"]).translate(f["p0"])
        elif f["op"] == "sphere":
            s = m3d.Manifold.sphere(f["d"] / 2, SEG).translate(f["c"])
        elif f["op"] == "cyl" and f.get("axis") == "x":       # hole along X through the whole part
            L = 1000.0
            s = m3d.Manifold.cylinder(L, f["d"] / 2, f["d"] / 2, SEG).rotate([0, 90, 0]).translate([-L / 2, f["c"][0], f["c"][1]])
        elif f["op"] == "cyl":
            s = m3d.Manifold.cylinder(f["h"], f["d"] / 2, f["d"] / 2, SEG).translate([f["c"][0], f["c"][1], f["z0"]])
        else:
            raise ValueError(f)
        acc = s if f["mode"] == "new" else (acc + s if f["mode"] == "join" else acc - s)
    m = acc.to_mesh()
    return trimesh.Trimesh(np.asarray(m.vert_properties)[:, :3], np.asarray(m.tri_verts), process=True)


def fname(pid):
    nm = SPEC["parts"][pid]["name"]
    nm = nm.replace("Ø", "D").replace(".", "p")
    return "%s_%s" % (pid, re.sub(r"[^A-Za-z0-9]+", "_", nm).strip("_"))


if __name__ == "__main__":
    for pid in sys.argv[1:]:
        mesh = solid(SPEC["parts"][pid]["features"])
        assert mesh.is_watertight and len(mesh.split(only_watertight=False)) == 1, pid
        base = REL / fname(pid)
        mesh.export(str(base) + ".stl")
        mesh.export(str(base) + ".3mf")
        print("%s -> %s.stl / .3mf  extents %s  volume %.1f mm3" % (pid, base.name, np.round(mesh.extents, 3).tolist(), mesh.volume))
