"""ATLAS-01 structural validator.

Checks the canonical config's schema, kinematic graph, mirror symmetry,
provisional actuator sizing and geometric targets. Emits a machine-readable
summary and a Markdown validation report. Exit code 0 = all checks passed.

Every run carries a provenance manifest: run id, config/schema/scenario
SHA-256 hashes, runner and dependency versions, the repository git
fingerprint, UTC start/finish times, the exit code and the failed checks.
The manifest is embedded in the ``--json`` summary, rendered as a
Provenance section of the ``--report``, written with ``--manifest-out``, or
printed to stdout when neither ``--json`` nor ``--report`` is used. No
manifest is produced for a config that cannot be loaded.

This validator proves internal consistency only. It is not a physical
validation and it does not prove the design will work.
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import platform
import sys
from pathlib import Path

import numpy as np

import atlas_core as core
import provenance

# Version of this validator, recorded as ``runner_version`` in manifests.
__version__ = "1.0"

REQUIRED_TOP_LEVEL = (
    "schema_version",
    "meta",
    "design_targets",
    "frames",
    "simulation_defaults",
    "torque_justification",
    "actuation",
    "links",
    "joints",
    "sensors",
    "validation_rules",
)

SI_UNIT_KEYS = ("length", "mass", "angle", "time", "force", "torque")

REQUIRED_LINK_KEYS = ("name", "mass_kg", "visual", "collision")
REQUIRED_JOINT_KEYS = (
    "name",
    "parent",
    "child",
    "origin_m",
    "axis",
    "limit_rad",
    "velocity_max_rad_s",
    "torque_max_nm",
    "group",
)

ACTUATION_JOINT_KEYS = (
    "kp_nm_per_rad",
    "kv_nms_per_rad",
    "armature_kg_m2",
    "damping_nms_per_rad",
)


def result(name, ok, detail=""):
    return {"name": name, "ok": bool(ok), "detail": detail}


def check_schema(cfg):
    missing = [key for key in REQUIRED_TOP_LEVEL if key not in cfg]
    units = cfg.get("meta", {}).get("units", {})
    missing_units = [key for key in SI_UNIT_KEYS if key not in units]
    bad_links = [
        link.get("name", "?")
        for link in cfg.get("links", [])
        if any(key not in link for key in REQUIRED_LINK_KEYS)
    ]
    bad_joints = [
        joint.get("name", "?")
        for joint in cfg.get("joints", [])
        if any(key not in joint for key in REQUIRED_JOINT_KEYS)
    ]
    ok = not (missing or missing_units or bad_links or bad_joints)
    detail = (
        f"missing top-level={missing}, missing units={missing_units}, "
        f"malformed links={bad_links}, malformed joints={bad_joints}"
    )
    return result("schema: required fields and SI units declared", ok, detail)


def check_unique_names(cfg):
    link_names = [link["name"] for link in cfg["links"]]
    joint_names = [joint["name"] for joint in cfg["joints"]]
    dup_links = sorted({n for n in link_names if link_names.count(n) > 1})
    dup_joints = sorted({n for n in joint_names if joint_names.count(n) > 1})
    ok = not dup_links and not dup_joints
    return result("names: links and joints are unique", ok, f"duplicate links={dup_links}, joints={dup_joints}")


def check_graph(cfg):
    links = core.link_map(cfg)
    joints = cfg["joints"]
    root = cfg["frames"]["root_link"]

    unknown = sorted(
        {j["parent"] for j in joints if j["parent"] not in links}
        | {j["child"] for j in joints if j["child"] not in links}
    )
    parent_counts = {}
    for joint in joints:
        parent_counts[joint["child"]] = parent_counts.get(joint["child"], 0) + 1
    multi_parent = sorted(name for name, count in parent_counts.items() if count > 1)
    root_is_child = root in parent_counts
    orphans = sorted(name for name in links if name != root and name not in parent_counts)

    connected, cyclic = True, False
    try:
        order = core.topological_joints(cfg)
        connected = len(order) == len(joints)
    except ValueError as exc:
        connected = False
        cyclic = True
        order = []

    returns = []
    ok = not (unknown or multi_parent or root_is_child or orphans or cyclic)
    returns.append(result("graph: single rooted tree, connected and acyclic", ok,
                          f"root={root}, unknown_links={unknown}, links_with_multiple_parents={multi_parent}, "
                          f"root_has_parent={root_is_child}, unreachable_links={orphans}, cycle_detected={cyclic}"))
    returns.append(result("graph: joint count equals link count minus one",
                          len(joints) == len(links) - 1,
                          f"links={len(links)}, joints={len(joints)}"))
    return returns


def check_dof(cfg):
    dof = len(cfg["joints"])
    target = int(cfg["design_targets"]["dof_target"])
    groups = {}
    for joint in cfg["joints"]:
        groups.setdefault(joint["group"], []).append(joint["name"])
    summary = ", ".join(f"{name}={len(names)}" for name, names in sorted(groups.items()))
    return result("dof: actuated joint count equals design target", dof == target,
                  f"counted={dof}, target={target}; by group: {summary}")


def check_joint_definitions(cfg):
    issues = []
    for joint in cfg["joints"]:
        name = joint["name"]
        axis = np.asarray(joint["axis"], dtype=float)
        norm = float(np.linalg.norm(axis))
        if abs(norm - 1.0) > 1e-9:
            issues.append(f"{name}: axis not unit length (norm={norm})")
        lower, upper = joint["limit_rad"]
        if not lower < upper:
            issues.append(f"{name}: limit_rad is not ordered ({lower} >= {upper})")
        if lower < -math.pi or upper > math.pi:
            issues.append(f"{name}: limit outside [-pi, pi]")
        if joint["velocity_max_rad_s"] <= 0:
            issues.append(f"{name}: velocity_max_rad_s must be positive")
        if joint["torque_max_nm"] <= 0:
            issues.append(f"{name}: torque_max_nm must be positive")
    ok = not issues
    return result("joints: unit axes, ordered limits, positive torque and velocity", ok,
                  "; ".join(issues) if issues else f"checked {len(cfg['joints'])} joints")


def check_primitives(cfg):
    issues = []
    for link in cfg["links"]:
        for field in ("visual", "collision"):
            if not link[field]:
                issues.append(f"{link['name']}: empty {field} list")
            for prim in link[field]:
                kind = prim.get("type")
                if kind not in core._SUPPORTED_SHAPES:
                    issues.append(f"{link['name']}: unsupported primitive {kind!r}")
                if kind == "box" and not (len(prim.get("size", [])) == 3 and min(prim["size"]) > 0):
                    issues.append(f"{link['name']}: box needs three positive size values")
                if kind == "cylinder" and not (prim.get("radius", 0) > 0 and prim.get("length", 0) > 0):
                    issues.append(f"{link['name']}: cylinder needs positive radius and length")
                if kind == "sphere" and not prim.get("radius", 0) > 0:
                    issues.append(f"{link['name']}: sphere needs a positive radius")
    ok = not issues
    return result("geometry: primitive-only, no external mesh assets", ok,
                  "; ".join(issues) if issues else "no mesh references; all geometry is procedural primitives")


def check_mass_budget(cfg):
    total = sum(link["mass_kg"] for link in cfg["links"])
    budget = float(cfg["design_targets"]["mass_budget_kg"])
    bad = [link["name"] for link in cfg["links"] if link["mass_kg"] <= 0]
    ok = total <= budget and not bad
    headroom = budget - total
    return result("mass: positive link masses within budget", ok,
                  f"total={total:.2f} kg, budget={budget:.2f} kg, headroom={headroom:.2f} kg, non_positive={bad}")


def check_height(cfg):
    metrics = core.model_metrics(cfg)
    target = float(cfg["design_targets"]["height_m"])
    tolerance = float(cfg["design_targets"]["height_tolerance_m"])
    ok = abs(metrics["height_m"] - target) <= tolerance
    return result("geometry: zero-pose standing height equals target", ok,
                  f"measured={metrics['height_m']:.4f} m, target={target:.4f} m +/- {tolerance:.4f} m, "
                  f"ground_clearance={metrics['min_m'][2]:.4f} m")


def check_com(cfg):
    metrics = core.model_metrics(cfg)
    height = metrics["height_m"]
    ratio = (metrics["com_m"][2] - metrics["min_m"][2]) / height
    rules = cfg["validation_rules"]
    lo, hi = rules["min_whole_body_com_height_ratio"], rules["max_whole_body_com_height_ratio"]
    ok = lo <= ratio <= hi
    return result("mass: whole-body centre of mass inside the expected band", ok,
                  f"com_ratio={ratio:.3f}, allowed={lo}-{hi}, com_height={metrics['com_m'][2] - metrics['min_m'][2]:.4f} m, "
                  f"com_xy=({metrics['com_m'][0]:.4f}, {metrics['com_m'][1]:.4f}) m")


def check_mirror(cfg):
    joints = core.joint_map(cfg)
    links = core.link_map(cfg)
    issues = []
    pairs = 0
    for name, joint in joints.items():
        if not name.startswith("left_"):
            continue
        right_name = "right_" + name[len("left_"):]
        mirror = joints.get(right_name)
        if mirror is None:
            issues.append(f"{name}: no mirror joint {right_name}")
            continue
        pairs += 1
        expected_axis = (-joint["axis"][0], joint["axis"][1], -joint["axis"][2])
        if not np.allclose(mirror["axis"], expected_axis):
            issues.append(f"{right_name}: axis={mirror['axis']} expected={list(expected_axis)}")
        expected_origin = (joint["origin_m"][0], -joint["origin_m"][1], joint["origin_m"][2])
        if not np.allclose(mirror["origin_m"], expected_origin):
            issues.append(f"{right_name}: origin={mirror['origin_m']} expected={list(expected_origin)}")
        for key in ("limit_rad", "torque_max_nm", "velocity_max_rad_s"):
            if mirror[key] != joint[key]:
                issues.append(f"{right_name}: {key} differs from {name}")
        left_link = links[joint["child"]]
        right_link = links[mirror["child"]]
        if left_link["mass_kg"] != right_link["mass_kg"]:
            issues.append(f"{right_link['name']}: mass differs from {left_link['name']}")
        if left_link["collision"] != right_link["collision"]:
            issues.append(f"{right_link['name']}: collision primitives differ from {left_link['name']}")
    ok = not issues and (pairs > 0 or not cfg["validation_rules"].get("require_mirror_pairs", True))
    return result("symmetry: left/right mirror pairs match the mirror rule", ok,
                  "; ".join(issues) if issues else f"{pairs} joint pairs and their links verified")


def torque_table(cfg):
    spec = cfg["torque_justification"]
    assumptions = spec["assumptions"]
    g = float(assumptions["gravity_m_s2"])
    margin = float(assumptions["design_margin_factor"])
    total_mass = sum(link["mass_kg"] for link in cfg["links"])
    payload = float(cfg["design_targets"]["payload_per_hand_kg"])
    rows = []
    for joint in cfg["joints"]:
        declared = float(joint["torque_max_nm"])
        base = joint["name"]
        for side in ("left_", "right_"):
            if base.startswith(side):
                base = base[len(side):]
        if base in spec["total_mass_levers_m"]:
            lever = float(spec["total_mass_levers_m"][base])
            basis, load = "total_mass", total_mass
        elif base in spec["payload_levers_m"]:
            lever = float(spec["payload_levers_m"][base])
            basis, load = "payload", payload
        else:
            lever, basis, load = None, "minimum", None
        if lever is None:
            required = float(spec["default_minimum_torque_nm"])
            required_with_margin = required
        else:
            required = load * g * lever
            required_with_margin = required * margin
        rows.append({
            "joint": joint["name"],
            "group": joint["group"],
            "basis": basis,
            "requirement_nm": round(required_with_margin, 2),
            "declared_nm": declared,
            "ratio": round(declared / required_with_margin, 2),
            "ok": declared >= required_with_margin,
        })
    return rows


def check_torque(cfg):
    rows = torque_table(cfg)
    failing = [row for row in rows if not row["ok"]]
    ok = not failing
    detail = (
        f"{len(rows)} joints sized against a static load case; margins range "
        f"{min(r['ratio'] for r in rows):.2f}x to {max(r['ratio'] for r in rows):.2f}x"
        if ok
        else "; ".join(f"{r['joint']}={r['declared_nm']} N*m < {r['requirement_nm']} N*m" for r in failing)
    )
    return result("actuators: declared torque exceeds the static load case with margin", ok, detail)


def check_actuation(cfg):
    actuation = cfg.get("actuation", {})
    joint_names = [joint["name"] for joint in cfg["joints"]]
    entries = actuation.get("joints", {})
    issues = []
    missing_labels = [
        key for key in ("status", "source")
        if not str(actuation.get(key, "")).strip()
    ]
    if missing_labels:
        issues.append(f"missing labels={missing_labels}")
    gear = actuation.get("gear_ratio")
    if isinstance(gear, bool) or not isinstance(gear, (int, float)) or not math.isfinite(gear) or gear <= 0:
        issues.append(f"gear_ratio must be finite and > 0 (got {gear!r})")
    missing_joints = [name for name in joint_names if name not in entries]
    unknown_joints = sorted(set(entries) - set(joint_names))
    if missing_joints:
        issues.append(f"joints without actuation={missing_joints}")
    if unknown_joints:
        issues.append(f"unknown joints={unknown_joints}")
    for name in sorted(set(entries) & set(joint_names)):
        entry = entries[name]
        if not isinstance(entry, dict):
            issues.append(f"{name}: entry is not an object")
            continue
        for key in ACTUATION_JOINT_KEYS:
            if key not in entry:
                issues.append(f"{name}: missing {key}")
                continue
            value = entry[key]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                issues.append(f"{name}: {key} must be finite and positive (got {value!r})")
    ok = not issues
    detail = "; ".join(issues) if issues else (
        f"{len(joint_names)} joints covered exactly once; all gains, armature and damping finite and positive; "
        f"gear_ratio={gear}, status={actuation.get('status')}, source={actuation.get('source')}"
    )
    return result("actuation: config torque motor and joint impedance parameters cover every joint", ok, detail)


def check_sensors(cfg):
    links = core.link_map(cfg)
    issues = []
    known_types = {"imu", "camera", "foot_contact"}
    for sensor in cfg["sensors"]:
        if sensor["link"] not in links:
            issues.append(f"{sensor['name']}: unknown link {sensor['link']}")
        if sensor["type"] not in known_types:
            issues.append(f"{sensor['name']}: unknown type {sensor['type']}")
    ok = not issues and len(cfg["sensors"]) > 0
    return result("sensors: every sensor references a known link and type", ok,
                  "; ".join(issues) if issues else f"{len(cfg['sensors'])} sensors declared")


def check_camera_clearance(cfg):
    """A camera origin must not sit inside its own link's solid geometry.

    The IMU is meant to be buried inside the torso; a camera is not, because it looks through
    geometry that would be opaque in a renderer.
    """
    links = core.link_map(cfg)
    offenders = []
    cameras = 0
    for sensor in cfg["sensors"]:
        if sensor["type"] != "camera":
            continue
        cameras += 1
        link = links[sensor["link"]]
        for prim in link["visual"]:
            if core.primitive_contains(prim, sensor["origin_m"]):
                offenders.append(f"{sensor['name']} inside {link['name']} {prim['type']}")
    ok = not offenders
    return result("sensors: camera origins clear their own link geometry", ok,
                  "; ".join(offenders) if offenders else f"{cameras} cameras clear of their link primitives")


def check_claims(cfg):
    forbidden = ("MEASURED", "VALIDATED", "CERTIFIED", "TESTED")
    state = cfg["meta"]["validation_state"]
    offenders = [
        f"{key}={value}"
        for key, value in state.items()
        if any(word in str(value).upper() for word in forbidden)
    ]
    status_ok = "PROVISIONAL" in cfg["meta"]["status"].upper()
    ok = not offenders and status_ok
    return result("claims: config asserts provisional status only", ok,
                  f"status={cfg['meta']['status']}, offending_fields={offenders}")


def run_all(cfg):
    checks = []
    checks.append(check_schema(cfg))
    checks.append(check_unique_names(cfg))
    checks.extend(check_graph(cfg))
    checks.append(check_dof(cfg))
    checks.append(check_joint_definitions(cfg))
    checks.append(check_primitives(cfg))
    checks.append(check_mass_budget(cfg))
    checks.append(check_height(cfg))
    checks.append(check_com(cfg))
    if cfg["validation_rules"].get("require_mirror_pairs", True):
        checks.append(check_mirror(cfg))
    checks.append(check_torque(cfg))
    checks.append(check_actuation(cfg))
    checks.append(check_sensors(cfg))
    checks.append(check_camera_clearance(cfg))
    checks.append(check_claims(cfg))
    return checks


# ---------------------------------------------------------------- provenance

def _utc_iso_now() -> str:
    """Current UTC time as an ISO-8601 string with a ``Z`` suffix."""
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _dependency_versions() -> dict[str, str]:
    """Runtime versions recorded in the provenance manifest."""
    return {
        "python": platform.python_version(),
        "platform": sys.platform,
        "numpy": np.__version__,
    }


def _discover_schema_and_scenario_paths(repo_root: Path) -> tuple[list[Path], list[Path]]:
    """Locate schema and scenario inputs under ``requirements/scenarios``.

    *schema.json* is treated as the schema file; every other ``*.json`` file
    in the directory is treated as a scenario file. Both lists are empty when
    the directory or the files do not exist.
    """
    scenarios_dir = Path(repo_root) / "requirements" / "scenarios"
    schema_paths: list[Path] = []
    scenario_paths: list[Path] = []
    if scenarios_dir.is_dir():
        schema_file = scenarios_dir / "schema.json"
        if schema_file.is_file():
            schema_paths.append(schema_file)
        for candidate in sorted(scenarios_dir.glob("*.json")):
            if candidate.is_file() and candidate != schema_file:
                scenario_paths.append(candidate)
    return schema_paths, scenario_paths


def _load_config_strict(config_path: Path) -> dict:
    """Load a JSON config, rejecting missing or invalid files with clear errors.

    Raises ``FileNotFoundError`` when *config_path* is not an existing file
    and ``json.JSONDecodeError`` when it does not parse as JSON. No provenance
    is produced for a config that cannot be loaded.
    """
    config_path = Path(config_path)
    if not config_path.is_file():
        raise FileNotFoundError(f"config file does not exist: {config_path}")
    try:
        with open(config_path, encoding="utf-8") as fh:
            return json.load(fh)
    except json.JSONDecodeError as exc:
        raise json.JSONDecodeError(
            f"invalid JSON in config file {config_path}: {exc.msg}", exc.doc, exc.pos
        ) from exc


def validate_config(config_path: Path) -> list[dict]:
    """Load the config at *config_path* and run every structural check.

    Path-based form of the existing ``run_all(cfg)`` API: the config is
    loaded strictly (``FileNotFoundError`` for a missing file,
    ``json.JSONDecodeError`` for invalid JSON) and the check results are
    returned. No provenance is produced; see
    ``validate_config_with_provenance`` for that.
    """
    return run_all(_load_config_strict(config_path))


def validate_config_with_provenance(
    config_path: Path,
    schema_paths: list[Path] | None = None,
    scenario_paths: list[Path] | None = None,
    run_id: str | None = None,
) -> dict:
    """Run validation and assemble a provenance manifest for the run.

    Returns a dict with the keys:

    - ``config``: the config path as a string
    - ``cfg``: the loaded canonical config
    - ``checks``: every check result (name/ok/detail)
    - ``failed_checks``: only the checks that failed
    - ``passed``: True when every check passed
    - ``manifest``: the provenance manifest - run id, config/schema/scenario
      SHA-256 hashes, runner and dependency versions, the repository git
      fingerprint, UTC start/finish times, exit code, the ``complete`` flag
      (True only when every check passed), the failed checks, and warnings
      (for example unavailable git provenance or missing schema/scenario
      files)

    *schema_paths* / *scenario_paths* default to discovery under
    ``requirements/scenarios`` when ``None``; an explicit list is used as
    given. *run_id* defaults to ``provenance.generate_run_id("validator")``.

    Raises ``FileNotFoundError`` / ``json.JSONDecodeError`` before any
    manifest is produced when the config cannot be loaded. A crashing check
    is recorded as a failed check so the manifest is never lost.
    """
    config_path = Path(config_path)
    if schema_paths is None or scenario_paths is None:
        discovered_schema, discovered_scenarios = _discover_schema_and_scenario_paths(core.REPO_ROOT)
        schema_paths = discovered_schema if schema_paths is None else schema_paths
        scenario_paths = discovered_scenarios if scenario_paths is None else scenario_paths
    schema_paths = [Path(p) for p in schema_paths]
    scenario_paths = [Path(p) for p in scenario_paths]

    started_at = _utc_iso_now()
    cfg = _load_config_strict(config_path)
    try:
        checks = run_all(cfg)
    except Exception as exc:  # a crashing check is a validation failure, not a lost manifest
        checks = [
            result(
                "validator: the check suite ran to completion without crashing",
                False,
                f"{type(exc).__name__}: {exc}",
            )
        ]
    failed = [c for c in checks if not c["ok"]]
    exit_code = 1 if failed else 0
    finished_at = _utc_iso_now()

    git_fingerprint = provenance.get_git_fingerprint(core.REPO_ROOT)
    manifest = provenance.generate_provenance_manifest(
        run_id=run_id or provenance.generate_run_id("validator"),
        mission_name="validator",
        config_path=config_path,
        schema_paths=schema_paths,
        scenario_paths=scenario_paths,
        runner_version=__version__,
        dependency_versions=_dependency_versions(),
        git_fingerprint=git_fingerprint,
        exit_code=exit_code,
        started_at=started_at,
        finished_at=finished_at,
    )
    manifest["schema_files"] = [str(p) for p in schema_paths]
    manifest["scenario_files"] = [str(p) for p in scenario_paths]
    manifest["failed_checks"] = [
        {"name": c["name"], "detail": c["detail"]} for c in failed
    ]

    warnings: list[str] = []
    if git_fingerprint.get("warning"):
        warnings.append(f"git provenance unavailable: {git_fingerprint['warning']}")
    if not schema_paths:
        warnings.append("no schema file present under requirements/scenarios; schema_hashes is empty")
    if not scenario_paths:
        warnings.append("no scenario file present under requirements/scenarios; scenario_hashes is empty")
    if warnings:
        manifest["warnings"] = warnings

    return {
        "config": str(config_path),
        "cfg": cfg,
        "checks": checks,
        "failed_checks": failed,
        "passed": not failed,
        "manifest": manifest,
    }


# ------------------------------------------------------------------- report

def _joint_rows(cfg):
    rows = []
    for joint in cfg["joints"]:
        lower, upper = joint["limit_rad"]
        group = joint["group"]
        rows.append(
            "| {name} | {parent} -> {child} | ({ax:+.0f}, {ay:+.0f}, {az:+.0f}) | "
            "[{lo:.0f} deg, {hi:.0f} deg] | {torque:.0f} | {vel:.0f} | {motion} |".format(
                name=joint["name"], parent=joint["parent"], child=joint["child"],
                ax=joint["axis"][0], ay=joint["axis"][1], az=joint["axis"][2],
                lo=math.degrees(lower), hi=math.degrees(upper),
                torque=joint["torque_max_nm"], vel=joint["velocity_max_rad_s"],
                motion=joint.get("positive_motion", ""),
            )
        )
    return rows


def _render_provenance_section(manifest):
    """Markdown lines for the report's Provenance section (additive)."""
    git = manifest.get("git", {})
    deps = manifest.get("dependency_versions", {})
    lines = ["## Provenance", ""]
    lines.append(f"- Run ID: `{manifest.get('run_id', 'unknown')}`")
    lines.append(f"- Config sha256: `{manifest.get('config_sha256', 'unknown')}`")
    schema_files = manifest.get("schema_files", [])
    scenario_files = manifest.get("scenario_files", [])
    lines.append(
        "- Schema files: "
        + (", ".join(f"`{p}`" for p in schema_files) if schema_files
           else "none present; schema hash not recorded")
    )
    lines.append(
        "- Scenario files: "
        + (", ".join(f"`{p}`" for p in scenario_files) if scenario_files
           else "none present; scenario hash not recorded")
    )
    lines.append(f"- Runner: `scripts/validate_config.py` version {manifest.get('runner_version', 'unknown')}")
    lines.append(
        f"- Python {deps.get('python', 'unknown')} on {deps.get('platform', 'unknown')}, "
        f"numpy {deps.get('numpy', 'unknown')}"
    )
    lines.append(
        f"- Git: commit `{git.get('commit', 'unknown')}`, branch `{git.get('branch', 'unknown')}`, "
        f"dirty={git.get('dirty')}"
    )
    lines.append(f"- Started: {manifest.get('started_at', 'unknown')}")
    lines.append(f"- Finished: {manifest.get('finished_at', 'unknown')}")
    lines.append(f"- Exit code: {manifest.get('exit_code')}, complete: {manifest.get('complete')}")
    failed = manifest.get("failed_checks", [])
    if failed:
        lines.append(f"- Failed checks: {len(failed)}")
        for check in failed:
            lines.append(f"  - {check['name']}: {check['detail']}")
    for warning in manifest.get("warnings", []):
        lines.append(f"- Warning: {warning}")
    lines.append("")
    return lines


