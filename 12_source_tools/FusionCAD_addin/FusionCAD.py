"""Autodesk Fusion add-in. CAD calls run exclusively on Fusion's main thread."""
import json
import math
import os
from pathlib import Path
import re
import secrets
import threading
import traceback
import uuid

import adsk.core
import adsk.fusion
from .bridge import BridgeServer

_app = None
_server = None
_thread = None
_event = None
_handler = None
_documents = []
_event_id = "fusion_cad_bridge_" + uuid.uuid4().hex
_directory = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "FusionCAD"
_connection = _directory / "connection.json"
_scripts = _directory / "scripts"


def document_info():
    document = _app.activeDocument
    if not document:
        return None
    for existing, token in _documents:
        if existing.isValid and existing == document:
            return {"document_id": token, "name": document.name}
    token = uuid.uuid4().hex
    _documents.append((document, token))
    return {"document_id": token, "name": document.name}


def design_for(args=None):
    info = document_info()
    design = adsk.fusion.Design.cast(_app.activeProduct)
    if not info or not design:
        raise ValueError("Open a Fusion design and activate the Design workspace first.")
    if args is not None and args.get("document_id") != info["document_id"]:
        raise ValueError("The active document changed. Inspect it before making changes.")
    return design


def items(collection, limit=200):
    return [collection.item(i) for i in range(min(collection.count, limit))]


def point_mm(point):
    return [round(point.x * 10, 6), round(point.y * 10, 6), round(point.z * 10, 6)]


def inspect():
    design = design_for()
    components = []
    for component in items(design.allComponents):
        bodies = []
        for body in items(component.bRepBodies):
            bounds = body.boundingBox
            bodies.append({"name": body.name, "is_solid": body.isSolid, "volume_mm3": body.volume * 1000,
                           "bounds_mm": {"min": point_mm(bounds.minPoint), "max": point_mm(bounds.maxPoint)}})
        components.append({"name": component.name, "body_count": component.bRepBodies.count, "bodies": bodies,
                           "sketch_count": component.sketches.count,
                           "sketches": [{"name": s.name, "profile_count": s.profiles.count} for s in items(component.sketches)]})
    selection = _app.userInterface.activeSelections
    selected = []
    for s in items(selection):
        entity = s.entity
        selected.append({"type": entity.objectType, "name": getattr(entity, "name", "")})
    return {**document_info(), "units": design.unitsManager.defaultLengthUnits,
            "component_count": design.allComponents.count, "components": components,
            "bounds_coordinate_system": "component-local", "selected": selected,
            "selection_count": selection.count, "item_limit": 200}


def numeric(args, key, positive=False):
    value = args.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(key + " must be a finite number in mm")
    if abs(value) > 100000 or (positive and value <= 0):
        raise ValueError(key + " is outside the supported range")
    return value / 10.0  # Fusion's internal length unit is cm.


def create_solid(method, args):
    design = design_for(args)
    label = args.get("name")
    if not isinstance(label, str) or not 1 <= len(label.strip()) <= 120:
        raise ValueError("name must contain 1 to 120 characters")
    x = numeric(args, "x_mm")
    y = numeric(args, "y_mm")
    height = numeric(args, "height_mm", True)
    if method == "create_box":
        width, depth = numeric(args, "width_mm", True), numeric(args, "depth_mm", True)
    else:
        radius = numeric(args, "radius_mm", True)
    occurrence = design.rootComponent.occurrences.addNewComponent(adsk.core.Matrix3D.create())
    try:
        component = occurrence.component
        component.name = label
        sketch = component.sketches.add(component.xYConstructionPlane)
        sketch.name = label + " Profile"
        origin = adsk.core.Point3D.create(x, y, 0)
        if method == "create_box":
            sketch.sketchCurves.sketchLines.addTwoPointRectangle(origin, adsk.core.Point3D.create(x + width, y + depth, 0))
        else:
            sketch.sketchCurves.sketchCircles.addByCenterRadius(origin, radius)
        feature = component.features.extrudeFeatures.addSimple(
            sketch.profiles.item(0), adsk.core.ValueInput.createByReal(height),
            adsk.fusion.FeatureOperations.NewBodyFeatureOperation)
        if not feature or feature.bodies.count == 0:
            raise RuntimeError("Fusion did not produce a solid")
        feature.name = label + " Extrusion"
        body = feature.bodies.item(0)
        body.name = label
        sketch.isVisible = False
        return {**document_info(), "component": component.name, "body": body.name, "volume_mm3": body.volume * 1000}
    except Exception as exc:
        try:
            occurrence.deleteMe()
        except Exception:
            raise RuntimeError(str(exc) + "; cleanup failed. Inspect the design before retrying.") from exc
        raise


