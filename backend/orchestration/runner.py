import asyncio
import logging
import re
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional
from database import SessionLocal
from models.trip import (
    AgentExecutionLog,
    BudgetBreakdown,
    DestinationRecord,
    ItineraryActivity,
    TravelPlan,
)
from orchestration.travel_graph import compiled_travel_graph

logger = logging.getLogger(__name__)

AGENT_ORDER = [
    ("requirement_agent", "Travel Requirement Analysis Agent"),
    ("destination_agent", "Destination Research Agent"),
    ("budget_agent", "Budget Planning Agent"),
    ("itinerary_agent", "Itinerary Planning Agent"),
    ("optimization_agent", "Travel Optimization Agent"),
]


def _default_agent_statuses() -> Dict[str, Dict[str, Any]]:
    return {
        key: {
            "agent_name": key,
            "label": label,
            "status": "pending",
            "summary": "Waiting in orchestration queue...",
            "details": {},
            "cycle": 0,
            "updated_at": datetime.utcnow().isoformat(),
        }
        for key, label in AGENT_ORDER
    }


def _persist_agent_update(trip_id: str, agent_key: str, status: str, summary: str, details: Dict[str, Any], cycle: int) -> None:
    """Persist real-time agent status update to SQLite so GET /api/agents/status/{trip_id} reflects live execution."""
    db = SessionLocal()
    try:
        plan = db.query(TravelPlan).filter(TravelPlan.id == trip_id).first()
        if not plan:
            return
        statuses = dict(plan.agent_statuses or _default_agent_statuses())
        label = dict(AGENT_ORDER).get(agent_key, agent_key)
        statuses[agent_key] = {
            "agent_name": agent_key,
            "label": label,
            "status": status,
            "summary": summary,
            "details": details or {},
            "cycle": cycle,
            "updated_at": datetime.utcnow().isoformat(),
        }
        plan.agent_statuses = statuses
        plan.revision_count = max(plan.revision_count or 0, cycle)

        log_row = AgentExecutionLog(
            trip_id=trip_id,
            agent_name=agent_key,
            status=status,
            summary=summary,
            details=details or {},
            cycle=cycle,
        )
        db.add(log_row)
        db.commit()
    except Exception as exc:
        logger.warning("Failed persisting agent status for %s/%s: %s", trip_id, agent_key, exc)
        db.rollback()
    finally:
        db.close()


