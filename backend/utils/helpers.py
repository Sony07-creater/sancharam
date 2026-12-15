import math
from typing import List


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance between two coordinates in kilometers."""
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(r * c, 2)


def normalize_interests(raw_interests: List[str]) -> List[str]:
    """Normalize interest labels to canonical categories."""
    mapping = {
        "nature": "nature",
        "hills": "nature",
        "mountains": "nature",
        "wildlife": "nature",
        "tea": "nature",
        "waterfalls": "nature",
        "adventure": "adventure",
        "trekking": "adventure",
        "hiking": "adventure",
        "boating": "adventure",
        "sightseeing": "sightseeing",
        "viewpoints": "sightseeing",
        "landmarks": "sightseeing",
        "beaches": "beaches",
        "beach": "beaches",
        "coast": "beaches",
        "food": "food",
        "cuisine": "food",
        "street food": "food",
        "culture": "culture",
        "history": "culture",
        "historical": "culture",
        "historical places": "culture",
        "heritage": "culture",
        "temples": "culture",
        "shopping": "shopping",
        "markets": "shopping",
    }
    normalized = []
    for item in raw_interests:
        key = item.strip().lower()
        canonical = mapping.get(key, key)
        if canonical and canonical not in normalized:
            normalized.append(canonical)
    return normalized or ["sightseeing", "nature"]


def clamp(val: float, low: float, high: float) -> float:
    return max(low, min(high, val))
