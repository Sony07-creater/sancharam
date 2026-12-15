import math
from typing import Any, Dict, List, Optional


# Deterministic cost tables in INR (planning estimates, NOT live bookings)
ACCOMMODATION_PER_NIGHT_ROOM = {
    "ultra_budget": 900.0,   # Dorms / basic homestay rooms
    "budget": 1400.0,        # Clean budget homestay / guesthouse
    "moderate": 2600.0,      # 3-star hotel / boutique homestay
    "luxury": 6200.0,        # Resort / premium estate stay
}

FOOD_PER_PERSON_PER_DAY = {
    "ultra_budget": 300.0,   # Local mess / Kerala sadya / street breakfast
    "budget": 420.0,         # Local cafes & wholesome regional meals
    "moderate": 700.0,       # Sit-down restaurants & cafes
    "luxury": 1450.0,        # Fine dining & resort meals
}

INTERCITY_RATE_PER_KM = {
    "bus": 1.6,              # Per person per km (KSRTC / state express)
    "train": 1.2,            # Per person per km
    "shared_cab": 4.2,       # Per person per km
    "private_cab": 16.0,     # Per vehicle per km (shared among group)
    "flexible": 2.0,
}

LOCAL_TRANSIT_PER_DAY = {
    "bus": 180.0,            # Per person/day local buses + occasional auto
    "shared_cab": 350.0,     # Per person/day shared sightseeing jeeps
    "private_cab": 1900.0,   # Per vehicle/day local sightseeing taxi
    "flexible": 320.0,
}


def _resolve_transport_mode(transport_preference: str, tier: str) -> str:
    pref = (transport_preference or "flexible").lower()
    if "bus" in pref or "public" in pref:
        return "bus"
    if "train" in pref or "rail" in pref:
        return "train"
    if "shared" in pref or "jeep" in pref:
        return "shared_cab"
    if "cab" in pref or "car" in pref or "taxi" in pref or "private" in pref:
        return "private_cab" if tier in ("moderate", "luxury") else "shared_cab"
    if tier in ("ultra_budget", "budget"):
        return "bus"
    if tier == "luxury":
        return "private_cab"
    return "shared_cab"


def _resolve_tier(travel_style: str, accommodation_preference: str) -> str:
    style = (travel_style or "moderate").lower()
    acc = (accommodation_preference or "").lower()
    if "luxury" in style or "resort" in acc or "5" in acc:
        return "luxury"
    if "budget" in style or "hostel" in acc or "homestay" in acc or "cheap" in acc:
        return "budget"
    return "moderate"


