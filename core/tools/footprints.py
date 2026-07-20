import math

import ee
import shapely.geometry

from core.gee import ensure_initialized

OPEN_BUILDINGS_COLLECTION = "GOOGLE/Research/open-buildings/v3/polygons"
CONFIDENCE_THRESHOLD = 0.7  # Open Buildings' own recommended cutoff for reliable footprints
MAX_AOI_AREA_KM2 = 4.0  # keeps queries well under Earth Engine's ~5000-element getInfo() cap


class AOITooLargeError(ValueError):
    pass


def _aoi_area_km2(aoi_geometry: dict) -> float:
    geom = shapely.geometry.shape(aoi_geometry)
    lat = geom.centroid.y
    km_per_deg_lat = 111.0
    km_per_deg_lon = 111.0 * abs(math.cos(math.radians(lat)))
    minx, miny, maxx, maxy = geom.bounds
    return (maxx - minx) * km_per_deg_lon * (maxy - miny) * km_per_deg_lat


def _filter_features(raw_features: list[dict], confidence_threshold: float = CONFIDENCE_THRESHOLD) -> list[dict]:
    features = []
    for i, f in enumerate(raw_features):
        props = f.get("properties", {})
        area = props.get("area_in_meters", 0)
        confidence = props.get("confidence", 0)
        if area <= 0 or confidence < confidence_threshold:
            continue
        features.append(
            {
                "type": "Feature",
                "id": str(i),
                "geometry": f["geometry"],
                "properties": {"area_in_meters": area, "confidence": confidence},
            }
        )
    return features


def get_footprints(aoi_geometry: dict) -> dict:
    area_km2 = _aoi_area_km2(aoi_geometry)
    if area_km2 > MAX_AOI_AREA_KM2:
        raise AOITooLargeError(
            f"Selected area is ~{area_km2:.1f} km², max supported is {MAX_AOI_AREA_KM2:.0f} km². "
            "Draw a smaller area."
        )

    ensure_initialized()
    region = ee.Geometry(aoi_geometry)
    fc = (
        ee.FeatureCollection(OPEN_BUILDINGS_COLLECTION)
        .filterBounds(region)
        .filter(ee.Filter.gte("confidence", CONFIDENCE_THRESHOLD))
    )
    raw = fc.getInfo()
    features = _filter_features(raw.get("features", []))
    return {"type": "FeatureCollection", "features": features}
