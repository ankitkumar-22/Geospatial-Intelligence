import json
from pathlib import Path

import duckdb

_DB_PATH = Path(__file__).resolve().parent.parent.parent / "cache.duckdb"

_con = duckdb.connect(str(_DB_PATH))
_con.execute(
    """
    CREATE TABLE IF NOT EXISTS aoi_cache (
        aoi_id TEXT PRIMARY KEY,
        geometry_json TEXT,
        footprints_json TEXT,
        provenance_json TEXT,
        created_at TIMESTAMP DEFAULT current_timestamp
    )
    """
)
_con.execute(
    """
    CREATE TABLE IF NOT EXISTS irradiance_cache (
        grid_key TEXT PRIMARY KEY,
        data_json TEXT,
        created_at TIMESTAMP DEFAULT current_timestamp
    )
    """
)


def get_aoi(aoi_id: str) -> dict | None:
    row = _con.execute(
        "SELECT geometry_json, footprints_json, provenance_json FROM aoi_cache WHERE aoi_id = ?",
        [aoi_id],
    ).fetchone()
    if row is None:
        return None
    geometry, footprints, provenance = row
    return {
        "geometry": json.loads(geometry),
        "footprints": json.loads(footprints),
        "provenance": json.loads(provenance),
    }


def put_aoi(aoi_id: str, geometry: dict, footprints: dict, provenance: dict) -> None:
    _con.execute(
        "INSERT OR REPLACE INTO aoi_cache (aoi_id, geometry_json, footprints_json, provenance_json) "
        "VALUES (?, ?, ?, ?)",
        [aoi_id, json.dumps(geometry), json.dumps(footprints), json.dumps(provenance)],
    )


def get_irradiance_cell(grid_key: str) -> dict | None:
    row = _con.execute(
        "SELECT data_json FROM irradiance_cache WHERE grid_key = ?", [grid_key]
    ).fetchone()
    return json.loads(row[0]) if row else None


def put_irradiance_cell(grid_key: str, data: dict) -> None:
    _con.execute(
        "INSERT OR REPLACE INTO irradiance_cache (grid_key, data_json) VALUES (?, ?)",
        [grid_key, json.dumps(data)],
    )
