"""ATLAS-01 Mission 004 scenario validator.

Loads a scenario JSON, validates it against requirements/scenarios/schema.json
and cross-checks parameter names and values against
requirements/atlas01_config.json: no unknown joints, no out-of-range base
values, config hash match, and valid provenance tiers. Emits a
machine-readable summary. Exit code 0 = all checks passed.

This validator proves internal consistency only. It is not a physical
validation and it does not prove the design will work.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import jsonschema

_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

import atlas_core as core  # noqa: E402

REPO_ROOT = _SCRIPTS_DIR.parent
DEFAULT_CONFIG = REPO_ROOT / "requirements" / "atlas01_config.json"
DEFAULT_SCHEMA = REPO_ROOT / "requirements" / "scenarios" / "schema.json"

ACTUATION_VARIATION_PARAMETERS = (
    "torque_max_nm",
    "velocity_max_rad_s",
    "kp_nm_per_rad",
    "kv_nms_per_rad",
    "damping_nms_per_rad",
    "armature_kg_m2",
)

ALLOWED_DELAY_MS = (1, 5, 10, 20)
PROVENANCE_TIERS = ("manufacturer", "derived", "provisional")
PROVENANCE_CATEGORIES = ("actuation", "sensing", "delay", "terrain")
PARAMETER_RANGE_BLOCKS = (
    "nominal",
    "actuator_variation",
    "sensor_variation",
    "terrain_variation",
    "delay_variation",
    "combined_uncertainty",
)
COMBINED_SUB_BLOCKS = ("actuator", "sensor", "delay", "terrain")


def result(name, ok, detail=""):
    return {"name": name, "ok": bool(ok), "detail": detail}


def _load_json(path, label):
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return None, f"{label} ({path}): {exc}"


def _is_finite_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and __import__("math").isfinite(value)
    )


def _base_actuation_value(config, joint, parameter):
    """Base value of an actuator parameter for a joint, from the config."""
    joints = {joint["name"]: joint for joint in config.get("joints", [])}
    joint_cfg = joints.get(joint)
    if joint_cfg is None:
        return None
    if parameter in ("torque_max_nm", "velocity_max_rad_s"):
        return joint_cfg.get(parameter)
    entry = config.get("actuation", {}).get("joints", {}).get(joint)
    if not isinstance(entry, dict):
        return None
    return entry.get(parameter)


def _check_schema_conformance(scenario, schema):
    try:
        jsonschema.validate(scenario, schema)
    except jsonschema.ValidationError as exc:
        return result(
            "schema: scenario conforms to requirements/scenarios/schema.json",
            False,
            exc.message,
        )
    return result(
        "schema: scenario conforms to requirements/scenarios/schema.json",
        True,
        "validated against draft 2020-12 schema",
    )


def _check_config_hash(scenario, config_path):
    declared = scenario.get("config_hash")
    actual = core.config_sha256(config_path)
    if not isinstance(declared, str) or not declared:
        return result(
            "config_hash",
            False,
            f"config_hash missing or not a string (got {declared!r})",
        )
    if declared != actual:
        return result(
            "config_hash",
            False,
            f"declared {declared} != current config sha256 {actual}; "
            "config drift detected",
        )
    return result("config_hash", True, f"matches current config sha256 {actual}")


def _check_provenance(scenario):
    provenance = scenario.get("provenance") or {}
    issues = []
    count = 0
    if not isinstance(provenance, dict):
        return result(
            "provenance: tiers are manufacturer/derived/provisional",
            False,
            "provenance is not an object",
        )
    for category in PROVENANCE_CATEGORIES:
        entries = provenance.get(category)
        if not isinstance(entries, dict):
            issues.append(f"{category}: missing or not an object")
            continue
        for parameter, entry in entries.items():
            count += 1
            if not isinstance(entry, dict):
                issues.append(f"{category}.{parameter}: entry is not an object")
                continue
            tier = entry.get("tier")
            if tier not in PROVENANCE_TIERS:
                issues.append(
                    f"{category}.{parameter}: unknown tier {tier!r}; "
                    f"allowed {PROVENANCE_TIERS}"
                )
            if tier == "provisional" and not entry.get("replacement_trigger"):
                issues.append(
                    f"{category}.{parameter}: provisional tier requires "
                    "replacement_trigger"
                )
    ok = not issues
    return result(
        "provenance: tiers are manufacturer/derived/provisional, "
        "provisional carries replacement_trigger",
        ok,
        "; ".join(issues) if issues else f"{count} parameter tiers checked",
    )


def _check_seeds(scenario):
    seeds = scenario.get("seeds")
    if (
        not isinstance(seeds, list)
        or not seeds
        or not all(isinstance(seed, int) and not isinstance(seed, bool) for seed in seeds)
    ):
        return result(
            "seeds", False, f"seeds must be a non-empty list of integers (got {seeds!r})"
        )
    if len(set(seeds)) != len(seeds):
        return result("seeds", False, "seed values are not unique")
    return result("seeds", True, f"{len(seeds)} seed(s): {seeds}")


def _nominal_issues(block):
    issues = []
    if not isinstance(block, dict):
        return ["nominal block is not an object"]
    if block.get("variation") != "none":
        issues.append("nominal variation must be 'none'")
    return issues


def _actuator_issues(block, config, family):
    issues = []
    if not isinstance(block, dict):
        return ["actuator_variation block is not an object"]
    parameters = block.get("parameters", [])
    if not isinstance(parameters, list) or not all(
        isinstance(p, str) for p in parameters
    ):
        issues.append("parameters must be a list of strings")
        parameters = []
    bad_parameters = [p for p in parameters if p not in ACTUATION_VARIATION_PARAMETERS]
    if bad_parameters:
        issues.append(
            f"unknown parameters={bad_parameters}; allowed={ACTUATION_VARIATION_PARAMETERS}"
        )
    variation_percent = block.get("variation_percent")
    if not _is_finite_number(variation_percent) or not 0 <= variation_percent <= 100:
        issues.append(
            f"variation_percent must be a number in [0, 100] (got {variation_percent!r})"
        )
    targets = block.get("targets", [])
    if not isinstance(targets, list):
        return ["targets must be a list"] + issues
    joint_names = {joint["name"] for joint in config.get("joints", [])}
    seen = set()
    for target in targets:
        if not isinstance(target, dict):
            issues.append("actuator target is not an object")
            continue
        joint = target.get("joint")
        parameter = target.get("parameter")
        key = (joint, parameter)
        if key in seen:
            issues.append(f"duplicate actuator target {key}")
        seen.add(key)
        if not isinstance(joint, str) or joint not in joint_names:
            issues.append(f"actuator target unknown joint {joint!r}")
        if parameter not in ACTUATION_VARIATION_PARAMETERS:
            issues.append(f"actuator target {joint}: unknown parameter {parameter!r}")
        if joint in joint_names and parameter in ACTUATION_VARIATION_PARAMETERS:
            base = _base_actuation_value(config, joint, parameter)
            if base is None:
                issues.append(f"{joint}.{parameter}: no base value in config")
            elif not _is_finite_number(base) or base <= 0:
                issues.append(
                    f"{joint}.{parameter}: base value {base!r} out of range "
                    "(must be finite and positive)"
                )
    if block.get("torque_limits_enforced") is not True:
        issues.append("torque_limits_enforced must be true")
    if block.get("speed_limits_enforced") is not True:
        issues.append("speed_limits_enforced must be true")
    if family == "nominal":
        if parameters != []:
            issues.append("nominal scenario must not vary actuator parameters")
        if targets != []:
            issues.append("nominal scenario must not name actuator targets")
    return issues


def _sensor_issues(block, config):
    issues = []
    if not isinstance(block, dict):
        return ["sensor_variation block is not an object"]
    sensor_names = {sensor["name"] for sensor in config.get("sensors", [])}
    noise = block.get("noise")
    if not isinstance(noise, dict):
        issues.append("noise is not an object")
    else:
        distribution = noise.get("distribution")
        if distribution not in ("gaussian", "uniform", "none"):
            issues.append(
                f"noise.distribution must be gaussian/uniform/none (got {distribution!r})"
            )
        std = noise.get("std")
        if not _is_finite_number(std) or std < 0:
            issues.append(f"noise.std must be a non-negative number (got {std!r})")
        units = noise.get("units")
        if not isinstance(units, str) or not units:
            issues.append("noise.units must be a non-empty string")
    bias = block.get("bias")
    if not _is_finite_number(bias):
        issues.append(f"bias must be a number (got {bias!r})")
    rate = block.get("update_rate_hz")
    if not _is_finite_number(rate) or rate < 0:
        issues.append(f"update_rate_hz must be a non-negative number (got {rate!r})")
    dropout = block.get("dropout_probability")
    if not _is_finite_number(dropout) or not 0 <= dropout <= 1:
        issues.append(f"dropout_probability must be in [0, 1] (got {dropout!r})")
    targets = block.get("targets", [])
    if not isinstance(targets, list) or not all(isinstance(t, str) for t in targets):
        issues.append("targets must be a list of strings")
    else:
        for name in targets:
            if name not in sensor_names:
                issues.append(f"sensor target unknown sensor {name!r}")
    return issues


def _delay_issues(block, config):
    issues = []
    if not isinstance(block, dict):
        return ["delay_variation block is not an object"]
    timestep = float(config["simulation_defaults"]["timestep_s"])
    requested = block.get("requested_ms", [])
    if not isinstance(requested, list) or not requested:
        issues.append("requested_ms must be a non-empty list")
    else:
        bad = [d for d in requested if d not in ALLOWED_DELAY_MS]
        if bad:
            issues.append(f"requested_ms values outside {{1, 5, 10, 20}}: {bad}")
    scenario_timestep = block.get("timestep_s")
    if not _is_finite_number(scenario_timestep) or scenario_timestep <= 0:
        issues.append(f"timestep_s must be positive (got {scenario_timestep!r})")
    elif abs(scenario_timestep - timestep) > 1e-12:
        issues.append(
            f"timestep_s {scenario_timestep} != config "
            f"simulation_defaults.timestep_s {timestep}"
        )
    documented = block.get("documented_actual_timesteps", [])
    if (
        isinstance(requested, list)
        and _is_finite_number(scenario_timestep)
        and scenario_timestep > 0
        and isinstance(documented, list)
    ):
        expected = [
            round(delay / (scenario_timestep * 1000))
            for delay in requested
            if delay in ALLOWED_DELAY_MS
        ]
        if documented != expected:
            issues.append(
                f"documented_actual_timesteps {documented} != "
                f"round(delay_ms / (timestep_s * 1000)) = {expected}"
            )
    return issues


def _terrain_issues(block):
    issues = []
    if not isinstance(block, dict):
        return ["terrain_variation block is not an object"]
    for key in ("friction", "slope_deg", "payload_kg"):
        value = block.get(key)
        if (
            not isinstance(value, list)
            or len(value) != 2
            or not all(_is_finite_number(v) for v in value)
        ):
            issues.append(f"{key} must be [min, max] of numbers (got {value!r})")
            continue
        if value[0] > value[1]:
            issues.append(f"{key}: min {value[0]} > max {value[1]}")
    geometry = block.get("geometry")
    if not isinstance(geometry, str) or not geometry:
        issues.append("geometry must be a non-empty string")
    return issues


def _block_issues(key, block, config, family):
    if key == "nominal":
        return _nominal_issues(block)
    if key == "actuator_variation":
        return _actuator_issues(block, config, family)
    if key == "sensor_variation":
        return _sensor_issues(block, config)
    if key == "delay_variation":
        return _delay_issues(block, config)
    if key == "terrain_variation":
        return _terrain_issues(block)
    if key == "combined_uncertainty":
        return []
    return []


def _check_parameter_ranges(scenario, config):
    checks = []
    blocks = scenario.get("parameter_ranges") or {}
    if not isinstance(blocks, dict):
        return [
            result(
                "parameter_ranges", False, "parameter_ranges is not an object"
            )
        ]
    family = scenario.get("family")
    for key in PARAMETER_RANGE_BLOCKS:
        block = blocks.get(key)
        if block is None:
            continue
        issues = _block_issues(key, block, config, family)
        ok = not issues
        checks.append(
            result(
                f"parameter_ranges: {key}",
                ok,
                "; ".join(issues) if issues else f"{key} block well formed",
            )
        )
    combined = blocks.get("combined_uncertainty")
    if isinstance(combined, dict):
        for sub in COMBINED_SUB_BLOCKS:
            subblock = combined.get(sub)
            if subblock is None:
                continue
            if sub == "actuator":
                issues = _actuator_issues(subblock, config, None)
            elif sub == "sensor":
                issues = _sensor_issues(subblock, config)
            elif sub == "delay":
                issues = _delay_issues(subblock, config)
            else:
                issues = _terrain_issues(subblock)
            checks.append(
                result(
                    f"parameter_ranges: combined_uncertainty.{sub}",
                    not issues,
                    "; ".join(issues)
                    if issues
                    else f"combined_uncertainty.{sub} block well formed",
                )
            )
    if not any(
        check["name"].startswith("parameter_ranges: ") for check in checks
    ):
        checks.append(
            result(
                "parameter_ranges", True, "no family block present (schema requires one)"
            )
        )
    return checks


def _check_acceptance_rules(scenario):
    rules = scenario.get("acceptance_rules") or {}
    if not isinstance(rules, dict):
        return [result("acceptance_rules", False, "acceptance_rules is not an object")]
    family = scenario.get("family")
    issues = []
    if family not in rules:
        issues.append(f"acceptance_rules missing rule set for family {family!r}")
    declared = 0
    for family_name, rule_set in rules.items():
        if not isinstance(rule_set, dict) or not rule_set:
            issues.append(
                f"acceptance_rules.{family_name}: must be a non-empty rule set"
            )
            continue
        declared += 1
        for name, rule in rule_set.items():
            if not isinstance(rule, dict):
                issues.append(
                    f"acceptance_rules.{family_name}.{name}: not an object"
                )
                continue
            for required in ("metric", "operator", "threshold", "unit"):
                if required not in rule:
                    issues.append(
                        f"acceptance_rules.{family_name}.{name}: missing {required}"
                    )
    ok = not issues
    detail = "; ".join(issues) if issues else f"{declared} rule set(s) declared"
    return result("acceptance_rules: per-family PASS/FAIL thresholds", ok, detail)


def validate_scenario(scenario_path, schema_path, config_path):
    """Validate one scenario file against the schema and the canonical config.

    Returns a list of check result dicts: {"name", "ok", "detail"}.
    """
    checks = []
    scenario_path = Path(scenario_path)
    schema_path = Path(schema_path)
    config_path = Path(config_path)

    schema, err = _load_json(schema_path, "schema")
    if err:
        return [result("load: schema", False, err)]
    scenario, err = _load_json(scenario_path, "scenario")
    if err:
        return [result("load: scenario", False, err)]
    config, err = _load_json(config_path, "config")
    if err:
        return [result("load: config", False, err)]

    checks.append(_check_schema_conformance(scenario, schema))
    checks.append(_check_config_hash(scenario, config_path))
    checks.append(_check_provenance(scenario))
    checks.append(_check_seeds(scenario))
    checks.extend(_check_parameter_ranges(scenario, config))
    checks.append(_check_acceptance_rules(scenario))
    return checks


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", help="Path to a scenario JSON file to validate")
    parser.add_argument(
        "--schema",
        default=str(DEFAULT_SCHEMA),
        help="Path to the scenario JSON schema (default: requirements/scenarios/schema.json)",
    )
    parser.add_argument(
        "--config",
        default=str(DEFAULT_CONFIG),
        help="Path to the canonical robot config (default: requirements/atlas01_config.json)",
    )
    args = parser.parse_args(argv)

    checks = validate_scenario(args.scenario, args.schema, args.config)
    failed = [check for check in checks if not check["ok"]]

    for check in checks:
        print(f"[{'PASS' if check['ok'] else 'FAIL'}] {check['name']}")
        if check["detail"]:
            print(f"       {check['detail']}")
    print(f"\n{len(checks) - len(failed)}/{len(checks)} checks passed")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
