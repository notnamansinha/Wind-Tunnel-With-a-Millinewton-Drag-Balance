"""Exploded view + detail renders (Fusion side). args: {"root": project dir}
Writes build/assembly/<name>.png and build/assembly/maps_details.json (world->pixel maps and part centres)."""
import json
import os

import adsk.core
import adsk.fusion

CM = 0.1


def set_grid(app, on):
    try:
        cd = adsk.core.CheckBoxControlDefinition.cast(app.userInterface.commandDefinitions.itemById("ViewLayoutGridCommand").controlDefinition)
        if cd and cd.isChecked != on:
            cd.isChecked = on
    except Exception:
        pass


def cam(vp, eye, tgt, up, fit=True, extents=None):
    c = vp.camera
    c.cameraType = adsk.core.CameraTypes.OrthographicCameraType
    c.eye = adsk.core.Point3D.create(*[v * CM for v in eye])
    c.target = adsk.core.Point3D.create(*[v * CM for v in tgt])
    c.upVector = adsk.core.Vector3D.create(*up)
    c.isSmoothTransition = False
    if extents:
        c.viewExtents = extents * CM
    vp.camera = c
    if fit:
        vp.fit()
    adsk.doEvents()
    vp.refresh()
    adsk.doEvents()


def shot(vp, path, scale=2):
    o = adsk.core.SaveImageFileOptions.create(path)
    o.width, o.height = vp.width * scale, vp.height * scale
    o.isBackgroundTransparent = True
    o.isAntiAliased = True
    vp.saveAsImageFileWithOptions(o)


def px(vp, p, scale=2):
    q = vp.modelToViewSpace(adsk.core.Point3D.create(*[v * CM for v in p]))
    return [q.x * scale, q.y * scale]


def mapping(vp):
    o = px(vp, (0, 0, 0))
    return {"origin_px": o, "px_per_mm": [[(px(vp, a)[0] - o[0]) / 100, (px(vp, a)[1] - o[1]) / 100] for a in ((100, 0, 0), (0, 100, 0), (0, 0, 100))]}


def centre(occ):
    bb = occ.boundingBox
    return [(bb.minPoint.x + bb.maxPoint.x) / 2 / CM, (bb.minPoint.y + bb.maxPoint.y) / 2 / CM, (bb.minPoint.z + bb.maxPoint.z) / 2 / CM]


