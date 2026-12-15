from typing import Any, Dict, List
from agents.status_helper import emit_agent_status
from orchestration.state import TravelPlanningState
from rag.retriever import retrieve_travel_knowledge
from services.maps_service import estimate_intercity_distance_km, geocode_location
from services.places_service import fetch_destination_and_attractions
from services.weather_service import fetch_weather_forecast


async def run_destination_agent(state: TravelPlanningState) -> Dict[str, Any]:
    """Agent 2: Discover attractions, gather RAG knowledge, geocode origin/destination, and fetch Open-Meteo weather."""
    req = state["requirements"]
    dest_name = req["destination"]
    origin_name = req["origin"]
    interests = req.get("interests", [])
    days = int(req.get("duration_days", 3))

    updates = emit_agent_status(
        state,
        "destination_agent",
        "processing",
        f"Researching {dest_name} attractions, querying RAG travel guides, and fetching Open-Meteo weather...",
    )

    # 1. Geocode origin & fetch destination + attractions (Geoapify if configured + curated fallback)
    origin_geo = await geocode_location(origin_name)
    places_res = await fetch_destination_and_attractions(dest_name, interests)
    dest_info = places_res["destination_info"]
    attractions: List[Dict[str, Any]] = list(places_res["attractions"])

    if (state.get("raw_request") or {}).get("request_alternatives"):
        # Rotate non-essential attractions to surface fresh alternative recommendations while keeping essentials
        essentials = [a for a in attractions if a.get("is_essential")]
        non_essentials = [a for a in attractions if not a.get("is_essential")]
        attractions = essentials + list(reversed(non_essentials))

    # Apply custom user removals / additions from Interactive Editor
    removed_lower = {r.strip().lower() for r in (state.get("custom_removed_places") or []) if r.strip()}
    if removed_lower:
        attractions = [a for a in attractions if a["name"].strip().lower() not in removed_lower]

    added_places = [p.strip() for p in (state.get("custom_added_places") or []) if p.strip()]
    existing_lower = {a["name"].strip().lower() for a in attractions}
    for idx, custom_name in enumerate(added_places):
        if custom_name.lower() not in existing_lower:
            attractions.insert(
                0,
                {
                    "name": custom_name,
                    "category": interests[0] if interests else "sightseeing",
                    "description": f"User-requested stop in {dest_info['name']}.",
                    "latitude": round(dest_info["latitude"] + 0.012 * ((idx + 1) % 3), 4),
                    "longitude": round(dest_info["longitude"] + 0.014 * ((idx + 1) % 2), 4),
                    "estimated_duration_hours": 1.5,
                    "estimated_entry_cost_inr": 0.0,
                    "opening_hours": "09:00 - 17:30",
                    "is_essential": True,
                    "source": "user_custom",
                },
            )

    # 2. Compute intercity route distance & Google Maps directions URL
    intercity = await estimate_intercity_distance_km(
        (origin_geo["latitude"], origin_geo["longitude"]),
        (dest_info["latitude"], dest_info["longitude"]),
        origin_name=origin_name,
        dest_name=dest_info["name"],
    )

    # 3. Weather forecast (Open-Meteo live API + seasonal fallback)
    weather = await fetch_weather_forecast(
        location=dest_info["name"],
        latitude=dest_info["latitude"],
        longitude=dest_info["longitude"],
        days=days,
    )

    # 4. RAG semantic retrieval for factual travel corridors, safety & local tips
    rag_chunks = retrieve_travel_knowledge(
        destination=dest_info["name"],
        interests=interests,
        query_extra=f"from {origin_name} budget {req.get('travel_style', 'moderate')}",
        top_k=5,
    )

    summary = (
        f"Discovered {len(attractions)} attractions in {dest_info['name']} "
        f"(data: {places_res['data_source']}), retrieved {len(rag_chunks)} RAG travel insights, "
        f"and loaded {weather['source']} weather forecast ({intercity['distance_km']} km from {origin_name})."
    )
    done_updates = emit_agent_status(
        {**state, **updates},
        "destination_agent",
        "completed",
        summary,
        details={
            "attraction_count": len(attractions),
            "places_source": places_res["data_source"],
            "weather_source": weather["source"],
            "rag_chunks_count": len(rag_chunks),
            "intercity_distance_km": intercity["distance_km"],
        },
    )

    return {
        "origin_coords": origin_geo,
        "intercity_route": intercity,
        "destination_info": dest_info,
        "attractions": attractions,
        "selected_attractions": attractions,
        "weather_info": weather,
        "rag_context": rag_chunks,
        **done_updates,
    }
