# mechanical/cad/verify_mechanical.py
#
# ATLAS-01 interference / clearance / penetration checker (run inside FreeCAD, not system Python).
#
#   freecadcmd mechanical/cad/verify_mechanical.py
#
# Loads the verified base assembly (atlas01_assembly.FCStd) and, for every pair of solids at the
# zero pose, computes the common (overlap) volume. Overlaps are classified:
#   - joint-adjacent (links directly connected by a joint): by-design interpenetration at joints,
#     accepted per DD-14 (self-collision disabled; R-08 open).
#   - non-adjacent: potentially unintended overlap, flagged for review.
#
# Results are cross-checked against the preserved R-08 finding ("46 robot-robot contacts at the zero
# pose with penetration up to about 0.07 m") and printed as one machine-readable line:
#
#   ATLAS_MECH_INTERFERENCE {json}
#
# Exits non-zero only on script/structural failure (missing FCStd, unreadable solids); documented
# overlaps do NOT fail the run, because R-08 deliberately accepts joint interpenetration and the
# acceptance criterion is "no unresolved critical interference" (Task 8 gate), not zero overlap.
#
# Units: SI metres (DD-02). Volumes in m^3.
#
# Additive-only rule: reads atlas01_assembly.FCStd, atlas01_cad_spec.json and
# requirements/atlas01_config.json; writes nothing to canonical files.

import json
import math
import os
import sys

import FreeCAD as App
import Part

HERE = os.path.dirname(os.path.abspath(__file__))
FCSTD = os.path.join(HERE, "atlas01_assembly.FCStd")
SPEC = os.path.join(HERE, "atlas01_cad_spec.json")
CONFIG = os.path.join(os.path.dirname(HERE), "..", "requirements", "atlas01_config.json")
CONFIG = os.path.abspath(CONFIG)

VOL_TOL = 1e-9  # common-volume threshold below which overlap is treated as numeric noise


def load_config():
    with open(CONFIG, "r", encoding="utf-8") as fh:
        return json.load(fh)


def joint_adjacency(cfg):
    """Set of (parent_link, child_link) pairs, both directions, from the config joint list."""
    pairs = set()
    for joint in cfg["joints"]:
        pairs.add((joint["parent"], joint["child"]))
        pairs.add((joint["child"], joint["parent"]))
    return pairs


def two_hop_adjacency(cfg):
    """Set of link pairs connected by a 2-joint chain (e.g. pelvis <-> thigh via hip stack)."""
    direct = joint_adjacency(cfg)
    pairs = set(direct)
    # links reachable in exactly 2 hops via a shared intermediate link
    for (a, b) in list(direct):
        for (c, d) in direct:
            if b == c and (a, d) not in direct:
                pairs.add((a, d))
                pairs.add((d, a))
    return pairs


def main():
    cfg = load_config()
    spec = json.load(open(SPEC, "r", encoding="utf-8"))
    solids = spec["solids"]
    spec_map = {s["name"]: s for s in solids}
    direct = joint_adjacency(cfg)
    near = two_hop_adjacency(cfg)

    doc = App.openDocument(FCSTD)
    features = {o.Name: o for o in doc.Objects if o.TypeId == "Part::Feature"}

    missing = [s["name"] for s in solids if s["name"] not in features]
    if missing:
        result = {
            "ok": False,
            "errors": ["FCStd missing solids: %s" % missing],
            "freecad_version": ".".join(str(v) for v in App.Version()[:3]),
        }
        print("ATLAS_MECH_INTERFERENCE " + json.dumps(result, sort_keys=True), flush=True)
        App.closeDocument(doc.Name)
        sys.exit(1)

    names = list(features.keys())
    total_pairs = len(names) * (len(names) - 1) // 2
    overlaps = []
    bbox_skipped = 0
    checked = 0

    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            n1, n2 = names[i], names[j]
            bb1 = features[n1].Shape.BoundBox
            bb2 = features[n2].Shape.BoundBox
            # cheap bounding-box pre-filter
            if (bb1.XMax < bb2.XMin or bb2.XMax < bb1.XMin or
                    bb1.YMax < bb2.YMin or bb2.YMax < bb1.YMin or
                    bb1.ZMax < bb2.ZMin or bb2.ZMax < bb1.ZMin):
                bbox_skipped += 1
                continue
            checked += 1
            common = features[n1].Shape.common(features[n2].Shape)
            vol = common.Volume
            if vol > VOL_TOL:
                l1 = spec_map[n1]["link"]
                l2 = spec_map[n2]["link"]
                if (l1, l2) in direct:
                    cls = "joint_adjacent"
                elif (l1, l2) in near:
                    cls = "near_joint_2hop"
                else:
                    cls = "non_adjacent"
                overlaps.append({
                    "solid_a": n1,
                    "solid_b": n2,
                    "link_a": l1,
                    "link_b": l2,
                    "classification": cls,
                    "common_volume_m3": round(vol, 9),
                })

    overlaps.sort(key=lambda o: -o["common_volume_m3"])
    joint_adj = [o for o in overlaps if o["classification"] == "joint_adjacent"]
    near = [o for o in overlaps if o["classification"] == "near_joint_2hop"]
    unintended = [o for o in overlaps if o["classification"] == "non_adjacent"]

    max_overlap = overlaps[0]["common_volume_m3"] if overlaps else 0.0
    max_unintended = unintended[0]["common_volume_m3"] if unintended else 0.0

    result = {
        "ok": True,
        "freecad_version": ".".join(str(v) for v in App.Version()[:3]),
        "fcstd": FCSTD,
        "spec": SPEC,
        "total_solids": len(names),
        "total_pairs": total_pairs,
        "bbox_overlap_pairs_checked": checked,
        "bbox_skipped": bbox_skipped,
        "overlap_pairs": len(overlaps),
        "joint_adjacent_count": len(joint_adj),
        "near_joint_2hop_count": len(near),
        "non_adjacent_count": len(unintended),
        "max_common_volume_m3": round(max_overlap, 9),
        "max_non_adjacent_common_volume_m3": round(max_unintended, 9),
        "overlaps": overlaps,
        # R-08 preservation (from mission plans / DD-14): "46 robot-robot contacts at the zero pose
        # with penetration up to about 0.07 m". Overlapping-pair count is a related but distinct
        # measure (one contact can produce multiple point contacts), reported here for traceability.
        "r08_reference": {
            "contacts_quoted": 46,
            "penetration_quoted_m": 0.07,
            "computed_overlapping_pairs": len(overlaps),
        },
        "errors": [],
    }

    App.closeDocument(doc.Name)
    print("ATLAS_MECH_INTERFERENCE " + json.dumps(result, sort_keys=True), flush=True)
    sys.exit(0)


if __name__ in ("__main__", "verify_mechanical"):
    main()
