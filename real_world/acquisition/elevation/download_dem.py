"""Download independently licensed DEM elevation for the K1 Hyderabad pilot bounds.

Downloads SRTM-derived elevation tiles covering the pilot bounds from the AWS
Open Data elevation-tiles-prod bucket (public domain SRTM, no API key required).
Tiles are stored as PNG (Terrarium encoding) next to a sidecar grid metadata
file. Only tiles intersecting the provisional pilot bounds are downloaded -
never unbounded.

Source: NASA SRTM (public domain / US government work), served via
https://elevation-tiles-prod.s3.amazonaws.com (AWS Open Data).
Attribution: credit NASA/USGS per product documentation.
License: public domain. No share-alike obligation.

PNG encoding observed from the bucket: elevation_m = R * 256 + G - 32768
(the B byte is unused / zero). Value -32768 marks no-data.

On missing libraries or network failure the script reports the error and exits
non-zero without fabricating any elevation data.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
import urllib.error
import urllib.request
from pathlib import Path

try:
    from PIL import Image
except ImportError as exc:  # pragma: no cover - environment dependency
    raise SystemExit(f"download_dem.py requires the Pillow package: {exc}") from exc

# ------------------------------------------------------------------ constants

DEM_TILE_URL = "https://elevation-tiles-prod.s3.amazonaws.com/terrarium/{z}/{x}/{y}.png"
USER_AGENT = "k1-pilot-acquisition/1.0 (https://k1-robotics.wdb/)"

# Provisional pilot bounds from pilot_inventory.md (Task 2 inventory).
PILOT_LAT_MIN = 17.3805
PILOT_LAT_MAX = 17.3895
PILOT_LON_MIN = 78.4820
PILOT_LON_MAX = 78.4914

# Zoom level chosen near SRTM's native ~3 arc-second / ~90 m resolution.
# Zoom 11 gives ~73 m pixels at Hyderabad latitude (~17 deg).
DEM_ZOOM = 11

REQUEST_TIMEOUT_S = 60
NO_DATA_ELEVATION = -32768.0

# Output files (created next to this script).
HERE = Path(__file__).resolve().parent
TILES_DIR = HERE / "tiles"
SIDECAR_OUT = HERE / "dem_grid.json"


# ---------------------------------------------------------------- tiling


def _latlon_to_tile(lat_deg: float, lon_deg: float, z: int) -> tuple[int, int]:
    """Web-mercator tile coordinates for a lat/lon at zoom z."""
    n = 1 << z
    xt = (lon_deg + 180.0) / 360.0 * n
    lat_r = math.radians(lat_deg)
    yt = (1.0 - math.asinh(math.tan(lat_r)) / math.pi) / 2.0 * n
    return math.floor(xt), math.floor(yt)


def covering_tiles(
    lat_min: float, lat_max: float, lon_min: float, lon_max: float, z: int
) -> list[tuple[int, int]]:
    """Return the (x, y) tiles whose extent intersects the pilot bounds."""
    xs = [
        _latlon_to_tile(lat_min, lon_min, z)[0],
        _latlon_to_tile(lat_min, lon_max, z)[0],
        _latlon_to_tile(lat_max, lon_min, z)[0],
        _latlon_to_tile(lat_max, lon_max, z)[0],
    ]
    ys = [
        _latlon_to_tile(lat_min, lon_min, z)[1],
        _latlon_to_tile(lat_min, lon_max, z)[1],
        _latlon_to_tile(lat_max, lon_min, z)[1],
        _latlon_to_tile(lat_max, lon_max, z)[1],
    ]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    return [(x, y) for x in range(x_min, x_max + 1) for y in range(y_min, y_max + 1)]


# ---------------------------------------------------------------- fetching


def download_tile(z: int, x: int, y: int) -> bytes:
    url = DEM_TILE_URL.format(z=z, x=x, y=y)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_S) as resp:
            return resp.read()
    except urllib.error.URLError as exc:
        raise RuntimeError(f"DEM tile {z}/{x}/{y} download failed: {exc}") from exc
    except Exception as exc:  # timeout, socket, etc.
        raise RuntimeError(f"DEM tile {z}/{x}/{y} download failed: {exc}") from exc


# ---------------------------------------------------------------- decoding


def decode_tile_png(png_bytes: bytes) -> tuple[list[float], int, int]:
    """Decode a PNG tile to a flat list of elevations (metres).

    Encoding observed from the bucket: elevation_m = R * 256 + G - 32768.
    """
    import io

    with Image.open(io.BytesIO(png_bytes)) as src:
        img = src.convert("RGB")
        width, height = img.size
        raw = img.tobytes()
    elevations: list[float] = []
    for i in range(0, len(raw), 3):
        r = raw[i]
        g = raw[i + 1]
        elevations.append(r * 256 + g - 32768)
    return elevations, width, height


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# ------------------------------------------------------------------ main


def main() -> int:
    tiles = covering_tiles(
        PILOT_LAT_MIN, PILOT_LAT_MAX, PILOT_LON_MIN, PILOT_LON_MAX, DEM_ZOOM
    )
    if not tiles:
        raise RuntimeError("no DEM tiles cover the pilot bounds")

    print(
        f"Downloading SRTM-derived DEM tiles (zoom {DEM_ZOOM}) for pilot bounds: "
        f"{len(tiles)} tile(s)"
    )

    TILES_DIR.mkdir(parents=True, exist_ok=True)

    tile_records: list[dict] = []
    all_elevations: list[float] = []

    for x, y in tiles:
        png_bytes = download_tile(DEM_ZOOM, x, y)
        tile_path = TILES_DIR / f"{DEM_ZOOM}_{x}_{y}.png"
        tile_path.write_bytes(png_bytes)
        tile_hash = sha256_bytes(png_bytes)

        elevations, width, height = decode_tile_png(png_bytes)
        valid = [e for e in elevations if e != NO_DATA_ELEVATION]
        all_elevations.extend(valid)

        tile_records.append(
            {
                "zoom": DEM_ZOOM,
                "x": x,
                "y": y,
                "file": str(tile_path),
                "sha256": tile_hash,
                "bytes": len(png_bytes),
                "width": width,
                "height": height,
                "elevation_min_m": (min(valid) if valid else None),
                "elevation_max_m": (max(valid) if valid else None),
                "valid_pixels": len(valid),
                "total_pixels": len(elevations),
            }
        )
        print(
            f"  tile {DEM_ZOOM}/{x}/{y}: {tile_path.name}  "
            f"{len(png_bytes)} bytes  sha256={tile_hash}  "
            f"valid={len(valid)}/{len(elevations)}"
        )

    sidecar = {
        "format": "SRTM-derived Terrarium PNG tiles (AWS Open Data elevation-tiles-prod)",
        "encoding": "elevation_m = R * 256 + G - 32768 (B byte unused); "
        f"{NO_DATA_ELEVATION} = no-data",
        "source": "NASA SRTM (public domain)",
        "service": "https://elevation-tiles-prod.s3.amazonaws.com",
        "license": "public domain (US government work)",
        "attribution": "credit NASA/USGS per product documentation",
        "share_alike": "none (public domain)",
        "zoom": DEM_ZOOM,
        "pilot_bounds": {
            "lat_min_deg": PILOT_LAT_MIN,
            "lat_max_deg": PILOT_LAT_MAX,
            "lon_min_deg": PILOT_LON_MIN,
            "lon_max_deg": PILOT_LON_MAX,
        },
        "resolution": None,
        "uncertainty_m": None,
        "evidence_tier": "provisional",
        "elevation_min_m": (min(all_elevations) if all_elevations else None),
        "elevation_max_m": (max(all_elevations) if all_elevations else None),
        "tiles": tile_records,
    }
    SIDECAR_OUT.write_text(
        json.dumps(sidecar, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    sidecar_hash = sha256_bytes(SIDECAR_OUT.read_bytes())
    print(
        f"DEM sidecar -> {SIDECAR_OUT}  "
        f"sha256={sidecar_hash}  "
        f"elevation {sidecar['elevation_min_m']:.1f}–{sidecar['elevation_max_m']:.1f} m"
    )
    print("DEM download complete (pilot bounds only, public domain SRTM).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (RuntimeError, SystemExit) as exc:
        if isinstance(exc, SystemExit):
            raise
        print(f"ERROR: {exc}", file=sys.stderr)
        print(
            "No DEM data was fabricated. Check network access to the SRTM tile "
            "service and re-run.",
            file=sys.stderr,
        )
        sys.exit(1)
