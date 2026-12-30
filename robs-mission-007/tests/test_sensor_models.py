"""Sensor imperfection models: noise, bias, dropout, latency and frequency.

Covers noise application, bias, dropout, latency/frequency, controller
integration (noisy readings reach the pipeline via the bridge), provenance
classification, determinism and config-unchanged.
"""

import math

import atlas_core
import mujoco
import pytest

from experiments.runner.controller_bridge import apply_sensor_readings
from simulation.sensors import (
    apply_all_sensor_variations,
    apply_sensor_bias,
    apply_sensor_dropout,
    apply_sensor_frequency,
    apply_sensor_latency,
    apply_sensor_noise,
    sensor_provenance,
)

MJCF = atlas_core.REPO_ROOT / "simulation" / "mujoco" / "atlas01.xml"

BASE_READINGS = {
    "pelvis_tilt_deg": 0.0,
    "torso_tilt_deg": 0.0,
    "right_foot_contact": True,
    "left_foot_contact": True,
    "both_feet_contact": True,
    "non_foot_floor_contact": False,
}


@pytest.fixture(scope="session")
def model():
    return mujoco.MjModel.from_xml_path(str(MJCF))


@pytest.fixture
def data(model):
    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)
    return data


def test_sensor_provenance_is_provisional_with_replacement_trigger(cfg):
    prov = sensor_provenance()
    assert prov["classification"] == "provisional"
    assert prov["supplier_data"] is False
    assert prov["replacement_trigger"].strip()
    assert "supplier-measured" in prov["replacement_trigger"]
    assert prov["source"].strip()


def test_noise_gaussian_applies_to_tilt_readings_with_std_and_units(cfg):
    spec = {"imu_torso": {"distribution": "gaussian", "std": 2.0, "units": "deg"}}
    noisy = apply_sensor_noise(dict(BASE_READINGS), spec, seed=7)
    assert noisy["pelvis_tilt_deg"] != BASE_READINGS["pelvis_tilt_deg"]
    assert noisy["torso_tilt_deg"] != BASE_READINGS["torso_tilt_deg"]
    # contacts are boolean and must be untouched by noise
    assert noisy["right_foot_contact"] is True
    assert noisy["left_foot_contact"] is True


def test_noise_uniform_stays_within_std_bounds(cfg):
    spec = {"imu_torso": {"distribution": "uniform", "std": 3.0, "units": "deg"}}
    for seed in (1, 2, 3):
        noisy = apply_sensor_noise(dict(BASE_READINGS), spec, seed=seed)
        for reading in ("pelvis_tilt_deg", "torso_tilt_deg"):
            delta = abs(noisy[reading] - BASE_READINGS[reading])
            assert delta <= 3.0 + 1e-9, (reading, noisy[reading], delta)


def test_noise_multiplier_references_nominal_std(cfg):
    nominal = {
        "imu_torso": {
            "distribution": "gaussian",
            "nominal_std": 1.0,
            "multiplier": 1.0,
            "units": "deg",
        }
    }
    doubled = {
        "imu_torso": {
            "distribution": "gaussian",
            "nominal_std": 1.0,
            "multiplier": 2.0,
            "units": "deg",
        }
    }
    base = apply_sensor_noise(dict(BASE_READINGS), nominal, seed=3)
    twice = apply_sensor_noise(dict(BASE_READINGS), doubled, seed=3)
    # same seed -> identical draw magnitude; 2x multiplier doubles the noise
    assert abs(twice["pelvis_tilt_deg"]) == pytest.approx(
        2.0 * abs(base["pelvis_tilt_deg"]), abs=1e-12
    )
    # explicit std equals the equivalent nominal * multiplier
    explicit = apply_sensor_noise(
        dict(BASE_READINGS),
        {"imu_torso": {"distribution": "gaussian", "std": 2.0, "units": "deg"}},
        seed=3,
    )
    assert explicit["pelvis_tilt_deg"] == twice["pelvis_tilt_deg"]


def test_noise_flat_spec_applies_to_all_numeric_readings(cfg):
    spec = {"distribution": "gaussian", "std": 1.5, "units": "deg"}
    noisy = apply_sensor_noise(dict(BASE_READINGS), spec, seed=4)
    assert noisy["pelvis_tilt_deg"] != BASE_READINGS["pelvis_tilt_deg"]
    assert noisy["torso_tilt_deg"] != BASE_READINGS["torso_tilt_deg"]


