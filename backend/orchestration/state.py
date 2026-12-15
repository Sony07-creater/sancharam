from typing import Any, Callable, Dict, List, Optional, TypedDict


class TravelPlanningState(TypedDict, total=False):
    trip_id: str
    raw_request: Dict[str, Any]
    requirements: Dict[str, Any]
    requirement_warnings: List[str]
    origin_coords: Dict[str, Any]
    intercity_route: Dict[str, Any]
    destination_info: Dict[str, Any]
    attractions: List[Dict[str, Any]]
    selected_attractions: List[Dict[str, Any]]
    dropped_attractions: List[Dict[str, Any]]
    weather_info: Dict[str, Any]
    rag_context: List[Dict[str, Any]]
    budget_breakdown: Dict[str, Any]
    itinerary: List[Dict[str, Any]]
    route_summary: Dict[str, Any]
    optimization_feedback: Dict[str, Any]
    final_plan: Dict[str, Any]
    agent_statuses: Dict[str, Dict[str, Any]]
    revision_count: int
    max_revisions: int
    revision_target: str  # "approved" | "revise_budget" | "revise_itinerary"
    preserve_essential_attractions: bool
    force_budget_recheck: bool
    custom_removed_places: List[str]
    custom_added_places: List[str]
    execution_logs: List[Dict[str, Any]]
    status_callback: Optional[Callable[[str, str, str, Dict[str, Any], int], None]]
