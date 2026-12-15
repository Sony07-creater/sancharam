import asyncio
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models.trip import TravelPlan
from orchestration.runner import create_trip_record, execute_trip_pipeline, modify_trip_pipeline
from schemas.trip import (
    BudgetBreakdownSchema,
    DestinationItemSchema,
    ItineraryActivitySchema,
    TripGenerateRequest,
    TripModifyRequest,
    TripResponse,
    TripSummaryItem,
)

router = APIRouter(prefix="/api/trips", tags=["Trips"])


def _serialize_trip(plan: TravelPlan) -> TripResponse:
    destinations = [
        DestinationItemSchema(
            name=d.name,
            category=d.category,
            description=d.description,
            latitude=d.latitude,
            longitude=d.longitude,
            estimated_duration_hours=d.estimated_duration_hours,
            estimated_entry_cost_inr=d.estimated_entry_cost_inr,
            opening_hours=d.opening_hours,
            source=d.source,
            is_essential=d.is_essential,
        )
        for d in plan.destinations
    ]

    activities = sorted(plan.activities, key=lambda a: (a.day_number, a.order_index))
    itinerary = [
        ItineraryActivitySchema(
            id=a.id,
            day_number=a.day_number,
            order_index=a.order_index,
            time_slot=a.time_slot,
            place_name=a.place_name,
            category=a.category,
            activity_description=a.activity_description,
            estimated_duration_hours=a.estimated_duration_hours,
            travel_distance_km=a.travel_distance_km,
            estimated_cost_inr=a.estimated_cost_inr,
            latitude=a.latitude,
            longitude=a.longitude,
            notes=a.notes,
        )
        for a in activities
    ]

    budget_schema = None
    if plan.budget_breakdown:
        b = plan.budget_breakdown
        budget_schema = BudgetBreakdownSchema(
            user_budget_inr=b.user_budget_inr,
            transportation_inr=b.transportation_inr,
            accommodation_inr=b.accommodation_inr,
            food_inr=b.food_inr,
            activities_inr=b.activities_inr,
            miscellaneous_inr=b.miscellaneous_inr,
            total_estimated_inr=b.total_estimated_inr,
            remaining_inr=b.remaining_inr,
            within_budget=b.within_budget,
            highest_category=b.highest_category,
            optimization_applied=b.optimization_applied,
            alternatives=b.alternatives or [],
            tier_used=b.tier_used,
            disclaimer=b.disclaimer,
        )

    return TripResponse(
        trip_id=plan.id,
        title=plan.title,
        status=plan.status,
        origin=plan.origin,
        destination=plan.destination,
        start_date=plan.start_date,
        end_date=plan.end_date,
        duration_days=plan.duration_days,
        travellers=plan.travellers,
        budget_inr=plan.budget_inr,
        travel_style=plan.travel_style,
        interests=plan.interests or [],
        transport_preference=plan.transport_preference,
        accommodation_preference=plan.accommodation_preference,
        revision_count=plan.revision_count,
        data_mode=plan.data_mode,
        destination_info=plan.destination_info or {},
        weather_info=plan.weather_info or {},
        route_summary=plan.route_summary or {},
        optimization_feedback=plan.optimization_feedback or {},
        rag_insights=plan.rag_insights or [],
        final_plan=plan.final_plan or {},
        agent_statuses=plan.agent_statuses or {},
        destinations=destinations,
        itinerary=itinerary,
        budget_breakdown=budget_schema,
        error_message=plan.error_message,
        created_at=plan.created_at,
        updated_at=plan.updated_at,
    )


@router.post("/generate", response_model=TripResponse)
async def generate_trip(request: TripGenerateRequest, db: Session = Depends(get_db)):
    """Initiate LangGraph multi-agent travel planning workflow."""
    raw_req = request.model_dump()
    if not raw_req.get("natural_language_prompt") and not raw_req.get("destination"):
        raise HTTPException(
            status_code=422,
            detail="Please provide either a destination or a natural language travel request.",
        )

    trip_id = create_trip_record(raw_req)

    if request.sync:
        await execute_trip_pipeline(trip_id, raw_req)
    else:
        asyncio.create_task(execute_trip_pipeline(trip_id, raw_req))

    plan = db.query(TravelPlan).filter(TravelPlan.id == trip_id).first()
    return _serialize_trip(plan)


@router.post("/modify", response_model=TripResponse)
async def modify_trip(request: TripModifyRequest, db: Session = Depends(get_db)):
    """Modify an existing trip and re-invoke relevant LangGraph agents."""
    plan = db.query(TravelPlan).filter(TravelPlan.id == request.trip_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail=f"Travel plan '{request.trip_id}' not found.")

    mod_payload = request.model_dump()
    if request.sync or (
        request.updated_itinerary is not None
        and not request.new_budget_inr
        and not request.modification_prompt
    ):
        await modify_trip_pipeline(mod_payload)
    else:
        asyncio.create_task(modify_trip_pipeline(mod_payload))

    db.expire_all()
    updated = db.query(TravelPlan).filter(TravelPlan.id == request.trip_id).first()
    return _serialize_trip(updated)


@router.get("", response_model=List[TripSummaryItem])
def list_trips(db: Session = Depends(get_db)):
    """List saved travel plans ordered by most recent."""
    plans = db.query(TravelPlan).order_by(TravelPlan.created_at.desc()).limit(50).all()
    return [
        TripSummaryItem(
            trip_id=p.id,
            title=p.title,
            origin=p.origin,
            destination=p.destination,
            duration_days=p.duration_days,
            travellers=p.travellers,
            budget_inr=p.budget_inr,
            total_estimated_inr=p.budget_breakdown.total_estimated_inr if p.budget_breakdown else None,
            status=p.status,
            created_at=p.created_at,
        )
        for p in plans
    ]


@router.get("/{trip_id}", response_model=TripResponse)
def get_trip(trip_id: str, db: Session = Depends(get_db)):
    """Retrieve a full saved travel plan by ID."""
    plan = db.query(TravelPlan).filter(TravelPlan.id == trip_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail=f"Travel plan '{trip_id}' not found.")
    return _serialize_trip(plan)


@router.delete("/{trip_id}")
def delete_trip(trip_id: str, db: Session = Depends(get_db)):
    """Delete a saved travel plan."""
    plan = db.query(TravelPlan).filter(TravelPlan.id == trip_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail=f"Travel plan '{trip_id}' not found.")
    db.delete(plan)
    db.commit()
    return {"deleted": True, "trip_id": trip_id}
