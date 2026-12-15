from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models.trip import AgentExecutionLog, TravelPlan
from orchestration.runner import AGENT_ORDER
from schemas.agent import AgentStatusResponse, AgentStepInfo

router = APIRouter(prefix="/api/agents", tags=["Agents"])


@router.get("/status/{trip_id}", response_model=AgentStatusResponse)
def get_agent_status(trip_id: str, db: Session = Depends(get_db)):
    """Retrieve real-time execution status and logs for all five Sancharam agents."""
    plan = db.query(TravelPlan).filter(TravelPlan.id == trip_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail=f"Travel plan '{trip_id}' not found.")

    statuses = plan.agent_statuses or {}
    agents = []
    current_agent = None

    for key, label in AGENT_ORDER:
        item = statuses.get(key, {})
        st = item.get("status", "pending")
        if st in ("processing", "revision_required"):
            current_agent = key
        agents.append(
            AgentStepInfo(
                agent_name=key,
                label=item.get("label", label),
                status=st,
                summary=item.get("summary", ""),
                details=item.get("details", {}),
                cycle=int(item.get("cycle", 0)),
                updated_at=item.get("updated_at"),
            )
        )

    logs_rows = (
        db.query(AgentExecutionLog)
        .filter(AgentExecutionLog.trip_id == trip_id)
        .order_by(AgentExecutionLog.id.asc())
        .all()
    )
    logs = [
        {
            "id": row.id,
            "agent_name": row.agent_name,
            "status": row.status,
            "summary": row.summary,
            "cycle": row.cycle,
            "updated_at": row.updated_at.isoformat() if row.updated_at else None,
        }
        for row in logs_rows
    ]

    return AgentStatusResponse(
        trip_id=plan.id,
        trip_status=plan.status,
        current_agent=current_agent,
        revision_count=plan.revision_count or 0,
        max_revisions=2,
        agents=agents,
        logs=logs,
        error_message=plan.error_message,
    )