def run_fc(app, args):
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
    vp = app.activeViewport
    out = os.path.join(args["root"], "build", "assembly")
    os.makedirs(out, exist_ok=True)
    set_grid(app, False)
    vp.visualStyle = adsk.core.VisualStyles.ShadedWithVisibleEdgesOnlyVisualStyle
    sa = {root.occurrences.item(i).component.name[3:]: root.occurrences.item(i) for i in range(root.occurrences.count)}
    result = {}

    # ---------------- exploded view: move whole sub-assemblies, plus lid parts and fan-stack parts
    moves = {"Settling chamber": (-190, 0, 0), "Contraction": (-95, 0, 0), "Test section": (0, 0, 0), "Diffuser": (95, 0, 0),
             "Fan stack": (190, 0, 0), "Base and supports": (0, 0, -150), "Force balance": (0, 0, -95), "Electronics": (0, 330, -40),
             "Cable routes (indicative)": (0, 900, 0)}
    nested = {"M15": (0, 0, 110), "P07": (0, 0, 110), "P06": (0, 0, 150), "R17": (0, 0, 190), "R18": (0, 0, 190),
              "M25": (0, 0, 0), "R02": (80, 0, 0), "R01": (40, 0, 0), "R19": (-110, 0, 0), "M06": (-180, 0, 0), "R20": (-60, 0, 0),
              "P04": (0, 0, 60), "M24": (0, 0, 20)}
    orig = {o.fullPathName: o.transform2 for o in root.allOccurrences}
    moved_nested = []
    hidden_sa = []
    try:
        for name, d in moves.items():
            occ = sa.get(name)
            if occ is None:
                continue
            if name.startswith("Cable"):
                occ.isLightBulbOn = False
                hidden_sa.append(occ)
                continue
            m = adsk.core.Matrix3D.create()
            m.translation = adsk.core.Vector3D.create(d[0] * CM, d[1] * CM, d[2] * CM)
            occ.transform2 = m
        fan_seen = 0
        for sub in list(root.allOccurrences):
            if sub.assemblyContext is None:
                continue
            pid = sub.component.name.split(" ")[0]
            if pid not in nested:
                continue
            d = list(nested[pid])
            ox = orig[sub.fullPathName].translation.x / CM
            if pid == "R02":
                d[0] = 80
            if pid == "R20":
                d[0] = -60 if ox < 50 else 50
            m = sub.transform2
            t = m.translation
            m.translation = adsk.core.Vector3D.create(t.x + d[0] * CM, t.y + d[1] * CM, t.z + d[2] * CM)
            sub.transform2 = m
            moved_nested.append(sub)
        cam(vp, (2100, -2300, 1700), (325, 60, 60), (0, 0, 1))
        shot(vp, os.path.join(out, "asm_exploded.png"))
        cents = {}
        for occ in root.allOccurrences:
            pid = occ.component.name.split(" ")[0]
            if occ.component.bRepBodies.count and pid not in cents and occ.isLightBulbOn and not occ.component.name.startswith("SA Cable"):
                cents[pid] = px(vp, centre(occ))
        result["asm_exploded"] = {"map": mapping(vp), "centres_px": cents}
    finally:
        for name, occ in sa.items():
            try:
                occ.transform2 = adsk.core.Matrix3D.create()
            except Exception:
                pass
        for occ in hidden_sa:
            occ.isLightBulbOn = True
        for sub in moved_nested:
            try:
                sub.transform2 = orig[sub.fullPathName]
            except Exception:
                pass
    bad = []
    for o in root.allOccurrences:
        a1, a0 = o.transform2.asArray(), orig[o.fullPathName].asArray()
        if max(abs(x - y) for x, y in zip(a1, a0)) > 1e-7:
            bad.append(o.fullPathName)
    result["restore_mismatches"] = bad[:20]

    # ---------------- detail views: show selected sub-assemblies only
    def only(names, hide_parts=()):
        state = []
        for name, occ in sa.items():
            state.append((occ, occ.isLightBulbOn))
            occ.isLightBulbOn = name in names
        hidden = []
        for occ in root.allOccurrences:
            if occ.component.name.split(" ")[0] in hide_parts and occ.isLightBulbOn:
                occ.isLightBulbOn = False
                hidden.append(occ)
        return state, hidden

    def restore(state, hidden):
        for occ in hidden:
            occ.isLightBulbOn = True
        for occ, on in state:
            occ.isLightBulbOn = on

    st_ = json.load(open(os.path.join(args["root"], "design", "tunnel_spec.json"), encoding="utf-8"))["summary"]["stations"]
    xm, xf = st_["model"], st_["fan_in"] + 12.5
    details = {
        "det_balance_front": (["Force balance", "Test section"], ("M15", "P07", "P06", "R17", "R18", "M12", "M14", "M28", "M29", "P05", "P14", "P15"), (xm, -1500, 70), (xm, 0, 70), (0, 0, 1)),
        "det_balance_iso": (["Force balance", "Test section", "Base and supports"], ("M15", "P07", "P06", "R17", "R18", "M14", "M12", "M28", "M29", "M30", "P14", "P15", "M01", "M03", "M19", "M21", "M22", "M04", "R22", "P09", "R15", "P05"), (xm + 560, -700, 520), (xm + 80, 0, 60), (0, 0, 1)),
        "det_lid_iso": (["Test section"], (), (xm + 380, -650, 700), (xm, 0, 120), (0, 0, 1)),
        "det_inlet_iso": (["Settling chamber"], (), (-480, -480, 400), (40, 0, 120), (0, 0, 1)),
        "det_fan_iso": (["Fan stack", "Diffuser"], ("M16", "M17", "M12"), (xf + 410, -520, 380), (xf, 0, 110), (0, 0, 1)),
        "det_fan_front": (["Fan stack", "Diffuser"], ("M16", "M17", "M12"), (xf, -1500, 120), (xf, 0, 120), (0, 0, 1)),
    }
    for name, (groups, hide, eye, tgt, up) in details.items():
        st, hd = only(groups, hide)
        try:
            cam(vp, eye, tgt, up)
            shot(vp, os.path.join(out, name + ".png"))
            result[name] = {"map": mapping(vp)}
        finally:
            restore(st, hd)
    cam(vp, (1300, -1000, 800), (325, 0, 100), (0, 0, 1))
    set_grid(app, True)
    json.dump(result, open(os.path.join(out, "maps_details.json"), "w"), indent=1)
    return {"views": list(result), "exploded_parts": len(result.get("asm_exploded", {}).get("centres_px", {}))}
