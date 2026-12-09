import math

EARTH_RADIUS_KM = 6371.0


def validate_coordinates(latitude: float, longitude: float) -> None:
    """Validate geographic coordinate bounds."""
    if math.isnan(latitude) or math.isinf(latitude) or not (-90.0 <= latitude <= 90.0):
        raise ValueError("Latitude must be between -90 and 90 degrees.")
    if math.isnan(longitude) or math.isinf(longitude) or not (-180.0 <= longitude <= 180.0):
        raise ValueError("Longitude must be between -180 and 180 degrees.")


def calculate_haversine_km(
    lat1: float,
    lng1: float,
    lat2: float,
    lng2: float,
) -> float:
    """Compute great-circle distance in kilometers without premature rounding."""
    validate_coordinates(lat1, lng1)
    validate_coordinates(lat2, lng2)

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lng2 - lng1)

    a = (
        math.sin(delta_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * (math.sin(delta_lambda / 2.0) ** 2)
    )
    # Clamp floating-point drift strictly into [0, 1] before sqrt/atan2
    a = min(1.0, max(0.0, a))
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return EARTH_RADIUS_KM * c


def build_directions_url(
    from_lat: float,
    from_lng: float,
    to_lat: float,
    to_lng: float,
) -> str:
    """Build an external OpenStreetMap directions URL."""
    return (
        f"https://www.openstreetmap.org/directions"
        f"?from={from_lat:.5f},{from_lng:.5f}&to={to_lat:.5f},{to_lng:.5f}"
    )
