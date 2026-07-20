import requests

from core.tools import irradiance


class _FakeResponse:
    def __init__(self, json_data, status_ok=True):
        self._json = json_data
        self._status_ok = status_ok

    def raise_for_status(self):
        if not self._status_ok:
            raise requests.RequestException("boom")

    def json(self):
        return self._json


def test_from_pvgis_parses_annual_yield(monkeypatch):
    def fake_get(url, params, timeout):
        return _FakeResponse({"outputs": {"totals": {"fixed": {"E_y": 1344.97}}}})

    monkeypatch.setattr(irradiance.requests, "get", fake_get)
    result = irradiance.get_irradiance(22.8, 86.2)
    assert result == {"annual_kwh_per_kwp": 1344.97, "source": "PVGIS"}


def test_falls_back_to_nasa_power_on_pvgis_failure(monkeypatch):
    def fake_get(url, params, timeout):
        if url == irradiance.PVGIS_URL:
            return _FakeResponse({}, status_ok=False)
        return _FakeResponse(
            {"properties": {"parameter": {"ALLSKY_SFC_SW_DWN": {"ANN": 4.8245}}}}
        )

    monkeypatch.setattr(irradiance.requests, "get", fake_get)
    result = irradiance.get_irradiance(22.8, 86.2)
    assert result["source"] == "NASA POWER"
    assert result["annual_kwh_per_kwp"] == 4.8245 * 365 * 0.8
