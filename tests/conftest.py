"""Shared fixtures for the ATLAS-01 test suite."""

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "scripts"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import atlas_core  # noqa: E402


@pytest.fixture(scope="session")
def repo_root():
    return REPO_ROOT


@pytest.fixture(scope="session")
def cfg():
    return atlas_core.load_config()


@pytest.fixture(scope="session")
def metrics(cfg):
    return atlas_core.model_metrics(cfg)


@pytest.fixture(scope="session")
def transforms(cfg):
    return atlas_core.zero_pose_transforms(cfg)