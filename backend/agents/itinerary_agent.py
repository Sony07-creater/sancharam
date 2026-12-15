import math
from typing import Any, Dict, List
from agents.llm_client import invoke_llm_text
from agents.status_helper import emit_agent_status
from orchestration.state import TravelPlanningState
from services.maps_service import compute_route_legs
from utils.helpers import haversine_km


REGIONAL_MEALS = {
    "munnar": {
        "breakfast": "Appam with vegetable/kadala stew & cardamom tea",
        "lunch": "Traditional Kerala Sadya / rice, sambar, avial & thoran at a local mess",
        "tea": "Fresh Nilgiri/High-Range cardamom tea with hot pazham pori (banana fritters)",
        "dinner": "Malabar parotta with veg kurma or grilled pepper chicken & hot soup",
    },
    "kochi": {
        "breakfast": "Puttu & kadala curry with filter coffee near Fort Kochi",
        "lunch": "Coastal Kerala meals or fish/veg curry rice at a neighborhood kitchen",
        "tea": "Sulaimani spiced black tea & local bakery snacks",
        "dinner": "Appam with coconut milk stew or fresh coastal tawa fry",
    },
    "alleppey": {
        "breakfast": "Idiyappam with egg/vegetable roast & black tea",
        "lunch": "Kuttanad rice meals with moru curry and stir-fried greens",
        "tea": "Masala chai with crisp banana chips",
        "dinner": "Kerala chapati/parotta with spicy roast & tender coconut water",
    },
    "wayanad": {
        "breakfast": "Pathiri or dosa with coconut chutney & estate coffee",
        "lunch": "Wayanad bamboo rice meals / local sadya",
        "tea": "Spiced pepper-ginger tea with local snacks",
        "dinner": "Hot stew, ghee rice, or homestay-cooked regional dinner",
    },
    "jaipur": {
        "breakfast": "Pyaaz kachori, poha & kulhad masala chai in the Old City",
        "lunch": "Rajasthani thali with gatte ki sabzi, ker sangri & missi roti",
        "tea": "Saffron lassi or masala chai near Johari Bazaar",
        "dinner": "Dal Baati Churma with bajra roti",
    },
    "goa": {
        "breakfast": "Goan poi bread with bhaji-pao or omelette & bakery coffee",
        "lunch": "Konkani fish/veg curry rice with kokum solkadhi",
        "tea": "Bebinca slice or cold kokum cooler by the coast",
        "dinner": "Xacuti or cafreal plates at a cozy Panjim/coastal eatery",
    },
    "manali": {
        "breakfast": "Hot aloo paratha with curd & ginger-lemon-honey tea",
        "lunch": "Himachali siddu or warm rajma-chawal at a riverside dhaba",
        "tea": "Hot chocolate or spiced chai in Old Manali",
        "dinner": "Fresh mountain trout / thukpa soup & warm roti",
    },
}

DEFAULT_MEALS = {
    "breakfast": "Fresh regional breakfast & hot tea/coffee before starting sightseeing",
    "lunch": "Wholesome regional thali / local meals along your sightseeing corridor",
    "tea": "Afternoon tea/coffee & local snack break to recharge",
    "dinner": "Warm local dinner near your stay & early rest for tomorrow",
}


def _get_meals(dest_name: str) -> Dict[str, str]:
    lower = (dest_name or "").lower()
    for key, val in REGIONAL_MEALS.items():
        if key in lower:
            return val
    return DEFAULT_MEALS


def _stay_zone_recommendation(dest_name: str, tier: str) -> str:
    lower = (dest_name or "").lower()
    if "munnar" in lower:
        if tier in ("budget", "ultra_budget"):
            return "Pallivasal / Chithirapuram or Old Munnar homestays (quiet tea-slope stays, 15–20% cheaper than town center)"
        return "Munnar Town / Lockhart / Devikulam boutique valley stays"
    if "kochi" in lower:
        return "Fort Kochi heritage homestays or Ernakulam Junction transit stays"
    if "alleppey" in lower:
        return "Punnamada canal-side homestays or Alappuzha Beach guesthouses"
    if "jaipur" in lower:
        return "Bani Park / MI Road guesthouses (budget) or C-Scheme heritage stays"
    if "goa" in lower:
        return "Anjuna/Vagator hostels (North) or Palolem beach huts (South)"
    if "manali" in lower:
        return "Old Manali / Vashisht riverside guesthouses (walkable cafes & quieter lanes)"
    return f"Central {dest_name} homestays or transit-friendly guesthouses"


