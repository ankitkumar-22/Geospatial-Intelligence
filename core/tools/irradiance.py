import requests

PVGIS_URL = "https://re.jrc.ec.europa.eu/api/v5_2/PVcalc"
NASA_POWER_URL = "https://power.larc.nasa.gov/api/temporal/climatology/point"
NASA_POWER_PERFORMANCE_RATIO = 0.8  # rough PV system efficiency applied to raw insolation


def _from_pvgis(lat: float, lon: float) -> dict:
    resp = requests.get(
        PVGIS_URL,
        params={"lat": lat, "lon": lon, "peakpower": 1, "loss": 14, "outputformat": "json"},
        timeout=15,
    )
    resp.raise_for_status()
    totals = resp.json()["outputs"]["totals"]["fixed"]
    return {"annual_kwh_per_kwp": totals["E_y"], "source": "PVGIS"}


def _from_nasa_power(lat: float, lon: float) -> dict:
    resp = requests.get(
        NASA_POWER_URL,
        params={
            "parameters": "ALLSKY_SFC_SW_DWN",
            "community": "RE",
            "longitude": lon,
            "latitude": lat,
            "format": "JSON",
        },
        timeout=15,
    )
    resp.raise_for_status()
    daily_avg = resp.json()["properties"]["parameter"]["ALLSKY_SFC_SW_DWN"]["ANN"]
    annual_kwh_per_kwp = daily_avg * 365 * NASA_POWER_PERFORMANCE_RATIO
    return {"annual_kwh_per_kwp": annual_kwh_per_kwp, "source": "NASA POWER"}


def get_irradiance(lat: float, lon: float) -> dict:
    try:
        return _from_pvgis(lat, lon)
    except (requests.RequestException, KeyError, ValueError):
        return _from_nasa_power(lat, lon)