def test_noise_unknown_sensor_raises(cfg):
    spec = {"does_not_exist": {"distribution": "gaussian", "std": 1.0, "units": "deg"}}
    with pytest.raises(ValueError, match="unknown sensor or reading"):
        apply_sensor_noise(dict(BASE_READINGS), spec, seed=1)


def test_noise_invalid_distribution_raises(cfg):
    spec = {"imu_torso": {"distribution": "poisson", "std": 1.0, "units": "deg"}}
    with pytest.raises(ValueError, match="unsupported noise distribution"):
        apply_sensor_noise(dict(BASE_READINGS), spec, seed=1)


def test_bias_applies_offset(cfg):
    spec = {"imu_torso": {"bias": 1.5, "units": "deg"}}
    biased = apply_sensor_bias(dict(BASE_READINGS), spec)
    assert biased["pelvis_tilt_deg"] == pytest.approx(1.5, abs=1e-12)
    assert biased["torso_tilt_deg"] == pytest.approx(1.5, abs=1e-12)
    assert biased["right_foot_contact"] is True  # boolean untouched


def test_bias_flat_spec_applies_to_all_numeric_readings(cfg):
    spec = {"bias": -0.75, "units": "deg"}
    biased = apply_sensor_bias(dict(BASE_READINGS), spec)
    assert biased["pelvis_tilt_deg"] == pytest.approx(-0.75, abs=1e-12)
    assert biased["torso_tilt_deg"] == pytest.approx(-0.75, abs=1e-12)


def test_dropout_drops_boolean_contacts_and_records_events(cfg):
    spec = {
        "foot_contact_left": {"dropout_probability": 1.0},
        "foot_contact_right": {"dropout_probability": 0.0},
    }
    dropped = apply_sensor_dropout(dict(BASE_READINGS), spec, seed=0)
    assert dropped["left_foot_contact"] is False
    assert dropped["right_foot_contact"] is True
    events = dropped["_dropout_events"]
    assert any(e["reading"] == "left_foot_contact" for e in events)
    assert not any(e["reading"] == "right_foot_contact" for e in events)


def test_dropout_sets_numeric_to_nan(cfg):
    spec = {"imu_torso": {"dropout_probability": 1.0}}
    dropped = apply_sensor_dropout(dict(BASE_READINGS), spec, seed=0)
    assert math.isnan(dropped["pelvis_tilt_deg"])
    assert math.isnan(dropped["torso_tilt_deg"])
    events = dropped["_dropout_events"]
    assert any(e["reading"] == "pelvis_tilt_deg" for e in events)
    assert any(e["reading"] == "torso_tilt_deg" for e in events)


def test_dropout_zero_probability_drops_nothing(cfg):
    spec = {"imu_torso": {"dropout_probability": 0.0}}
    dropped = apply_sensor_dropout(dict(BASE_READINGS), spec, seed=0)
    assert dropped["pelvis_tilt_deg"] == BASE_READINGS["pelvis_tilt_deg"]
    assert dropped["left_foot_contact"] is True
    assert dropped["_dropout_events"] == []


def test_latency_tags_readings(cfg):
    spec = {"imu_torso": {"latency_ms": 50.0}}
    tagged = apply_sensor_latency(dict(BASE_READINGS), spec)
    assert tagged["_latency_applied"] is True
    assert tagged["_latency_ms"]["imu_torso"] == 50.0
    # readings themselves are unchanged by latency
    assert tagged["pelvis_tilt_deg"] == BASE_READINGS["pelvis_tilt_deg"]


def test_latency_flat_spec(cfg):
    tagged = apply_sensor_latency(dict(BASE_READINGS), {"latency_ms": 20.0})
    assert tagged["_latency_applied"] is True
    assert tagged["_latency_ms"]["imu_torso"] == 20.0


def test_frequency_fresh_gate(cfg):
    spec = {"frequency": {"update_rate_hz": 100.0}}
    dt = 0.002  # 100 Hz -> one fresh reading every 5 steps
    fresh = apply_sensor_frequency(dict(BASE_READINGS), spec, step_index=0, dt=dt)[
        "_fresh"
    ]
    assert fresh is True
    not_fresh = apply_sensor_frequency(dict(BASE_READINGS), spec, step_index=1, dt=dt)[
        "_fresh"
    ]
    assert not_fresh is False
    again_fresh = apply_sensor_frequency(
        dict(BASE_READINGS), spec, step_index=5, dt=dt
    )["_fresh"]
    assert again_fresh is True
    assert apply_sensor_frequency(dict(BASE_READINGS), spec)["_fresh"] is True


