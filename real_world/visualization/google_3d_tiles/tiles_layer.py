"""Google Photorealistic 3D Tiles visual layer for the Hyderabad pilot area.

Interface-only stub, not a runtime tile fetcher. Real Google Photorealistic
3D Tiles access requires an API key and acceptance of Google's terms, so live
loading is key-gated and out of scope for this task: the caller supplies the
tileset URL (or None while unprovisioned) and this module applies the single
shared transform from real_world/world_format/coordinates/coordinate_transform.py
(Task 3) so the visual layer sits at the same local origin as MuJoCo physics.

The tiles are a visualization backdrop only and are explicitly NOT a source of
physics, collision or navigation geometry -- see licensing_notice.md and the
google_3d_tiles restriction in reference_manifest.json.

Evidence tier: provisional.
"""

from __future__ import annotations

import sys
from pathlib import Path

_COORDS_DIR = Path(__file__).resolve().parents[2] / "world_format" / "coordinates"
if str(_COORDS_DIR) not in sys.path:
    sys.path.insert(0, str(_COORDS_DIR))

import coordinate_transform

_TILES_DIR = Path(__file__).resolve().parent
if str(_TILES_DIR) not in sys.path:
    sys.path.insert(0, str(_TILES_DIR))

import live_tiles_client

__all__ = [
    "ATTRIBUTION",
    "EVIDENCE_TIER",
    "PROHIBITED_AS_PHYSICS_SOURCE",
    "VISUAL_ONLY",
    "Google3DTilesLayer",
    "TilesNotProvisioned",
]

# Google-required attribution for Photorealistic 3D Tiles (displayed whenever
# the tiles are shown; see licensing_notice.md).
ATTRIBUTION = "Google Photorealistic 3D Tiles"
VISUAL_ONLY = True
PROHIBITED_AS_PHYSICS_SOURCE = True
EVIDENCE_TIER = "provisional"


class TilesNotProvisioned(RuntimeError):
    """Raised when tileset loading is requested but no tileset URL was
    supplied (live loading awaits an API key and terms acceptance)."""


class Google3DTilesLayer:
    """Google Photorealistic 3D Tiles backdrop for the Hyderabad pilot area.

    Parameters
    ----------
    tileset_url : str | None
        Caller-supplied tileset URL. None means live loading is not yet
        provisioned; no credentials or keys are stored here.
    spec : dict | None
        Coordinate spec override; defaults to the single shared spec from
        coordinate_transform.py.
    """

    def __init__(self, tileset_url: str | None = None, spec=None) -> None:
        self.tileset_url = tileset_url
        self._spec = coordinate_transform.SPEC if spec is None else spec
        self._tileset_loaded = False
        self._local_origin_m = self._compute_local_origin()

    # -- origin alignment (single shared transform) -----------------------

    def _compute_local_origin(self) -> tuple[float, float, float]:
        """Local metres of the Hyderabad origin (always local (0, 0, 0))."""
        origin = self._spec["origin"]
        return coordinate_transform.forward_transform(
            origin["lat_deg"],
            origin["lon_deg"],
            origin["height_m"],
            spec=self._spec,
        )

    def local_origin_m(self) -> tuple[float, float, float]:
        """Local origin of the visual layer in metres, aligned with physics."""
        return self._local_origin_m

    def local_position_for(
        self, lat_deg, lon_deg, height_m
    ) -> tuple[float, float, float]:
        """Lat/lon/height (WGS84 degrees, metres) -> local metres.

        Applies coordinate_transform.forward_transform so any body placed by
        Task 13 sync lands at the same local origin as MuJoCo physics.
        """
        return coordinate_transform.forward_transform(
            lat_deg, lon_deg, height_m, spec=self._spec
        )

    # -- attribution -------------------------------------------------------

    def attribution(self) -> str:
        """Google-required attribution for Photorealistic 3D Tiles."""
        return ATTRIBUTION

    def requires_attribution(self) -> bool:
        return True

    # -- physics-geometry prohibition --------------------------------------

    def is_visual_only(self) -> bool:
        return VISUAL_ONLY

    def derive_collision_geometry(self) -> None:
        """Forbidden: tiles are never a source of physics geometry."""
        raise PermissionError(
            "Google Photorealistic 3D Tiles is visualization-only and must "
            "never be used as a source of collision, physics or navigation "
            "geometry (see licensing_notice.md)."
        )

    # -- loading (key-gated, provisional) ---------------------------------

    def is_loaded(self) -> bool:
        return self._tileset_loaded

    def load(self) -> None:
        """Attach the caller-supplied tileset, or fetch live tiles when keyed.

        With a tileset URL the layer reports itself loaded (provisional stub).
        With no tileset URL the layer attempts a live fetch from Google's
        Photorealistic 3D Tiles API if a user-provisioned API key is present
        in the environment (GOOGLE_3D_TILES_API_KEY). Without a key the layer
        stays unloaded and raises TilesNotProvisioned exactly as before: no
        credentials are stored and no geometry is invented.
        """
        if self.tileset_url is None:
            if not live_tiles_client.is_provisioned():
                self._tileset_loaded = False
                raise TilesNotProvisioned(
                    "no tileset URL configured: Google Photorealistic 3D Tiles "
                    "live loading awaits an API key and terms acceptance; the "
                    "visual layer stays unloaded (provisional)."
                )
            origin = self._spec["origin"]
            try:
                self._tileset = live_tiles_client.fetch_live_tileset(
                    origin["lat_deg"], origin["lon_deg"], origin["height_m"]
                )
                self._tileset_loaded = True
            except live_tiles_client.LiveTilesUnavailable as exc:
                self._tileset_loaded = False
                raise TilesNotProvisioned(
                    "live Google Photorealistic 3D Tiles fetch failed: "
                    f"{exc}; the visual layer stays unloaded (provisional)."
                ) from exc
        else:
            self._tileset_loaded = True
