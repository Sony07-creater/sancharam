from datetime import datetime
from typing import Any, Dict
from orchestration.state import TravelPlanningState


def emit_agent_status(
    state: TravelPlanningState,
    agent_key: str,
    status: str,
    summary: str,
    details: Dict[str, Any] | None = None,
    cycle: int | None = None,
) -> Dict[str, Any]:
    """Update shared state agent_statuses, execution_logs, and invoke live callback if attached."""
    rev = cycle if cycle is not None else int(state.get("revision_count", 0))
    payload_details = details or {}
    statuses = dict(state.get("agent_statuses") or {})
    statuses[agent_key] = {
        "agent_name": agent_key,
        "status": status,
        "summary": summary,
        "details": payload_details,
        "cycle": rev,
        "updated_at": datetime.utcnow().isoformat(),
    }
    logs = list(state.get("execution_logs") or [])
    logs.append(
        {
            "timestamp": datetime.utcnow().isoformat(),
            "agent_name": agent_key,
            "status": status,
            "summary": summary,
            "cycle": rev,
        }
    )

    cb = state.get("status_callback")
    if callable(cb):
        try:
            cb(agent_key, status, summary, payload_details, rev)
        except Exception:
            pass

    return {"agent_statuses": statuses, "execution_logs": logs}
