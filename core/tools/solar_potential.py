USABLE_ROOF_FRACTION = 0.7  # default fraction of roof area assumed clear of obstructions/shading
PANEL_KWP_PER_M2 = 0.15  # ~150 Wp/m2 for standard c-Si panels
SYSTEM_COST_PER_KWP_INR = 55000  # rough installed cost, residential India, 2025
ELECTRICITY_TARIFF_INR_PER_KWH = 7.0


def estimate_solar_potential(
    footprint: dict, irradiance: dict, coverage_fraction: float = USABLE_ROOF_FRACTION
) -> dict:
    area = footprint["properties"]["area_in_meters"]
    usable_area = area * coverage_fraction
    system_kwp = usable_area * PANEL_KWP_PER_M2
    annual_kwh = system_kwp * irradiance["annual_kwh_per_kwp"]

    install_cost = system_kwp * SYSTEM_COST_PER_KWP_INR
    annual_savings = annual_kwh * ELECTRICITY_TARIFF_INR_PER_KWH
    payback_years = install_cost / annual_savings if annual_savings > 0 else None

    return {
        "building_id": footprint["id"],
        "area_in_meters": area,
        "system_kwp": round(system_kwp, 2),
        "annual_kwh": round(annual_kwh, 1),
        "payback_years": round(payback_years, 1) if payback_years is not None else None,
        "irradiance_source": irradiance["source"],
    }
