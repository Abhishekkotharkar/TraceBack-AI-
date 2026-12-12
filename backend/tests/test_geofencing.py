import pytest

from app.geofencing import classify_geofence


@pytest.mark.parametrize(
    ("distance", "accuracy", "radius", "expected"),
    [
        (20, 5, 30, "inside"),
        (40, 5, 30, "outside"),
        (30, 5, 30, None),
        (22, 10, 30, None),
        (40, 100, 30, None),
        (5, 0, 30, "inside"),
        (31, 0, 30, "outside"),
        (-1, 1, 30, None),
        (1, -1, 30, None),
    ],
)
def test_geofence_uses_uncertainty_circle(distance, accuracy, radius, expected):
    assert classify_geofence(distance, accuracy, radius) == expected
