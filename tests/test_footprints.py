from core.tools.footprints import _aoi_area_km2, _filter_features


def _feature(area, confidence):
    return {
        "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [1, 0], [1, 1], [0, 0]]]},
        "properties": {"area_in_meters": area, "confidence": confidence},
    }


def test_drops_zero_area():
    raw = [_feature(0, 0.9), _feature(25.0, 0.9)]
    result = _filter_features(raw)
    assert len(result) == 1
    assert result[0]["properties"]["area_in_meters"] == 25.0


def test_drops_low_confidence():
    raw = [_feature(25.0, 0.5), _feature(25.0, 0.95)]
    result = _filter_features(raw, confidence_threshold=0.7)
    assert len(result) == 1
    assert result[0]["properties"]["confidence"] == 0.95


def test_assigns_stable_ids():
    raw = [_feature(10.0, 0.9), _feature(20.0, 0.9)]
    result = _filter_features(raw)
    assert [f["id"] for f in result] == ["0", "1"]


def test_aoi_area_small_rectangle():
    # ~0.003deg square near the equator-ish latitude used in the plan (Jamshedpur, ~23N)
    # is roughly 300m x 300m => ~0.09 km2
    geometry = {
        "type": "Polygon",
        "coordinates": [[[86.200, 22.800], [86.203, 22.800], [86.203, 22.803], [86.200, 22.803], [86.200, 22.800]]],
    }
    area = _aoi_area_km2(geometry)
    assert 0.05 < area < 0.2


def test_aoi_area_large_rectangle_exceeds_limit():
    geometry = {
        "type": "Polygon",
        "coordinates": [[[86.15, 22.75], [86.25, 22.75], [86.25, 22.85], [86.15, 22.85], [86.15, 22.75]]],
    }
    area = _aoi_area_km2(geometry)
    assert area > 4.0
