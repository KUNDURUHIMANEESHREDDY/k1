# tests/test_mechanical_interference.py
#
# Automated interference tests for Task 7 (Agent 2 mechanical plan). Drives
# mechanical/cad/verify_mechanical.py under FreeCAD headless and asserts the
# interference report matches the contract pinned by the verified run:
#   - 26 solids (matching atlas01_cad_spec.json)
#   - 33 overlapping pairs at zero pose
#   - 15 joint-adjacent overlaps (accepted by-design interpenetration, DD-14 / R-08)
#   - 8 near-joint-2hop overlaps
#   - 10 non-adjacent overlaps (flagged for review, accepted as open items here)
#   - R-08 preserved: 46 contacts quoted, ~0.07 m penetration; computed overlapping pairs reported
#
# These tests pin observed behaviour from the verified zero-pose model. They do NOT fail on the
# documented overlaps themselves: R-08 deliberately accepts joint interpenetration, and the
# acceptance criterion is "no unresolved critical interference" (Task 8 gate), not zero overlap.
#
# Run: python -m pytest tests/test_mechanical_interference.py -q
#   (requires FreeCAD 26.3 on PATH as freecadcmd, or set FREECADCMD)

import json
import os
import shutil
import subprocess
import sys

import pytest

# Auto-discover the FreeCAD command-line binary portably: honour the FREECADCMD
# environment variable first, then search PATH via shutil.which. No host-specific
# path is hard-coded; if neither source yields a binary, FreeCAD is reported as
# unavailable and the tests skip rather than failing on a missing executable.
FREECADCMD = os.environ.get("FREECADCMD") or shutil.which("freecadcmd")

VERIFY_SCRIPT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "mechanical", "cad", "verify_mechanical.py",
)


def _require_freecadcmd():
    """Skip when the FreeCAD CLI is not available on this machine."""
    if not FREECADCMD:
        pytest.skip(
            "FreeCAD CLI not available: set the FREECADCMD environment variable "
            "or add freecadcmd to PATH"
        )


def run_verifier():
    """Run verify_mechanical.py under FreeCAD headless; return the parsed JSON report."""
    _require_freecadcmd()
    result = subprocess.run(
        [FREECADCMD, VERIFY_SCRIPT],
        capture_output=True, text=True,
    )
    # FreeCADCmd prints a banner before the verdict line; find the JSON line.
    verdict = None
    for line in result.stdout.splitlines():
        if line.startswith("ATLAS_MECH_INTERFERENCE "):
            verdict = json.loads(line[len("ATLAS_MECH_INTERFERENCE "):])
            break
    assert verdict is not None, (
        "verify_mechanical.py did not emit ATLAS_MECH_INTERFERENCE verdict.\n"
        "stdout: %s\nstderr: %s" % (result.stdout, result.stderr)
    )
    return verdict


@pytest.mark.interference
def test_verifier_exits_zero():
    verdict = run_verifier()
    assert verdict["ok"] is True
    assert verdict["errors"] == []


@pytest.mark.interference
def test_solid_count_matches_spec():
    verdict = run_verifier()
    assert verdict["total_solids"] == 26  # one solid per canonical link


@pytest.mark.interference
def test_overlap_pair_counts():
    verdict = run_verifier()
    assert verdict["overlap_pairs"] == 33
    assert verdict["joint_adjacent_count"] == 15   # accepted by-design interpenetration
    assert verdict["near_joint_2hop_count"] == 8   # near joints, review-adjacent
    assert verdict["non_adjacent_count"] == 10     # flagged for review


@pytest.mark.interference
def test_r08_preserved():
    """R-08 finding preserved: 46 contacts, ~0.07 m penetration (computed overlaps reported
    alongside as a related but distinct measure)."""
    verdict = run_verifier()
    r08 = verdict["r08_reference"]
    assert r08["contacts_quoted"] == 46
    assert r08["penetration_quoted_m"] == 0.07
    assert r08["computed_overlapping_pairs"] == verdict["overlap_pairs"]


@pytest.mark.interference
def test_max_overlap_within_reported_bounds():
    verdict = run_verifier()
    assert verdict["max_common_volume_m3"] == 0.000678584  # hip yaw/roll joint pair
    assert verdict["max_non_adjacent_common_volume_m3"] <= 0.0004


@pytest.mark.interference
def test_non_adjacent_overlaps_documented():
    """Every non-adjacent overlap is classified and listed (flagged for Task 8 review)."""
    verdict = run_verifier()
    unintended = [o for o in verdict["overlaps"] if o["classification"] == "non_adjacent"]
    assert len(unintended) == 10
    for o in unintended:
        assert o["common_volume_m3"] > 0
        assert "link_a" in o and "link_b" in o


pytestmark = pytest.mark.interference
