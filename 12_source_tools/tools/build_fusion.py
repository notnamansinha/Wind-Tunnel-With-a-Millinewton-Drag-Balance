"""Fusion-side build script (run through the FusionCAD bridge `run_script`).

Creates a new parametric design from design/tunnel_spec.json: user parameters, one component per
unique part (built in its own flat/local frame), occurrences placed by the spec transforms inside
one sub-assembly component per tunnel group, appearances, and cable-route pipes.
args: {"spec": <path to tunnel_spec.json>, "skip_straws": bool}
"""
import json
import math
import time
import traceback

import adsk.core
import adsk.fusion

CM = 0.1  # mm -> cm (Fusion internal unit)


def P(x, y, z=0.0):
    return adsk.core.Point3D.create(x * CM, y * CM, z * CM)


def matrix(inst):
    o, u, v = inst["origin"], inst["u"], inst["v"]
    w = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
    m = adsk.core.Matrix3D.create()
    m.setWithArray([u[0], v[0], w[0], o[0] * CM,
                    u[1], v[1], w[1], o[1] * CM,
                    u[2], v[2], w[2], o[2] * CM,
                    0, 0, 0, 1])
    return m


class Builder:
    def __init__(self, design, app):
        self.design = design
        self.app = app
        self.lib = app.materialLibraries.itemByName("Fusion Appearance Library")
        self.errors = []

    # ------------------------------------------------------------ sketch helpers
    def plane(self, comp, z):
        if abs(z) < 1e-9:
            return comp.xYConstructionPlane
        inp = comp.constructionPlanes.createInput()
        inp.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(z * CM))
        pl = comp.constructionPlanes.add(inp)
        pl.isLightBulbOn = False
        return pl

    def polyline(self, sk, pts):
        lines = sk.sketchCurves.sketchLines
        pts3 = [P(x, y) for x, y in pts]
        first = last = lines.addByTwoPoints(pts3[0], pts3[1])
        for p in pts3[2:]:
            last = lines.addByTwoPoints(last.endSketchPoint, p)
        lines.addByTwoPoints(last.endSketchPoint, first.startSketchPoint)

    def extrude(self, comp, profiles, dist_mm, op, expr=None, bodies=None):
        coll = adsk.core.ObjectCollection.create()
        if isinstance(profiles, (list, tuple)):
            for p in profiles:
                coll.add(p)
        else:
            coll.add(profiles)
        ext = comp.features.extrudeFeatures
        inp = ext.createInput(coll, op)
        val = adsk.core.ValueInput.createByString(expr) if expr else adsk.core.ValueInput.createByReal(dist_mm * CM)
        inp.setDistanceExtent(False, val)
        if bodies is not None and op != adsk.fusion.FeatureOperations.NewBodyFeatureOperation:
            inp.participantBodies = bodies
        return ext.add(inp)

    @staticmethod
    def op(mode):
        F = adsk.fusion.FeatureOperations
        return {"new": F.NewBodyFeatureOperation, "join": F.JoinFeatureOperation, "cut": F.CutFeatureOperation}[mode]

    # ------------------------------------------------------------ part builders
    def sheet(self, comp, part):
        sk = comp.sketches.add(comp.xYConstructionPlane)
        sk.name = "Outline"
        self.polyline(sk, part["outline"])
        prof = max((sk.profiles.item(i) for i in range(sk.profiles.count)), key=lambda p: p.areaProperties().area)
        f = self.extrude(comp, prof, part["thickness"], self.op("new"), expr="t_sheet")
        f.name = "Sheet thickness (t_sheet)"
        body = f.bodies.item(0)
        if part["holes"]:
            hs = comp.sketches.add(comp.xYConstructionPlane)
            hs.name = "Holes and cut-outs"
            hs.isComputeDeferred = True
            for h in part["holes"]:
                if h["type"] == "circle":
                    hs.sketchCurves.sketchCircles.addByCenterRadius(P(*h["c"]), h["d"] / 2 * CM)
                else:
                    self.polyline(hs, h["pts"])
            hs.isComputeDeferred = False
            profs = [hs.profiles.item(i) for i in range(hs.profiles.count)]
            c = self.extrude(comp, profs, part["thickness"], self.op("cut"), expr="t_sheet", bodies=[body])
            c.name = "Cut-outs"
            hs.isVisible = False
        sk.isVisible = False
        return body

    def feature(self, comp, f):
        op = self.op(f["mode"])
        kind = f["op"]
        if kind == "cyl" and f.get("axis") == "x":
            # hole along the part's X axis (R3.1 load-cell clamps): circle on the YZ plane, cut through all, both directions
            sk = comp.sketches.add(comp.yZConstructionPlane)
            cy, cz = f["c"]
            sk.sketchCurves.sketchCircles.addByCenterRadius(sk.modelToSketchSpace(P(0, cy, cz)), f["d"] / 2 * CM)
            prof = min((sk.profiles.item(i) for i in range(sk.profiles.count)), key=lambda p: p.areaProperties().area)
            ext = comp.features.extrudeFeatures
            inp = ext.createInput(prof, self.op("cut"))
            # symmetric 400 mm total ("through all" fails when the sketch plane lies in empty space between two cheeks)
            inp.setSymmetricExtent(adsk.core.ValueInput.createByReal(40.0), True)
            inp.participantBodies = [comp.bRepBodies.item(i) for i in range(comp.bRepBodies.count)]
            ext.add(inp)
            sk.isVisible = False
        elif kind in ("box", "cyl"):
            z0 = f["p0"][2] if kind == "box" else f["z0"]
            h = f["d"][2] if kind == "box" else f["h"]
            sk = comp.sketches.add(self.plane(comp, z0))
            if kind == "box":
                x0, y0 = f["p0"][0], f["p0"][1]
                sk.sketchCurves.sketchLines.addTwoPointRectangle(P(x0, y0), P(x0 + f["d"][0], y0 + f["d"][1]))
            else:
                sk.sketchCurves.sketchCircles.addByCenterRadius(P(*f["c"]), f["d"] / 2 * CM)
            prof = max((sk.profiles.item(i) for i in range(sk.profiles.count)), key=lambda p: p.areaProperties().area)
            self.extrude(comp, prof, h, op)
            sk.isVisible = False
        elif kind == "sphere":
            cx, cy, cz = f["c"]
            r = f["d"] / 2
            sk = comp.sketches.add(comp.xZConstructionPlane)
            pts = [sk.modelToSketchSpace(P(cx, cy, cz + r)), sk.modelToSketchSpace(P(cx + r, cy, cz)), sk.modelToSketchSpace(P(cx, cy, cz - r))]
            arc = sk.sketchCurves.sketchArcs.addByThreePoints(pts[0], pts[1], pts[2])
            axis = sk.sketchCurves.sketchLines.addByTwoPoints(arc.startSketchPoint, arc.endSketchPoint)
            rv = comp.features.revolveFeatures
            inp = rv.createInput(sk.profiles.item(0), axis, op)
            inp.setAngleExtent(False, adsk.core.ValueInput.createByReal(2 * math.pi))
            rv.add(inp)
            sk.isVisible = False
        elif kind == "loft":
            lf = comp.features.loftFeatures
            inp = lf.createInput(op)
            for s in f["sections"]:
                sk = comp.sketches.add(self.plane(comp, s["z"]))
                if s["shape"] == "rect":
                    sk.sketchCurves.sketchLines.addTwoPointRectangle(P(-s["w"] / 2, -s["h"] / 2), P(s["w"] / 2, s["h"] / 2))
                else:
                    sk.sketchCurves.sketchCircles.addByCenterRadius(P(0, 0), s["d"] / 2 * CM)
                inp.loftSections.add(sk.profiles.item(0))
                sk.isVisible = False
            lf.add(inp)
        elif kind == "straws":
            sk = comp.sketches.add(comp.xYConstructionPlane)
            sk.isComputeDeferred = True
            circles = sk.sketchCurves.sketchCircles
            for i in range(f["n"]):
                for j in range(f["n"]):
                    c = P(f["x0"] + i * f["pitch"], f["x0"] + j * f["pitch"])
                    circles.addByCenterRadius(c, f["od"] / 2 * CM)
                    circles.addByCenterRadius(c, f["id"] / 2 * CM)
            sk.isComputeDeferred = False
            rings = [sk.profiles.item(i) for i in range(sk.profiles.count) if sk.profiles.item(i).profileLoops.count == 2]
            self.extrude(comp, rings, f["h"], self.op("new"))
            sk.isVisible = False

    def part(self, comp, part):
        if part["kind"] == "sheet":
            self.sheet(comp, part)
        else:
            for f in part["features"]:
                self.feature(comp, f)
        app = self.appearance(part["appearance"])
        for i in range(comp.bRepBodies.count):
            b = comp.bRepBodies.item(i)
            b.name = part["id"] if comp.bRepBodies.count == 1 else "%s_%d" % (part["id"], i + 1)
            if app:
                b.appearance = app

    def appearance(self, name):
        a = self.design.appearances.itemByName(name)
        if a:
            return a
        src = self.lib.appearances.itemByName(name) if self.lib else None
        return self.design.appearances.addByCopy(src, name) if src else None


