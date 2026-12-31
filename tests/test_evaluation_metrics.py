"""Metric computation correctness and report schema for the K1 M6 evaluation.

Tests the pure stability metrics (unit-testable without launching a simulation)
and the machine-readable experiment report schema. Build success, visual
success and physical task success are asserted as three separate acceptance
outcomes.

Criteria are asserted to be pre-registered (fixed dicts) so they cannot be
tuned after seeing results.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SCRIPTS = _REPO_ROOT / "scripts"
_EVAL = _REPO_ROOT / "evaluation"
_STABILITY = _EVAL / "stability"
_REPORTS = _EVAL / "reports"
_LOCOMOTION = _EVAL / "locomotion"
_NAVIGATION = _EVAL / "navigation"
for _d in (_REPO_ROOT, _SCRIPTS, _STABILITY, _REPORTS, _LOCOMOTION, _NAVIGATION):
    if str(_d) not in sys.path:
        sys.path.insert(0, str(_d))

import experiment_report
import stability_metrics

T = 0.2  # logging timestep used in synthetic logs


def _synth_log(steps=10, t0=0.0):
    return [t0 + i * T for i in range(steps)]


# ---------------------------------------------------------------- falls


def test_fall_events_detect_contiguous_runs():
    z = [0.9, 0.9, 0.4, 0.4, 0.9, 0.3, 0.3, 0.3, 0.9]
    tilt = [1.0, 1.0, 1.0, 1.0, 1.0, 50.0, 50.0, 50.0, 1.0]
    t = _synth_log(9)
    events = stability_metrics.fall_events(z, tilt, t_s=t)
    assert len(events) == 2
    assert events[0]["reason"].startswith("pelvis_z 0.400 m < 0.50 m")
    assert "pelvis_tilt 50.0 deg > 45.0 deg" in events[1]["reason"]
    assert events[0]["t_start_s"] == pytest.approx(0.4)
    assert events[0]["t_end_s"] == pytest.approx(0.6)
    assert stability_metrics.fall_count(z, tilt) == 2


def test_fall_count_zero_when_no_fall():
    z = [0.9] * 10
    tilt = [1.0] * 10
    assert stability_metrics.fall_count(z, tilt) == 0
    assert stability_metrics.fall_events(z, tilt) == []


def test_fall_count_tilt_only():
    z = [0.9] * 5
    tilt = [1.0, 1.0, 50.0, 1.0, 1.0]
    assert stability_metrics.fall_count(z, tilt) == 1


# ------------------------------------------------------------- contact stability


def test_contact_stability_both_feet_threshold():
    both = [True] * 9 + [False]
    non_foot = [False] * 10
    result = stability_metrics.contact_stability(both, non_foot)
    assert result["both_feet_contact_fraction"] == pytest.approx(0.9)
    assert result["non_foot_floor_contact_steps"] == 0
    assert result["contact_stable"] is True


def test_contact_stability_unstable_on_non_foot_contact():
    both = [True] * 10
    non_foot = [False] * 9 + [True]
    result = stability_metrics.contact_stability(both, non_foot)
    assert result["non_foot_floor_contact_steps"] == 1
    assert result["contact_stable"] is False


def test_contact_stability_window_mask_applied():
    both = [False] * 5 + [True] * 5
    non_foot = [False] * 10
    window = [False] * 5 + [True] * 5
    result = stability_metrics.contact_stability(both, non_foot, window_mask=window)
    assert result["both_feet_contact_fraction"] == pytest.approx(1.0)


# ----------------------------------------------------------- path deviation


def test_path_deviation_lateral_only():
    x = [0.0, 1.0, 2.0]
    y = [0.0, 0.25, -0.1]
    result = stability_metrics.path_deviation(x, y, (0.0, 0.0))
    assert result["max_lateral_deviation_m"] == pytest.approx(0.25)
    assert result["forward_progression_m"] == pytest.approx(2.0)
    assert result["path_within_limit"] is True


def test_path_deviation_exceeds_limit():
    x = [0.0, 1.0]
    y = [0.0, 0.5]
    result = stability_metrics.path_deviation(
        x, y, (0.0, 0.0), criteria={"max_path_deviation_m": 0.2}
    )
    assert result["max_lateral_deviation_m"] == pytest.approx(0.5)
    assert result["path_within_limit"] is False


# ------------------------------------------------------- joint tracking error


def test_joint_tracking_error_per_joint_and_overall():
    q_cmd = [[0.0, 0.1], [0.0, 0.1], [0.05, 0.1]]
    q = [[0.0, 0.1], [0.0, 0.1], [0.0, 0.05]]
    result = stability_metrics.joint_tracking_error(
        q_cmd, q, joint_names=["hip", "knee"]
    )
    assert result["per_joint_max_tracking_error_rad"] == {"hip": 0.05, "knee": 0.05}
    assert result["max_joint_tracking_error_rad"] == pytest.approx(0.05)
    assert result["tracking_within_limit"] is True


def test_joint_tracking_error_exceeds_limit():
    q_cmd = [[0.0], [0.2]]
    q = [[0.0], [0.0]]
    result = stability_metrics.joint_tracking_error(
        q_cmd, q, criteria={"max_joint_tracking_error_rad": 0.1}
    )
    assert result["max_joint_tracking_error_rad"] == pytest.approx(0.2)
    assert result["tracking_within_limit"] is False


# ---------------------------------------------------------------- collisions


def test_collision_count_non_foot_steps():
    non_foot = [False, False, True, False, True, True]
    result = stability_metrics.collision_count(non_foot)
    assert result["non_foot_contact_steps"] == 3
    assert result["collision_within_limit"] is False


def test_collision_count_within_limit():
    non_foot = [False, True, False]
    result = stability_metrics.collision_count(
        non_foot, criteria={"non_foot_floor_contact_steps": 1}
    )
    assert result["collision_within_limit"] is True


# ------------------------------------------------------- repeatability


def test_repeatability_identical_metrics_pass():
    runs = [
        {"metrics": {"a": 1.0, "b": 2.0}, "passed": True},
        {"metrics": {"a": 1.0, "b": 2.0}, "passed": True},
    ]
    result = stability_metrics.repeatability(runs)
    assert result["passed"] is True
    assert result["metrics_identical"] is True
    assert result["max_metric_diff"] == 0.0
    assert result["differences"] == []


def test_repeatability_reports_measured_difference_not_equivalence():
    runs = [
        {"metrics": {"a": 1.0, "b": 2.0}, "passed": True},
        {"metrics": {"a": 1.0 + 1e-6, "b": 2.0}, "passed": True},
    ]
    result = stability_metrics.repeatability(runs, tolerance=1e-9)
    assert result["metrics_identical"] is False
    assert result["passed"] is False
    assert result["differences"][0]["metric"] == "a"
    assert result["differences"][0]["max_diff"] is not None
    assert result["differences"][0]["max_diff"] > 0


# ------------------------------------------------------------- report schema


def _synthetic_experiment(*, name, build, visual, physical, passed, reasons=None):
    return {
        "experiment": name,
        "criteria_definitions": {"duration_s": 10.0},
        "repeats": 1,
        "passed": passed,
        "build_success": build,
        "visual_success": visual,
        "physical_task_success": physical,
        "success_rate": 1.0 if passed else 0.0,
        "failure_reasons": reasons or [],
        "trials": [
            {
                "trial": 1,
                "passed": passed,
                "build_success": build,
                "visual_success": visual,
                "physical_task_success": physical,
                "failure_reasons": reasons or [],
                "metrics": {},
                "criteria": [],
            }
        ],
        "repeatability": {
            "passed": passed,
            "all_runs_passed": passed,
            "metrics_identical": True,
            "max_metric_diff": 0.0,
            "differences": [],
            "scalar_metrics_compared": 0,
            "tolerance": 1e-9,
        },
        "metrics_summary": {},
        "wall_time_s": 1.0,
    }


def test_report_schema_has_separate_acceptance_outcomes():
    report = {
        "run_id": "m6-evaluation-20260101T000000Z-abcdef0",
        "run_dir": "/tmp/x",
        "config_sha256": "deadbeef",
        "experiments": [],
        "acceptance": {
            "build_success": True,
            "visual_success": True,
            "physical_task_success": False,
            "overall_passed": False,
        },
    }
    assert set(report["acceptance"]) == {
        "build_success",
        "visual_success",
        "physical_task_success",
        "overall_passed",
    }
    assert report["acceptance"]["build_success"] is True
    assert report["acceptance"]["visual_success"] is True
    assert report["acceptance"]["physical_task_success"] is False
    assert report["acceptance"]["overall_passed"] is False


def test_write_markdown_contains_separate_acceptance_outcomes():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "experiment_report.md"
        experiment_report.write_markdown(
            path,
            {
                "run_id": "m6-evaluation-20260101T000000Z-abcdef0",
                "run_dir": tmp,
                "config_sha256": "deadbeef",
                "environment": {
                    "python": "3.11",
                    "platform": "linux",
                    "mujoco": "4.2.0",
                    "numpy": "1.26",
                },
                "non_claims": "not physical validation",
                "overall_passed": False,
                "acceptance": {
                    "build_success": True,
                    "visual_success": True,
                    "physical_task_success": False,
                    "overall_passed": False,
                },
                "experiments": [
                    _synthetic_experiment(
                        name="walking",
                        build=True,
                        visual=True,
                        physical=True,
                        passed=True,
                    ),
                    _synthetic_experiment(
                        name="obstacle_avoidance",
                        build=True,
                        visual=True,
                        physical=False,
                        passed=False,
                        reasons=["trial 1: obstacle contact detected"],
                    ),
                ],
                "failure_reasons": [
                    "obstacle_avoidance: trial 1: obstacle contact detected"
                ],
                "evidence_files": [
                    "raw/provenance_manifest.json",
                    "summary/experiment_report.json",
                    "summary/experiment_report.md",
                ],
            },
        )
        text = path.read_text(encoding="utf-8")
        assert "| Build success | PASS |" in text
        assert "| Visual success | PASS |" in text
        assert "| Physical task success | FAIL |" in text
        assert "| Overall | FAIL |" in text
        assert "obstacle contact detected" in text


def test_generate_report_acceptance_from_synthetic_results():
    with tempfile.TemporaryDirectory() as tmp:
        passing = _synthetic_experiment(
            name="walking", build=True, visual=True, physical=True, passed=True
        )
        failing = _synthetic_experiment(
            name="obstacle_avoidance",
            build=True,
            visual=True,
            physical=False,
            passed=False,
            reasons=["trial 1: max tilt exceeded"],
        )
        report, exit_code = experiment_report.generate_report(
            [passing, failing], output_dir=tmp
        )
        assert exit_code == 1
        assert report["acceptance"]["build_success"] is True
        assert report["acceptance"]["visual_success"] is True
        assert report["acceptance"]["physical_task_success"] is False
        assert report["acceptance"]["overall_passed"] is False
        assert (Path(tmp) / report["run_id"] / "_COMPLETE").exists() is False
        assert (
            Path(tmp) / report["run_id"] / "summary" / "experiment_report.json"
        ).exists()


def test_generate_report_all_pass_writes_sentinel():
    with tempfile.TemporaryDirectory() as tmp:
        passing = _synthetic_experiment(
            name="walking", build=True, visual=True, physical=True, passed=True
        )
        report, exit_code = experiment_report.generate_report([passing], output_dir=tmp)
        assert exit_code == 0
        assert report["acceptance"]["overall_passed"] is True
        assert (Path(tmp) / report["run_id"] / "_COMPLETE").exists()
        manifest_path = (
            Path(tmp) / report["run_id"] / "raw" / "provenance_manifest.json"
        )
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        assert manifest["run_id"] == report["run_id"]
        assert manifest["complete"] is True


def test_criteria_are_pre_registered_fixed_dicts():
    import obstacle_avoidance
    import walking_experiments

    assert isinstance(walking_experiments.WALKING_EXPERIMENT_CRITERIA, dict)
    assert isinstance(obstacle_avoidance.OBSTACLE_AVOIDANCE_CRITERIA, dict)
    assert walking_experiments.WALKING_EXPERIMENT_CRITERIA["max_fall_events"] == 0
    assert obstacle_avoidance.OBSTACLE_AVOIDANCE_CRITERIA["max_obstacle_contacts"] == 0
