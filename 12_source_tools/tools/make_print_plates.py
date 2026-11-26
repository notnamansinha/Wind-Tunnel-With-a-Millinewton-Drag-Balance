"""Build bed-packed print plates for the Anycubic Kobra 2 Neo (220 x 220 x 250 mm bed) from the Released STLs.
Geometry is never scaled or edited: each part is only rotated into its PRINT_SETTINGS orientation and translated."""
import json, os, sys
import numpy as np
import trimesh
import manifold3d as m3d
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union

ROOT = sys.argv[1]
OUT = os.path.join(ROOT, "03_3D_Printing", "Print_Plates_Kobra_Neo_2")
REL = os.path.join(ROOT, "03_3D_Printing", "Released")
os.makedirs(os.path.join(OUT, "single_parts"), exist_ok=True)
BED = 220.0
GAP = 15.0           # nominal gap between part bounding boxes
MIN_GAP = 10.0       # hard minimum between real footprints


# ---------------------------------------------------------------- P10 from the R3.2 spec CSG (no Fusion STL exists yet)
def csg(features, seg=96):
    acc = None
    for f in features:
        if f["op"] == "box":
            s = m3d.Manifold.cube(f["d"]).translate(f["p0"])
        elif f["op"] == "cyl" and f.get("axis") != "x":
            s = m3d.Manifold.cylinder(f["h"], f["d"] / 2, f["d"] / 2, seg).translate([f["c"][0], f["c"][1], f["z0"]])
        else:
            raise ValueError(f)
        acc = s if f["mode"] == "new" else (acc + s if f["mode"] == "join" else acc - s)
    mesh = acc.to_mesh()
    return trimesh.Trimesh(np.asarray(mesh.vert_properties)[:, :3], np.asarray(mesh.tri_verts), process=True)


spec = json.load(open(os.path.join(ROOT, "99_Source_Files", "design", "tunnel_spec.json")))
p10 = csg(spec["parts"]["P10"]["features"])
assert p10.is_watertight
p10.export(os.path.join(OUT, "single_parts", "P10_BMP280_tap_pod_R3.2_from_spec.stl"))


def load(pid):
    if pid == "P10":                 # plate 1 keeps the copy it was first made with (same spec CSG as Released/P10, 96-side Ø4 hole)
        return p10.copy()
    name = [f for f in os.listdir(REL) if f.startswith(pid + "_") and f.endswith(".stl")][0]
    return trimesh.load(os.path.join(REL, name))


def R(axis, deg):
    return trimesh.transformations.rotation_matrix(np.radians(deg), axis)


# part -> rotation into its PRINT_SETTINGS orientation (part frame -> print frame)
ORIENT = {
    "P04": (np.eye(4), "socket face down (as exported)"),
    "P05": (np.eye(4), "socket down, needs TREE support"),
    "P06": (np.eye(4), "flat"),
    "P07": (np.eye(4), "insert hole up"),
    "P10": (R([1, 0, 0], 90), "open side down (cavity open to the bed)"),
    "P11": (R([0, 1, 0], -90), "L on its side (L profile on the bed)"),
    "P12": (R([1, 0, 0], 180), "cap down"),
    "P13": (np.eye(4), "plate down"),
    "P14": (R([1, 0, 0], 180), "bridge down (arms up)"),
    "P15": (np.eye(4), "flat"),
    "P03": (np.eye(4), "flange down"),
    "P08": (R([1, 0, 0], 180), "bridge down (U opening up)"),
    "P09": (np.eye(4), "flat"),
}


def oriented(pid):
    m = load(pid)
    m.apply_transform(ORIENT[pid][0])
    b = m.bounds
    m.apply_translation([-b[0][0], -b[0][1], -b[0][2]])     # footprint corner at 0,0 and lowest point on the bed
    return m


def footprint(m):
    tri = m.vertices[m.faces][:, :, :2]
    polys = [Polygon(t) for t in tri if Polygon(t).area > 1e-9]
    return unary_union(polys).buffer(0)


