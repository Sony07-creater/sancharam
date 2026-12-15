import logging
import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlencode
import httpx
from config import get_settings
from utils.fallbacks import CURATED_DESTINATIONS, ORIGIN_HUBS
from utils.helpers import haversine_km

logger = logging.getLogger(__name__)


def _strip_html(raw: str) -> str:
    return re.sub(r"<[^>]+>", " ", raw or "").replace("  ", " ").strip()


def _decode_google_polyline(encoded: str) -> List[List[float]]:
    """Decode a Google Maps encoded polyline string into [[lat, lon], ...]."""
    points: List[List[float]] = []
    index = 0
    lat = 0
    lng = 0
    length = len(encoded)
    while index < length:
        for is_lng in (False, True):
            shift = 0
            result = 0
            while index < length:
                b = ord(encoded[index]) - 63
                index += 1
                result |= (b & 0x1F) << shift
                shift += 5
                if b < 0x20:
                    break
            d = ~(result >> 1) if (result & 1) else (result >> 1)
            if is_lng:
                lng += d
            else:
                lat += d
        points.append([round(lat / 1e5, 6), round(lng / 1e5, 6)])
    return points


def build_google_maps_directions_url(
    origin: str,
    destination: str,
    waypoints: Optional[List[str]] = None,
    travel_mode: str = "driving",
) -> str:
    """Build a standard Google Maps Directions deep-link URL for turn-by-turn navigation."""
    params: Dict[str, str] = {
        "api": "1",
        "origin": origin,
        "destination": destination,
        "travelmode": travel_mode,
    }
    if waypoints:
        params["waypoints"] = "|".join(waypoints[:9])
    return f"https://www.google.com/maps/dir/?{urlencode(params)}"


async def geocode_location(place_name: str) -> Dict[str, Any]:
    """Resolve coordinates via curated hubs, Google Maps Geocoding API, or OpenStreetMap Nominatim."""
    clean = (place_name or "").strip()
    lower = clean.lower()

    for key, hub in ORIGIN_HUBS.items():
        if key in lower or lower in key:
            return {
                "name": clean,
                "latitude": hub["latitude"],
                "longitude": hub["longitude"],
                "source": "curated_hub",
            }

    for key, dest in CURATED_DESTINATIONS.items():
        if key in lower or lower in dest["name"].lower():
            return {
                "name": dest["name"],
                "latitude": dest["latitude"],
                "longitude": dest["longitude"],
                "source": "curated_hub",
            }

    settings = get_settings()
    gmaps_key = settings.google_maps_api_key.strip()
    if gmaps_key and clean:
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.get(
                    "https://maps.googleapis.com/maps/api/geocode/json",
                    params={"address": clean, "key": gmaps_key},
                )
                resp.raise_for_status()
                payload = resp.json()
                if payload.get("status") == "OK" and payload.get("results"):
                    loc = payload["results"][0]["geometry"]["location"]
                    return {
                        "name": payload["results"][0].get("formatted_address", clean),
                        "latitude": float(loc["lat"]),
                        "longitude": float(loc["lng"]),
                        "source": "live_api_google_maps",
                    }
        except Exception as exc:
            logger.warning("Google Geocoding failed for %s: %s", clean, exc)

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": clean, "format": "json", "limit": 1},
                headers={"User-Agent": "SancharamTravelPlanner/1.0"},
            )
            resp.raise_for_status()
            items = resp.json()
            if items:
                return {
                    "name": clean,
                    "latitude": float(items[0]["lat"]),
                    "longitude": float(items[0]["lon"]),
                    "source": "live_api_osm_nominatim",
                }
    except Exception as exc:
        logger.warning("Nominatim geocoding failed for %s: %s", clean, exc)

    return {
        "name": clean or "Kochi",
        "latitude": 9.9312,
        "longitude": 76.2673,
        "source": "fallback",
    }


