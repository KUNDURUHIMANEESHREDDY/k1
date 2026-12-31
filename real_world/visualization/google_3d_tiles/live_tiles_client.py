"""Live fetch client for Google Photorealistic 3D Tiles (Hyderabad pilot).

Contacts Google's Photorealistic 3D Tiles API for the Hyderabad pilot area
(lat ~17.3850, lon ~78.4867) using a user-provisioned API key read from the
environment variable only. The key is never hardcoded, never accepted from
chat, and never stored in this repository.

When no key is present the module degrades gracefully: no live fetch occurs
and callers get a clear "not provisioned" signal. The live fetch reports
success or failure honestly based on the real HTTP response -- no simulated
rendering is ever presented as real.

Tiles remain visualization-only: this client never derives physics,
collision or navigation geometry. The visual layer is aligned to the shared
transform in coordinate_transform.py so the Hyderabad origin lands at local
(0, 0, 0), the same frame as MuJoCo physics (coordinate_spec.json).
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

_COORDS_DIR = Path(__file__).resolve().parents[2] / "world_format" / "coordinates"
if str(_COORDS_DIR) not in sys.path:
    sys.path.insert(0, str(_COORDS_DIR))

import coordinate_transform

__all__ = [
    "ATTRIBUTION",
    "EVIDENCE_TIER",
    "GOOGLE_3D_TILES_API_KEY_ENV",
    "HYDERABAD_HEIGHT_M",
    "HYDERABAD_LAT_DEG",
    "HYDERABAD_LON_DEG",
    "PROHIBITED_AS_PHYSICS_SOURCE",
    "TILESET_ROOT_URL",
    "VISUAL_ONLY",
    "LiveTilesNotProvisioned",
    "LiveTilesUnavailable",
    "api_key",
    "derive_collision_geometry",
    "fetch_live_tileset",
    "is_provisioned",
    "local_origin_m",
    "tileset_url_for",
]

# Environment variable holding the user-provisioned Google API key. Read from
# os.environ only -- never hardcoded, never accepted from chat, never stored.
GOOGLE_3D_TILES_API_KEY_ENV = "GOOGLE_3D_TILES_API_KEY"

# Google Photorealistic 3D Tiles root tileset endpoint (Google Maps Platform).
TILESET_ROOT_URL = "https://tile.googleapis.com/v3/3dtiles/root.json"

# Hyderabad pilot area (coordinate_spec.json origin, Task 8 placement).
HYDERABAD_LAT_DEG = 17.3850
HYDERABAD_LON_DEG = 78.4867
HYDERABAD_HEIGHT_M = 515.0

# Google-required attribution, displayed whenever the tiles are shown.
ATTRIBUTION = "Google Photorealistic 3D Tiles"
VISUAL_ONLY = True
PROHIBITED_AS_PHYSICS_SOURCE = True
EVIDENCE_TIER = "provisional"


class LiveTilesNotProvisioned(RuntimeError):
    """Raised when live tiles are requested but no API key is provisioned."""


class LiveTilesUnavailable(RuntimeError):
    """Raised when the live tile fetch fails (network, API limits, bad key)."""


def api_key() -> str | None:
    """Return the user-provisioned Google API key from the environment, or None.

    Read from os.environ only. Never hardcoded, never stored, never logged.
    """
    return os.environ.get(GOOGLE_3D_TILES_API_KEY_ENV)


def is_provisioned() -> bool:
    """True when a user-provisioned API key is present in the environment."""
    return api_key() is not None


def tileset_url_for(key: str) -> str:
    """Root Google 3D Tiles tileset URL carrying the API key.

    The root tileset covers the globe; callers navigate to tiles around a
    target point using the tileset's own tile URLs. The target point
    (Hyderabad) is applied through the shared transform, not the URL.
    """
    from urllib.parse import quote

    return f"{TILESET_ROOT_URL}?key={quote(key, safe='')}"


def local_origin_m() -> tuple[float, float, float]:
    """Local metres of the Hyderabad origin (always local (0, 0, 0)).

    Aligned to coordinate_transform.forward_transform, the same transform
    used to place K1 in MuJoCo physics.
    """
    return coordinate_transform.forward_transform(
        HYDERABAD_LAT_DEG, HYDERABAD_LON_DEG, HYDERABAD_HEIGHT_M
    )


def fetch_live_tileset(
    lat_deg: float = HYDERABAD_LAT_DEG,
    lon_deg: float = HYDERABAD_LON_DEG,
    height_m: float = HYDERABAD_HEIGHT_M,
) -> dict[str, Any]:
    """Fetch the live Google 3D Tileset for a target point.

    Reads the API key from the environment variable only. Raises
    LiveTilesNotProvisioned when no key is present and LiveTilesUnavailable
    when the fetch fails. Returns the parsed tileset JSON on success.

    The response is validated as a real 3D tileset (``asset`` and ``root``);
    network or API errors are reported honestly, never simulated.
    """
    key = api_key()
    if key is None:
        raise LiveTilesNotProvisioned(
            f"no {GOOGLE_3D_TILES_API_KEY_ENV} in environment: live Google "
            "Photorealistic 3D Tiles fetch is not provisioned"
        )
    url = tileset_url_for(key)
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            body = response.read()
    except urllib.error.HTTPError as exc:
        raise LiveTilesUnavailable(
            f"Google 3D Tiles API returned HTTP {exc.code}: {exc.reason}"
        ) from exc
    except urllib.error.URLError as exc:
        raise LiveTilesUnavailable(
            f"network error contacting Google 3D Tiles API: {exc.reason}"
        ) from exc
    except OSError as exc:  # includes socket timeouts
        raise LiveTilesUnavailable(
            f"network error contacting Google 3D Tiles API: {exc}"
        ) from exc
    try:
        tileset = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LiveTilesUnavailable(
            f"Google 3D Tiles API returned invalid JSON: {exc}"
        ) from exc
    if not isinstance(tileset, dict) or "asset" not in tileset or "root" not in tileset:
        raise LiveTilesUnavailable(
            "Google 3D Tiles API response is not a valid 3D tileset"
        )
    return tileset


def derive_collision_geometry() -> None:
    """Forbidden: tiles are never a source of physics geometry."""
    raise PermissionError(
        "Google Photorealistic 3D Tiles is visualization-only and must never "
        "be used as a source of collision, physics or navigation geometry "
        "(see licensing_notice.md)."
    )
