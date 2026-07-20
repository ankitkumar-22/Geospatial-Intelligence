import uuid

from core.catalog import cache


def test_aoi_cache_roundtrip():
    aoi_id = f"test-{uuid.uuid4()}"
    geometry = {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]}
    footprints = {"type": "FeatureCollection", "features": []}
    provenance = {"source": "test", "date": None}

    assert cache.get_aoi(aoi_id) is None
    cache.put_aoi(aoi_id, geometry, footprints, provenance)

    entry = cache.get_aoi(aoi_id)
    assert entry["geometry"] == geometry
    assert entry["footprints"] == footprints
    assert entry["provenance"] == provenance


def test_irradiance_cache_roundtrip():
    grid_key = f"test-{uuid.uuid4()}"
    data = {"annual_kwh_per_kwp": 1300.0, "source": "PVGIS"}

    assert cache.get_irradiance_cell(grid_key) is None
    cache.put_irradiance_cell(grid_key, data)
    assert cache.get_irradiance_cell(grid_key) == data
