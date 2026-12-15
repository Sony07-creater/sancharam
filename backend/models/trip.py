import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, DateTime, Text, ForeignKey, JSON, Boolean
from sqlalchemy.orm import relationship
from database import Base


class TravelPlan(Base):
    """Core saved travel plan record."""

    __tablename__ = "travel_plans"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    title = Column(String(200), nullable=False)
    natural_language_prompt = Column(Text, nullable=True)

    # Core structured requirements
    origin = Column(String(120), nullable=False)
    destination = Column(String(120), nullable=False)
    start_date = Column(String(20), nullable=True)
    end_date = Column(String(20), nullable=True)
    duration_days = Column(Integer, nullable=False, default=3)
    travellers = Column(Integer, nullable=False, default=2)
    budget_inr = Column(Float, nullable=False, default=10000.0)
    travel_style = Column(String(40), nullable=False, default="moderate")
    interests = Column(JSON, default=list)
    transport_preference = Column(String(60), default="flexible")
    accommodation_preference = Column(String(60), default="budget-friendly")

    # Execution & result payloads
    status = Column(String(40), nullable=False, default="pending")  # pending | processing | completed | failed
    revision_count = Column(Integer, nullable=False, default=0)
    data_mode = Column(String(40), default="hybrid")
    destination_info = Column(JSON, default=dict)
    weather_info = Column(JSON, default=dict)
    route_summary = Column(JSON, default=dict)
    optimization_feedback = Column(JSON, default=dict)
    rag_insights = Column(JSON, default=list)
    final_plan = Column(JSON, default=dict)
    agent_statuses = Column(JSON, default=dict)
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="travel_plans")
    destinations = relationship("DestinationRecord", back_populates="travel_plan", cascade="all, delete-orphan")
    activities = relationship("ItineraryActivity", back_populates="travel_plan", cascade="all, delete-orphan")
    budget_breakdown = relationship("BudgetBreakdown", back_populates="travel_plan", uselist=False, cascade="all, delete-orphan")
    agent_logs = relationship("AgentExecutionLog", back_populates="travel_plan", cascade="all, delete-orphan")


class DestinationRecord(Base):
    """Recommended destinations & attractions linked to a travel plan."""

    __tablename__ = "destinations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    trip_id = Column(String(36), ForeignKey("travel_plans.id"), nullable=False)
    name = Column(String(160), nullable=False)
    category = Column(String(60), nullable=False)  # sightseeing | adventure | nature | food | culture
    description = Column(Text, nullable=True)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    estimated_duration_hours = Column(Float, default=1.5)
    estimated_entry_cost_inr = Column(Float, default=0.0)
    opening_hours = Column(String(120), nullable=True)
    source = Column(String(40), default="curated_fallback")  # live_api | curated_fallback | rag_knowledge
    is_essential = Column(Boolean, default=False)

    travel_plan = relationship("TravelPlan", back_populates="destinations")


class ItineraryActivity(Base):
    """Individual day-wise scheduled activity."""

    __tablename__ = "itinerary_activities"

    id = Column(Integer, primary_key=True, autoincrement=True)
    trip_id = Column(String(36), ForeignKey("travel_plans.id"), nullable=False)
    day_number = Column(Integer, nullable=False)
    order_index = Column(Integer, nullable=False, default=0)
    time_slot = Column(String(40), nullable=False)
    place_name = Column(String(160), nullable=False)
    category = Column(String(60), default="sightseeing")
    activity_description = Column(Text, nullable=False)
    estimated_duration_hours = Column(Float, default=1.5)
    travel_distance_km = Column(Float, nullable=True)
    estimated_cost_inr = Column(Float, default=0.0)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    notes = Column(Text, nullable=True)

    travel_plan = relationship("TravelPlan", back_populates="activities")


class BudgetBreakdown(Base):
    """Deterministic budget breakdown for a travel plan."""

    __tablename__ = "budget_breakdowns"

    id = Column(Integer, primary_key=True, autoincrement=True)
    trip_id = Column(String(36), ForeignKey("travel_plans.id"), nullable=False, unique=True)
    user_budget_inr = Column(Float, nullable=False)
    transportation_inr = Column(Float, nullable=False, default=0.0)
    accommodation_inr = Column(Float, nullable=False, default=0.0)
    food_inr = Column(Float, nullable=False, default=0.0)
    activities_inr = Column(Float, nullable=False, default=0.0)
    miscellaneous_inr = Column(Float, nullable=False, default=0.0)
    total_estimated_inr = Column(Float, nullable=False, default=0.0)
    remaining_inr = Column(Float, nullable=False, default=0.0)
    within_budget = Column(Boolean, default=True)
    highest_category = Column(String(60), nullable=True)
    optimization_applied = Column(Boolean, default=False)
    alternatives = Column(JSON, default=list)
    tier_used = Column(String(60), default="moderate")
    disclaimer = Column(String(255), default="All prices are estimates for planning only, not confirmed bookings.")

    travel_plan = relationship("TravelPlan", back_populates="budget_breakdown")


class AgentExecutionLog(Base):
    """Per-agent status & execution logs for live frontend tracking."""

    __tablename__ = "agent_execution_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    trip_id = Column(String(36), ForeignKey("travel_plans.id"), nullable=False)
    agent_name = Column(String(80), nullable=False)
    status = Column(String(40), nullable=False, default="pending")  # pending | processing | completed | revision_required
    summary = Column(Text, nullable=True)
    details = Column(JSON, default=dict)
    cycle = Column(Integer, default=0)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    travel_plan = relationship("TravelPlan", back_populates="agent_logs")