async def _fetch_osrm_route(coords_lon_lat: List[List[float]]) -> Optional[Dict[str, Any]]:
    """Query public OSRM driving router for real highway/mountain road geometry and turn-by-turn steps."""
    if len(coords_lon_lat) < 2:
        return None
    coord_str = ";".join(f"{c[0]},{c[1]}" for c in coords_lon_lat)
    url = f"https://router.project-osrm.org/route/v1/driving/{coord_str}"
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                url,
                params={"overview": "simplified", "geometries": "geojson", "steps": "true"},
            )
            resp.raise_for_status()
            data = resp.json()
            if data.get("code") != "Ok" or not data.get("routes"):
                return None
            route = data["routes"][0]
            geom = route.get("geometry", {}).get("coordinates", [])
            legs = route.get("legs", [])
            legs_km = [round(leg["distance"] / 1000.0, 1) for leg in legs]
            legs_minutes = [max(1, round(leg["duration"] / 60.0)) for leg in legs]

            turn_steps: List[Dict[str, Any]] = []
            for leg_idx, leg in enumerate(legs):
                for st in leg.get("steps", [])[:10]:
                    name = st.get("name") or "unnamed road"
                    maneuver = st.get("maneuver", {})
                    m_type = (maneuver.get("type") or "continue").replace("_", " ").title()
                    mod = maneuver.get("modifier") or ""
                    instr = f"{m_type} {mod} onto {name}".replace("  ", " ").strip()
                    dist_m = float(st.get("distance", 0.0))
                    if dist_m >= 80:
                        turn_steps.append(
                            {
                                "leg": leg_idx + 1,
                                "instruction": instr,
                                "distance_km": round(dist_m / 1000.0, 2),
                                "duration_min": max(1, round(float(st.get("duration", 0.0)) / 60.0)),
                            }
                        )

            return {
                "distance_km": round(route["distance"] / 1000.0, 1),
                "duration_hours": round(route["duration"] / 3600.0, 2),
                "duration_minutes": max(1, round(route["duration"] / 60.0)),
                "legs_km": legs_km,
                "legs_minutes": legs_minutes,
                "polyline": [[c[1], c[0]] for c in geom],
                "steps": turn_steps[:16],
                "highway_summary": legs[0].get("summary", "") if legs else "",
                "source": "live_api_osrm_road_routing",
            }
    except Exception as exc:
        logger.warning("OSRM road routing unavailable (%s); continuing to fallback.", exc)
        return None