def _save_final_state_to_db(trip_id: str, final_state: Dict[str, Any]) -> None:
    """Persist completed LangGraph state (destinations, itinerary, budget, optimization) to SQLite."""
    db = SessionLocal()
    try:
        plan = db.query(TravelPlan).filter(TravelPlan.id == trip_id).first()
        if not plan:
            return

        req = final_state.get("requirements") or {}
        dest_info = final_state.get("destination_info") or {}
        weather = final_state.get("weather_info") or {}
        route_summary = final_state.get("route_summary") or {}
        opt = final_state.get("optimization_feedback") or {}
        rag = final_state.get("rag_context") or []
        final_plan = final_state.get("final_plan") or {}
        budget = final_state.get("budget_breakdown") or {}
        attractions = final_state.get("selected_attractions") or final_state.get("attractions") or []
        itinerary = final_state.get("itinerary") or []

        plan.title = final_plan.get("title") or f"{req.get('duration_days', 3)}-Day {req.get('destination', 'Trip')}"
        plan.origin = req.get("origin", plan.origin)
        plan.destination = dest_info.get("name", req.get("destination", plan.destination))
        plan.start_date = req.get("start_date")
        plan.end_date = req.get("end_date")
        plan.duration_days = int(req.get("duration_days", plan.duration_days))
        plan.travellers = int(req.get("travellers", plan.travellers))
        plan.budget_inr = float(req.get("budget_inr", plan.budget_inr))
        plan.travel_style = req.get("travel_style", plan.travel_style)
        plan.interests = req.get("interests", plan.interests)
        plan.transport_preference = req.get("transport_preference", plan.transport_preference)
        plan.accommodation_preference = req.get("accommodation_preference", plan.accommodation_preference)

        plan.status = "completed"
        plan.revision_count = int(final_state.get("revision_count", 0))
        plan.data_mode = dest_info.get("data_source", "hybrid")
        plan.destination_info = dest_info
        plan.weather_info = weather
        plan.route_summary = route_summary
        plan.optimization_feedback = opt
        plan.rag_insights = rag
        plan.final_plan = final_plan
        plan.error_message = None

        # Merge labels into agent_statuses
        statuses = dict(plan.agent_statuses or {})
        for key, label in AGENT_ORDER:
            if key in (final_state.get("agent_statuses") or {}):
                item = dict(final_state["agent_statuses"][key])
                item["label"] = label
                statuses[key] = item
        plan.agent_statuses = statuses

        # Replace child destinations
        db.query(DestinationRecord).filter(DestinationRecord.trip_id == trip_id).delete()
        for attr in attractions:
            db.add(
                DestinationRecord(
                    trip_id=trip_id,
                    name=attr["name"],
                    category=attr.get("category", "sightseeing"),
                    description=attr.get("description", ""),
                    latitude=float(attr["latitude"]),
                    longitude=float(attr["longitude"]),
                    estimated_duration_hours=float(attr.get("estimated_duration_hours", 1.5)),
                    estimated_entry_cost_inr=float(attr.get("estimated_entry_cost_inr", 0.0)),
                    opening_hours=attr.get("opening_hours"),
                    source=attr.get("source", "curated_fallback"),
                    is_essential=bool(attr.get("is_essential", False)),
                )
            )

        # Replace child activities
        db.query(ItineraryActivity).filter(ItineraryActivity.trip_id == trip_id).delete()
        for act in itinerary:
            db.add(
                ItineraryActivity(
                    trip_id=trip_id,
                    day_number=int(act["day_number"]),
                    order_index=int(act.get("order_index", 0)),
                    time_slot=act["time_slot"],
                    place_name=act["place_name"],
                    category=act.get("category", "sightseeing"),
                    activity_description=act["activity_description"],
                    estimated_duration_hours=float(act.get("estimated_duration_hours", 1.5)),
                    travel_distance_km=act.get("travel_distance_km"),
                    estimated_cost_inr=float(act.get("estimated_cost_inr", 0.0)),
                    latitude=act.get("latitude"),
                    longitude=act.get("longitude"),
                    notes=act.get("notes"),
                )
            )

        # Upsert budget breakdown
        existing_budget = db.query(BudgetBreakdown).filter(BudgetBreakdown.trip_id == trip_id).first()
        if existing_budget:
            db.delete(existing_budget)
            db.flush()
        db.add(
            BudgetBreakdown(
                trip_id=trip_id,
                user_budget_inr=float(budget.get("user_budget_inr", plan.budget_inr)),
                transportation_inr=float(budget.get("transportation_inr", 0.0)),
                accommodation_inr=float(budget.get("accommodation_inr", 0.0)),
                food_inr=float(budget.get("food_inr", 0.0)),
                activities_inr=float(budget.get("activities_inr", 0.0)),
                miscellaneous_inr=float(budget.get("miscellaneous_inr", 0.0)),
                total_estimated_inr=float(budget.get("total_estimated_inr", 0.0)),
                remaining_inr=float(budget.get("remaining_inr", 0.0)),
                within_budget=bool(budget.get("within_budget", True)),
                highest_category=budget.get("highest_category"),
                optimization_applied=bool(budget.get("optimization_applied", False)),
                alternatives=budget.get("alternatives", []),
                tier_used=budget.get("tier_used", "moderate"),
                disclaimer=budget.get("disclaimer", "All prices are estimates, not confirmed bookings."),
            )
        )

        db.commit()
    except Exception as exc:
        logger.exception("Failed saving completed trip %s", trip_id)
        db.rollback()
        raise exc
    finally:
        db.close()


