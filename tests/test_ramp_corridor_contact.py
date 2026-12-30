"""Ramp and corridor contact tests for K1 Phase A.

Verify intended ramp and corridor contact behavior and absence of
unintended geometry contacts in the composite environment.

Read-only: no files modified, no canonical changes.
"""

from __future__ import annotations

import mujoco
import pytest

from simulation.environments.residential import load_residential_environment


def _geom_id(model, name: str) -> int:
    gid = int(mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_GEOM, name))
    assert gid >= 0, f"geom {name!r} not found in the composite model"
    return gid


@pytest.fixture
def composite_model(cfg):
    """A freshly loaded composite model (canonical robot + residential env)."""
    return load_residential_environment(cfg)


def test_ramp_geom_exists(composite_model):
    """The ramp geom must exist in the composite."""
    assert _geom_id(composite_model, "res_ramp") >= 0


def test_corridor_floor_geom_exists(composite_model):
    """The corridor floor geom must exist in the composite."""
    assert _geom_id(composite_model, "res_corridor_floor") >= 0


def test_no_unintended_ramp_floor_penetration(composite_model):
    """The ramp must contact the floor without deep unintended penetration.

    Runs a short zero-control horizon and checks that ramp contacts do not
    indicate deep interpenetration with the floor (which would suggest
    a geometry placement error at _RAMP_POS_Z).
    """
    model = composite_model
    floor_id = _geom_id(model, "floor")
    ramp_id = _geom_id(model, "res_ramp")

    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    max_penetration = 0.0
    for _ in range(100):
        mujoco.mj_step(model, data)
        for index in range(int(data.ncon)):
            contact = data.contact[index]
            g1, g2 = int(contact.geom1), int(contact.geom2)
            if {g1, g2} == {floor_id, ramp_id}:
                # dist is negative for penetration depth
                dist = float(contact.dist)
                penetration = max(0.0, -dist)
                max_penetration = max(max_penetration, penetration)

    # Ramp should rest on floor with minimal penetration (< 5 cm)
    assert max_penetration < 0.05, (
        f"ramp-floor penetration too deep: {max_penetration} m"
    )


def test_no_unintended_corridor_floor_overlap(composite_model):
    """The corridor floor box should rest on the canonical floor without deep penetration.

    The corridor floor is a thin box at z=0.005 sitting on the floor plane.
    Deep penetration would indicate a geometry placement error.
    """
    model = composite_model
    floor_id = _geom_id(model, "floor")
    corridor_id = _geom_id(model, "res_corridor_floor")

    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    max_penetration = 0.0
    for _ in range(100):
        mujoco.mj_step(model, data)
        for index in range(int(data.ncon)):
            contact = data.contact[index]
            g1, g2 = int(contact.geom1), int(contact.geom2)
            if {g1, g2} == {floor_id, corridor_id}:
                dist = float(contact.dist)
                penetration = max(0.0, -dist)
                max_penetration = max(max_penetration, penetration)

    # Corridor floor is a thin surface on top of the main floor
    assert max_penetration < 0.05, (
        f"corridor-floor penetration too deep: {max_penetration} m"
    )


def test_robot_geoms_do_not_penetrate_walls(composite_model):
    """Robot geoms should not penetrate residential walls at zero pose.

    Deep robot-wall penetration would indicate a collision configuration issue.
    """
    model = composite_model
    wall_geom_ids = set()
    for i in range(model.ngeom):
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, i)
        if name and name.startswith("res_wall"):
            wall_geom_ids.add(i)

    assert wall_geom_ids, "no wall geoms found in composite"

    robot_geom_ids = set()
    for i in range(model.ngeom):
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, i)
        if name and name.startswith(
            ("pelvis_", "torso_", "right_", "left_", "head_", "neck_", "waist_")
        ):
            robot_geom_ids.add(i)

    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    max_penetration = 0.0
    for _ in range(100):
        mujoco.mj_step(model, data)
        for index in range(int(data.ncon)):
            contact = data.contact[index]
            g1, g2 = int(contact.geom1), int(contact.geom2)
            if (
                g1 in robot_geom_ids
                and g2 in wall_geom_ids
                or g2 in robot_geom_ids
                and g1 in wall_geom_ids
            ):
                dist = float(contact.dist)
                penetration = max(0.0, -dist)
                max_penetration = max(max_penetration, penetration)

    # Robot should not deeply penetrate walls at zero pose
    assert max_penetration < 0.05, (
        f"robot-wall penetration too deep: {max_penetration} m"
    )
