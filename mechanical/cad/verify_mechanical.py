# mechanical/cad/verify_mechanical.py
#
# ATLAS-01 interference / clearance / penetration checker (run inside FreeCAD, not system Python).
#
#   freecadcmd mechanical/cad/verify_mechanical.py          # zero pose (default, unchanged)
#   freecadcmd mechanical/cad/verify_mechanical.py --limit-pose   # also checks joint-limit poses
#
# Loads the verified base assembly (atlas01_assembly.FCStd) and, for every pair of solids at the
# zero pose, computes the common (overlap) volume. Overlaps are classified:
#   - joint-adjacent (links directly connected by a joint): by-design interpenetration at joints,
#     accepted per DD-14 (self-collision disabled; R-08 open).
#   - non-adjacent: potentially unintended overlap, flagged for review.
#
# With --limit-pose (or ATLAS01_LIMIT_POSE=1), each actuated joint is additionally driven to its
# configured lower and upper limit_rad (read from requirements/atlas01_config.json, never invented).
# Placements are rebuilt through the kinematic tree using the mandated delta-from-zero-pose formula
# (one joint at a time, all other joints at zero) and the pairwise common-volume check is re-run
# per pose. Tested poses, collisions, skipped joints and limitations are recorded in the same
# ATLAS_MECH_INTERFERENCE verdict under the "limit_pose" key.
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
# Units: SI metres (DD-02). Volumes in m^3. Joint angles: radians (DD-02).
#
# Additive-only rule: reads atlas01_assembly.FCStd, atlas01_cad_spec.json and
# requirements/atlas01_config.json; writes nothing to canonical files. Link placements are
# recomputed in memory and the original placements are restored before closing; the native
# assembly is never saved or overwritten.

import json
import math
import os
import sys

import FreeCAD as App

HERE = os.path.dirname(os.path.abspath(__file__))
FCSTD = os.path.join(HERE, "atlas01_assembly.FCStd")
SPEC = os.path.join(HERE, "atlas01_cad_spec.json")
CONFIG = os.path.join(os.path.dirname(HERE), "..", "requirements", "atlas01_config.json")
CONFIG = os.path.abspath(CONFIG)

VOL_TOL = 1e-9  # common-volume threshold below which overlap is treated as numeric noise

LIMIT_POSE_FLAG = "--limit-pose"
LIMIT_POSE_ENV = "ATLAS01_LIMIT_POSE"
LIMIT_POSE_TRUE = {"1", "true", "yes", "on"}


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


def limit_pose_enabled(argv):
    """--limit-pose flag or ATLAS01_LIMIT_POSE env var; zero pose remains the default."""
    if LIMIT_POSE_FLAG in argv:
        return True
    return os.environ.get(LIMIT_POSE_ENV, "").strip().lower() in LIMIT_POSE_TRUE


def joint_limit_info(joint):
    """Return (options, reason) for a joint's limit_rad.

    options: [("lower", rad), ("upper", rad)] or None if the joint has no usable limit information.
    reason: None when usable, otherwise a human-readable limitation reason.

    Limits are read strictly from requirements/atlas01_config.json joints[*].limit_rad: never
    invented, never clamped. Missing, null, non-numeric or degenerate (lower == upper) limits are
    reported as limitations rather than skipped silently.
    """
    limits = joint.get("limit_rad")
    if not isinstance(limits, list) or len(limits) != 2:
        return None, "limit_rad missing or not a length-2 list in requirements/atlas01_config.json"
    lower, upper = limits
    if lower is None or upper is None:
        return None, "limit_rad lower/upper is null in requirements/atlas01_config.json"
    try:
        lower_f = float(lower)
        upper_f = float(upper)
    except (TypeError, ValueError):
        return None, "limit_rad values are not numeric in requirements/atlas01_config.json"
    if lower_f == upper_f:
        return None, "degenerate limit range (lower == upper == %r) in requirements/atlas01_config.json" % lower_f
    return [("lower", lower_f), ("upper", upper_f)], None


def usable_limits(cfg):
    """joint name -> [("lower", rad), ("upper", rad)] for joints with usable limit_rad.

    Joints lacking usable lower/upper limit information are omitted: the caller reports the
    limitation instead of inventing values.
    """
    usable = {}
    for joint in cfg["joints"]:
        options, _reason = joint_limit_info(joint)
        if options:
            usable[joint["name"]] = options
    return usable


