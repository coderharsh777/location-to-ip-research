"""Validated Haversine distance calculations."""

from __future__ import annotations

import math


EARTH_RADIUS_KM = 6371.0088
DEFAULT_MAX_SEARCH_RADIUS_KM = 500.0


def validate_max_radius(max_radius_km: float) -> float:
    if isinstance(max_radius_km, bool):
        raise ValueError("maximum radius must not be a boolean")
    try:
        maximum_value = float(max_radius_km)
    except (TypeError, ValueError) as error:
        raise ValueError("maximum radius must be numeric") from error
    if not math.isfinite(maximum_value) or maximum_value <= 0:
        raise ValueError("maximum radius must be finite and positive")
    return maximum_value


def validate_coordinates(latitude: float, longitude: float) -> tuple[float, float]:
    if isinstance(latitude, bool) or isinstance(longitude, bool):
        raise ValueError("latitude and longitude must not be booleans")
    try:
        latitude_value = float(latitude)
        longitude_value = float(longitude)
    except (TypeError, ValueError) as error:
        raise ValueError("latitude and longitude must be numeric") from error

    if not math.isfinite(latitude_value) or not -90.0 <= latitude_value <= 90.0:
        raise ValueError("latitude must be finite and between -90 and 90")
    if not math.isfinite(longitude_value) or not -180.0 <= longitude_value <= 180.0:
        raise ValueError("longitude must be finite and between -180 and 180")
    return latitude_value, longitude_value


def validate_radius(
    radius_km: float,
    max_radius_km: float = DEFAULT_MAX_SEARCH_RADIUS_KM,
) -> float:
    if isinstance(radius_km, bool):
        raise ValueError("radius must not be a boolean")
    try:
        radius_value = float(radius_km)
    except (TypeError, ValueError) as error:
        raise ValueError("radius must be numeric") from error

    maximum_value = validate_max_radius(max_radius_km)
    if not math.isfinite(radius_value) or radius_value <= 0:
        raise ValueError("radius must be finite and positive")
    if radius_value > maximum_value:
        raise ValueError(f"radius must not exceed the configured maximum of {maximum_value:g} km")
    return radius_value


def haversine_distance_km(
    latitude_1: float,
    longitude_1: float,
    latitude_2: float,
    longitude_2: float,
) -> float:
    latitude_1, longitude_1 = validate_coordinates(latitude_1, longitude_1)
    latitude_2, longitude_2 = validate_coordinates(latitude_2, longitude_2)

    lat_1 = math.radians(latitude_1)
    lat_2 = math.radians(latitude_2)
    delta_lat = lat_2 - lat_1
    delta_lon = math.radians(longitude_2 - longitude_1)
    haversine = (
        math.sin(delta_lat / 2.0) ** 2
        + math.cos(lat_1) * math.cos(lat_2) * math.sin(delta_lon / 2.0) ** 2
    )
    central_angle = 2.0 * math.atan2(
        math.sqrt(haversine),
        math.sqrt(max(0.0, 1.0 - haversine)),
    )
    return EARTH_RADIUS_KM * central_angle
