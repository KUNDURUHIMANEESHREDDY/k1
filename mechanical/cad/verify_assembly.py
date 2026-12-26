# ATLAS-01 CAD assembly verifier (run inside FreeCAD, not system Python).
#
#   freecadcmd mechanical/cad/verify_assembly.py
#
# Opens atlas01_assembly.FCStd and atlas01_assembly.step beside this file and checks that the
# solids FreeCAD actually built agree with atlas01_cad_spec.json: count, names, placements,
# volumes, and the zero-to-target-height bounding box. Prints one machine-readable line:
#
#   ATLAS_CAD_VERIFY {json}
#
# and exits non-zero when any check fails. FreeCAD 26.3 exposes the global position through
# Shape.BoundBox directly (Shape already carries the Placement); do not transform it a second time.

import json
import math
import os
import sys

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = os.path.join(HERE, "atlas01_cad_spec.json")
FCSTD = os.path.join(HERE, "atlas01_assembly.FCStd")
STEP = os.path.join(HERE, "atlas01_assembly.step")

POS_TOL = 1e-6
VOL_TOL = 1e-9
HEIGHT_TOL = 5e-3


def expected_volume(solid):
    d = solid["dims"]
    if solid["shape"] == "box":
        return d["size"][0] * d["size"][1] * d["size"][2]
    if solid["shape"] == "cylinder":
        return math.pi * d["radius"] ** 2 * d["length"]
    if solid["shape"] == "sphere":
        return 4.0 / 3.0 * math.pi * d["radius"] ** 3
    raise ValueError("unsupported shape %r" % solid["shape"])


def main():
    spec = json.load(open(SPEC, "r", encoding="utf-8"))
    solids = spec["solids"]
    result = {
        "freecad_version": ".".join(str(v) for v in App.Version()[:3]),
        "fcstd_present": os.path.exists(FCSTD),
        "step_present": os.path.exists(STEP),
        "expected_solids": len(solids),
        "errors": [],
    }
    if not result["fcstd_present"]:
        result["errors"].append("atlas01_assembly.FCStd is missing")
        return finish(result)

    doc = App.openDocument(FCSTD)
    features = {o.Name: o for o in doc.Objects if o.TypeId == "Part::Feature"}
    groups = {o.Name for o in doc.Objects if o.TypeId == "App::DocumentObjectGroup"}
    result["fcstd_solids"] = len(features)
    result["link_groups"] = len(groups)

    if len(features) != len(solids):
        result["errors"].append("FCStd has %d features, spec has %d" % (len(features), len(solids)))
    if set(features) != {s["name"] for s in solids}:
        missing = sorted({s["name"] for s in solids} - set(features))
        extra = sorted(set(features) - {s["name"] for s in solids})
        result["errors"].append("solid names differ: missing=%s extra=%s" % (missing, extra))
    expected_groups = {"link_" + link for link in {s["link"] for s in solids}}
    if groups != expected_groups:
        result["errors"].append("link groups differ: %s" % sorted(expected_groups ^ groups))

    worst_pos = 0.0
    worst_vol = 0.0
    zmin, zmax = float("inf"), float("-inf")
    xmin, xmax, ymin, ymax = (float("inf"), float("-inf")) * 2
    total_volume = 0.0
    for solid in solids:
        obj = features.get(solid["name"])
        if obj is None:
            continue
        m = solid["matrix_4x4"]
        placement = obj.Placement
        pos_err = max(
            abs(placement.Base.x - m[3]),
            abs(placement.Base.y - m[7]),
            abs(placement.Base.z - m[11]),
        )
        rot = placement.Rotation.toMatrix()
        rot_err = 0.0
        for r in range(3):
            for c in range(3):
                rot_err = max(rot_err, abs(getattr(rot, "A%d%d" % (r + 1, c + 1)) - m[r * 4 + c]))
        worst_pos = max(worst_pos, pos_err, rot_err)
        shape = obj.Shape
        worst_vol = max(worst_vol, abs(shape.Volume - expected_volume(solid)))
        total_volume += shape.Volume
        box = shape.BoundBox
        xmin, xmax = min(xmin, box.XMin), max(xmax, box.XMax)
        ymin, ymax = min(ymin, box.YMin), max(ymax, box.YMax)
        zmin, zmax = min(zmin, box.ZMin), max(zmax, box.ZMax)

    result["placement_max_error"] = worst_pos
    result["volume_max_error"] = worst_vol
    result["bbox_min_m"] = [round(xmin, 6), round(ymin, 6), round(zmin, 6)]
    result["bbox_max_m"] = [round(xmax, 6), round(ymax, 6), round(zmax, 6)]
    result["height_m"] = round(zmax - zmin, 6)
    result["total_volume_m3"] = round(total_volume, 9)
    if worst_pos > POS_TOL:
        result["errors"].append("placement error %.3e exceeds %.0e" % (worst_pos, POS_TOL))
    if worst_vol > VOL_TOL:
        result["errors"].append("volume error %.3e exceeds %.0e" % (worst_vol, VOL_TOL))
    if abs(zmin) > 1e-6:
        result["errors"].append("sole is at z=%.6f, expected 0" % zmin)
    if abs((zmax - zmin) - 1.70) > HEIGHT_TOL:
        result["errors"].append("bbox height %.6f does not match 1.70 m" % (zmax - zmin))

    if result["step_present"]:
        step = Part.read(STEP)
        result["step_volume_m3"] = round(step.Volume, 9)
        result["step_bbox_z"] = [round(step.BoundBox.ZMin, 6), round(step.BoundBox.ZMax, 6)]
        if abs(step.Volume - total_volume) > 1e-6:
            result["errors"].append("STEP volume %.9f differs from FCStd %.9f" % (step.Volume, total_volume))
        if abs(step.BoundBox.ZMin) > 1e-6 or abs(step.BoundBox.ZMax - 1.70) > HEIGHT_TOL:
            result["errors"].append("STEP z range is not 0.000 to 1.700 m")

    App.closeDocument(doc.Name)
    return finish(result)


def finish(result):
    result["ok"] = not result["errors"]
    # flush=True matters: FreeCADCmd calls SystemExit before Python flushes buffered stdout.
    print("ATLAS_CAD_VERIFY " + json.dumps(result, sort_keys=True), flush=True)
    return 0 if result["ok"] else 1


if __name__ in ("__main__", "verify_assembly"):
    sys.exit(main())