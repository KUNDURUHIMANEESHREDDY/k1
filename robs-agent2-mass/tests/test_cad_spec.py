"""CAD hand-off: the solid placement spec and the FreeCAD macro that consumes it."""

import ast

import numpy as np
import pytest

import atlas_core
import generate_models

SPEC = atlas_core.REPO_ROOT / generate_models.CAD_SPEC_REL
MACRO = atlas_core.REPO_ROOT / "mechanical" / "cad" / "atlas01_assembly.FCMacro"


@pytest.fixture(scope="session")
def spec():
    import json
    return json.loads(SPEC.read_text(encoding="utf-8"))


def _half_extents(solid, matrix):
    dims = solid["dims"]
    if solid["shape"] == "box":
        return np.abs(matrix[:3, :3]) @ (np.asarray(dims["size"], float) / 2.0)
    if solid["shape"] == "cylinder":
        axis = matrix[:3, :3] @ np.array([0.0, 0.0, 1.0])
        return dims["radius"] * np.sqrt(np.clip(1.0 - axis * axis, 0.0, None)) + 0.5 * dims["length"] * np.abs(axis)
    return np.full(3, dims["radius"])


def test_one_solid_per_visual_primitive(spec, cfg):
    expected = sum(len(link["visual"]) for link in cfg["links"])
    assert len(spec["solids"]) == expected == 26
    assert {solid["link"] for solid in spec["solids"]} == {link["name"] for link in cfg["links"]}


def test_every_solid_placement_is_a_rigid_transform(spec):
    for solid in spec["solids"]:
        matrix = np.asarray(solid["matrix_4x4"], float).reshape(4, 4)
        rotation = matrix[:3, :3]
        assert np.allclose(rotation @ rotation.T, np.eye(3), atol=1e-9), solid["name"]
        assert np.linalg.det(rotation) == pytest.approx(1.0, abs=1e-9), solid["name"]
        assert np.allclose(matrix[3], [0.0, 0.0, 0.0, 1.0], atol=1e-12), solid["name"]


def test_solid_layout_sits_on_the_ground_plane_and_reaches_the_target_height(spec):
    lo = np.full(3, np.inf)
    hi = np.full(3, -np.inf)
    for solid in spec["solids"]:
        matrix = np.asarray(solid["matrix_4x4"], float).reshape(4, 4)
        half = _half_extents(solid, matrix)
        lo = np.minimum(lo, matrix[:3, 3] - half)
        hi = np.maximum(hi, matrix[:3, 3] + half)
    assert lo[2] == pytest.approx(0.0, abs=1e-6)
    assert hi[2] == pytest.approx(1.70, abs=1e-6)
    assert lo[0] < 0.0 < hi[0] and lo[1] < 0.0 < hi[1]


def test_macro_is_valid_python_and_reads_the_generated_spec():
    source = MACRO.read_text(encoding="utf-8")
    ast.parse(source)
    assert "atlas01_cad_spec.json" in source
    assert "STATUS: VERIFIED with FreeCAD" in source, "the macro must keep its verified status note"


def test_freecad_verifier_is_valid_python_and_reports_a_machine_readable_verdict():
    verifier = MACRO.parent / "verify_assembly.py"
    source = verifier.read_text(encoding="utf-8")
    ast.parse(source)
    assert "ATLAS_CAD_VERIFY" in source
    assert "flush=True" in source, "FreeCADCmd exits before flushing buffered stdout"


def test_macro_covers_every_primitive_shape_used_in_the_spec(spec):
    source = MACRO.read_text(encoding="utf-8")
    for solid in spec["solids"]:
        assert f'"{solid["shape"]}"' in source, solid["shape"]