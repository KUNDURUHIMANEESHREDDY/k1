"""Download OSM roads + building footprints for the K1 Hyderabad pilot bounds.

Calls the OpenStreetMap Overpass API directly (stdlib only - no osmnx/geopandas)
and writes GeoJSON extracts for roads (highway=*) and building footprints
(building=*) clipped to the provisional pilot bounds from
real_world/acquisition/licensing/pilot_inventory.md.

Only pilot bounds (~500 m x 500 m around Hyderabad placeholder
lat 17.3850 / lon 78.4867 / height 515.0 m) are downloaded - never unbounded.

License: Open Data Commons Open Database License (ODbL) 1.0.
Attribution: © OpenStreetMap contributors. Share-alike applies to adaptations.
This source is physics-safe for roads/footprints provided ODbL obligations are
recorded (see acquisition_manifest.md).

On missing libraries or network failure the script reports the error and exits
non-zero without fabricating any data.
"""

from __future__ import annotations

import hashlib
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# ------------------------------------------------------------------ constants

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
USER_AGENT = "k1-pilot-acquisition/1.0 (https://k1-robotics.wdb/)"

# Provisional pilot bounds from pilot_inventory.md (Task 2 inventory).
# ~500 m x 500 m around the Hyderabad placeholder origin.
PILOT_LAT_MIN = 17.3805
PILOT_LAT_MAX = 17.3895
PILOT_LON_MIN = 78.4820
PILOT_LON_MAX = 78.4914

# Output files (created next to this script).
HERE = Path(__file__).resolve().parent
ROADS_OUT = HERE / "roads.geojson"
BUILDINGS_OUT = HERE / "buildings.geojson"

REQUEST_TIMEOUT_S = 90

# Overpass QL templates. `out geom` returns each matching way with a `geometry`
# array of {lat, lon} vertices, so no separate node recursion is needed.
ROADS_QUERY = (
    "[out:json][timeout:{timeout}];"
    'way["highway"]({south},{west},{north},{east});'
    "out geom;"
)
BUILDINGS_QUERY = (
    "[out:json][timeout:{timeout}];"
    'way["building"]({south},{west},{north},{east});'
    "out geom;"
)


# ---------------------------------------------------------------- fetching


def overpass_query(query: str) -> dict:
    """POST an Overpass QL query and return the parsed JSON response."""
    data = urllib.parse.urlencode({"data": query}).encode("utf-8")
    req = urllib.request.Request(
        OVERPASS_URL,
        data=data,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": USER_AGENT,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT_S) as resp:
            body = resp.read()
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Overpass API request failed: {exc}") from exc
    except Exception as exc:  # timeout, socket, etc.
        raise RuntimeError(f"Overpass API request failed: {exc}") from exc
    try:
        return json.loads(body.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Overpass API returned invalid JSON: {exc}") from exc


# ---------------------------------------------------------------- conversion


def _way_to_feature(element: dict, layer: str) -> dict | None:
    """Convert one Overpass way element to a GeoJSON feature."""
    geometry = element.get("geometry")
    if not isinstance(geometry, list) or len(geometry) < 2:
        return None
    coords = []
    for vertex in geometry:
        lat = vertex.get("lat")
        lon = vertex.get("lon")
        if not isinstance(lat, (int, float)) or not isinstance(lon, (int, float)):
            return None
        coords.append([float(lon), float(lat)])  # GeoJSON: [lon, lat]

    tags = element.get("tags", {}) or {}
    props = {
        "osm_id": element.get("id"),
        "layer": layer,
        "source": "OpenStreetMap",
        "license": "ODbL 1.0",
        "attribution": "© OpenStreetMap contributors",
    }
    for key in ("highway", "building", "name", "building:levels", "height"):
        if key in tags:
            props[key] = tags[key]

    if layer == "roads":
        geom = {"type": "LineString", "coordinates": coords}
    else:
        # Close the ring for a valid GeoJSON polygon.
        ring = list(coords)
        if ring[0] != ring[-1]:
            ring.append(ring[0])
        geom = {"type": "Polygon", "coordinates": [ring]}

    return {
        "type": "Feature",
        "geometry": geom,
        "properties": props,
    }


def fetch_layer(query: str, layer: str) -> list[dict]:
    """Fetch one OSM layer and return GeoJSON features."""
    payload = overpass_query(query)
    elements = payload.get("elements", [])
    features: list[dict] = []
    for element in elements:
        if not isinstance(element, dict) or element.get("type") != "way":
            continue
        feature = _way_to_feature(element, layer)
        if feature is not None:
            features.append(feature)
    return features


def write_geojson(path: Path, features: list[dict], layer: str) -> None:
    collection = {
        "type": "FeatureCollection",
        "features": features,
    }
    path.write_text(
        json.dumps(collection, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


# ------------------------------------------------------------------ main


def main() -> int:
    bounds_label = (
        f"lat {PILOT_LAT_MIN}–{PILOT_LAT_MAX}, lon {PILOT_LON_MIN}–{PILOT_LON_MAX}"
    )
    print(f"Downloading OSM pilot extract: {bounds_label}")

    roads_query = ROADS_QUERY.format(
        timeout=REQUEST_TIMEOUT_S,
        south=PILOT_LAT_MIN,
        west=PILOT_LON_MIN,
        north=PILOT_LAT_MAX,
        east=PILOT_LON_MAX,
    )
    roads = fetch_layer(roads_query, "roads")
    write_geojson(ROADS_OUT, roads, "roads")
    roads_hash = sha256_file(ROADS_OUT)
    print(f"  roads: {len(roads)} features -> {ROADS_OUT}  sha256={roads_hash}")

    buildings_query = BUILDINGS_QUERY.format(
        timeout=REQUEST_TIMEOUT_S,
        south=PILOT_LAT_MIN,
        west=PILOT_LON_MIN,
        north=PILOT_LAT_MAX,
        east=PILOT_LON_MAX,
    )
    buildings = fetch_layer(buildings_query, "buildings")
    write_geojson(BUILDINGS_OUT, buildings, "buildings")
    buildings_hash = sha256_file(BUILDINGS_OUT)
    print(
        f"  buildings: {len(buildings)} features -> {BUILDINGS_OUT}  "
        f"sha256={buildings_hash}"
    )

    print("OSM pilot download complete (pilot bounds only, ODbL 1.0).")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print(
            "No OSM data was fabricated. Check network access to the Overpass API "
            "and re-run.",
            file=sys.stderr,
        )
        sys.exit(1)
