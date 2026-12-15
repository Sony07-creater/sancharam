import logging
from typing import Any, Dict, List
import httpx
from config import get_settings
from services.maps_service import geocode_location
from utils.fallbacks import get_curated_destination

logger = logging.getLogger(__name__)

GEOAPIFY_CATEGORY_MAP = {
    "nature": "natural,tourism.sights",
    "sightseeing": "tourism.attraction,tourism.sights",
    "adventure": "sport,natural",
    "culture": "heritage,tourism.sights,entertainment.museum",
    "food": "catering.restaurant,catering.cafe",
    "beaches": "beach,natural",
    "shopping": "commercial.shopping_mall,commercial.marketplace",
}


def _classify_geoapify_category(categories: List[str]) -> str:
    joined = " ".join(categories).lower()
    if "beach" in joined:
        return "beaches"
    if "catering" in joined or "restaurant" in joined or "cafe" in joined:
        return "food"
    if "heritage" in joined or "museum" in joined or "religion" in joined:
        return "culture"
    if "sport" in joined or "hiking" in joined:
        return "adventure"
    if "natural" in joined or "park" in joined:
        return "nature"
    return "sightseeing"


async def fetch_destination_and_attractions(destination: str, interests: List[str]) -> Dict[str, Any]:
    """Retrieve destination metadata & attractions using Geoapify (if configured) + curated dataset."""
    curated = get_curated_destination(destination)
    if curated:
        dest_info = {
            "name": curated["name"],
            "region": curated["region"],
            "country": curated["country"],
            "latitude": curated["latitude"],
            "longitude": curated["longitude"],
            "summary": curated["summary"],
            "best_season": curated.get("best_season", "Year-round"),
            "source": "curated_fallback",
        }
        attractions = [dict(a, source="curated_fallback") for a in curated["attractions"]]
    else:
        geo = await geocode_location(destination)
        dest_info = {
            "name": destination.title(),
            "region": "India",
            "country": "India",
            "latitude": geo["latitude"],
            "longitude": geo["longitude"],
            "summary": f"Explore the landmarks, local culture, and scenic routes around {destination.title()}.",
            "best_season": "October to March",
            "source": geo["source"],
        }
        attractions = []

    settings = get_settings()
    geoapify_key = settings.geoapify_api_key.strip()
    live_attractions: List[Dict[str, Any]] = []

    if geoapify_key:
        try:
            cat_tokens = set()
            for interest in interests or ["sightseeing", "nature"]:
                mapped = GEOAPIFY_CATEGORY_MAP.get(interest.lower(), "tourism.attraction")
                for part in mapped.split(","):
                    cat_tokens.add(part)
            categories_param = ",".join(sorted(cat_tokens)) or "tourism.attraction,natural"

            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    "https://api.geoapify.com/v2/places",
                    params={
                        "categories": categories_param,
                        "filter": f"circle:{dest_info['longitude']},{dest_info['latitude']},22000",
                        "limit": 12,
                        "apiKey": geoapify_key,
                    },
                )
                resp.raise_for_status()
                features = resp.json().get("features", [])

            existing_names = {a["name"].lower() for a in attractions}
            for feat in features:
                props = feat.get("properties", {})
                name = props.get("name")
                if not name or name.lower() in existing_names:
                    continue
                existing_names.add(name.lower())
                cats = props.get("categories", [])
                live_attractions.append(
                    {
                        "name": name,
                        "category": _classify_geoapify_category(cats),
                        "description": props.get("formatted") or f"Discovered point of interest in {dest_info['name']}.",
                        "latitude": float(props.get("lat", dest_info["latitude"])),
                        "longitude": float(props.get("lon", dest_info["longitude"])),
                        "estimated_duration_hours": 1.5,
                        "estimated_entry_cost_inr": 50.0,
                        "opening_hours": "Check locally (typically 09:00 - 17:30)",
                        "is_essential": False,
                        "source": "live_api_geoapify",
                    }
                )
        except Exception as exc:
            logger.warning("Geoapify Places API failed for %s (%s); using curated dataset.", destination, exc)

    combined = attractions + live_attractions
    if not combined:
        # Query free OpenStreetMap Overpass API for real tourist attractions near the destination
        lat, lon = dest_info["latitude"], dest_info["longitude"]
        try:
            overpass_query = f"""
            [out:json][timeout:8];
            (
              nwr["tourism"~"attraction|museum|viewpoint|gallery"](around:15000,{lat},{lon});
              nwr["historic"~"monument|fort|palace|temple|ruins"](around:15000,{lat},{lon});
              nwr["natural"~"beach|waterfall|peak"](around:18000,{lat},{lon});
            );
            out center 15;
            """
            async with httpx.AsyncClient(timeout=9.0) as client:
                ov_resp = await client.post("https://overpass-api.de/api/interpreter", data={"data": overpass_query})
                ov_resp.raise_for_status()
                elements = ov_resp.json().get("elements", [])
            seen = set()
            for el in elements:
                tags = el.get("tags", {})
                name = tags.get("name:en") or tags.get("name")
                el_lat = el.get("lat") or (el.get("center") or {}).get("lat")
                el_lon = el.get("lon") or (el.get("center") or {}).get("lon")
                if not name or el_lat is None or el_lon is None or name.lower() in seen:
                    continue
                seen.add(name.lower())
                t_val = tags.get("tourism") or tags.get("historic") or tags.get("natural") or "sightseeing"
                cat = "culture" if t_val in ("museum", "monument", "fort", "palace", "temple", "ruins") else (
                    "beaches" if t_val == "beach" else ("nature" if t_val in ("waterfall", "peak", "viewpoint") else "sightseeing")
                )
                combined.append(
                    {
                        "name": name,
                        "category": cat,
                        "description": tags.get("description") or f"Local {t_val.replace('_', ' ')} in {dest_info['name']} (OpenStreetMap).",
                        "latitude": float(el_lat),
                        "longitude": float(el_lon),
                        "estimated_duration_hours": 1.5,
                        "estimated_entry_cost_inr": 30.0 if cat == "culture" else 0.0,
                        "opening_hours": tags.get("opening_hours") or "08:00 - 18:00",
                        "is_essential": len(combined) < 3,
                        "source": "live_api_osm_overpass",
                    }
                )
                if len(combined) >= 8:
                    break
        except Exception as exc:
            logger.warning("Overpass API failed for %s (%s); using landmark anchors.", destination, exc)

    if not combined:
        # Generic landmark anchors around geocoded point if completely offline and uncurated
        lat, lon = dest_info["latitude"], dest_info["longitude"]
        combined = [
            {
                "name": f"{dest_info['name']} Heritage Center & Old Quarter",
                "category": "culture",
                "description": f"Historic neighborhood walk and cultural landmarks in {dest_info['name']}.",
                "latitude": round(lat + 0.012, 4),
                "longitude": round(lon + 0.008, 4),
                "estimated_duration_hours": 2.0,
                "estimated_entry_cost_inr": 50.0,
                "opening_hours": "09:00 - 17:30",
                "is_essential": True,
                "source": "curated_fallback",
            },
            {
                "name": f"{dest_info['name']} Scenic Viewpoint & Nature Park",
                "category": "nature",
                "description": f"Popular natural overlook and landscaped park near {dest_info['name']}.",
                "latitude": round(lat - 0.018, 4),
                "longitude": round(lon + 0.019, 4),
                "estimated_duration_hours": 2.0,
                "estimated_entry_cost_inr": 40.0,
                "opening_hours": "07:00 - 18:00",
                "is_essential": True,
                "source": "curated_fallback",
            },
            {
                "name": f"{dest_info['name']} Local Culinary Bazaar",
                "category": "food",
                "description": f"Traditional street snacks, regional meals, and spice shops in {dest_info['name']}.",
                "latitude": round(lat + 0.004, 4),
                "longitude": round(lon - 0.011, 4),
                "estimated_duration_hours": 1.5,
                "estimated_entry_cost_inr": 0.0,
                "opening_hours": "10:00 - 21:30",
                "is_essential": False,
                "source": "curated_fallback",
            },
        ]

    # Prioritize attractions matching user's interests & essential status
    pref_set = {i.lower() for i in interests}
    combined.sort(
        key=lambda a: (
            1 if a.get("is_essential") else 0,
            1 if a.get("category", "").lower() in pref_set else 0,
            1 if a.get("source") == "live_api_geoapify" else 0,
        ),
        reverse=True,
    )

    data_source = "hybrid_live_and_curated" if live_attractions else dest_info["source"]
    dest_info["data_source"] = data_source
    return {
        "destination_info": dest_info,
        "attractions": combined,
        "data_source": data_source,
    }