def render_report(cfg, checks, provenance=None):
    metrics = core.model_metrics(cfg)
    passed = sum(1 for c in checks if c["ok"])
    lines = []
    lines.append("# ATLAS-01 configuration validation report")
    lines.append("")
    lines.append(f"- Config: `requirements/atlas01_config.json` sha256 `{core.config_sha256()}`")
    lines.append(f"- Status: `{cfg['meta']['status']}` - {cfg['meta']['claim']}")
    lines.append(f"- Checks passed: **{passed}/{len(checks)}**")
    lines.append("")
    lines.append("This report proves internal consistency of the canonical configuration.")
    lines.append("It is not a physical validation.")
    lines.append("")
    if provenance is not None:
        lines.extend(_render_provenance_section(provenance))
    lines.append("## Check results")
    lines.append("")
    lines.append("| Check | Result | Detail |")
    lines.append("| --- | --- | --- |")
    for check in checks:
        lines.append(f"| {check['name']} | {'PASS' if check['ok'] else 'FAIL'} | {check['detail']} |")
    lines.append("")
    lines.append("## Degrees of freedom by group")
    lines.append("")
    lines.append("| Group | Count | Joints |")
    lines.append("| --- | --- | --- |")
    groups = {}
    for joint in cfg["joints"]:
        groups.setdefault(joint["group"], []).append(joint["name"])
    for group in sorted(groups):
        names = groups[group]
        lines.append(f"| {group} | {len(names)} | {', '.join(names)} |")
    lines.append(f"| **total** | **{len(cfg['joints'])}** | |")
    lines.append("")
    lines.append("## Joint table")
    lines.append("")
    lines.append("| Joint | Parent -> child | Axis | Limits | Torque max (N*m) | Velocity max (rad/s) | Positive motion |")
    lines.append("| --- | --- | --- | --- | --- | --- | --- |")
    lines.extend(_joint_rows(cfg))
    lines.append("")
    lines.append("## Link mass table")
    lines.append("")
    lines.append("| Link | Mass (kg) | COM in link frame (m) |")
    lines.append("| --- | --- | --- |")
    for link in cfg["links"]:
        inertial = core.link_inertial(link)
        com = ", ".join(f"{v:+.4f}" for v in inertial["com_m"])
        lines.append(f"| {link['name']} | {inertial['mass_kg']:.2f} | ({com}) |")
    lines.append(f"| **total** | **{metrics['total_mass_kg']:.2f}** | |")
    lines.append("")
    lines.append("## Actuator sizing against the static load case")
    lines.append("")
    lines.append("Provisional estimate. Requirement = load x gravity x lever x margin factor, per "
                 "`torque_justification` in the config. Ratios above 1.0 mean the declared torque exceeds the case.")
    lines.append("")
    lines.append("| Joint | Basis | Required (N*m) | Declared (N*m) | Ratio | Result |")
    lines.append("| --- | --- | --- | --- | --- | --- |")
    for row in torque_table(cfg):
        lines.append(
            f"| {row['joint']} | {row['basis']} | {row['requirement_nm']:.1f} | "
            f"{row['declared_nm']:.1f} | {row['ratio']:.2f} | {'PASS' if row['ok'] else 'FAIL'} |"
        )
    lines.append("")
    lines.append("## Model totals (zero pose, root frame)")
    lines.append("")
    lines.append(f"- Total mass: {metrics['total_mass_kg']:.2f} kg")
    lines.append(f"- Standing height: {metrics['height_m']:.4f} m")
    lines.append(
        f"- Bounding box: x [{metrics['min_m'][0]:.3f}, {metrics['max_m'][0]:.3f}], "
        f"y [{metrics['min_m'][1]:.3f}, {metrics['max_m'][1]:.3f}], "
        f"z [{metrics['min_m'][2]:.3f}, {metrics['max_m'][2]:.3f}] m"
    )
    lines.append(f"- Whole-body COM: ({metrics['com_m'][0]:.4f}, {metrics['com_m'][1]:.4f}, {metrics['com_m'][2]:.4f}) m")
    lines.append(f"- Root link height above ground: {core.root_height_offset(cfg):.4f} m")
    lines.append("")
    lines.append("Generated by `scripts/validate_config.py`. Do not edit by hand.")
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=str(core.DEFAULT_CONFIG))
    parser.add_argument("--json", dest="json_out", default=None)
    parser.add_argument("--report", dest="report_out", default=None)
    parser.add_argument(
        "--manifest-out",
        dest="manifest_out",
        default=None,
        help="write the provenance manifest as JSON to PATH (in addition to any --json embedding)",
    )
    args = parser.parse_args(argv)

    config_path = Path(args.config)
    schema_paths, scenario_paths = _discover_schema_and_scenario_paths(core.REPO_ROOT)
    outcome = validate_config_with_provenance(config_path, schema_paths, scenario_paths)
    checks = outcome["checks"]
    failed = outcome["failed_checks"]
    manifest = outcome["manifest"]

    for check in checks:
        print(f"[{'PASS' if check['ok'] else 'FAIL'}] {check['name']}")
        if check["detail"]:
            print(f"       {check['detail']}")
    print(f"\n{len(checks) - len(failed)}/{len(checks)} checks passed")

    summary = {
        "config": outcome["config"],
        "config_sha256": core.config_sha256(config_path),
        "checks_total": len(checks),
        "checks_passed": len(checks) - len(failed),
        "passed": not failed,
        "checks": checks,
        "provenance": manifest,
    }
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    if args.report_out:
        Path(args.report_out).write_text(
            render_report(outcome["cfg"], checks, provenance=manifest), encoding="utf-8", newline="\n"
        )
    if args.manifest_out:
        provenance.write_provenance_manifest(manifest, Path(args.manifest_out))
    if not args.json_out and not args.report_out:
        print(json.dumps(manifest, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())