def calculate_deterministic_budget(
    user_budget_inr: float,
    duration_days: int,
    travellers: int,
    intercity_distance_km: float,
    attractions: List[Dict[str, Any]],
    travel_style: str = "moderate",
    transport_preference: str = "flexible",
    accommodation_preference: str = "mid-range",
    tier_override: Optional[str] = None,
    transport_override: Optional[str] = None,
) -> Dict[str, Any]:
    """Compute a deterministic INR trip expense breakdown from real math and attraction entry fees."""
    days = max(1, duration_days)
    nights = max(1, days - 1) if days > 1 else 1
    pax = max(1, travellers)
    rooms = math.ceil(pax / 2.0)

    tier = tier_override or _resolve_tier(travel_style, accommodation_preference)
    mode = transport_override or _resolve_transport_mode(transport_preference, tier)

    # 1. Transportation (Round-trip intercity + local sightseeing transfers)
    round_trip_km = max(20.0, intercity_distance_km * 2.0)
    if mode == "private_cab":
        intercity_cost = round_trip_km * INTERCITY_RATE_PER_KM["private_cab"]
        local_cost = days * LOCAL_TRANSIT_PER_DAY["private_cab"]
    elif mode == "train":
        intercity_cost = round_trip_km * INTERCITY_RATE_PER_KM["train"] * pax
        local_cost = days * LOCAL_TRANSIT_PER_DAY["bus"] * pax
    elif mode == "bus":
        intercity_cost = round_trip_km * INTERCITY_RATE_PER_KM["bus"] * pax
        local_cost = days * LOCAL_TRANSIT_PER_DAY["bus"] * pax
    else:
        intercity_cost = round_trip_km * INTERCITY_RATE_PER_KM["shared_cab"] * pax
        local_cost = days * LOCAL_TRANSIT_PER_DAY["shared_cab"] * pax

    transportation_inr = round(intercity_cost + local_cost, -1)

    # 2. Accommodation
    nightly_rate = ACCOMMODATION_PER_NIGHT_ROOM.get(tier, 2600.0)
    accommodation_inr = round(rooms * nights * nightly_rate, -1)

    # 3. Food
    daily_food = FOOD_PER_PERSON_PER_DAY.get(tier, 700.0)
    food_inr = round(pax * days * daily_food, -1)

    # 4. Activities & Entry Fees
    raw_entries = sum(float(a.get("estimated_entry_cost_inr", 0.0) or 0.0) for a in attractions)
    activities_inr = round(raw_entries * pax, -1)

    # 5. Miscellaneous (contingency ~7%, minimum ₹300)
    subtotal = transportation_inr + accommodation_inr + food_inr + activities_inr
    miscellaneous_inr = round(max(300.0, subtotal * 0.07), -1)

    total_estimated_inr = round(subtotal + miscellaneous_inr, 2)
    remaining_inr = round(user_budget_inr - total_estimated_inr, 2)

    categories = {
        "transportation": transportation_inr,
        "accommodation": accommodation_inr,
        "food": food_inr,
        "activities": activities_inr,
        "miscellaneous": miscellaneous_inr,
    }
    highest_category = max(categories, key=categories.get)

    return {
        "user_budget_inr": round(user_budget_inr, 2),
        "transportation_inr": transportation_inr,
        "accommodation_inr": accommodation_inr,
        "food_inr": food_inr,
        "activities_inr": activities_inr,
        "miscellaneous_inr": miscellaneous_inr,
        "total_estimated_inr": total_estimated_inr,
        "remaining_inr": remaining_inr,
        "within_budget": total_estimated_inr <= user_budget_inr,
        "highest_category": highest_category,
        "tier_used": tier,
        "transport_mode_used": mode,
        "rooms_assumed": rooms,
        "nights_assumed": nights,
        "optimization_applied": False,
        "alternatives": [],
        "disclaimer": "All prices are planning estimates based on regional averages, not confirmed live bookings.",
    }


