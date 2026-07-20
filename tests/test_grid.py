from core.catalog.grid import snap_to_grid


def test_nearby_points_snap_to_same_cell():
    a = snap_to_grid(22.8046, 86.2029)
    b = snap_to_grid(22.8047, 86.2031)
    assert a == b


def test_distant_points_snap_to_different_cells():
    a = snap_to_grid(22.8046, 86.2029)
    b = snap_to_grid(22.9046, 86.3029)
    assert a != b