def run_fc(app, args):
    t0 = time.time()
    spec = json.load(open(args["spec"], encoding="utf-8"))
    for name in args.get("close_docs", []):
        for i in range(app.documents.count - 1, -1, -1):
            d = app.documents.item(i)
            if d.name == name and not d.isSaved:
                d.close(False)
    # the model is Z-up: create the document Z-up (the user's default is put back straight away)
    gp = app.preferences.generalPreferences
    old_orient = gp.defaultModelingOrientation
    try:
        gp.defaultModelingOrientation = adsk.core.DefaultModelingOrientations.ZUpModelingOrientation
        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
    finally:
        gp.defaultModelingOrientation = old_orient
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
    root = design.rootComponent
    up = design.userParameters
    for k, v in spec["params"].items():
        up.add(k, adsk.core.ValueInput.createByString("%g mm" % v["value"]), "mm", v["comment"])

    b = Builder(design, app)
    groups, comps, built = {}, {}, []
    order = ["Base and supports", "Settling chamber", "Contraction", "Test section", "Diffuser", "Fan stack", "Force balance", "Electronics"]
    for g in order:
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        occ.component.name = "SA " + g
        groups[g] = occ.component
    for inst in spec["instances"]:
        pid = inst["part"]
        part = spec["parts"][pid]
        if pid == "R19" and args.get("skip_straws"):
            continue
        gcomp = groups[inst["group"]]
        try:
            if pid not in comps:
                occ = gcomp.occurrences.addNewComponent(matrix(inst))
                comp = occ.component
                comp.name = "%s %s" % (pid, part["name"])
                comp.description = "%s | %s | %s | status %s" % (part["material"], part.get("process", ""), part.get("notes", ""), part["status"])
                b.part(comp, part)
                comps[pid] = comp
                built.append(pid)
            else:
                gcomp.occurrences.addExistingComponent(comps[pid], matrix(inst))
        except Exception:
            b.errors.append("%s (%s): %s" % (pid, inst["name"], traceback.format_exc()[-800:]))

    # cable routes as Ø4 pipes along fitted splines
    try:
        cocc = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        cc = cocc.component
        cc.name = "SA Cable routes (indicative)"
        cable_app = b.appearance("Plastic - Glossy (Red)")
        for name, pts in spec["cables"]:
            sk = cc.sketches.add(cc.xYConstructionPlane)
            sk.name = name
            coll = adsk.core.ObjectCollection.create()
            for p in pts:
                coll.add(P(*p))
            spl = sk.sketchCurves.sketchFittedSplines.add(coll)
            try:
                path = cc.features.createPath(spl, False)
                pin = cc.features.pipeFeatures.createInput(path, adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
                pin.sectionSize = adsk.core.ValueInput.createByReal(0.4)
                pf = cc.features.pipeFeatures.add(pin)
                for i in range(pf.bodies.count):
                    pf.bodies.item(i).name = name
                    if cable_app:
                        pf.bodies.item(i).appearance = cable_app
            except Exception:
                b.errors.append("pipe %s: %s" % (name, traceback.format_exc()[-300:]))
    except Exception:
        b.errors.append("cables: " + traceback.format_exc()[-500:])

    app.activeViewport.fit()
    return {"seconds": round(time.time() - t0, 1), "components_built": len(built),
            "occurrences": root.allOccurrences.count, "bodies": sum(c.bRepBodies.count for c in comps.values()),
            "errors": b.errors[:30], "error_count": len(b.errors)}
