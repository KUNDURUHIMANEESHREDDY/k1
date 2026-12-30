"""ATLAS-01 foundational checks (Day 1 evidence).

Runs the checks that a Day 1 exit condition actually depends on:
  - config validates
  - generated artefacts are in sync with the config
  - the MJCF and the URDF both compile in MuJoCo with the same topology
  - MuJoCo forward kinematics agrees with the independent FK in atlas_core
  - joint limits and link masses agree between config and both models
  - a zero-control simulation step probe runs without numerical failure
  - the CAD spec covers every visual solid

Writes simulation/results/foundational_checks.json and .md. Exit 0 = all pass.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

import atlas_core as core
import validate_config
import generate_models

RESULTS_DIR = core.REPO_ROOT / "simulation" / "results"
CONFIG_REL = Path("requirements") / "atlas01_config.json"
URDF_REL = generate_models.URDF_REL
MJCF_REL = generate_models.MJCF_REL
CAD_REL = generate_models.CAD_SPEC_REL


def record(checks, name, ok, detail=""):
    checks.append({"name": name, "ok": bool(ok), "detail": str(detail)})


def freecad_available():
    """Locate FreeCAD's console binary: on PATH, or in the standard Windows install roots.

    The winget package installs per user under %LOCALAPPDATA%\\Programs; the installer default is
    %ProgramFiles%. Both are searched, plus an explicit ATLAS01_FREECAD_CMD override.
    """
    override = os.environ.get("ATLAS01_FREECAD_CMD")
    if override and Path(override).exists():
        return override
    for exe in ("freecadcmd", "FreeCADCmd", "freecad", "FreeCAD"):
        found = shutil.which(exe)
        if found:
            return found
    roots = [Path(os.environ.get("LOCALAPPDATA", "")) / "Programs", Path("C:/Program Files"),
             Path("C:/Program Files (x86)")]
    for root in roots:
        for candidate in sorted(root.glob("FreeCAD*/bin/freecadcmd.exe")):
            return str(candidate)
    return None


def run_freecad_verification(freecad, checks):
    """Run mechanical/cad/verify_assembly.py inside FreeCAD and turn its verdict into checks."""
    script = core.REPO_ROOT / "mechanical" / "cad" / "verify_assembly.py"
    try:
        proc = subprocess.run([freecad, str(script)], capture_output=True, text=True, timeout=300)
    except Exception as exc:
        record(checks, "cad: FreeCAD verifier ran", False, f"{type(exc).__name__}: {exc}")
        return {"executable": freecad, "ok": False, "error": str(exc)}
    output = (proc.stdout or "") + "\n" + (proc.stderr or "")
    verdict = None
    for line in output.splitlines():
        if line.strip().startswith("ATLAS_CAD_VERIFY "):
            verdict = json.loads(line.strip()[len("ATLAS_CAD_VERIFY "):])
    if verdict is None:
        tail = " | ".join(output.strip().splitlines()[-4:])[:400]
        record(checks, "cad: FreeCAD verifier produced a verdict", False,
               f"exit={proc.returncode}, no ATLAS_CAD_VERIFY line; tail: {tail}")
        return {"executable": freecad, "ok": False, "returncode": proc.returncode, "tail": tail}

    version = verdict.get("freecad_version", "?")
    errors = verdict.get("errors", [])
    record(checks, "cad: FreeCAD assembly holds one solid per spec entry with spec placements",
           verdict.get("fcstd_solids") == verdict.get("expected_solids")
           and verdict.get("link_groups") == verdict.get("expected_solids")
           and verdict.get("placement_max_error", 1.0) < 1e-6
           and verdict.get("volume_max_error", 1.0) < 1e-9,
           f"FreeCAD {version}: solids={verdict.get('fcstd_solids')}/{verdict.get('expected_solids')}, "
           f"link groups={verdict.get('link_groups')}, placement max error "
           f"{verdict.get('placement_max_error', float('nan')):.3e}, volume max error "
           f"{verdict.get('volume_max_error', float('nan')):.3e}")
    record(checks, "cad: FreeCAD assembly stands on z=0 and reaches the target height",
           abs(verdict.get("bbox_min_m", [0, 0, 1])[2]) <= 1e-6
           and abs(verdict.get("height_m", 0.0) - 1.70) <= 5e-3,
           f"bbox z {verdict.get('bbox_min_m', [None]*3)[2]} to {verdict.get('bbox_max_m', [None]*3)[2]} m, "
           f"height {verdict.get('height_m')} m, xy bbox "
           f"{verdict.get('bbox_min_m', [None]*3)[:2]} to {verdict.get('bbox_max_m', [None]*3)[:2]}")
    if verdict.get("step_present"):
        record(checks, "cad: STEP export carries the same volume as the FCStd",
               abs(verdict.get("step_volume_m3", 0.0) - verdict.get("total_volume_m3", 1.0)) < 1e-6,
               f"step volume {verdict.get('step_volume_m3')} m3 vs fcstd {verdict.get('total_volume_m3')} m3, "
               f"step z {verdict.get('step_bbox_z')}")
    if errors:
        record(checks, "cad: FreeCAD verifier reported no errors", False, "; ".join(errors))
    if proc.returncode != 0:
        record(checks, "cad: FreeCAD verifier exited cleanly", False,
               f"exit={proc.returncode}; {verdict.get('errors')}")
    return {"executable": freecad, "ok": bool(verdict.get("ok")) and proc.returncode == 0,
            "freecad_version": version, "verdict": verdict, "returncode": proc.returncode}


def compare_fk(model, data, cfg, mujoco, checks, label):
    transforms = core.zero_pose_transforms(cfg)
    root = cfg["frames"]["root_link"]
    mujoco.mj_resetData(model, data)
    mujoco.mj_forward(model, data)
    root_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, root)
    if root_id < 0:
        record(checks, f"{label}: root body {root} exists", False, "root body missing from model")
        return
    # The two models place the root differently (MJCF lifts it to standing height, URDF leaves it
    # at the origin). Anchor the comparison on the root body and check every link relative to it.
    anchor = data.xpos[root_id] - transforms[root][:3, 3]
    worst = 0.0
    worst_link = ""
    for link in cfg["links"]:
        body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, link["name"])
        if body_id < 0:
            record(checks, f"{label}: body {link['name']} exists", False, "body missing from model")
            return
        expected = transforms[link["name"]][:3, 3] + anchor
        actual = data.xpos[body_id]
        error = float(np.max(np.abs(expected - actual)))
        if error > worst:
            worst, worst_link = error, link["name"]
    record(checks, f"{label}: forward kinematics matches atlas_core at the zero pose", worst < 1e-6,
           f"max position error {worst:.3e} m (worst link: {worst_link})")


def compare_joint_ranges(model, cfg, mujoco, checks, label):
    joint_map = core.joint_map(cfg)
    worst = 0.0
    worst_name = ""
    missing = []
    for name, joint in joint_map.items():
        joint_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, name)
        if joint_id < 0:
            missing.append(name)
            continue
        lo, hi = joint["limit_rad"]
        actual_lo, actual_hi = model.jnt_range[joint_id]
        error = max(abs(lo - actual_lo), abs(hi - actual_hi))
        if error > worst:
            worst, worst_name = float(error), name
    record(checks, f"{label}: hinge ranges match the config", not missing and worst < 1e-9,
           f"missing={missing}, max range error {worst:.3e} rad (worst joint: {worst_name})")


def compare_masses(model, cfg, mujoco, checks, label):
    link_map = core.link_map(cfg)
    worst = 0.0
    worst_name = ""
    for name, link in link_map.items():
        body_id = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, name)
        if body_id < 0:
            record(checks, f"{label}: body {name} exists", False, "body missing from model")
            return
        error = abs(float(model.body_mass[body_id]) - float(link["mass_kg"]))
        if error > worst:
            worst, worst_name = error, name
    total = float(model.body_mass[1:].sum())
    expected_total = sum(link["mass_kg"] for link in cfg["links"])
    record(checks, f"{label}: link masses match the config", worst < 1e-9 and abs(total - expected_total) < 1e-6,
           f"total {total:.4f} kg (config {expected_total:.4f} kg), max link error {worst:.3e} kg ({worst_name})")


def probe_simulation(model, mujoco, cfg, checks):
    """Zero-control step probe. Actuators exist but are unpowered; a fall is expected."""
    expected_actuators = len(cfg["joints"])
    data = mujoco.MjData(model)
    mujoco.mj_resetData(model, data)
    mujoco.mj_forward(model, data)
    data.ctrl[:] = 0.0
    start_height = float(data.xpos[1][2])
    period = 1.0
    steps = int(round(period / model.opt.timestep))
    finite = True
    for _ in range(steps):
        data.ctrl[:] = 0.0
        mujoco.mj_step(model, data)
        if not (np.all(np.isfinite(data.qpos)) and np.all(np.isfinite(data.qvel))):
            finite = False
            break
    end_height = float(data.xpos[1][2])
    ncon = int(data.ncon)
    ctrl_abs_max = float(np.max(np.abs(data.ctrl))) if model.nu else 0.0
    probe = {
        "duration_s": period,
        "steps": steps,
        "timestep_s": float(model.opt.timestep),
        "actuators": int(model.nu),
        "control_abs_max": ctrl_abs_max,
        "finite_state": finite,
        "pelvis_height_start_m": start_height,
        "pelvis_height_end_m": end_height,
        "contacts_at_end": ncon,
        "interpretation": (
            "Zero-control unpowered probe: the model carries one torque motor per hinge joint, all "
            "held at zero control, and no controller. Motion after release is unconstrained collapse "
            "under gravity and is expected. This probe only shows the physics steps without numerical "
            "failure. It is NOT a stability, balance or walking result."
        ),
    }
    record(checks, "simulation: zero-control unpowered step probe stays numerically finite",
           finite and (model.nu == expected_actuators) and ctrl_abs_max == 0.0,
           f"{steps} steps at dt={model.opt.timestep}s; pelvis z {start_height:.3f} -> {end_height:.3f} m; "
           f"actuators in model={model.nu} (expected {expected_actuators}, control held at zero; collapse expected)")
    return probe


def check_cad_spec(cfg, checks):
    spec = json.loads((core.REPO_ROOT / CAD_REL).read_text(encoding="utf-8"))
    solids = spec["solids"]
    expected = sum(len(link["visual"]) for link in cfg["links"])
    lo = np.full(3, np.inf)
    hi = np.full(3, -np.inf)
    for solid in solids:
        matrix = np.asarray(solid["matrix_4x4"], dtype=float).reshape(4, 4)
        dims = solid["dims"]
        if solid["shape"] == "box":
            half_local = np.asarray(dims["size"], dtype=float) / 2.0
            half = np.abs(matrix[:3, :3]) @ half_local
        elif solid["shape"] == "cylinder":
            axis = matrix[:3, :3] @ np.array([0.0, 0.0, 1.0])
            half = dims["radius"] * np.sqrt(np.clip(1.0 - axis * axis, 0.0, None)) + 0.5 * dims["length"] * np.abs(axis)
        else:
            half = np.full(3, dims["radius"])
        centre = matrix[:3, 3]
        lo = np.minimum(lo, centre - half)
        hi = np.maximum(hi, centre + half)
    height = float(hi[2] - lo[2])
    record(checks, "cad: one solid per visual primitive", len(solids) == expected,
           f"solids={len(solids)}, expected={expected}")
    record(checks, "cad: specified solid layout spans the target height",
           abs(height - cfg["design_targets"]["height_m"]) <= cfg["design_targets"]["height_tolerance_m"]
           and abs(float(lo[2])) < 1e-6,
           f"z from {lo[2]:.4f} to {hi[2]:.4f} m (height {height:.4f} m)")
    return {"solids": len(solids), "bbox_min_m": lo.tolist(), "bbox_max_m": hi.tolist(), "height_m": height}


def main(argv=None):
    global mujoco
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", default=str(RESULTS_DIR))
    args = parser.parse_args(argv)

    import mujoco as _mujoco
    mujoco = _mujoco

    cfg = core.load_config()
    sha = core.config_sha256()
    checks = []

    config_checks = validate_config.run_all(cfg)
    failed = [c for c in config_checks if not c["ok"]]
    record(checks, "config: structural validation passes", not failed,
           f"{len(config_checks) - len(failed)}/{len(config_checks)} checks passed")

    generated = generate_models.generate_all(cfg, sha)
    stale = []
    for rel, text in generated.items():
        path = core.REPO_ROOT / rel
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            stale.append(str(rel))
    record(checks, "generated artefacts are in sync with the canonical config", not stale,
           f"out of sync: {stale}" if stale else f"{len(generated)} artefacts up to date")

    model_mjcf = mujoco.MjModel.from_xml_path(str(core.REPO_ROOT / MJCF_REL))
    data_mjcf = mujoco.MjData(model_mjcf)
    model_urdf = mujoco.MjModel.from_xml_path(str(core.REPO_ROOT / URDF_REL))
    data_urdf = mujoco.MjData(model_urdf)

    expected_dof = len(cfg["joints"])
    for label, model in (("mjcf", model_mjcf), ("urdf", model_urdf)):
        hinges = sum(1 for t in model.jnt_type if int(t) == int(mujoco.mjtJoint.mjJNT_HINGE))
        frees = sum(1 for t in model.jnt_type if int(t) == int(mujoco.mjtJoint.mjJNT_FREE))
        record(checks, f"{label}: compiles in MuJoCo with the expected topology",
               hinges == expected_dof and frees == 1 and model.nq == expected_dof + 7,
               f"hinges={hinges}, free={frees}, nq={model.nq}, nv={model.nv}, nbody={model.nbody}, ngeom={model.ngeom}")

    record(checks, "mjcf and urdf describe the same mechanism",
           (model_mjcf.nq, model_mjcf.nv, model_mjcf.njnt, model_mjcf.nbody) ==
           (model_urdf.nq, model_urdf.nv, model_urdf.njnt, model_urdf.nbody),
           f"mjcf={(model_mjcf.nq, model_mjcf.nv, model_mjcf.njnt, model_mjcf.nbody)} "
           f"urdf={(model_urdf.nq, model_urdf.nv, model_urdf.njnt, model_urdf.nbody)}")

    compare_fk(model_mjcf, data_mjcf, cfg, mujoco, checks, "mjcf")
    compare_fk(model_urdf, data_urdf, cfg, mujoco, checks, "urdf")
    compare_joint_ranges(model_mjcf, cfg, mujoco, checks, "mjcf")
    compare_joint_ranges(model_urdf, cfg, mujoco, checks, "urdf")
    compare_masses(model_mjcf, cfg, mujoco, checks, "mjcf")
    compare_masses(model_urdf, cfg, mujoco, checks, "urdf")

    probe = probe_simulation(model_mjcf, mujoco, cfg, checks)
    cad_summary = check_cad_spec(cfg, checks)

    freecad = freecad_available()
    blockers = []
    freecad_result = None
    if freecad is None:
        blockers.append({
            "item": "FreeCAD macro execution",
            "status": "UNVERIFIED",
            "detail": "No FreeCAD executable on this machine. mechanical/cad/atlas01_assembly.FCMacro has "
                      "never been executed. Its input spec is generated and checked; the macro itself is "
                      "syntax-checked only.",
        })
    else:
        freecad_result = run_freecad_verification(freecad, checks)
        if not freecad_result.get("ok"):
            blockers.append({
                "item": "FreeCAD macro execution",
                "status": "FAILED",
                "detail": f"FreeCAD at {freecad} ran the verifier but did not pass: "
                          f"{freecad_result.get('verdict', {}).get('errors', freecad_result.get('error', freecad_result.get('tail')))}",
            })

    failed = [c for c in checks if not c["ok"]]
    evidence = {
        "generated_by": "scripts/run_foundational_checks.py",
        "config_sha256": sha,
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "mujoco": mujoco.__version__,
            "numpy": np.__version__,
            "freecad": freecad,
            "freecad_result": freecad_result,
        },
        "summary": {"total": len(checks), "passed": len(checks) - len(failed), "failed": [c["name"] for c in failed]},
        "checks": checks,
        "blockers": blockers,
        "simulation_probe": probe,
        "cad_spec": cad_summary,
    }

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "foundational_checks.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8", newline="\n")

    lines = ["# ATLAS-01 foundational checks (Day 1)", "",
             f"- config sha256: `{sha}`",
             f"- MuJoCo {mujoco.__version__}, Python {platform.python_version()}",
             f"- result: **{len(checks) - len(failed)}/{len(checks)} passed**",
             "- status: PROVISIONAL digital prototype. No physical validation. No stability or walking claim.", "",
             "| Check | Result | Detail |", "| --- | --- | --- |"]
    for check in checks:
        lines.append(f"| {check['name']} | {'PASS' if check['ok'] else 'FAIL'} | {check['detail']} |")
    if blockers:
        lines += ["", "## Blockers and unverified items", "", "| Item | Status | Detail |", "| --- | --- | --- |"]
        for b in blockers:
            lines.append(f"| {b['item']} | {b['status']} | {b['detail']} |")
    lines += ["", "## Passive step probe", "", "```json", json.dumps(probe, indent=2), "```", ""]
    (out_dir / "foundational_checks.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    for check in checks:
        print(f"[{'PASS' if check['ok'] else 'FAIL'}] {check['name']}")
        print(f"       {check['detail']}")
    for b in blockers:
        print(f"[BLOCKER] {b['item']}: {b['status']} - {b['detail']}")
    print(f"\n{len(checks) - len(failed)}/{len(checks)} checks passed, {len(blockers)} blocker(s)")
    print(f"evidence: simulation/results/foundational_checks.json (and .md)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())