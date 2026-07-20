from typing import Any

import shapely.geometry

from core.catalog.cache import get_irradiance_cell, put_irradiance_cell
from core.catalog.grid import snap_to_grid
from core.tools.irradiance import get_irradiance
from core.tools.solar_potential import USABLE_ROOF_FRACTION, estimate_solar_potential
from modules.registry import AOI, ModuleResult, register


class SolarModule:
    id = "solar"
    name = "Rooftop Solar Potential"
    required_tools = ["get_footprints", "get_irradiance", "estimate_solar_potential"]

    def run(self, aoi: AOI, params: dict[str, Any]) -> ModuleResult:
        footprints = params.get("footprints")
        if not footprints or not footprints.get("features"):
            raise ValueError("solar module requires footprints — call POST /api/aoi first")

        features = footprints["features"]
        building_ids = params.get("building_ids")
        if building_ids:
            wanted = set(building_ids)
            features = [f for f in features if f["id"] in wanted]

        coverage_fraction = params.get("coverage_fraction", USABLE_ROOF_FRACTION)
        if not 0 < coverage_fraction <= 1:
            raise ValueError("coverage_fraction must be between 0 and 1")

        per_building = []
        irradiance_sources: set[str] = set()
        result_geojson_features = []

        for feature in features:
            centroid = shapely.geometry.shape(feature["geometry"]).centroid
            grid_key = snap_to_grid(centroid.y, centroid.x)

            irradiance = get_irradiance_cell(grid_key)
            if irradiance is None:
                irradiance = get_irradiance(centroid.y, centroid.x)
                put_irradiance_cell(grid_key, irradiance)

            result = estimate_solar_potential(feature, irradiance, coverage_fraction)
            per_building.append(result)
            irradiance_sources.add(result["irradiance_source"])
            result_geojson_features.append(
                {
                    "type": "Feature",
                    "id": feature["id"],
                    "geometry": feature["geometry"],
                    "properties": {**feature["properties"], **result},
                }
            )

        total_kwh = sum(r["annual_kwh"] for r in per_building)
        total_kwp = sum(r["system_kwp"] for r in per_building)

        return ModuleResult(
            geojson={"type": "FeatureCollection", "features": result_geojson_features},
            stats={
                "building_count": len(per_building),
                "total_annual_kwh": round(total_kwh, 1),
                "total_system_kwp": round(total_kwp, 2),
                "coverage_fraction": coverage_fraction,
            },
            layers=[],
            provenance={
                "footprints_source": "Google Open Buildings v3",
                "irradiance_sources": sorted(irradiance_sources),
            },
        )


register(SolarModule())