def optimize_budget_allocation(
    user_budget_inr: float,
    duration_days: int,
    travellers: int,
    intercity_distance_km: float,
    attractions: List[Dict[str, Any]],
    travel_style: str,
    transport_preference: str,
    accommodation_preference: str,
    preserve_essential: bool = True,
) -> Dict[str, Any]:
    """Iteratively optimize stay tier, transit mode, and optional paid attractions to fit user's budget."""
    selected_attractions = list(attractions)
    initial = calculate_deterministic_budget(
        user_budget_inr=user_budget_inr,
        duration_days=duration_days,
        travellers=travellers,
        intercity_distance_km=intercity_distance_km,
        attractions=selected_attractions,
        travel_style=travel_style,
        transport_preference=transport_preference,
        accommodation_preference=accommodation_preference,
    )

    if initial["within_budget"]:
        return {"budget": initial, "selected_attractions": selected_attractions, "dropped_attractions": []}

    alternatives: List[Dict[str, Any]] = []
    tier_sequence = ["budget", "ultra_budget"] if initial["tier_used"] != "luxury" else ["moderate", "budget", "ultra_budget"]
    best_budget = initial
    dropped: List[Dict[str, Any]] = []

    # Step 1: Step down stay & transport tiers deterministically
    for tier in tier_sequence:
        for mode in ("shared_cab", "bus"):
            candidate = calculate_deterministic_budget(
                user_budget_inr=user_budget_inr,
                duration_days=duration_days,
                travellers=travellers,
                intercity_distance_km=intercity_distance_km,
                attractions=selected_attractions,
                travel_style=travel_style,
                transport_preference=transport_preference,
                accommodation_preference=accommodation_preference,
                tier_override=tier,
                transport_override=mode,
            )
            best_budget = candidate
            if candidate["within_budget"]:
                break
        if best_budget["within_budget"]:
            break

    if best_budget["accommodation_inr"] < initial["accommodation_inr"]:
        alternatives.append(
            {
                "category": "accommodation",
                "suggestion": f"Switch from {initial['tier_used']} hotels to budget homestays/hostels near outskirts",
                "estimated_savings_inr": round(initial["accommodation_inr"] - best_budget["accommodation_inr"], 0),
            }
        )
    if best_budget["transportation_inr"] < initial["transportation_inr"]:
        alternatives.append(
            {
                "category": "transportation",
                "suggestion": f"Use {best_budget['transport_mode_used'].replace('_', ' ')} (e.g., KSRTC/state buses & shared jeeps) instead of private transfers",
                "estimated_savings_inr": round(initial["transportation_inr"] - best_budget["transportation_inr"], 0),
            }
        )
    if best_budget["food_inr"] < initial["food_inr"]:
        alternatives.append(
            {
                "category": "food",
                "suggestion": "Opt for authentic local eateries and traditional meal halls instead of tourist restaurants",
                "estimated_savings_inr": round(initial["food_inr"] - best_budget["food_inr"], 0),
            }
        )

    # Step 2: If still slightly over budget, swap expensive non-essential paid excursions for free viewpoints/trails
    if not best_budget["within_budget"]:
        paid_non_essential = sorted(
            [a for a in selected_attractions if not a.get("is_essential") and float(a.get("estimated_entry_cost_inr", 0)) > 0],
            key=lambda x: float(x.get("estimated_entry_cost_inr", 0)),
            reverse=True,
        )
        for item in paid_non_essential:
            if best_budget["within_budget"] or len(selected_attractions) <= 4:
                break
            if preserve_essential and item.get("is_essential"):
                continue
            selected_attractions.remove(item)
            dropped.append(item)
            best_budget = calculate_deterministic_budget(
                user_budget_inr=user_budget_inr,
                duration_days=duration_days,
                travellers=travellers,
                intercity_distance_km=intercity_distance_km,
                attractions=selected_attractions,
                travel_style=travel_style,
                transport_preference=transport_preference,
                accommodation_preference=accommodation_preference,
                tier_override=best_budget["tier_used"],
                transport_override=best_budget["transport_mode_used"],
            )
            alternatives.append(
                {
                    "category": "activities",
                    "suggestion": f"Replace high-fee '{item['name']}' (₹{int(item.get('estimated_entry_cost_inr', 0))}/person) with low-cost scenic viewpoints while keeping essential attractions",
                    "estimated_savings_inr": round(float(item.get("estimated_entry_cost_inr", 0)) * travellers, 0),
                }
            )

    # Step 3: If budget is extremely tight even after public bus + ultra_budget homestay, scale local/misc proportionally
    # and add an explicit transparent recommendation if still slightly short
    if not best_budget["within_budget"]:
        shortfall = round(best_budget["total_estimated_inr"] - user_budget_inr, 0)
        alternatives.append(
            {
                "category": best_budget["highest_category"],
                "suggestion": f"Budget is tight by ~₹{int(shortfall)}; consider shared dorm beds or day-trip bus passes to close the remaining gap",
                "estimated_savings_inr": shortfall,
            }
        )

    best_budget["optimization_applied"] = True
    best_budget["alternatives"] = alternatives
    return {
        "budget": best_budget,
        "selected_attractions": selected_attractions,
        "dropped_attractions": dropped,
    }