async def estimate_intercity_distance_km(
    origin_coords: Tuple[float, float],
    dest_coords: Tuple[float, float],
    origin_name: str = "",
    dest_name: str = "",
) -> Dict[str, Any]:
    """Compute real intercity driving route using Google Maps Directions, OpenRouteService, OSRM, or Haversine."""
    settings = get_settings()
    gmaps_key = settings.google_maps_api_key.strip()
    ors_key = settings.openrouteservice_api_key.strip()
    lat1, lon1 = origin_coords
    lat2, lon2 = dest_coords

    gmaps_origin = origin_name or f"{lat1},{lon1}"
    gmaps_dest = dest_name or f"{lat2},{lon2}"
    google_maps_url = build_google_maps_directions_url(gmaps_origin, gmaps_dest)

    # 1. Google Maps Directions API
    if gmaps_key:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(
                    "https://maps.googleapis.com/maps/api/directions/json",
                    params={
                        "origin": f"{lat1},{lon1}",
                        "destination": f"{lat2},{lon2}",
                        "mode": "driving",
                        "key": gmaps_key,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                if data.get("status") == "OK" and data.get("routes"):
                    route = data["routes"][0]
                    leg = route["legs"][0]
                    steps = [
                        {
                            "leg": 1,
                            "instruction": _strip_html(st.get("html_instructions", "")),
                            "distance_km": round(st["distance"]["value"] / 1000.0, 2),
                            "duration_min": max(1, round(st["duration"]["value"] / 60.0)),
                        }
                        for st in leg.get("steps", [])[:15]
                    ]
                    poly = _decode_google_polyline(route["overview_polyline"]["points"])
                    return {
                        "distance_km": round(leg["distance"]["value"] / 1000.0, 1),
                        "duration_hours": round(leg["duration"]["value"] / 3600.0, 2),
                        "duration_minutes": max(1, round(leg["duration"]["value"] / 60.0)),
                        "highway_summary": route.get("summary", ""),
                        "steps": steps,
                        "route_polyline": poly,
                        "google_maps_url": google_maps_url,
                        "source": "live_api_google_maps",
                    }
        except Exception as exc:
            logger.warning("Google Maps Directions failed (%s); trying fallback router.", exc)

    # 2. OpenRouteService
    if ors_key:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    "https://api.openrouteservice.org/v2/directions/driving-car/geojson",
                    headers={"Authorization": ors_key, "Content-Type": "application/json"},
                    json={"coordinates": [[lon1, lat1], [lon2, lat2]]},
                )
                resp.raise_for_status()
                data = resp.json()
                summary = data["features"][0]["properties"]["summary"]
                coords = data["features"][0]["geometry"]["coordinates"]
                return {
                    "distance_km": round(summary["distance"] / 1000.0, 1),
                    "duration_hours": round(summary["duration"] / 3600.0, 2),
                    "duration_minutes": max(1, round(summary["duration"] / 60.0)),
                    "highway_summary": "",
                    "steps": [],
                    "route_polyline": [[c[1], c[0]] for c in coords[:: max(1, len(coords) // 60)]],
                    "google_maps_url": google_maps_url,
                    "source": "live_api_openrouteservice",
                }
        except Exception as exc:
            logger.warning("OpenRouteService failed (%s); trying OSRM.", exc)

    # 3. Live OSRM road routing (no API key needed)
    osrm = await _fetch_osrm_route([[lon1, lat1], [lon2, lat2]])
    if osrm:
        return {
            "distance_km": osrm["distance_km"],
            "duration_hours": osrm["duration_hours"],
            "duration_minutes": osrm["duration_minutes"],
            "highway_summary": osrm["highway_summary"],
            "steps": osrm["steps"],
            "route_polyline": osrm["polyline"],
            "google_maps_url": google_maps_url,
            "source": osrm["source"],
        }

    # 4. Offline road-curved Haversine fallback
    straight_km = haversine_km(lat1, lon1, lat2, lon2)
    road_km = round(max(10.0, straight_km * 1.35), 1)
    est_hours = round(road_km / 38.0, 2)
    return {
        "distance_km": road_km,
        "duration_hours": est_hours,
        "duration_minutes": max(15, round(est_hours * 60)),
        "highway_summary": "Regional highway corridor",
        "steps": [
            {
                "leg": 1,
                "instruction": f"Drive from {gmaps_origin} toward {gmaps_dest} via main regional highway",
                "distance_km": road_km,
                "duration_min": max(15, round(est_hours * 60)),
            }
        ],
        "route_polyline": [[lat1, lon1], [lat2, lon2]],
        "google_maps_url": google_maps_url,
        "source": "estimated_fallback",
    }


async def compute_route_legs(stops: List[Dict[str, Any]], travel_mode: str = "driving") -> Dict[str, Any]:
    """Compute leg-by-leg route distances, drive times, polylines, and Google Maps URL for a day's stops."""
    if not stops:
        return {
            "total_distance_km": 0.0,
            "total_duration_minutes": 0,
            "legs_km": [],
            "legs_minutes": [],
            "leg_details": [],
            "steps": [],
            "polyline": [],
            "google_maps_url": "",
            "source": "no_stops",
        }

    if len(stops) == 1:
        s = stops[0]
        g_url = build_google_maps_directions_url(
            f"{s['latitude']},{s['longitude']}",
            f"{s['latitude']},{s['longitude']}",
            travel_mode=travel_mode,
        )
        return {
            "total_distance_km": 0.0,
            "total_duration_minutes": 0,
            "legs_km": [],
            "legs_minutes": [],
            "leg_details": [],
            "steps": [],
            "polyline": [[s["latitude"], s["longitude"]]],
            "google_maps_url": g_url,
            "source": "single_stop",
        }

    # Build Google Maps multi-stop deep-link URL
    stop_coords_str = [f"{s['latitude']},{s['longitude']}" for s in stops]
    google_maps_url = build_google_maps_directions_url(
        origin=stop_coords_str[0],
        destination=stop_coords_str[-1],
        waypoints=stop_coords_str[1:-1] if len(stop_coords_str) > 2 else None,
        travel_mode=travel_mode,
    )

    def _build_leg_details(legs_km_list: List[float], legs_min_list: List[int]) -> List[Dict[str, Any]]:
        details = []
        for idx in range(len(stops) - 1):
            a = stops[idx]
            b = stops[idx + 1]
            km = legs_km_list[idx] if idx < len(legs_km_list) else 2.5
            mins = legs_min_list[idx] if idx < len(legs_min_list) else max(5, round((km / 28.0) * 60))
            details.append(
                {
                    "from_place": a["name"],
                    "to_place": b["name"],
                    "distance_km": km,
                    "duration_minutes": mins,
                    "google_maps_leg_url": build_google_maps_directions_url(
                        f"{a['latitude']},{a['longitude']}",
                        f"{b['latitude']},{b['longitude']}",
                        travel_mode=travel_mode,
                    ),
                }
            )
        return details

    settings = get_settings()
    gmaps_key = settings.google_maps_api_key.strip()
    ors_key = settings.openrouteservice_api_key.strip()
    coords_lon_lat = [[s["longitude"], s["latitude"]] for s in stops]

    # 1. Google Maps Directions API
    if gmaps_key:
        try:
            params: Dict[str, Any] = {
                "origin": stop_coords_str[0],
                "destination": stop_coords_str[-1],
                "mode": travel_mode,
                "key": gmaps_key,
            }
            if len(stop_coords_str) > 2:
                params["waypoints"] = "|".join(stop_coords_str[1:-1])

            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get("https://maps.googleapis.com/maps/api/directions/json", params=params)
                resp.raise_for_status()
                data = resp.json()
                if data.get("status") == "OK" and data.get("routes"):
                    route = data["routes"][0]
                    legs = route.get("legs", [])
                    legs_km = [round(l["distance"]["value"] / 1000.0, 1) for l in legs]
                    legs_min = [max(1, round(l["duration"]["value"] / 60.0)) for l in legs]
                    steps = []
                    for l_idx, leg in enumerate(legs):
                        for st in leg.get("steps", [])[:6]:
                            steps.append(
                                {
                                    "leg": l_idx + 1,
                                    "instruction": _strip_html(st.get("html_instructions", "")),
                                    "distance_km": round(st["distance"]["value"] / 1000.0, 2),
                                    "duration_min": max(1, round(st["duration"]["value"] / 60.0)),
                                }
                            )
                    poly = _decode_google_polyline(route["overview_polyline"]["points"])
                    return {
                        "total_distance_km": round(sum(legs_km), 1),
                        "total_duration_minutes": sum(legs_min),
                        "legs_km": legs_km,
                        "legs_minutes": legs_min,
                        "leg_details": _build_leg_details(legs_km, legs_min),
                        "steps": steps,
                        "polyline": poly,
                        "google_maps_url": google_maps_url,
                        "source": "live_api_google_maps",
                    }
        except Exception as exc:
            logger.warning("Google Maps leg routing failed (%s); falling back.", exc)

    # 2. OpenRouteService
    if ors_key and len(coords_lon_lat) <= 15:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    "https://api.openrouteservice.org/v2/directions/driving-car/geojson",
                    headers={"Authorization": ors_key, "Content-Type": "application/json"},
                    json={"coordinates": coords_lon_lat},
                )
                resp.raise_for_status()
                data = resp.json()
                props = data["features"][0]["properties"]
                segments = props.get("segments", [])
                legs_km = [round(seg["distance"] / 1000.0, 1) for seg in segments]
                legs_min = [max(1, round(seg.get("duration", 0.0) / 60.0)) for seg in segments]
                geom_coords = data["features"][0]["geometry"]["coordinates"]
                return {
                    "total_distance_km": round(props["summary"]["distance"] / 1000.0, 1),
                    "total_duration_minutes": sum(legs_min),
                    "legs_km": legs_km,
                    "legs_minutes": legs_min,
                    "leg_details": _build_leg_details(legs_km, legs_min),
                    "steps": [],
                    "polyline": [[c[1], c[0]] for c in geom_coords],
                    "google_maps_url": google_maps_url,
                    "source": "live_api_openrouteservice",
                }
        except Exception as exc:
            logger.warning("ORS leg routing failed (%s); trying OSRM.", exc)

    # 3. Live OSRM public road routing
    osrm = await _fetch_osrm_route(coords_lon_lat)
    if osrm:
        return {
            "total_distance_km": osrm["distance_km"],
            "total_duration_minutes": osrm["duration_minutes"],
            "legs_km": osrm["legs_km"],
            "legs_minutes": osrm["legs_minutes"],
            "leg_details": _build_leg_details(osrm["legs_km"], osrm["legs_minutes"]),
            "steps": osrm["steps"],
            "polyline": osrm["polyline"],
            "google_maps_url": google_maps_url,
            "source": osrm["source"],
        }

    # 4. Offline road-adjusted Haversine fallback
    legs_km: List[float] = []
    legs_min: List[int] = []
    polyline: List[List[float]] = []
    for i, stop in enumerate(stops):
        polyline.append([stop["latitude"], stop["longitude"]])
        if i > 0:
            prev = stops[i - 1]
            dist = haversine_km(prev["latitude"], prev["longitude"], stop["latitude"], stop["longitude"])
            road_d = round(max(0.8, dist * 1.32), 1)
            legs_km.append(road_d)
            legs_min.append(max(5, round((road_d / 28.0) * 60)))

    return {
        "total_distance_km": round(sum(legs_km), 1),
        "total_duration_minutes": sum(legs_min),
        "legs_km": legs_km,
        "legs_minutes": legs_min,
        "leg_details": _build_leg_details(legs_km, legs_min),
        "steps": [],
        "polyline": polyline,
        "google_maps_url": google_maps_url,
        "source": "estimated_fallback",
    }
