import adsk.core, adsk.fusion, json, traceback
CM = 0.1
def run_fc(app, args):
    spec = json.load(open(args["spec"], encoding="utf-8"))
    design = adsk.fusion.Design.cast(app.activeProduct)
    cc = [design.allComponents.item(i) for i in range(design.allComponents.count) if design.allComponents.item(i).name.startswith("SA Cable")][0]
    have = {cc.bRepBodies.item(i).name for i in range(cc.bRepBodies.count)}
    app_red = design.appearances.itemByName("Plastic - Glossy (Red)")
    errs, added = [], []
    for name, pts in spec["cables"]:
        if name in have:
            continue
        for i in range(cc.sketches.count - 1, -1, -1):
            if cc.sketches.item(i).name == name:
                cc.sketches.item(i).deleteMe()
        try:
            sk = cc.sketches.add(cc.xYConstructionPlane); sk.name = name
            coll = adsk.core.ObjectCollection.create()
            for p in pts: coll.add(adsk.core.Point3D.create(p[0]*CM, p[1]*CM, p[2]*CM))
            spl = sk.sketchCurves.sketchFittedSplines.add(coll)
            pin = cc.features.pipeFeatures.createInput(cc.features.createPath(spl, False), adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
            pin.sectionSize = adsk.core.ValueInput.createByReal(0.4)
            pf = cc.features.pipeFeatures.add(pin)
            for i in range(pf.bodies.count):
                pf.bodies.item(i).name = name
                if app_red: pf.bodies.item(i).appearance = app_red
            added.append(name)
        except Exception:
            errs.append(name + ": " + traceback.format_exc()[-300:])
    return {"added": added, "errors": errs, "pipe_bodies": cc.bRepBodies.count}