def test_all_sensor_variations_composes_in_order(cfg):
    variation = {
        "noise": {
            "imu_torso": {"distribution": "gaussian", "std": 2.0, "units": "deg"}
        },
        "bias": {"imu_torso": {"bias": 0.5, "units": "deg"}},
        "dropout": {"foot_contact_left": {"dropout_probability": 1.0}},
        "latency": {"imu_torso": {"latency_ms": 10.0}},
        "frequency": {"update_rate_hz": 100.0},
    }
    out = apply_all_sensor_variations(
        dict(BASE_READINGS), variation, seed=3, step_index=0, dt=0.002
    )
    # noise + bias changed the tilt
    assert out["pelvis_tilt_deg"] != BASE_READINGS["pelvis_tilt_deg"]
    assert out["torso_tilt_deg"] != BASE_READINGS["torso_tilt_deg"]
    # dropout removed the left contact and recorded it
    assert out["left_foot_contact"] is False
    assert any(e["reading"] == "left_foot_contact" for e in out["_dropout_events"])
    # latency and frequency tags present
    assert out["_latency_applied"] is True
    assert out["_latency_ms"]["imu_torso"] == 10.0
    assert out["_fresh"] is True


def test_determinism_same_seed_spec(cfg):
    spec = {
        "noise": {
            "imu_torso": {"distribution": "gaussian", "std": 2.0, "units": "deg"}
        },
        "dropout": {"foot_contact_left": {"dropout_probability": 0.5}},
    }
    first = apply_all_sensor_variations(dict(BASE_READINGS), spec, seed=11)
    second = apply_all_sensor_variations(dict(BASE_READINGS), spec, seed=11)
    assert first == second
    # a different seed gives different noisy readings (essentially always)
    third = apply_all_sensor_variations(dict(BASE_READINGS), spec, seed=12)
    assert third["pelvis_tilt_deg"] != first["pelvis_tilt_deg"]


def test_controller_integration_noisy_readings_reach_pipeline(cfg, model, data):
    """Noisy readings must change the values the bridge hands to the pipeline.

    The runner logs ``readings["pelvis_tilt_deg"]``/``readings["torso_tilt_deg"]``
    and the contact booleans straight into the step log, which feeds the metrics
    criteria. Applying noise through ``apply_sensor_readings`` therefore changes
    controller/metrics inputs, not a side log.
    """
    nominal = apply_sensor_readings(data, None)
    assert isinstance(nominal["pelvis_tilt_deg"], float)
    assert isinstance(nominal["right_foot_contact"], bool)

    variation = {
        "noise": {"imu_torso": {"distribution": "gaussian", "std": 8.0, "units": "deg"}}
    }
    noisy = apply_sensor_readings(data, variation)

    d_pelvis = abs(noisy["pelvis_tilt_deg"] - nominal["pelvis_tilt_deg"])
    d_torso = abs(noisy["torso_tilt_deg"] - nominal["torso_tilt_deg"])
    assert max(d_pelvis, d_torso) > 0.05, "noise did not change the tilt readings"
    assert max(d_pelvis, d_torso) < 60.0, "noise std unreasonably large"
    # the same dict is what the runner logs, so noisy values reach the pipeline
    assert isinstance(noisy["pelvis_tilt_deg"], float)
    assert isinstance(noisy["right_foot_contact"], bool)
    # contacts have no noise spec here, so they pass through unchanged
    assert noisy["right_foot_contact"] == nominal["right_foot_contact"]


def test_config_unchanged(cfg):
    before = atlas_core.config_sha256()
    apply_all_sensor_variations(
        dict(BASE_READINGS),
        {
            "noise": {
                "imu_torso": {"distribution": "gaussian", "std": 2.0, "units": "deg"}
            },
            "dropout": {"foot_contact_left": {"dropout_probability": 0.5}},
        },
        seed=1,
    )
    after = atlas_core.config_sha256()
    assert before == after