def build_kinematic_tree(cfg):
    """parent_link -> [child_link, ...] and child_link -> parent_link from the config joint list."""
    children = {}
    parent_of = {}
    for joint in cfg["joints"]:
        children.setdefault(joint["parent"], []).append(joint["child"])
        parent_of[joint["child"]] = joint["parent"]
    return children, parent_of


def validate_kinematic_tree(cfg, spec):
    """Check links, parents, cycles and reachability of the kinematic tree.

    Returns (ok, errors). A structurally invalid tree must not yield a COMPLETE verdict.
    """
    errors = []
    links = {link["name"] for link in cfg.get("links", [])}
    root = cfg["frames"]["root_link"]

    if root not in links:
        errors.append("root link %r is not a configured link" % (root,))

    for joint in cfg["joints"]:
        if joint["parent"] not in links:
            errors.append("joint %r: parent %r is not a configured link" % (joint["name"], joint["parent"]))
        if joint["child"] not in links:
            errors.append("joint %r: child %r is not a configured link" % (joint["name"], joint["child"]))
        if joint["parent"] == joint["child"]:
            errors.append("joint %r: parent and child are the same link (%r)" % (joint["name"], joint["parent"]))

    _children, parent_of = build_kinematic_tree(cfg)

    # Duplicate-parent detection: a link claimed as a child by more than one joint is invalid.
    # build_kinematic_tree above silently keeps only the last parent (last joint wins), so inspect
    # the full claim list directly instead of relying on parent_of, which would mask the duplicate.
    child_to_parents = {}
    for joint in cfg["joints"]:
        child_to_parents.setdefault(joint["child"], []).append(joint["parent"])
    for child in sorted(child_to_parents):
        parents = child_to_parents[child]
        distinct = []
        for parent in parents:
            if parent not in distinct:
                distinct.append(parent)
        if len(distinct) > 1:
            errors.append(
                "link %r has multiple parents (%s); a kinematic-tree link must have exactly one parent"
                % (child, ", ".join(repr(p) for p in distinct))
            )

    for child, parent in parent_of.items():
        if child == root:
            errors.append("root link %r is a child of joint -> %r" % (root, parent))
    for link in links:
        if link != root and link not in parent_of:
            errors.append("link %r has no parent joint (disconnected from root %r)" % (link, root))

    # Cycles: following parent pointers must terminate at the root without revisiting a link.
    for link in links:
        seen = set()
        node = link
        while node in parent_of:
            if node in seen:
                errors.append("kinematic cycle detected at link %r" % (node,))
                break
            seen.add(node)
            node = parent_of[node]

    return (len(errors) == 0), errors


def link_zero_transforms(features, spec_map):
    """Zero-pose world placement of each link, taken from the verified FCStd placements.

    The FCStd assembly is the verified zero pose (DD-09), so these placements are the authoritative
    T^0 references for the delta-from-zero-pose kinematics.
    """
    transforms = {}
    for solid in spec_map.values():
        transforms[solid["link"]] = features[solid["name"]].Placement
    return transforms


def descendants_of(children, start):
    """All links in the subtree rooted at start (including start), via child links."""
    found = []
    stack = [start]
    seen = {start}
    while stack:
        node = stack.pop()
        found.append(node)
        for child in children.get(node, []):
            if child not in seen:
                seen.add(child)
                stack.append(child)
    return found


def posed_link_placements(cfg, spec_map, zero_transforms, joint_angles):
    """World placement of every link at the given joint angles (radians).

    Implements the mandated delta-from-zero-pose kinematics. Let T_p^0 / T_c^0 be the zero-pose world
    transforms of joint J's parent/child link and T_pj the joint-origin transform (translation by
    origin_m, expressed in the parent link frame per the config link_frame_rule):

        T_jc^0 = T_pj^-1 (T_p^0)^-1 T_c^0
        T_c(q) = T_p^0 T_pj R(a, q) T_jc^0

    For each descendant link of J's child, the pose delta Delta T_c = T_c(q) (T_c^0)^-1 is applied:

        T_desc(q) = Delta T_c . T_desc^0

    Exactly one joint is posed; every other joint stays at zero. Returns {link: Placement}.
    """
    children, _parent_of = build_kinematic_tree(cfg)
    placements = dict(zero_transforms)

    if not joint_angles:
        return placements

    jname, angle_rad = next(iter(joint_angles.items()))
    joint = next((j for j in cfg["joints"] if j["name"] == jname), None)
    if joint is None:
        return placements

    parent = joint["parent"]
    child = joint["child"]
    origin = joint["origin_m"]
    axis = joint["axis"]

    T_p0 = zero_transforms[parent]
    T_c0 = zero_transforms[child]
    T_pj = App.Placement(App.Vector(origin[0], origin[1], origin[2]), App.Rotation())
    T_jc0 = T_pj.inverse() * T_p0.inverse() * T_c0
    R_q = App.Placement(App.Vector(0.0, 0.0, 0.0),
                        App.Rotation(App.Vector(axis[0], axis[1], axis[2]), math.degrees(angle_rad)))
    T_cq = T_p0 * T_pj * R_q * T_jc0
    delta = T_cq * T_c0.inverse()

    for desc in descendants_of(children, child):
        placements[desc] = delta * zero_transforms[desc]

    return placements


