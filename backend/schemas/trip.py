from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class TripGenerateRequest(BaseModel):
    natural_language_prompt: Optional[str] = Field(
        default=None,
        description="Optional natural-language travel request (e.g., 'Plan a 3-day trip to Munnar from Kochi for 2 people under ₹10,000')",
    )
    origin: Optional[str] = Field(default="Kochi", description="Starting location")
    destination: Optional[str] = Field(default=None, description="Destination or preferred region")
    start_date: Optional[str] = Field(default=None, description="ISO date YYYY-MM-DD")
    end_date: Optional[str] = Field(default=None, description="ISO date YYYY-MM-DD")
    duration_days: Optional[int] = Field(default=None, ge=1, le=21)
    travellers: Optional[int] = Field(default=2, ge=1, le=30)
    budget_inr: Optional[float] = Field(default=15000.0, gt=0)
    travel_style: Optional[str] = Field(default="moderate", description="budget | moderate | luxury")
    interests: List[str] = Field(default_factory=list)
    transport_preference: Optional[str] = Field(default="flexible")
    accommodation_preference: Optional[str] = Field(default="mid-range")
    sync: bool = Field(default=False, description="If true, waits until the LangGraph pipeline finishes before returning")


class ItineraryActivityEdit(BaseModel):
    day_number: int = Field(ge=1)
    order_index: int = Field(ge=0, default=0)
    time_slot: str
    place_name: str
    category: str = "sightseeing"
    activity_description: str
    estimated_duration_hours: float = 1.5
    travel_distance_km: Optional[float] = None
    estimated_cost_inr: float = 0.0
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    notes: Optional[str] = None


class TripModifyRequest(BaseModel):
    trip_id: str
    modification_prompt: Optional[str] = Field(
        default=None,
        description="Natural language change request, e.g. 'My budget has decreased to ₹7,000. Modify the trip without removing the most important attractions.'",
    )
    new_budget_inr: Optional[float] = Field(default=None, gt=0)
    new_duration_days: Optional[int] = Field(default=None, ge=1, le=21)
    new_travellers: Optional[int] = Field(default=None, ge=1, le=30)
    new_travel_style: Optional[str] = None
    new_transport_preference: Optional[str] = None
    new_accommodation_preference: Optional[str] = None
    remove_places: List[str] = Field(default_factory=list)
    add_places: List[str] = Field(default_factory=list)
    preserve_essential_attractions: bool = True
    request_alternatives: bool = False
    updated_itinerary: Optional[List[ItineraryActivityEdit]] = None
    sync: bool = False


class ItineraryActivitySchema(BaseModel):
    id: Optional[int] = None
    day_number: int
    order_index: int = 0
    time_slot: str
    place_name: str
    category: str = "sightseeing"
    activity_description: str
    estimated_duration_hours: float = 1.5
    travel_distance_km: Optional[float] = None
    estimated_cost_inr: float = 0.0
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    notes: Optional[str] = None


class BudgetBreakdownSchema(BaseModel):
    user_budget_inr: float
    transportation_inr: float
    accommodation_inr: float
    food_inr: float
    activities_inr: float
    miscellaneous_inr: float
    total_estimated_inr: float
    remaining_inr: float
    within_budget: bool
    highest_category: Optional[str] = None
    optimization_applied: bool = False
    alternatives: List[Dict[str, Any]] = Field(default_factory=list)
    tier_used: str = "moderate"
    disclaimer: str = "All prices are estimates for planning only, not confirmed bookings."


class DestinationItemSchema(BaseModel):
    name: str
    category: str
    description: Optional[str] = None
    latitude: float
    longitude: float
    estimated_duration_hours: float = 1.5
    estimated_entry_cost_inr: float = 0.0
    opening_hours: Optional[str] = None
    source: str = "curated_fallback"
    is_essential: bool = False


class TripResponse(BaseModel):
    trip_id: str
    title: str
    status: str
    origin: str
    destination: str
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    duration_days: int
    travellers: int
    budget_inr: float
    travel_style: str
    interests: List[str] = Field(default_factory=list)
    transport_preference: str
    accommodation_preference: str
    revision_count: int = 0
    data_mode: str = "hybrid"
    destination_info: Dict[str, Any] = Field(default_factory=dict)
    weather_info: Dict[str, Any] = Field(default_factory=dict)
    route_summary: Dict[str, Any] = Field(default_factory=dict)
    optimization_feedback: Dict[str, Any] = Field(default_factory=dict)
    rag_insights: List[Dict[str, Any]] = Field(default_factory=list)
    final_plan: Dict[str, Any] = Field(default_factory=dict)
    agent_statuses: Dict[str, Any] = Field(default_factory=dict)
    destinations: List[DestinationItemSchema] = Field(default_factory=list)
    itinerary: List[ItineraryActivitySchema] = Field(default_factory=list)
    budget_breakdown: Optional[BudgetBreakdownSchema] = None
    error_message: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class TripSummaryItem(BaseModel):
    trip_id: str
    title: str
    origin: str
    destination: str
    duration_days: int
    travellers: int
    budget_inr: float
    total_estimated_inr: Optional[float] = None
    status: str
    created_at: datetime
