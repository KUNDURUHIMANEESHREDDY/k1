"""Contact resolution tests for K1 Phase A.

Verify that robot feet contact the floor in the composite environment
(canonical robot MJCF + residential worldbody). These tests confirm
that the single-floor resolution (canonical "floor" geom only) provides
effective foot-floor contact for standing integration.

Read-only: no files modified, no canonical changes, no experiments that
alter repository state.
"""

from __future__ import annotations

import atlas_core
import mujoco
import pytest

from simulation.environments.residential import load_residential_environment

MJCF = atlas_core.REPO_ROOT / "simulation" / "mujoco" / "atlas01.xml"

FOOT_GEOM_NAMES = (
    "right_foot_link_collision",
    "left_foot_link_collision",
)


def _geom_id(model, name: str) -> int:
    gid = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name))
    assert gid >= 0, f"geom {name!r} not found in the composite model"
    return gid


def _contact_pairs(data):
    """Return the set of (geom1, geom2) contact pairs for the current step."""
    pairs = set()
    for index in range(int(data.ncon)):
        contact = data.contact[index]
        pairs.add((int(contact.geom1), int(contact.geom2)))
    return pairs


@pytest.fixture
def composite_model(cfg):
    """A freshly loaded composite model (canonical robot + residential env)."""
    return load_residential_environment(cfg)


def test_composite_has_floor_geom(composite_model):
    """The composite model must contain the canonical floor geom."""
    assert _geom_id(composite_model, "floor") >= 0


def test_composite_has_foot_collision_geoms(composite_model):
    """The composite model must contain both foot collision geoms."""
    for name in FOOT_GEOM_NAMES:
        assert _geom_id(composite_model, name) >= 0


def test_robot_feet_contact_floor(composite_model):
    """Robot feet must contact the floor in the composite environment.

    Runs a short zero-control horizon and checks that each foot collision
    geom participates in at least one contact with the floor geom during
    the robot's natural settling under gravity.
    """
    model = composite_model
    floor_id = _geom_id(model, "floor")
    foot_geom_ids = {_geom_id(model, name) for name in FOOT_GEOM_NAMES}

    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    foot_contacted = {name: False for name in FOOT_GEOM_NAMES}
    floor_contact_steps = 0

    for _ in range(200):
        mujoco.mj_step(model, data)
        pairs = _contact_pairs(data)
        for g1, g2 in pairs:
            if g1 == floor_id and g2 in foot_geom_ids:
                name_idx = list(foot_geom_ids).index(g2)
                name = FOOT_GEOM_NAMES[name_idx]
                foot_contacted[name] = True
                floor_contact_steps += 1
            elif g2 == floor_id and g1 in foot_geom_ids:
                name_idx = list(foot_geom_ids).index(g1)
                name = FOOT_GEOM_NAMES[name_idx]
                foot_contacted[name] = True
                floor_contact_steps += 1

    assert all(foot_contacted.values()), (
        f"robot feet did not all contact the floor: {foot_contacted}"
    )
    assert floor_contact_steps > 0, "no floor-contact steps recorded"


def test_floor_friction_source_is_canonical(composite_model):
    """The floor friction must come from the canonical atlas01.xml, not the
    residential fragment's synthetic value.

    The residential fragment no longer adds a duplicate floor plane, so the
    only floor geom in the composite is the canonical one.
    """
    model = composite_model
    floor_id = _geom_id(model, "floor")
    # MuJoCo stores friction as (slide, spin, roll) per geom
    friction = model.geom_friction[floor_id]
    # Canonical atlas01.xml floor: friction="1 0.5 0.1"
    assert friction[0] == pytest.approx(1.0, abs=1e-9), (
        f"floor slide friction = {friction[0]}"
    )
    assert friction[1] == pytest.approx(0.5, abs=1e-9), (
        f"floor spin friction = {friction[1]}"
    )
    assert friction[2] == pytest.approx(0.1, abs=1e-9), (
        f"floor roll friction = {friction[2]}"
    )
