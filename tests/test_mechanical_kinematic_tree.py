# tests/test_mechanical_kinematic_tree.py
#
# Regression tests for kinematic-tree validation in mechanical/cad/verify_mechanical.py.
#
# validate_kinematic_tree is a pure function of the cfg/spec dicts: it needs no FreeCAD and no
# FCStd assembly, so these tests run under system Python. The verify_mechanical module imports
# FreeCAD at its top, so a lightweight FreeCAD stub is injected into sys.modules before import.
#
# Run: python -m pytest tests/test_mechanical_kinematic_tree.py -q

import json
import sys
import types
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Stub FreeCAD so mechanical/cad/verify_mechanical.py imports under system Python. Only
# validate_kinematic_tree (a pure cfg/spec function) is exercised; no FreeCAD API is called.
if "FreeCAD" not in sys.modules:
    sys.modules["FreeCAD"] = types.ModuleType("FreeCAD")

from mechanical.cad.verify_mechanical import validate_kinematic_tree


def _load_json(relative):
    with open(REPO_ROOT / relative, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _make_cfg(links, joints, root_link="base"):
    return {"frames": {"root_link": root_link}, "links": links, "joints": joints}


def _make_spec():
    return {"solids": []}


def test_validate_kinematic_tree_accepts_valid_k1_config():
    """The actual K1 configuration has no duplicate parents and must validate cleanly."""
    cfg = _load_json("requirements/atlas01_config.json")
    spec = _load_json("mechanical/cad/atlas01_cad_spec.json")
    ok, errors = validate_kinematic_tree(cfg, spec)
    assert ok is True
    assert errors == []


def test_validate_kinematic_tree_rejects_duplicate_parent():
    """A link claimed by two different parents is rejected, naming child and both parents."""
    links = [
        {"name": "base"},
        {"name": "link_a"},
        {"name": "link_b"},
    ]
    joints = [
        {"name": "j_base_a", "parent": "base", "child": "link_a"},
        {"name": "j_base_b", "parent": "base", "child": "link_b"},
        {"name": "j_linkb_a", "parent": "link_b", "child": "link_a"},
    ]
    cfg = _make_cfg(links, joints)
    ok, errors = validate_kinematic_tree(cfg, _make_spec())
    assert ok is False
    assert errors
    combined = " ".join(errors)
    assert "link_a" in combined
    assert "base" in combined
    assert "link_b" in combined


def test_validate_kinematic_tree_rejects_cycle():
    """A parent-pointer cycle (link_a <-> link_b) is rejected."""
    links = [
        {"name": "base"},
        {"name": "link_a"},
        {"name": "link_b"},
    ]
    joints = [
        {"name": "j_b_a", "parent": "link_b", "child": "link_a"},
        {"name": "j_a_b", "parent": "link_a", "child": "link_b"},
    ]
    cfg = _make_cfg(links, joints)
    ok, errors = validate_kinematic_tree(cfg, _make_spec())
    assert ok is False
    assert errors
    assert any("cycle" in error.lower() for error in errors)


def test_validate_kinematic_tree_rejects_disconnected_link():
    """A non-root link with no parent joint is rejected as disconnected."""
    links = [
        {"name": "base"},
        {"name": "link_a"},
        {"name": "orphan"},
    ]
    joints = [
        {"name": "j_base_a", "parent": "base", "child": "link_a"},
    ]
    cfg = _make_cfg(links, joints)
    ok, errors = validate_kinematic_tree(cfg, _make_spec())
    assert ok is False
    assert errors
    assert any("no parent joint" in error.lower() for error in errors)


pytestmark = pytest.mark.kinematic_tree