def _cluster_attractions_by_days(attractions: List[Dict[str, Any]], days: int, center_lat: float, center_lon: float) -> List[List[Dict[str, Any]]]:
    """Group attractions geographically so each day covers a coherent corridor without backtracking."""
    if not attractions:
        return [[] for _ in range(days)]

    max_places = max(days * 2, min(len(attractions), days * 3 + 1))
    pool = list(attractions[:max_places])

    def bearing_key(item: Dict[str, Any]) -> float:
        dlat = item["latitude"] - center_lat
        dlon = item["longitude"] - center_lon
        return math.atan2(dlat, dlon)

    clusters_present = [a.get("cluster") for a in pool if a.get("cluster")]
    if len(clusters_present) >= len(pool) // 2 and days >= 2:
        by_cluster: Dict[str, List[Dict[str, Any]]] = {}
        for item in pool:
            cl = item.get("cluster") or "central"
            by_cluster.setdefault(cl, []).append(item)
        ordered_pool: List[Dict[str, Any]] = []
        priority_order = [
            "central", "south", "fort_kochi", "mattancherry", "walled_city",
            "madikeri", "town", "east", "north", "amer", "west", "southeast",
        ]
        for cl in priority_order:
            if cl in by_cluster:
                ordered_pool.extend(by_cluster.pop(cl))
        for cl_items in by_cluster.values():
            ordered_pool.extend(cl_items)
        pool = ordered_pool
    else:
        pool.sort(key=bearing_key)

    buckets: List[List[Dict[str, Any]]] = [[] for _ in range(days)]
    if days == 1:
        buckets[0] = pool
        return buckets

    idx = 0
    per_day = max(1, len(pool) // days)
    remainder = len(pool) % days
    for d in range(days):
        count = per_day + (1 if d < remainder else 0)
        buckets[d] = pool[idx : idx + count]
        idx += count

    for d in range(days):
        day_items = buckets[d]
        if len(day_items) <= 1:
            continue
        day_items.sort(
            key=lambda x: (
                0 if any(t in (x.get("opening_hours") or "") for t in ("05:", "06:", "07:")) else 1,
                -(x.get("estimated_duration_hours") or 1.5),
            )
        )
        ordered = [day_items[0]]
        remaining = day_items[1:]
        while remaining:
            last = ordered[-1]
            nearest = min(
                remaining,
                key=lambda c: haversine_km(last["latitude"], last["longitude"], c["latitude"], c["longitude"]),
            )
            ordered.append(nearest)
            remaining.remove(nearest)
        buckets[d] = ordered

    return buckets


def _build_day_theme(day_idx: int, total_days: int, stops: List[Dict[str, Any]], dest_name: str) -> str:
    if not stops:
        return f"{dest_name} Leisure & Local Exploration"
    cats = [s.get("category", "sightseeing").title() for s in stops[:2]]
    first_stop = stops[0]["name"].split("(")[0].strip()
    if day_idx == 1:
        return f"Arrival, Check-in & {first_stop} Trail"
    if day_idx == total_days:
        return f"{first_stop}, Local Markets & Return Journey"
    return f"Full-Day {' & '.join(dict.fromkeys(cats))} Corridor ({first_stop})"


async def run_itinerary_agent(state: TravelPlanningState) -> Dict[str, Any]:
    """Agent 4: Build a deeply detailed, geographically clustered day-wise itinerary with Google Maps/OSRM routes."""
    req = state["requirements"]
    dest_info = state["destination_info"]
    attractions = state.get("selected_attractions") or state.get("attractions") or []
    intercity = state.get("intercity_route") or {"distance_km": 120.0, "duration_hours": 3.5}
    weather = state.get("weather_info") or {}
    days = int(req.get("duration_days", 3))
    cycle = int(state.get("revision_count", 0))
    travellers = int(req.get("travellers", 2))
    budget_info = state.get("budget_breakdown") or {}
    tier_used = budget_info.get("tier_used", "moderate")
    transport_mode = budget_info.get("transport_mode_used", "bus").replace("_", " ")
    meals = _get_meals(dest_info["name"])
    stay_zone = _stay_zone_recommendation(dest_info["name"], tier_used)

    updates = emit_agent_status(
        state,
        "itinerary_agent",
        "processing",
        f"Building detailed {days}-day schedule, meal & stay blocks, and turn-by-turn road routes...",
        cycle=cycle,
    )

    day_buckets = _cluster_attractions_by_days(
        attractions,
        days=days,
        center_lat=dest_info["latitude"],
        center_lon=dest_info["longitude"],
    )

    itinerary_items: List[Dict[str, Any]] = []
    day_routes: Dict[str, Any] = {}
    daily_briefings: List[Dict[str, Any]] = []
    order_global = 0
    has_intercity = req["origin"].lower() != dest_info["name"].lower()

    for day_idx, stops in enumerate(day_buckets, start=1):
        route_info = await compute_route_legs(stops)
        day_routes[f"day_{day_idx}"] = route_info
        legs = route_info.get("legs_km", [])
        legs_min = route_info.get("legs_minutes", [])

        # Morning Breakfast / Intercity Departure
        if day_idx == 1 and has_intercity:
            intercity_dur = round(float(intercity.get("duration_hours", 3.5)), 1)
            intercity_km = float(intercity.get("distance_km", 120.0))
            hwy = intercity.get("highway_summary") or "regional highway corridor"
            itinerary_items.append(
                {
                    "day_number": 1,
                    "order_index": order_global,
                    "time_slot": "06:45 - 10:45",
                    "place_name": f"{req['origin']} → {dest_info['name']} Intercity Transit",
                    "category": "transit",
                    "activity_description": (
                        f"Board early {transport_mode} from {req['origin']} via {hwy} (~{intercity_km} km, ~{intercity_dur} hrs). "
                        f"Grab quick breakfast en route ({meals['breakfast']})."
                    ),
                    "estimated_duration_hours": intercity_dur,
                    "travel_distance_km": intercity_km,
                    "estimated_cost_inr": 0.0,
                    "latitude": dest_info["latitude"],
                    "longitude": dest_info["longitude"],
                    "notes": f"Route source: {intercity.get('source', 'road_estimate')} • Start early to beat ghat/highway traffic",
                }
            )
            order_global += 1

            itinerary_items.append(
                {
                    "day_number": 1,
                    "order_index": order_global,
                    "time_slot": "10:45 - 11:45",
                    "place_name": f"Check-in & Freshen Up ({dest_info['name']})",
                    "category": "accommodation",
                    "activity_description": (
                        f"Arrive in {dest_info['name']}, check into your {tier_used.replace('_', ' ')} stay around {stay_zone}. "
                        "Keep IDs handy, drop luggage, and carry water & light layers."
                    ),
                    "estimated_duration_hours": 1.0,
                    "travel_distance_km": 0.0,
                    "estimated_cost_inr": 0.0,
                    "latitude": dest_info["latitude"],
                    "longitude": dest_info["longitude"],
                    "notes": f"Recommended stay corridor: {stay_zone}",
                }
            )
            order_global += 1
            current_hour = 11.75
        else:
            itinerary_items.append(
                {
                    "day_number": day_idx,
                    "order_index": order_global,
                    "time_slot": "07:00 - 07:45",
                    "place_name": f"Morning Breakfast ({dest_info['name']})",
                    "category": "food",
                    "activity_description": f"Fuel up early with {meals['breakfast']} before heading out to beat mid-morning crowds.",
                    "estimated_duration_hours": 0.75,
                    "travel_distance_km": 0.0,
                    "estimated_cost_inr": 0.0,
                    "latitude": stops[0]["latitude"] if stops else dest_info["latitude"],
                    "longitude": stops[0]["longitude"] if stops else dest_info["longitude"],
                    "notes": "Included in daily food estimate • Carry small cash for rural entry booths",
                }
            )
            order_global += 1
            current_hour = 7.75

        lunch_inserted = False
        tea_inserted = False
        day_sightseeing_hours = 0.0

        for i, stop in enumerate(stops):
            if not lunch_inserted and current_hour >= 12.25:
                itinerary_items.append(
                    {
                        "day_number": day_idx,
                        "order_index": order_global,
                        "time_slot": "12:45 - 13:45",
                        "place_name": f"Lunch & Mid-Day Rest ({dest_info['name']})",
                        "category": "food",
                        "activity_description": f"Pause for {meals['lunch']}. Rest during peak afternoon sun before the next corridor.",
                        "estimated_duration_hours": 1.0,
                        "travel_distance_km": 0.0,
                        "estimated_cost_inr": 0.0,
                        "latitude": stop["latitude"],
                        "longitude": stop["longitude"],
                        "notes": "Included in daily food budget estimate",
                    }
                )
                order_global += 1
                current_hour = max(current_hour + 1.0, 13.75)
                lunch_inserted = True

            dur = float(stop.get("estimated_duration_hours", 1.5))
            day_sightseeing_hours += dur
            start_h = int(current_hour)
            start_m = int((current_hour - start_h) * 60)
            end_hour = current_hour + dur
            end_h = int(end_hour)
            end_m = int((end_hour - end_h) * 60)
            time_slot = f"{start_h:02d}:{start_m:02d} - {end_h:02d}:{end_m:02d}"

            leg_dist = legs[i - 1] if i > 0 and (i - 1) < len(legs) else 2.5
            leg_min = legs_min[i - 1] if i > 0 and (i - 1) < len(legs_min) else max(6, round((leg_dist / 28.0) * 60))
            entry_total = round(float(stop.get("estimated_entry_cost_inr", 0.0)) * travellers, 0)

            practical_tip = (
                f"Transit from previous stop: ~{leg_dist} km (~{leg_min} min). "
                f"Hours: {stop.get('opening_hours', 'Daytime')}. "
                + ("Priority must-visit stop — arrive promptly." if stop.get("is_essential") else "Flexible pace stop.")
            )

            itinerary_items.append(
                {
                    "day_number": day_idx,
                    "order_index": order_global,
                    "time_slot": time_slot,
                    "place_name": stop["name"],
                    "category": stop.get("category", "sightseeing"),
                    "activity_description": (
                        f"{stop.get('description') or 'Explore ' + stop['name']} "
                        f"Spend ~{dur} hrs exploring main viewpoints, walking trails, and photo spots."
                    ),
                    "estimated_duration_hours": dur,
                    "travel_distance_km": leg_dist,
                    "estimated_cost_inr": entry_total,
                    "latitude": stop["latitude"],
                    "longitude": stop["longitude"],
                    "notes": practical_tip,
                }
            )
            order_global += 1
            current_hour = end_hour + max(0.35, round(leg_min / 60.0, 2))

            if not tea_inserted and current_hour >= 15.75 and i < len(stops) - 1:
                itinerary_items.append(
                    {
                        "day_number": day_idx,
                        "order_index": order_global,
                        "time_slot": f"{int(current_hour):02d}:{int((current_hour%1)*60):02d} - {int(current_hour+0.5):02d}:{int(((current_hour+0.5)%1)*60):02d}",
                        "place_name": "Evening Tea & Local Snack Stop",
                        "category": "food",
                        "activity_description": f"Quick tea-stall break for {meals['tea']} before golden-hour sightseeing.",
                        "estimated_duration_hours": 0.5,
                        "travel_distance_km": 0.0,
                        "estimated_cost_inr": 0.0,
                        "latitude": stop["latitude"],
                        "longitude": stop["longitude"],
                        "notes": "Great local refreshment stop",
                    }
                )
                order_global += 1
                current_hour += 0.5
                tea_inserted = True

        if not lunch_inserted:
            itinerary_items.append(
                {
                    "day_number": day_idx,
                    "order_index": order_global,
                    "time_slot": "13:00 - 14:00",
                    "place_name": f"Local Lunch & Rest ({dest_info['name']})",
                    "category": "food",
                    "activity_description": f"Relax over {meals['lunch']}.",
                    "estimated_duration_hours": 1.0,
                    "travel_distance_km": 0.0,
                    "estimated_cost_inr": 0.0,
                    "latitude": dest_info["latitude"],
                    "longitude": dest_info["longitude"],
                    "notes": "Included in daily food budget estimate",
                }
            )
            order_global += 1

        # Final day checkout + return OR evening dinner + rest
        if day_idx == days and has_intercity:
            itinerary_items.append(
                {
                    "day_number": days,
                    "order_index": order_global,
                    "time_slot": "16:30 - 20:30",
                    "place_name": f"Check-out & Return to {req['origin']}",
                    "category": "transit",
                    "activity_description": (
                        f"Collect bags from stay, buy local spices/souvenirs, and depart via {transport_mode} "
                        f"back to {req['origin']} (~{intercity.get('distance_km', 120)} km)."
                    ),
                    "estimated_duration_hours": round(float(intercity.get("duration_hours", 3.5)), 1),
                    "travel_distance_km": float(intercity.get("distance_km", 120.0)),
                    "estimated_cost_inr": 0.0,
                    "latitude": dest_info["latitude"],
                    "longitude": dest_info["longitude"],
                    "notes": "Keep 30 min buffer before bus/train departure",
                }
            )
            order_global += 1
        else:
            itinerary_items.append(
                {
                    "day_number": day_idx,
                    "order_index": order_global,
                    "time_slot": "19:30 - 20:45",
                    "place_name": f"Dinner & Night Rest ({dest_info['name']})",
                    "category": "food",
                    "activity_description": (
                        f"Unwind with {meals['dinner']} near {stay_zone}. Charge cameras/power banks and prep daypack for Day {day_idx + 1}."
                    ),
                    "estimated_duration_hours": 1.25,
                    "travel_distance_km": 0.0,
                    "estimated_cost_inr": 0.0,
                    "latitude": dest_info["latitude"],
                    "longitude": dest_info["longitude"],
                    "notes": "Early sleep recommended for morning viewpoints",
                }
            )
            order_global += 1

        # Weather-aware packing checklist for the day
        checklist = ["Reusable water bottle", "ID proof & digital tickets", "Small cash for local stalls/autos"]
        daily_forecasts = weather.get("daily_forecast") or []
        day_wx = daily_forecasts[day_idx - 1] if (day_idx - 1) < len(daily_forecasts) else {}
        if float(day_wx.get("temp_min_c", 20)) <= 16:
            checklist.append("Light fleece / windbreaker for cool mornings")
        if float(day_wx.get("precipitation_prob", 0) or 0) >= 40:
            checklist.append("Compact umbrella / rain jacket")
        else:
            checklist.append("Sunglasses & comfortable walking shoes")

        daily_briefings.append(
            {
                "day_number": day_idx,
                "theme_title": _build_day_theme(day_idx, days, stops, dest_info["name"]),
                "stay_zone": stay_zone if day_idx < days else "Return transit evening",
                "local_transit_tip": f"Use {transport_mode} / local auto between clustered stops to avoid parking delays.",
                "packing_checklist": checklist,
                "total_sightseeing_hours": round(day_sightseeing_hours, 1),
                "total_driving_km": route_info.get("total_distance_km", 0.0),
                "total_driving_minutes": route_info.get("total_duration_minutes", 0),
                "google_maps_url": route_info.get("google_maps_url", ""),
                "leg_details": route_info.get("leg_details", []),
            }
        )

    narrative_tip = await invoke_llm_text(
        system_prompt="You are Sancharam's Itinerary Planner. Give a 2-sentence practical pacing tip for this trip.",
        user_prompt=f"{days}-day trip to {dest_info['name']} from {req['origin']} with {len(attractions)} stops.",
    )

    total_local_km = round(sum(v.get("total_distance_km", 0.0) for v in day_routes.values()), 1)
    route_summary = {
        "origin_name": req["origin"],
        "origin_coords": state.get("origin_coords") or {},
        "intercity_distance_km": intercity.get("distance_km", 0.0),
        "intercity_duration_hours": intercity.get("duration_hours", 0.0),
        "intercity_duration_minutes": intercity.get("duration_minutes", 0),
        "intercity_highway_summary": intercity.get("highway_summary", ""),
        "intercity_polyline": intercity.get("route_polyline", []),
        "intercity_steps": intercity.get("steps", []),
        "intercity_google_maps_url": intercity.get("google_maps_url", ""),
        "intercity_source": intercity.get("source", "estimated_fallback"),
        "local_sightseeing_distance_km": total_local_km,
        "day_routes": day_routes,
        "daily_briefings": daily_briefings,
        "pacing_tip": narrative_tip or "Attractions are grouped by geographic corridor with meals, stay zones, and Google Maps routes.",
    }

    summary = (
        f"Generated detailed {days}-day plan ({len(itinerary_items)} blocks incl. meals, stay & transit) "
        f"with road-routed legs (~{total_local_km} km local + {intercity.get('distance_km', 0)} km intercity)."
    )
    done_updates = emit_agent_status(
        {**state, **updates},
        "itinerary_agent",
        "completed",
        summary,
        details={"total_blocks": len(itinerary_items), "local_distance_km": total_local_km},
        cycle=cycle,
    )

    return {
        "itinerary": itinerary_items,
        "route_summary": route_summary,
        **done_updates,
    }
