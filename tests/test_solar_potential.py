from core.tools.solar_potential import estimate_solar_potential


def test_estimate_solar_potential_math():
    footprint = {"id": "3", "properties": {"area_in_meters": 100.0}}
    irradiance = {"annual_kwh_per_kwp": 1300.0, "source": "PVGIS"}

    result = estimate_solar_potential(footprint, irradiance)

    # 100 m2 * 0.7 usable * 0.15 kWp/m2 = 10.5 kWp
    assert result["system_kwp"] == 10.5
    # 10.5 kWp * 1300 kWh/kWp = 13650 kWh/yr
    assert result["annual_kwh"] == 13650.0
    assert result["building_id"] == "3"
    assert result["irradiance_source"] == "PVGIS"
    assert result["payback_years"] > 0


def test_estimate_solar_potential_custom_coverage():
    footprint = {"id": "3", "properties": {"area_in_meters": 100.0}}
    irradiance = {"annual_kwh_per_kwp": 1300.0, "source": "PVGIS"}

    result = estimate_solar_potential(footprint, irradiance, coverage_fraction=0.4)

    # 100 m2 * 0.4 usable * 0.15 kWp/m2 = 6.0 kWp
    assert result["system_kwp"] == 6.0
    assert result["annual_kwh"] == 7800.0


def test_payback_is_none_when_no_generation():
    footprint = {"id": "0", "properties": {"area_in_meters": 0.0}}
    irradiance = {"annual_kwh_per_kwp": 1300.0, "source": "PVGIS"}

    result = estimate_solar_potential(footprint, irradiance)

    assert result["annual_kwh"] == 0.0
    assert result["payback_years"] is None
