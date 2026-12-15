from typing import Any, Dict
from agents.status_helper import emit_agent_status
from orchestration.state import TravelPlanningState
from services.budget_service import optimize_budget_allocation


async def run_budget_agent(state: TravelPlanningState) -> Dict[str, Any]:
    """Agent 3: Deterministic budget calculation, over-budget detection, and cost optimization."""
    req = state["requirements"]
    attractions = state.get("attractions") or []
    intercity_km = float((state.get("intercity_route") or {}).get("distance_km", 125.0))
    preserve_essential = bool(state.get("preserve_essential_attractions", True))
    cycle = int(state.get("revision_count", 0))

    updates = emit_agent_status(
        state,
        "budget_agent",
        "processing",
        f"Calculating transport, accommodation, food & activity estimates against ₹{int(req['budget_inr']):,} budget...",
        cycle=cycle,
    )

    result = optimize_budget_allocation(
        user_budget_inr=float(req["budget_inr"]),
        duration_days=int(req["duration_days"]),
        travellers=int(req["travellers"]),
        intercity_distance_km=intercity_km,
        attractions=attractions,
        travel_style=req.get("travel_style", "moderate"),
        transport_preference=req.get("transport_preference", "flexible"),
        accommodation_preference=req.get("accommodation_preference", "mid-range"),
        preserve_essential=preserve_essential,
    )

    budget = result["budget"]
    selected = result["selected_attractions"]
    dropped = result["dropped_attractions"]

    status_note = (
        f"Estimated total ₹{int(budget['total_estimated_inr']):,} fits within ₹{int(budget['user_budget_inr']):,} "
        f"(remaining ₹{int(budget['remaining_inr']):,}; tier: {budget['tier_used']}, transit: {budget['transport_mode_used']})."
        if budget["within_budget"]
        else f"Estimated total ₹{int(budget['total_estimated_inr']):,} exceeds ₹{int(budget['user_budget_inr']):,} "
        f"by ₹{int(abs(budget['remaining_inr'])):,}. Highest category: {budget['highest_category']}."
    )

    done_updates = emit_agent_status(
        {**state, **updates},
        "budget_agent",
        "completed",
        status_note,
        details={
            "total_estimated_inr": budget["total_estimated_inr"],
            "within_budget": budget["within_budget"],
            "tier_used": budget["tier_used"],
            "transport_mode_used": budget["transport_mode_used"],
            "dropped_count": len(dropped),
        },
        cycle=cycle,
    )

    return {
        "budget_breakdown": budget,
        "selected_attractions": selected,
        "dropped_attractions": dropped,
        **done_updates,
    }
