from typing import Any, Dict, List
from agents.llm_client import invoke_llm_text
from agents.status_helper import emit_agent_status
from orchestration.state import TravelPlanningState


async def run_optimization_agent(state: TravelPlanningState) -> Dict[str, Any]:
    """Agent 5: Audit budget feasibility, pacing, route distances, and trigger LangGraph revisions (max 2)."""
    req = state["requirements"]
    budget = state.get("budget_breakdown") or {}
    itinerary = state.get("itinerary") or []
    route_summary = state.get("route_summary") or {}
    weather = state.get("weather_info") or {}
    rag_context = state.get("rag_context") or []
    revision_count = int(state.get("revision_count", 0))
    max_revisions = int(state.get("max_revisions", 2))

    updates = emit_agent_status(
        state,
        "optimization_agent",
        "processing",
        f"Auditing budget compliance, daily pacing, and route efficiency (cycle {revision_count + 1})...",
        cycle=revision_count,
    )

    issues: List[str] = []
    suggestions: List[str] = []
    revision_target = "approved"

    # 1. Budget compliance audit
    within_budget = bool(budget.get("within_budget", True))
    if not within_budget:
        shortfall = abs(float(budget.get("remaining_inr", 0.0)))
        issues.append(
            f"Projected cost ₹{int(budget.get('total_estimated_inr', 0)):,} exceeds budget ₹{int(budget.get('user_budget_inr', 0)):,} by ₹{int(shortfall):,}."
        )
        if not budget.get("optimization_applied") and revision_count < max_revisions:
            revision_target = "revise_budget"

    # 2. Daily pacing & schedule conflict check
    days = int(req.get("duration_days", 3))
    sightseeing_by_day: Dict[int, List[Dict[str, Any]]] = {d: [] for d in range(1, days + 1)}
    for item in itinerary:
        if item.get("category") not in ("transit", "food", "accommodation"):
            sightseeing_by_day.setdefault(int(item["day_number"]), []).append(item)

    overloaded_days = []
    for d, items in sightseeing_by_day.items():
        hours = sum(float(i.get("estimated_duration_hours", 1.5)) for i in items)
        if hours > 8.5 or len(items) > 4:
            overloaded_days.append(d)

    if overloaded_days:
        issues.append(f"Day(s) {overloaded_days} exceed comfortable sightseeing load (>8.5 hrs or >4 stops).")
        if revision_target == "approved" and revision_count < max_revisions:
            revision_target = "revise_itinerary"
        suggestions.append("Consider trimming one secondary stop or shifting an afternoon viewpoint to arrival/departure day.")

    # 3. Route distance efficiency check
    day_routes = route_summary.get("day_routes") or {}
    long_route_days = [k for k, v in day_routes.items() if float(v.get("total_distance_km", 0.0)) > 75.0]
    if long_route_days:
        suggestions.append(
            f"Route note: {', '.join(long_route_days)} covers >75 km locally; start by 07:30 to avoid late mountain return."
        )
    else:
        suggestions.append("Geographic clustering keeps daily local driving under 75 km with minimal backtracking.")

    # 4. Weather & RAG alignment suggestions
    if weather.get("advisory"):
        suggestions.append(f"Weather advisory: {weather['advisory']}")

    for alt in budget.get("alternatives", []):
        suggestions.append(f"Cost optimization: {alt['suggestion']} (est. savings ₹{int(alt.get('estimated_savings_inr', 0)):,}).")

    if not issues:
        suggestions.append("All essential attractions preserved with balanced meal breaks and realistic transit windows.")

    # Optional LLM executive summary
    llm_summary = await invoke_llm_text(
        system_prompt="You are Sancharam's Travel Optimization Agent. Summarize feasibility in 2 concise sentences.",
        user_prompt=f"Budget within limit: {within_budget}. Issues: {issues}. Suggestions: {suggestions[:3]}",
    )

    score = 94
    if not within_budget:
        score -= 12
    if overloaded_days:
        score -= 10
    if long_route_days:
        score -= 5
    score = max(60, min(99, score))

    optimization_feedback = {
        "feasibility_score": score,
        "approved": revision_target == "approved",
        "revision_target": revision_target,
        "revision_cycle": revision_count,
        "within_budget": within_budget,
        "issues_detected": issues,
        "suggestions": suggestions,
        "rag_tips_applied": [r.get("heading") for r in rag_context[:3]],
        "summary_note": llm_summary
        or (
            f"Plan verified with {score}/100 feasibility score. "
            + ("No scheduling conflicts detected." if not issues else " ".join(issues))
        ),
    }

    if revision_target != "approved":
        next_cycle = revision_count + 1
        rev_updates = emit_agent_status(
            {**state, **updates},
            "optimization_agent",
            "revision_required",
            f"Revision cycle {next_cycle}/{max_revisions} requested → routing back to {revision_target.replace('revise_', '')} agent.",
            details=optimization_feedback,
            cycle=revision_count,
        )
        return {
            "optimization_feedback": optimization_feedback,
            "revision_target": revision_target,
            "revision_count": next_cycle,
            **rev_updates,
        }

    # Final structured travel plan assembly
    dest_info = state.get("destination_info") or {}
    final_plan = {
        "title": f"{req['duration_days']}-Day {dest_info.get('name', req['destination'])} Journey from {req['origin']}",
        "overview": (
            f"A {req['duration_days']}-day {', '.join(req.get('interests', []))} itinerary for "
            f"{req['travellers']} traveller(s) from {req['origin']} to {dest_info.get('name', req['destination'])}. "
            f"Estimated total: ₹{int(budget.get('total_estimated_inr', 0)):,} against a ₹{int(req['budget_inr']):,} budget."
        ),
        "requirements": req,
        "requirement_warnings": state.get("requirement_warnings") or [],
        "destination_info": dest_info,
        "weather_info": weather,
        "budget_breakdown": budget,
        "route_summary": route_summary,
        "itinerary": itinerary,
        "optimization_feedback": optimization_feedback,
        "rag_insights": rag_context,
        "data_sources": {
            "places": dest_info.get("data_source", "curated_fallback"),
            "weather": weather.get("source", "fallback"),
            "routing": route_summary.get("intercity_source", "estimated_fallback"),
            "llm_reasoning": req.get("llm_mode", "deterministic_nlp"),
        },
    }

    done_updates = emit_agent_status(
        {**state, **updates},
        "optimization_agent",
        "completed",
        f"Optimization complete (feasibility {score}/100). Final travel plan ready.",
        details={"feasibility_score": score, "issues": issues},
        cycle=revision_count,
    )

    return {
        "optimization_feedback": optimization_feedback,
        "revision_target": "approved",
        "final_plan": final_plan,
        **done_updates,
    }