def dispatch(method, args):
    if method == "fusion_status":
        return {"connected": True, "fusion_version": _app.version, "active_document": document_info(), "bridge_version": "0.1.0"}
    if method == "inspect_design":
        return inspect()
    if method == "new_design":
        _app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        return {**document_info(), "saved": False}
    if method in ("create_box", "create_cylinder"):
        return create_solid(method, args)
    if method == "list_parameters":
        design = design_for(args)
        limit = args.get("limit", 100)
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500")
        return {**document_info(), "total": design.allParameters.count,
                "parameters": [{"name": p.name, "expression": p.expression, "unit": p.unit, "comment": p.comment,
                                "is_user_parameter": bool(adsk.fusion.UserParameter.cast(p))} for p in items(design.allParameters, limit)]}
    if method == "set_parameter":
        design = design_for(args)
        parameter = design.userParameters.itemByName(args.get("name", ""))
        if not parameter:
            raise ValueError("User parameter does not exist. Read list_parameters first.")
        expression = args.get("expression")
        if not isinstance(expression, str) or not 1 <= len(expression) <= 500:
            raise ValueError("expression must contain 1 to 500 characters")
        if not design.unitsManager.isValidExpression(expression, parameter.unit):
            raise ValueError("Expression is not valid for this parameter's units")
        old = parameter.expression
        try:
            parameter.expression = expression
        except Exception:
            try:
                parameter.expression = old
            except Exception:
                raise RuntimeError("Parameter update and restoration failed. Inspect the design before retrying.")
            raise
        return {**document_info(), "name": parameter.name, "old_expression": old, "expression": parameter.expression}
    if method == "export_design":
        design = design_for(args)
        filename, fmt = args.get("filename", ""), args.get("format")
        if not isinstance(filename, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", filename):
            raise ValueError("Use a base filename with only letters, digits, underscores, or hyphens")
        if filename.upper() in {"CON", "PRN", "AUX", "NUL", *("COM%d" % i for i in range(1, 10)), *("LPT%d" % i for i in range(1, 10))}:
            raise ValueError("This filename is reserved by Windows")
        if fmt not in ("step", "stl", "f3d"):
            raise ValueError("Unsupported export format")
        directory = _directory / "exports"
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / (filename + "." + fmt)
        if path.exists():
            raise ValueError("Export already exists; choose another filename")
        manager = design.exportManager
        if fmt == "step":
            options = manager.createSTEPExportOptions(str(path), design.rootComponent)
        elif fmt == "stl":
            options = manager.createSTLExportOptions(design.rootComponent, str(path))
            options.sendToPrintUtility = False
        else:
            options = manager.createFusionArchiveExportOptions(str(path), design.rootComponent)
        if not manager.execute(options) or not path.exists():
            raise RuntimeError("Fusion export failed; a partial file may exist")
        return {"path": str(path), "format": fmt, "bytes": path.stat().st_size}
    if method == "run_script":
        return run_script(args)
    raise ValueError("Unknown operation: " + method)


def run_script(args):
    # Only scripts placed in %LOCALAPPDATA%\FusionCAD\scripts can run; the script defines run_fc(app, args) -> dict.
    name = args.get("script", "")
    if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}\.py", name):
        raise ValueError("script must be a .py file name inside the FusionCAD scripts folder")
    path = _scripts / name
    if not path.is_file():
        raise ValueError("Script not found: " + str(path))
    namespace = {"__name__": "fusioncad_script", "__file__": str(path), "adsk": adsk}
    try:
        exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), namespace)
        result = namespace["run_fc"](_app, args.get("args", {}))
    except Exception:
        raise RuntimeError(traceback.format_exc()[-6000:])
    return result if isinstance(result, dict) else {"result": result}


class MainThreadHandler(adsk.core.CustomEventHandler):
    def notify(self, args):
        if _server:
            _server.execute(args.additionalInfo, dispatch)


def run(context):
    global _app, _server, _thread, _event, _handler
    if _server:
        return
    _app = adsk.core.Application.get()
    try:
        _directory.mkdir(parents=True, exist_ok=True)
        if _connection.exists():
            # Do not replace the connection for another running Fusion instance.
            import urllib.request
            try:
                current = json.loads(_connection.read_text(encoding="utf-8"))
                request = urllib.request.Request("http://127.0.0.1:%d/call" % current["port"],
                    data=b'{"method":"fusion_status","args":{}}',
                    headers={"Authorization": "Bearer " + current["token"], "Content-Type": "application/json"})
                with urllib.request.urlopen(request, timeout=2):
                    raise RuntimeError("FusionCAD is already running in another Fusion instance.")
            except (OSError, ValueError, KeyError):
                pass
        _event = _app.registerCustomEvent(_event_id)
        _handler = MainThreadHandler()
        _event.add(_handler)
        token = secrets.token_hex(32)
        _scripts.mkdir(parents=True, exist_ok=True)
        _server = BridgeServer(token, lambda job_id: _app.fireCustomEvent(_event_id, job_id), timeout=600)
        _thread = threading.Thread(target=_server.serve_forever, daemon=True, name="FusionCAD-HTTP")
        _thread.start()
        temporary = _connection.with_suffix(".tmp")
        temporary.write_text(json.dumps({"port": _server.server_port, "token": token}), encoding="utf-8")
        temporary.replace(_connection)
        _app.log("FusionCAD local bridge started.")
    except Exception:
        error = traceback.format_exc()
        stop(context)
        _app.userInterface.messageBox("FusionCAD could not start:\n" + error)


def stop(context):
    global _server, _thread, _event, _handler
    if _server:
        token = _server.token
        _server.shutdown()
        _server.server_close()
        try:
            if json.loads(_connection.read_text(encoding="utf-8")).get("token") == token:
                _connection.unlink()
        except (OSError, ValueError):
            pass
        _server = None
    if _thread:
        _thread.join(timeout=2)
        _thread = None
    if _event:
        _event.remove(_handler)
        _app.unregisterCustomEvent(_event_id)
        _event = None
        _handler = None
    _documents.clear()
