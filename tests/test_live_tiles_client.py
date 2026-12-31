"""Live Google Photorealistic 3D Tiles client tests (Hyderabad pilot).

Covers the live tile fetch client:

  1. API key is read from the environment variable only (never hardcoded).
  2. Without a key the client degrades gracefully and tests skip -- no
     fabricated or mocked live rendering is presented as real.
  3. With a key the client actually contacts Google's 3D Tiles API and reports
     success or failure honestly.
  4. Google-required attribution is present.
  5. Tiles remain visual-only: derive_collision_geometry() raises PermissionError.
  6. The visual layer is aligned to coordinate_transform.forward_transform
     (Hyderabad origin -> local (0, 0, 0), same frame as MuJoCo physics).

No API key is stored in this repository. Set GOOGLE_3D_TILES_API_KEY in the
environment to run the live-fetch test; without it that test skips.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

_TILES_DIR = (
    Path(__file__).resolve().parent.parent
    / "real_world"
    / "visualization"
    / "google_3d_tiles"
)
_COORDS_DIR = (
    Path(__file__).resolve().parent.parent
    / "real_world"
    / "world_format"
    / "coordinates"
)
for _dir in (_TILES_DIR, _COORDS_DIR):
    if str(_dir) not in sys.path:
        sys.path.insert(0, str(_dir))

import coordinate_transform
import live_tiles_client

_ENV_VAR = live_tiles_client.GOOGLE_3D_TILES_API_KEY_ENV
_LAT0 = 17.3850
_LON0 = 78.4867
_H0 = 515.0


def _env_var_absent() -> bool:
    return os.environ.get(_ENV_VAR) is None


# -- env var / provisioning ---------------------------------------------------


def test_api_key_read_from_env_only(monkeypatch):
    """api_key() returns the value from os.environ and None when absent.

    The key is read from the environment only -- never hardcoded, never
    accepted from chat, never stored.
    """
    monkeypatch.delenv(_ENV_VAR, raising=False)
    assert live_tiles_client.api_key() is None
    monkeypatch.setenv(_ENV_VAR, "test-key-value")
    assert live_tiles_client.api_key() == "test-key-value"
    monkeypatch.delenv(_ENV_VAR, raising=False)
    assert live_tiles_client.api_key() is None


def test_is_provisioned_matches_env(monkeypatch):
    monkeypatch.delenv(_ENV_VAR, raising=False)
    assert live_tiles_client.is_provisioned() is False
    monkeypatch.setenv(_ENV_VAR, "test-key-value")
    assert live_tiles_client.is_provisioned() is True
    monkeypatch.delenv(_ENV_VAR, raising=False)
    assert live_tiles_client.is_provisioned() is False


def test_fetch_without_key_raises_not_provisioned(monkeypatch):
    """No key: fetch refuses with LiveTilesNotProvisioned, invents nothing."""
    monkeypatch.delenv(_ENV_VAR, raising=False)
    with pytest.raises(live_tiles_client.LiveTilesNotProvisioned):
        live_tiles_client.fetch_live_tileset(_LAT0, _LON0, _H0)


def test_no_hardcoded_api_key():
    """No API key literal is stored in the client source."""
    source = Path(live_tiles_client.__file__).read_text(encoding="utf-8")
    assert "AIza" not in source  # Google API key prefix
    assert _ENV_VAR in source
    assert "os.environ.get" in source


def test_tileset_url_for_carries_key():
    url = live_tiles_client.tileset_url_for("test-key")
    assert "key=test-key" in url
    assert "tile.googleapis.com" in url


# -- attribution and visual-only boundary -------------------------------------


def test_attribution_present():
    attributed = live_tiles_client.ATTRIBUTION
    assert attributed == "Google Photorealistic 3D Tiles"
    assert live_tiles_client.VISUAL_ONLY is True
    assert live_tiles_client.PROHIBITED_AS_PHYSICS_SOURCE is True


def test_derive_collision_geometry_refused():
    """Tiles are never a source of physics/collision/navigation geometry."""
    with pytest.raises(PermissionError):
        live_tiles_client.derive_collision_geometry()


# -- transform alignment ------------------------------------------------------


def test_local_origin_matches_forward_transform():
    """Hyderabad origin maps to local (0, 0, 0), same frame as physics."""
    assert live_tiles_client.local_origin_m() == (0.0, 0.0, 0.0)
    assert live_tiles_client.local_origin_m() == coordinate_transform.forward_transform(
        _LAT0, _LON0, _H0
    )


# -- live fetch (key-gated, honest success/failure) ---------------------------


def test_network_error_reported_honestly(monkeypatch):
    """A real network/HTTP failure becomes LiveTilesUnavailable, not success."""
    monkeypatch.setenv(_ENV_VAR, "test-key")

    def boom(url, timeout=None):
        raise urllib.error.URLError("boom")

    import urllib.error

    monkeypatch.setattr(live_tiles_client.urllib.request, "urlopen", boom)
    with pytest.raises(live_tiles_client.LiveTilesUnavailable):
        live_tiles_client.fetch_live_tileset(_LAT0, _LON0, _H0)


def test_live_fetch_contacts_google_api():
    """With a key, actually fetches from Google's 3D Tiles API.

    Skips without a key (no fabricated pass). On a real key, network or API
    errors fail the test honestly -- nothing is simulated.
    """
    if _env_var_absent():
        pytest.skip(
            f"{_ENV_VAR} not set: live Google Photorealistic 3D Tiles fetch "
            "is not provisioned; skipping instead of fabricating a result."
        )
    tileset = live_tiles_client.fetch_live_tileset(_LAT0, _LON0, _H0)
    assert isinstance(tileset, dict)
    assert "asset" in tileset
    assert "root" in tileset
