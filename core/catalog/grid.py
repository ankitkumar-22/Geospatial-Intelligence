GRID_CELL_DEG = 0.003  # ~300m at Jamshedpur's latitude; irradiance barely varies within a cell


def snap_to_grid(lat: float, lon: float, cell_deg: float = GRID_CELL_DEG) -> str:
    lat_cell = round(lat / cell_deg) * cell_deg
    lon_cell = round(lon / cell_deg) * cell_deg
    return f"{lat_cell:.4f},{lon_cell:.4f}"
