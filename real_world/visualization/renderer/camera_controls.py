"""Camera controls and environment selection for the K1 visual layer.

Visualization affordances only: camera parameters (eye, target, up, fov, clip
planes) and a registry of selectable environments anchored to the pilot origin
(lat/lon/height from coordinate_transform / reference_manifest.json).

No live renderer, no tile download, no API key. These settings never influence
the MuJoCo physics simulation (one-way: sim -> visual; camera and environment
are purely visual).
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

_COORDS_DIR = (
    Path(__file__).resolve().parents[2] / "real_world" / "world_format" / "coordinates"
)
if str(_COORDS_DIR) not in sys.path:
    sys.path.insert(0, str(_COORDS_DIR))

import coordinate_transform  # type: ignore[import]

DEFAULT_EYE_M = (5.0, -5.0, 2.0)
DEFAULT_TARGET_M = (0.0, 0.0, 0.9)
DEFAULT_UP_M = (0.0, 0.0, 1.0)
DEFAULT_FOV_DEG = 60.0
DEFAULT_NEAR_CLIP_M = 0.01
DEFAULT_FAR_CLIP_M = 1e4


@dataclass(frozen=True)
class CameraParams:
    """Camera state; pure visual, never written into the sim."""

    position_m: tuple[float, float, float]  # eye
    target_m: tuple[float, float, float]  # look-at
    up_m: tuple[float, float, float] = DEFAULT_UP_M
    fov_deg: float = DEFAULT_FOV_DEG
    near_clip_m: float = DEFAULT_NEAR_CLIP_M
    far_clip_m: float = DEFAULT_FAR_CLIP_M


@dataclass(frozen=True)
class Environment:
    id: str
    label: str
    lat_deg: float
    lon_deg: float
    height_m: float

    def local_position_m(self) -> tuple[float, float, float]:
        """Local metres of the environment origin via the shared transform."""
        return coordinate_transform.forward_transform(
            self.lat_deg, self.lon_deg, self.height_m
        )


PILOT_ENVIRONMENT = Environment(
    id="hyderabad-pilot",
    label="Hyderabad pilot (Google 3D Tiles)",
    lat_deg=coordinate_transform.ORIGIN_LAT_DEG,
    lon_deg=coordinate_transform.ORIGIN_LON_DEG,
    height_m=coordinate_transform.ORIGIN_HEIGHT_M,
)


def _subtract(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _scale(v, s):
    return (v[0] * s, v[1] * s, v[2] * s)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _normalize(v):
    n = math.sqrt(_dot(v, v))
    if n == 0.0:
        return v
    return _scale(v, 1.0 / n)


class CameraControls:
    """Mutable camera state for the visual layer.

    Methods return self for chaining. All parameters are visual-only and are
    never fed back into MuJoCo physics.
    """

    def __init__(self, params: CameraParams | None = None) -> None:
        self.params = params or CameraParams(DEFAULT_EYE_M, DEFAULT_TARGET_M)

    # -- direct setters ---------------------------------------------------

    def set_position(self, x: float, y: float, z: float) -> CameraControls:
        self.params = CameraParams(
            (x, y, z),
            self.params.target_m,
            self.params.up_m,
            self.params.fov_deg,
            self.params.near_clip_m,
            self.params.far_clip_m,
        )
        return self

    def set_target(self, x: float, y: float, z: float) -> CameraControls:
        self.params = CameraParams(
            self.params.position_m,
            (x, y, z),
            self.params.up_m,
            self.params.fov_deg,
            self.params.near_clip_m,
            self.params.far_clip_m,
        )
        return self

    def set_up(self, x: float, y: float, z: float) -> CameraControls:
        self.params = CameraParams(
            self.params.position_m,
            self.params.target_m,
            (x, y, z),
            self.params.fov_deg,
            self.params.near_clip_m,
            self.params.far_clip_m,
        )
        return self

    def set_fov(self, fov_deg: float) -> CameraControls:
        self.params = CameraParams(
            self.params.position_m,
            self.params.target_m,
            self.params.up_m,
            fov_deg,
            self.params.near_clip_m,
            self.params.far_clip_m,
        )
        return self

    def set_clips(self, near_clip_m: float, far_clip_m: float) -> CameraControls:
        self.params = CameraParams(
            self.params.position_m,
            self.params.target_m,
            self.params.up_m,
            self.params.fov_deg,
            near_clip_m,
            far_clip_m,
        )
        return self

    # -- navigation -------------------------------------------------------

    def look_at(
        self, eye: tuple[float, float, float], target: tuple[float, float, float]
    ) -> CameraControls:
        self.params = CameraParams(eye, target, self.params.up_m)
        return self

    def orbit(self, dx_deg: float, dy_deg: float) -> CameraControls:
        """Rotate the eye around the target (degrees)."""
        eye = self.params.position_m
        target = self.params.target_m
        up = self.params.up_m
        offset = _subtract(eye, target)
        f = _normalize(_subtract(target, eye))
        s = _normalize(_cross(f, up))

        dx = math.radians(dx_deg)
        dy = math.radians(dy_deg)
        # Yaw around world up, then pitch around the camera right axis.
        offset = _rotate_around_axis(offset, up, dx)
        offset = _rotate_around_axis(offset, s, dy)
        self.params = CameraParams(
            _add(target, offset),
            target,
            up,
            self.params.fov_deg,
            self.params.near_clip_m,
            self.params.far_clip_m,
        )
        return self

    def dolly(self, factor: float) -> CameraControls:
        """Move the eye toward/away from the target by *factor*."""
        eye = self.params.position_m
        target = self.params.target_m
        offset = _subtract(eye, target)
        self.params = CameraParams(
            _add(target, _scale(offset, factor)),
            target,
            self.params.up_m,
            self.params.fov_deg,
            self.params.near_clip_m,
            self.params.far_clip_m,
        )
        return self

    def pan(self, dx: float, dy: float, dz: float) -> CameraControls:
        """Translate eye and target together by (dx, dy, dz)."""
        shift = (dx, dy, dz)
        self.params = CameraParams(
            _add(self.params.position_m, shift),
            _add(self.params.target_m, shift),
            self.params.up_m,
            self.params.fov_deg,
            self.params.near_clip_m,
            self.params.far_clip_m,
        )
        return self

    def reset(self) -> CameraControls:
        self.params = CameraParams(DEFAULT_EYE_M, DEFAULT_TARGET_M)
        return self

    # -- outputs ----------------------------------------------------------

    def view_matrix(self) -> list[list[float]]:
        """Right-handed look-at view matrix (4x4, row-major)."""
        eye = self.params.position_m
        target = self.params.target_m
        up = self.params.up_m
        f = _normalize(_subtract(target, eye))
        s = _normalize(_cross(f, up))
        u = _cross(s, f)
        return [
            [s[0], s[1], s[2], -_dot(s, eye)],
            [u[0], u[1], u[2], -_dot(u, eye)],
            [-f[0], -f[1], -f[2], _dot(f, eye)],
            [0.0, 0.0, 0.0, 1.0],
        ]

    def as_dict(self) -> dict:
        return {
            "position_m": self.params.position_m,
            "target_m": self.params.target_m,
            "up_m": self.params.up_m,
            "fov_deg": self.params.fov_deg,
            "near_clip_m": self.params.near_clip_m,
            "far_clip_m": self.params.far_clip_m,
        }


def _rotate_around_axis(
    v: tuple[float, float, float],
    axis: tuple[float, float, float],
    angle: float,
) -> tuple[float, float, float]:
    """Rodrigues rotation of *v* around unit *axis* by *angle* radians."""
    k = _normalize(axis)
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    return _add(
        _add(
            _scale(v, cos_a),
            _scale(_cross(k, v), sin_a),
        ),
        _scale(k, _dot(k, v) * (1.0 - cos_a)),
    )


class EnvironmentSelector:
    """Registry of selectable visual environments; pilot is the default.

    Environment selection is visual-only: choosing an environment changes
    what the camera/tiles layer renders, never the sim physics.
    """

    ENVIRONMENTS: ClassVar[dict[str, Environment]] = {
        "hyderabad-pilot": PILOT_ENVIRONMENT,
    }

    def __init__(self, default_id: str = "hyderabad-pilot") -> None:
        if default_id not in self.ENVIRONMENTS:
            raise ValueError(f"unknown environment {default_id!r}")
        self._selected_id = default_id

    def ids(self) -> list[str]:
        return list(self.ENVIRONMENTS)

    def select(self, env_id: str) -> Environment:
        if env_id not in self.ENVIRONMENTS:
            raise ValueError(f"unknown environment {env_id!r}")
        self._selected_id = env_id
        return self.ENVIRONMENTS[env_id]

    def selected(self) -> Environment:
        return self.ENVIRONMENTS[self._selected_id]
