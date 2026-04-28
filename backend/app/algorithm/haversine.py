import math


def haversine_distance(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Return distance in kilometers between two lat/lng points."""
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(dlng / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def travel_time_minutes(lat1: float, lng1: float, lat2: float, lng2: float,
                        speed_kmh: float = 30.0) -> float:
    """Return travel time in minutes between two points at given speed."""
    distance_km = haversine_distance(lat1, lng1, lat2, lng2)
    return (distance_km / speed_kmh) * 60.0
