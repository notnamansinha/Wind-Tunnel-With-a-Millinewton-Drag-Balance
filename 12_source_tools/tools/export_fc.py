"""Fusion-side exports and renders. args:
{"root": project folder, "do": ["native","step","mesh","print","parts_iso","assembly"], "only": [part ids] (optional)}
"""
import json
import math
import os

import adsk.core
import adsk.fusion

CM = 0.1


def comps_by_id(design):
    out = {}
    for i in range(design.allComponents.count):
        c = design.allComponents.item(i)
        key = c.name.split(" ")[0]
        if c.bRepBodies.count and not c.name.startswith("SA "):
            out[key] = c
    return out


def first_occ(root, comp):
    for occ in root.allOccurrences:
        if occ.component == comp:
            return occ
    return None


def set_grid(app, on):
    try:
        cd = adsk.core.CheckBoxControlDefinition.cast(app.userInterface.commandDefinitions.itemById("ViewLayoutGridCommand").controlDefinition)
        if cd and cd.isChecked != on:
            cd.isChecked = on
    except Exception:
        pass


def camera(vp, eye, target, up, ortho=True):
    cam = vp.camera
    cam.cameraType = adsk.core.CameraTypes.OrthographicCameraType if ortho else adsk.core.CameraTypes.PerspectiveCameraType
    cam.eye = adsk.core.Point3D.create(*eye)
    cam.target = adsk.core.Point3D.create(*target)
    cam.upVector = adsk.core.Vector3D.create(*up)
    cam.isSmoothTransition = False
    vp.camera = cam
    vp.fit()
    adsk.doEvents()
    vp.refresh()
    adsk.doEvents()


def save(vp, path, scale=2, transparent=True):
    opt = adsk.core.SaveImageFileOptions.create(path)
    opt.width, opt.height = vp.width * scale, vp.height * scale
    opt.isBackgroundTransparent = transparent
    opt.isAntiAliased = True
    return vp.saveAsImageFileWithOptions(opt)


def mapping(vp, scale=2):
    """Affine world(mm)->pixel map for the current (orthographic) camera."""
    pts = {"o": (0, 0, 0), "x": (100, 0, 0), "y": (0, 100, 0), "z": (0, 0, 100)}
    m = {}
    for k, p in pts.items():
        q = vp.modelToViewSpace(adsk.core.Point3D.create(p[0] * CM, p[1] * CM, p[2] * CM))
        m[k] = [q.x * scale, q.y * scale]
    o = m["o"]
    return {"origin_px": o, "px_per_mm": [[(m[a][0] - o[0]) / 100, (m[a][1] - o[1]) / 100] for a in ("x", "y", "z")]}


def run_fc(app, args):
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
    em = design.exportManager
    R = args["root"]
    do = set(args.get("do", []))
    only = set(args.get("only", []))
    comps = comps_by_id(design)
    spec = json.load(open(os.path.join(R, "design", "tunnel_spec.json"), encoding="utf-8"))
    log = {"exported": [], "errors": []}

    def mk(*p):
        d = os.path.join(R, *p)
        os.makedirs(d, exist_ok=True)
        return d

    if "native" in do:
        p = os.path.join(mk("Native_Fusion"), "ENR206_Wind_Tunnel_R3.1.f3d")
        if os.path.exists(p):
            os.remove(p)
        log["exported"].append([p, em.execute(em.createFusionArchiveExportOptions(p, root))])
    if "step" in do:
        p = os.path.join(mk("STEP"), "ENR206_Wind_Tunnel_R3.1_assembly.step")
        log["exported"].append([p, em.execute(em.createSTEPExportOptions(p, root))])
    for pid, c in sorted(comps.items()):
        if only and pid not in only:
            continue
        part = spec["parts"].get(pid)
        if not part:
            continue
        try:
            if "mesh" in do and pid != "R19":
                p = os.path.join(mk("build", "mesh"), pid + ".stl")
                o = em.createSTLExportOptions(c, p)
                o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
                o.isBinaryFormat = True
                em.execute(o)
            if "print" in do and pid.startswith("P"):
                folder = mk("Print_Released") if part["status"] != "HOLD" else mk("Holds_and_Validation", "Print_HOLD")
                base = "%s_%s" % (pid, part["name"].split(" (")[0].replace(" ", "_").replace("-", "").replace("/", "_").replace("Ø", "D").replace(".", "p"))
                o = em.createSTLExportOptions(c, os.path.join(folder, base + ".stl"))
                o.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
                o.isBinaryFormat = True
                em.execute(o)
                em.execute(em.createC3MFExportOptions(c, os.path.join(folder, base + ".3mf")))
                em.execute(em.createSTEPExportOptions(os.path.join(mk("STEP", "printed_parts"), base + ".step"), c))
                log["exported"].append(base)
        except Exception as e:
            log["errors"].append("%s: %s" % (pid, e))

    vp = app.activeViewport
    set_grid(app, False)
    if "parts_iso" in do:
        vp.visualStyle = adsk.core.VisualStyles.ShadedWithVisibleEdgesOnlyVisualStyle
        out = mk("build", "part_iso")
        for pid, c in sorted(comps.items()):
            if only and pid not in only:
                continue
            part = spec["parts"].get(pid)
            if not part:
                continue
            occ = first_occ(root, c)
            if not occ:
                continue
            try:
                occ.isIsolated = True
                a = occ.transform2.asArray()
                rot = lambda v: [a[0] * v[0] + a[1] * v[1] + a[2] * v[2], a[4] * v[0] + a[5] * v[1] + a[6] * v[2], a[8] * v[0] + a[9] * v[1] + a[10] * v[2]]
                if part["kind"] == "sheet":
                    d, up = rot([1, 1, 1.2]), rot([0, 1, 0])
                else:
                    d, up = rot([1, -1, 0.9]), rot([0, 0, 1])
                bb = occ.boundingBox
                ctr = [(bb.minPoint.x + bb.maxPoint.x) / 2, (bb.minPoint.y + bb.maxPoint.y) / 2, (bb.minPoint.z + bb.maxPoint.z) / 2]
                n = math.sqrt(sum(x * x for x in d))
                eye = [ctr[i] + d[i] / n * 100 for i in range(3)]
                camera(vp, eye, ctr, up)
                save(vp, os.path.join(out, pid + ".png"), scale=1)
            except Exception as e:
                log["errors"].append("iso %s: %s" % (pid, e))
            finally:
                occ.isIsolated = False
    if "assembly" in do:
        out = mk("build", "assembly")
        views = args.get("views") or {
            "asm_front": ([325, -3000, 95], [325, 0, 95], [0, 0, 1]),
            "asm_top": ([325, 0, 3000], [325, 0, 95], [0, 1, 0]),
            "asm_right": ([4000, 0, 95], [325, 0, 95], [0, 0, 1]),
            "asm_iso": ([1700, -1700, 1350], [325, 0, 95], [0, 0, 1]),
            "asm_iso_rear": ([-800, 1500, 1150], [325, 0, 95], [0, 0, 1]),
        }
        maps = {}
        for name, (eye, tgt, up) in views.items():
            for style_name, style in (("edges", adsk.core.VisualStyles.ShadedWithVisibleEdgesOnlyVisualStyle),):
                vp.visualStyle = style
                camera(vp, [e * CM for e in eye], [t * CM for t in tgt], up)
                save(vp, os.path.join(out, name + ".png"))
                maps[name] = mapping(vp)
        json.dump(maps, open(os.path.join(out, "maps.json"), "w"), indent=1)
        log["maps"] = list(maps)
    set_grid(app, True)
    return log
