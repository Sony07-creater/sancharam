from langgraph.graph import END, START, StateGraph
from agents import (
    run_budget_agent,
    run_destination_agent,
    run_itinerary_agent,
    run_optimization_agent,
    run_requirement_agent,
)
from orchestration.state import TravelPlanningState


def _route_after_optimization(state: TravelPlanningState) -> str:
    """Conditional edge controlling revision cycles (hard limit: max 2 cycles)."""
    revision_count = int(state.get("revision_count", 0))
    max_revisions = int(state.get("max_revisions", 2))
    target = state.get("revision_target", "approved")

    if revision_count > max_revisions:
        return END
    if target == "revise_budget":
        return "budget_agent"
    if target == "revise_itinerary":
        return "itinerary_agent"
    return END


def build_travel_graph():
    """Construct and compile the Sancharam LangGraph multi-agent workflow."""
    graph = StateGraph(TravelPlanningState)

    graph.add_node("requirement_agent", run_requirement_agent)
    graph.add_node("destination_agent", run_destination_agent)
    graph.add_node("budget_agent", run_budget_agent)
    graph.add_node("itinerary_agent", run_itinerary_agent)
    graph.add_node("optimization_agent", run_optimization_agent)

    graph.add_edge(START, "requirement_agent")
    graph.add_edge("requirement_agent", "destination_agent")
    graph.add_edge("destination_agent", "budget_agent")
    graph.add_edge("budget_agent", "itinerary_agent")
    graph.add_edge("itinerary_agent", "optimization_agent")

    graph.add_conditional_edges(
        "optimization_agent",
        _route_after_optimization,
        {
            "budget_agent": "budget_agent",
            "itinerary_agent": "itinerary_agent",
            END: END,
        },
    )

    return graph.compile()


compiled_travel_graph = build_travel_graph()