def apply_link_placements(features, spec, placements):
    """Write computed link placements onto the matching Part::Feature solids."""
    for solid in spec["solids"]:
        link = solid["link"]
        if link in placements:
            features[solid["name"]].Placement = placements[link]


def collect_overlaps(features, spec_map, direct, near):
    """Pairwise common-volume check at the current solid placements.

    The loop body is the verified zero-pose loop verbatim, so zero-pose results are unchanged.
    """
    names = list(features.keys())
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
    return overlaps, checked, bbox_skipped


def overlap_counts(overlaps):
    """Classify ranked overlaps into counts and maxima (zero-pose result shape preserved)."""
    joint_adj = [o for o in overlaps if o["classification"] == "joint_adjacent"]
    near = [o for o in overlaps if o["classification"] == "near_joint_2hop"]
    unintended = [o for o in overlaps if o["classification"] == "non_adjacent"]

    max_overlap = overlaps[0]["common_volume_m3"] if overlaps else 0.0
    max_unintended = unintended[0]["common_volume_m3"] if unintended else 0.0
    return joint_adj, near, unintended, max_overlap, max_unintended


def zero_pose_result(features, checked, bbox_skipped, overlaps):
    """Assemble the verified ATLAS_MECH_INTERFERENCE verdict for the zero pose."""
    joint_adj, near_cls, unintended, max_overlap, max_unintended = overlap_counts(overlaps)

    return {
        "ok": True,
        "freecad_version": ".".join(str(v) for v in App.Version()[:3]),
        "fcstd": FCSTD,
        "spec": SPEC,
        "total_solids": len(features),
        "total_pairs": len(features) * (len(features) - 1) // 2,
        "bbox_overlap_pairs_checked": checked,
        "bbox_skipped": bbox_skipped,
        "overlap_pairs": len(overlaps),
        "joint_adjacent_count": len(joint_adj),
        "near_joint_2hop_count": len(near_cls),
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


def _overlap_key(o):
    """Identity key for an overlap pair, independent of solid ordering."""
    return tuple(sorted((o["link_a"], o["link_b"])))


def run_limit_poses(cfg, spec, spec_map, features, direct, near, zero_non_adjacent_keys):
    """Drive each actuated joint to its lower and upper limit_rad, one joint at a time.

    All other joints stay at zero. Link placements are rebuilt through the kinematic tree using the
    mandated delta-from-zero-pose formula and the pairwise common-volume check is re-run per pose.
    Returns a structured report with tested poses, collisions, skipped joints and limitations.

    Completion status:
      COMPLETE: every actuated joint has both endpoints successfully evaluated.
      PARTIAL: any endpoint remains unevaluated, with a specific reason (missing/degenerate limits,
               tree-structure problems, or a per-pose failure).
    A successful report-generation run may exit zero while reporting PARTIAL; exit status is never
    treated as proof of complete coverage.
    """
    tree_ok, tree_errors = validate_kinematic_tree(cfg, spec)
    planned = usable_limits(cfg)

    zero_transforms = link_zero_transforms(features, spec_map)
    # Capture pristine placements so they can be restored: computations use in-memory placements
    # only and the native assembly is never saved or overwritten.
    original_placements = {name: feat.Placement for name, feat in features.items()}

    poses = []
    joints_report = []
    limitations = []
    new_non_adjacent = []
    tested = 0
    all_endpoints_tested = True

    for joint in cfg["joints"]:
        jname = joint["name"]
        options, reason = joint_limit_info(joint)
        joint_entry = {
            "joint": jname,
            "group": joint.get("group"),
            "lower_limit_rad": None,
            "upper_limit_rad": None,
            "status": "LIMITATION",
            "limitation_reason": None,
            "poses": [],
        }
        if not options:
            joint_entry["limitation_reason"] = reason
            limitations.append({"joint": jname, "reason": reason})
            poses.append({
                "joint": jname,
                "skipped": True,
                "skip_reason": reason,
                "angles_tested": [],
                "limit": None,
                "angle_rad": None,
            })
            all_endpoints_tested = False
            joints_report.append(joint_entry)
            continue

        joint_entry["lower_limit_rad"] = options[0][1]
        joint_entry["upper_limit_rad"] = options[1][1]
        joint_complete = True
        for label, angle_rad in options:
            joint_angles = {jname: angle_rad}
            try:
                placements = posed_link_placements(cfg, spec_map, zero_transforms, joint_angles)
                apply_link_placements(features, spec, placements)
                overlaps, checked, bbox_skipped = collect_overlaps(
                    features, spec_map, direct, near)
                joint_adj, near_cls, unintended, max_overlap, max_unintended = overlap_counts(
                    overlaps)
                pose_entry = {
                    "joint": jname,
                    "limit": label,
                    "angle_rad": angle_rad,
                    "skipped": False,
                    "skip_reason": None,
                    "bbox_overlap_pairs_checked": checked,
                    "bbox_skipped": bbox_skipped,
                    "overlap_pairs": len(overlaps),
                    "joint_adjacent_count": len(joint_adj),
                    "near_joint_2hop_count": len(near_cls),
                    "non_adjacent_count": len(unintended),
                    "max_common_volume_m3": round(max_overlap, 9),
                    "max_non_adjacent_common_volume_m3": round(max_unintended, 9),
                    "overlaps": overlaps,
                }
                new_pairs = [o for o in unintended if _overlap_key(o) not in zero_non_adjacent_keys]
                if new_pairs:
                    pose_entry["new_non_adjacent_vs_zero"] = new_pairs
                    new_non_adjacent.append({
                        "joint": jname,
                        "limit": label,
                        "angle_rad": angle_rad,
                        "overlaps": new_pairs,
                    })
                poses.append(pose_entry)
                joint_entry["poses"].append(pose_entry)
                tested += 1
            except Exception as exc:  # noqa: BLE001  # record the failure, keep testing the remaining poses
                joint_complete = False
                all_endpoints_tested = False
                failure = "%s: %s" % (type(exc).__name__, exc)
                limitations.append({"joint": jname, "limit": label, "reason": failure})
                pose_entry = {
                    "joint": jname,
                    "limit": label,
                    "angle_rad": angle_rad,
                    "skipped": False,
                    "skip_reason": None,
                    "failed": True,
                    "failure": failure,
                }
                poses.append(pose_entry)
                joint_entry["poses"].append(pose_entry)
        if joint_complete:
            joint_entry["status"] = "COMPLETE"
        else:
            all_endpoints_tested = False
        joints_report.append(joint_entry)

    # Restore original placements: the native assembly must not be left in a posed state.
    for name, feat in features.items():
        feat.Placement = original_placements[name]

    status = ("COMPLETE"
              if (tree_ok and all_endpoints_tested and tested == len(cfg["joints"]) * 2)
              else "PARTIAL")
    status_reason = (None if status == "COMPLETE"
                     else ("; ".join(tree_errors) if tree_errors else
                           "not all limit-pose endpoints evaluated"))

    return {
        "enabled": True,
        "status": status,
        "status_reason": status_reason,
        "tree_valid": tree_ok,
        "tree_errors": tree_errors,
        "joints_in_config": len(cfg["joints"]),
        "joints_with_limits": len(planned),
        "poses_planned": len(cfg["joints"]) * 2,
        "poses_tested": tested,
        "poses": poses,
        "joints": joints_report,
        "limitations": limitations,
        "new_non_adjacent_vs_zero": new_non_adjacent,
        "freecad_version": ".".join(str(v) for v in App.Version()[:3]),
    }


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

    # Zero pose: verified behaviour, unchanged.
    overlaps, checked, bbox_skipped = collect_overlaps(features, spec_map, direct, near)
    result = zero_pose_result(features, checked, bbox_skipped, overlaps)

    # Optional joint-limit-pose mode: an additive section; the zero-pose verdict above is untouched.
    if limit_pose_enabled(sys.argv):
        zero_non_adjacent_keys = {
            _overlap_key(o) for o in overlaps if o["classification"] == "non_adjacent"
        }
        result["limit_pose"] = run_limit_poses(
            cfg, spec, spec_map, features, direct, near, zero_non_adjacent_keys)

    App.closeDocument(doc.Name)
    print("ATLAS_MECH_INTERFERENCE " + json.dumps(result, sort_keys=True), flush=True)
    sys.exit(0)


if __name__ in ("__main__", "verify_mechanical"):
    main()
