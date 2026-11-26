"""UI states for genuine Fusion screenshots. args: {"mode": ..., "root": dir}"""
import json, os
import adsk.core, adsk.fusion
CM = 0.1
def cam(vp, eye, tgt, up=(0, 0, 1), fit=True):
    c = vp.camera
    c.cameraType = adsk.core.CameraTypes.PerspectiveCameraType
    c.eye = adsk.core.Point3D.create(*[v * CM for v in eye]); c.target = adsk.core.Point3D.create(*[v * CM for v in tgt])
    c.upVector = adsk.core.Vector3D.create(*up); c.isSmoothTransition = False
    vp.camera = c
    if fit: vp.fit()
    adsk.doEvents(); vp.refresh(); adsk.doEvents()
def grid(app, on):
    # Fusion 2706 no longer exposes the layout-grid state as a check box; leave the grid as the user has it
    d = app.userInterface.commandDefinitions.itemById("ViewLayoutGridCommand")
    cd = adsk.core.CheckBoxControlDefinition.cast(d.controlDefinition) if d else None
    if cd and cd.isChecked != on: cd.isChecked = on
def run_fc(app, args):
    design = adsk.fusion.Design.cast(app.activeProduct)
    root = design.rootComponent
    vp = app.activeViewport
    ui = app.userInterface
    mode = args["mode"]
    store = os.path.join(args["root"], "build", "explode_state.json")
    vp.visualStyle = adsk.core.VisualStyles.ShadedWithVisibleEdgesOnlyVisualStyle
    if mode == "view":
        grid(app, False); cam(vp, (1300, -1050, 850), (325, 0, 100))
    elif mode == "sensors":
        xm = json.load(open(os.path.join(args["root"], "design", "tunnel_spec.json"), encoding="utf-8"))["summary"]["stations"]["model"]
        grid(app, False); cam(vp, (xm + 260, -380, 300), (xm - 10, 25, 85), fit=False)
    elif mode == "params":
        ui.commandDefinitions.itemById("ChangeParameterCommand").execute()
    elif mode == "end_cmd":
        try: ui.terminateActiveCommand()
        except Exception: pass
    elif mode == "isolate":
        for o in root.allOccurrences:
            if o.component.name.startswith(args["comp"]):
                o.isIsolated = True; break
        grid(app, False); vp.fit()
    elif mode == "unisolate":
        for o in root.allOccurrences:
            if o.isIsolated: o.isIsolated = False
    elif mode == "explode_on":
        orig = {o.fullPathName: list(o.transform2.asArray()) for o in root.allOccurrences}
        json.dump(orig, open(store, "w"))
        moves = {"Settling chamber": (-190, 0, 0), "Contraction": (-95, 0, 0), "Diffuser": (95, 0, 0), "Fan stack": (190, 0, 0),
                 "Base and supports": (0, 0, -170), "Force balance": (0, 0, -95), "Electronics": (0, 330, -40)}
        for i in range(root.occurrences.count):
            o = root.occurrences.item(i); d = moves.get(o.component.name[3:])
            if o.component.name.startswith("SA Cable"): o.isLightBulbOn = False
            if d:
                m = adsk.core.Matrix3D.create(); m.translation = adsk.core.Vector3D.create(d[0] * CM, d[1] * CM, d[2] * CM); o.transform2 = m
        for o in list(root.allOccurrences):
            if o.assemblyContext and o.component.name.split(" ")[0] in ("M15", "P07"):
                m = o.transform2; t = m.translation; m.translation = adsk.core.Vector3D.create(t.x, t.y, t.z + 11); o.transform2 = m
        grid(app, False); cam(vp, (2100, -2300, 1700), (325, 60, 60))
    elif mode == "explode_off":
        orig = json.load(open(store))
        for i in range(root.occurrences.count):
            o = root.occurrences.item(i); o.transform2 = adsk.core.Matrix3D.create(); o.isLightBulbOn = True
        for o in list(root.allOccurrences):
            a = orig.get(o.fullPathName)
            if a and o.assemblyContext and max(abs(x - y) for x, y in zip(o.transform2.asArray(), a)) > 1e-9:
                m = adsk.core.Matrix3D.create(); m.setWithArray(a); o.transform2 = m
        bad = [o.fullPathName for o in root.allOccurrences if max(abs(x - y) for x, y in zip(o.transform2.asArray(), orig[o.fullPathName])) > 1e-7]
        grid(app, True)
        return {"mode": mode, "mismatch": bad[:10]}
    return {"mode": mode}