def create_trip_record(raw_request: Dict[str, Any]) -> str:
    """Create initial TravelPlan row in SQLite and return trip_id."""
    trip_id = str(uuid.uuid4())
    db = SessionLocal()
    try:
        origin = raw_request.get("origin") or "Kochi"
        destination = raw_request.get("destination") or "Destination"
        plan = TravelPlan(
            id=trip_id,
            title=f"Planning {destination} Trip...",
            natural_language_prompt=raw_request.get("natural_language_prompt"),
            origin=origin,
            destination=destination,
            start_date=raw_request.get("start_date"),
            end_date=raw_request.get("end_date"),
            duration_days=int(raw_request.get("duration_days") or 3),
            travellers=int(raw_request.get("travellers") or 2),
            budget_inr=float(raw_request.get("budget_inr") or 10000.0),
            travel_style=raw_request.get("travel_style") or "moderate",
            interests=raw_request.get("interests") or [],
            transport_preference=raw_request.get("transport_preference") or "flexible",
            accommodation_preference=raw_request.get("accommodation_preference") or "mid-range",
            status="processing",
            agent_statuses=_default_agent_statuses(),
        )
        db.add(plan)
        db.commit()
        return trip_id
    finally:
        db.close()


async def execute_trip_pipeline(
    trip_id: str,
    raw_request: Dict[str, Any],
    preserve_essential_attractions: bool = True,
    custom_removed_places: Optional[List[str]] = None,
    custom_added_places: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Execute the full LangGraph multi-agent workflow and persist results."""

    def on_status(agent_key: str, status: str, summary: str, details: Dict[str, Any], cycle: int) -> None:
        _persist_agent_update(trip_id, agent_key, status, summary, details, cycle)

    initial_state = {
        "trip_id": trip_id,
        "raw_request": raw_request,
        "agent_statuses": _default_agent_statuses(),
        "execution_logs": [],
        "revision_count": 0,
        "max_revisions": 2,
        "preserve_essential_attractions": preserve_essential_attractions,
        "custom_removed_places": custom_removed_places or [],
        "custom_added_places": custom_added_places or [],
        "status_callback": on_status,
    }

    try:
        # Small yield so initial 'processing' HTTP response is visible when running in background
        await asyncio.sleep(0.05)
        final_state = await compiled_travel_graph.ainvoke(initial_state)
        _save_final_state_to_db(trip_id, final_state)
        return final_state
    except Exception as exc:
        logger.exception("LangGraph pipeline failed for trip %s", trip_id)
        db = SessionLocal()
        try:
            plan = db.query(TravelPlan).filter(TravelPlan.id == trip_id).first()
            if plan:
                plan.status = "failed"
                plan.error_message = str(exc)
                db.commit()
        finally:
            db.close()
        raise exc


def _parse_modification_prompt(prompt: str, current_plan: TravelPlan) -> Dict[str, Any]:
    """Extract modification directives (e.g. budget decreased to ₹7,000, keep essentials) from natural language."""
    parsed: Dict[str, Any] = {}
    if not prompt:
        return parsed
    lower = prompt.lower()

    m_budget = re.search(r"(?:₹|rs\.?|inr|to|budget(?:\s+is|\s+of)?)\s*([\d,]+(?:\.\d+)?)\s*(k)?", lower)
    if m_budget:
        val = float(m_budget.group(1).replace(",", ""))
        if m_budget.group(2) == "k":
            val *= 1000.0
        if val >= 500:
            parsed["new_budget_inr"] = val

    m_days = re.search(r"(\d+)\s*[-\s]*(?:day|days)\b", lower)
    if m_days:
        parsed["new_duration_days"] = max(1, min(21, int(m_days.group(1))))

    m_pax = re.search(r"(\d+)\s*(?:people|persons|travellers|travelers|adults)\b", lower)
    if m_pax:
        parsed["new_travellers"] = max(1, min(30, int(m_pax.group(1))))

    if "without removing" in lower or "keep" in lower or "important" in lower or "essential" in lower:
        parsed["preserve_essential_attractions"] = True

    return parsed


async def modify_trip_pipeline(modify_req: Dict[str, Any]) -> Dict[str, Any]:
    """Re-run multi-agent collaboration on an existing trip with updated constraints or custom edits."""
    trip_id = modify_req["trip_id"]
    db = SessionLocal()
    try:
        plan = db.query(TravelPlan).filter(TravelPlan.id == trip_id).first()
        if not plan:
            raise ValueError(f"Trip '{trip_id}' not found.")

        # Handle direct manual itinerary reordering/edits if provided without major constraint change
        if modify_req.get("updated_itinerary") is not None and not modify_req.get("new_budget_inr") and not modify_req.get("modification_prompt"):
            db.query(ItineraryActivity).filter(ItineraryActivity.trip_id == trip_id).delete()
            for idx, item in enumerate(modify_req["updated_itinerary"]):
                db.add(
                    ItineraryActivity(
                        trip_id=trip_id,
                        day_number=int(item["day_number"]),
                        order_index=int(item.get("order_index", idx)),
                        time_slot=item["time_slot"],
                        place_name=item["place_name"],
                        category=item.get("category", "sightseeing"),
                        activity_description=item["activity_description"],
                        estimated_duration_hours=float(item.get("estimated_duration_hours", 1.5)),
                        travel_distance_km=item.get("travel_distance_km"),
                        estimated_cost_inr=float(item.get("estimated_cost_inr", 0.0)),
                        latitude=item.get("latitude"),
                        longitude=item.get("longitude"),
                        notes=item.get("notes"),
                    )
                )
            db.commit()
            return {"trip_id": trip_id, "mode": "manual_itinerary_update"}

        nl_mods = _parse_modification_prompt(modify_req.get("modification_prompt") or "", plan)
        new_budget = float(modify_req.get("new_budget_inr") or nl_mods.get("new_budget_inr") or plan.budget_inr)
        new_days = int(modify_req.get("new_duration_days") or nl_mods.get("new_duration_days") or plan.duration_days)
        new_pax = int(modify_req.get("new_travellers") or nl_mods.get("new_travellers") or plan.travellers)
        new_style = modify_req.get("new_travel_style") or ("budget" if new_budget < plan.budget_inr else plan.travel_style)
        new_transport = modify_req.get("new_transport_preference") or plan.transport_preference
        new_accommodation = modify_req.get("new_accommodation_preference") or plan.accommodation_preference
        preserve_essential = bool(
            modify_req.get("preserve_essential_attractions", True)
            or nl_mods.get("preserve_essential_attractions", True)
        )

        raw_request = {
            "natural_language_prompt": modify_req.get("modification_prompt") or None,
            "origin": plan.origin,
            "destination": plan.destination,
            "start_date": plan.start_date,
            "end_date": plan.end_date,
            "duration_days": new_days,
            "travellers": new_pax,
            "budget_inr": new_budget,
            "travel_style": new_style,
            "interests": list(plan.interests or []),
            "transport_preference": new_transport,
            "accommodation_preference": new_accommodation,
            "request_alternatives": bool(modify_req.get("request_alternatives", False)),
        }

        plan.status = "processing"
        plan.budget_inr = new_budget
        plan.duration_days = new_days
        plan.travellers = new_pax
        plan.agent_statuses = _default_agent_statuses()
        db.commit()
    finally:
        db.close()

    return await execute_trip_pipeline(
        trip_id=trip_id,
        raw_request=raw_request,
        preserve_essential_attractions=preserve_essential,
        custom_removed_places=modify_req.get("remove_places") or [],
        custom_added_places=modify_req.get("add_places") or [],
    )
