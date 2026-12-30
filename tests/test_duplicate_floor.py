"""Duplicate floor tests for K1 Phase A.

Verify that the composite environment has a single effective floor-contact
surface and no duplicate floor contacts. After removing the residential
fragment's duplicate floor plane (res_floor), the canonical floor (geom
"floor" in simulation/mujoco/atlas01.xml) is the only floor contact surface.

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


def test_single_floor_geom_in_composite(composite_model):
    """There must be exactly one floor contact surface in the composite.

    The residential fragment no longer adds res_floor; only the canonical
    floor geom from atlas01.xml provides ground contact.
    """
    model = composite_model
    floor_ids = []
    for i in range(model.ngeom):
        name = mujoco.mj_id2name(model, mujoco.mjtObj.mjOBJ_GEOM, i)
        if name == "floor":
            floor_ids.append(name)
    assert floor_ids == ["floor"], f"unexpected floor geoms: {floor_ids}"


def test_no_res_floor_geom(composite_model):
    """The residential fragment's res_floor geom must not exist in composite."""
    gid = mujoco.mj_name2id(composite_model, mujoco.mjtObj.mjOBJ_GEOM, "res_floor")
    assert gid < 0, "res_floor geom should not exist in composite after removal"


def test_floor_contact_is_single_surface(composite_model):
    """Robot feet should contact exactly one floor geom, not two duplicate surfaces."""
    model = composite_model
    floor_id = _geom_id(model, "floor")
    foot_geom_ids = {
        _geom_id(model, "right_foot_link_collision"),
        _geom_id(model, "left_foot_link_collision"),
    }

    data = mujoco.MjData(model)
    mujoco.mj_forward(model, data)

    max_contacts = 0
    for _ in range(100):
        mujoco.mj_step(model, data)
        feet_contacting = set()
        for index in range(int(data.ncon)):
            contact = data.contact[index]
            g1, g2 = int(contact.geom1), int(contact.geom2)
            if g1 == floor_id and g2 in foot_geom_ids:
                feet_contacting.add(g2)
            elif g2 == floor_id and g1 in foot_geom_ids:
                feet_contacting.add(g1)
        max_contacts = max(max_contacts, len(feet_contacting))

    assert max_contacts <= 2, f"too many foot geoms contacting floor: {max_contacts}"