def build(name, rows, row_gap=GAP):
    """rows: list of lists of part ids; each row is laid left to right, rows stacked in Y."""
    parts, y = [], 0.0
    for row in rows:
        x, h = 0.0, 0.0
        for pid in row:
            m = oriented(pid)
            m.apply_translation([x, y, 0])
            parts.append((pid, m))
            x += m.extents[0] + GAP
            h = max(h, m.extents[1])
        y += h + row_gap
    allb = np.array([p[1].bounds for p in parts])
    lo, hi = allb[:, 0, :2].min(0), allb[:, 1, :2].max(0)
    shift = np.array([BED / 2, BED / 2]) - (lo + hi) / 2           # centre the layout on the bed
    for _, m in parts:
        m.apply_translation([shift[0], shift[1], 0])
    # ---- checks
    fps = [footprint(m) for _, m in parts]
    worst = 1e9
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            d = fps[i].distance(fps[j])
            worst = min(worst, d)
            assert d >= MIN_GAP, (name, parts[i][0], parts[j][0], d)
    allb = np.array([p[1].bounds for p in parts])
    lo, hi = allb[:, 0, :].min(0), allb[:, 1, :].max(0)
    assert lo[0] >= 10 and lo[1] >= 10 and hi[0] <= BED - 10 and hi[1] <= BED - 10 and hi[2] <= 250, (lo, hi)
    for pid, m in parts:
        assert abs(m.bounds[0][2]) < 1e-6 and m.is_watertight, pid
    merged = trimesh.util.concatenate([m for _, m in parts])
    merged.export(os.path.join(OUT, name + ".stl"))
    scene = trimesh.Scene()
    cnt = {}
    for pid, m in parts:
        cnt[pid] = cnt.get(pid, 0) + 1
        scene.add_geometry(m, node_name="%s_%d" % (pid, cnt[pid]), geom_name="%s_%d" % (pid, cnt[pid]))
    try:
        scene.export(os.path.join(OUT, name + ".3mf"))
    except Exception as e:
        print("3mf export failed:", e)
    print("%s: %d parts, layout X %.1f-%.1f  Y %.1f-%.1f  max Z %.1f, min footprint gap %.1f mm"
          % (name, len(parts), lo[0], hi[0], lo[1], hi[1], hi[2], worst))
    return parts


def draw(name, parts, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 7))
    ax.add_patch(plt.Rectangle((0, 0), BED, BED, fill=False, lw=2))
    cnt = {}
    for pid, m in parts:
        fp = footprint(m)
        for g in (fp.geoms if isinstance(fp, MultiPolygon) else [fp]):
            xs, ys = g.exterior.xy
            ax.fill(xs, ys, alpha=0.35)
            ax.plot(xs, ys, "k-", lw=0.8)
        c = m.bounds.mean(0)
        cnt[pid] = cnt.get(pid, 0) + 1
        ax.text(c[0], c[1], "%s\nh %.0f mm" % (pid, m.extents[2]), ha="center", va="center", fontsize=8, weight="bold")
    ax.set_xlim(-5, BED + 5); ax.set_ylim(-5, BED + 5); ax.set_aspect("equal")
    ax.set_xlabel("X (mm)"); ax.set_ylabel("Y (mm)")
    ax.set_title(title + "\nKobra 2 Neo bed 220 x 220 mm, top view")
    ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(os.path.join(OUT, name + "_layout.png"), dpi=120); plt.close(fig)


# 4 Nov 2026 (night): the team has only PLA -> 2 plates, both PLA. Plate 1 geometry is unchanged (only renamed from PLATE_1_PETG_12_parts);
# the old plate 2 (P04 / P05 / P15) and plate 3 (P03 / P08 / P09) are merged into one plate.
petg = build("PLATE_1_PLA_12_parts", [["P13", "P10", "P06", "P06"],
                                      ["P14", "P12", "P11"],
                                      ["P07", "P07", "P07", "P07", "P11"]])
draw("PLATE_1_PLA_12_parts", petg, "PLATE 1 - PLA - 12 parts")
pla = build("PLATE_2_PLA_6_parts", [["P03", "P08", "P09"],
                                    ["P15", "P04", "P05"]])
draw("PLATE_2_PLA_6_parts", pla, "PLATE 2 - PLA - 6 parts")

# manifest for the verifiers
man = []
for plate, parts in (("PLATE_1_PLA_12_parts", petg), ("PLATE_2_PLA_6_parts", pla)):
    for pid, m in parts:
        man.append({"plate": plate, "part": pid, "orientation": ORIENT[pid][1], "bounds": m.bounds.round(3).tolist(),
                    "volume": round(m.volume, 2), "extents": m.extents.round(3).tolist()})
json.dump(man, open(os.path.join(OUT, "single_parts", "plate_manifest.json"), "w"), indent=1)
print("P10 from spec: extents", p10.extents, "volume", round(p10.volume, 1))
