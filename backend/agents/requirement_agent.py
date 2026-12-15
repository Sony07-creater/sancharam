import re
from datetime import datetime
from typing import Any, Dict, List
from agents.llm_client import invoke_llm_json
from agents.status_helper import emit_agent_status
from config import get_settings
from orchestration.state import TravelPlanningState
from utils.fallbacks import CURATED_DESTINATIONS, ORIGIN_HUBS
from utils.helpers import normalize_interests


KNOWN_PLACES = sorted(
    set(list(CURATED_DESTINATIONS.keys()) + list(ORIGIN_HUBS.keys()) + ["shimla", "darjeeling", "rishikesh", "udaipur", "kodaikanal", "varkala"]),
    key=len,
    reverse=True,
)


def _extract_from_natural_language(prompt: str) -> Dict[str, Any]:
    """Deterministic NLP extractor for travel requests when LLM is off or as validation baseline."""
    text = prompt.strip()
    lower = text.lower()
    extracted: Dict[str, Any] = {}

    # Duration: "3-day", "4 days", "for 5 nights"
    m_days = re.search(r"(\d+)\s*[-\s]*(?:day|days)\b", lower)
    if m_days:
        extracted["duration_days"] = max(1, min(21, int(m_days.group(1))))
    else:
        m_nights = re.search(r"(\d+)\s*[-\s]*(?:night|nights)\b", lower)
        if m_nights:
            extracted["duration_days"] = max(2, min(21, int(m_nights.group(1)) + 1))

    # Travellers: "for 2 people", "3 adults", "solo", "couple", "family of 4"
    m_pax = re.search(r"(?:for\s+)?(\d+)\s*(?:people|persons|travellers|travelers|pax|adults|friends|members)\b", lower)
    if m_pax:
        extracted["travellers"] = max(1, min(30, int(m_pax.group(1))))
    elif "solo" in lower:
        extracted["travellers"] = 1
    elif "couple" in lower:
        extracted["travellers"] = 2

    # Budget: "₹10,000", "Rs 15000", "INR 7,000", "under 10000", "10k"
    m_budget = re.search(
        r"(?:₹|rs\.?|inr|budget(?:\s+of|\s+decreased\s+to|\s+is|\s+to)?|under|within)\s*([\d,]+(?:\.\d+)?)\s*(k)?",
        lower,
    )
    if m_budget:
        num_str = m_budget.group(1).replace(",", "")
        if num_str:
            val = float(num_str)
            if m_budget.group(2) == "k":
                val *= 1000.0
            if val >= 500:
                extracted["budget_inr"] = val

    # Origin & destination ("to Munnar from Kochi" or "from Kochi to Munnar")
    m_from_to = re.search(r"\bfrom\s+([a-zA-Z\s]{2,25}?)\s+to\s+([a-zA-Z\s]{2,25}?)(?:\s+for|\s+with|\s+under|[.,]|$)", lower)
    m_to_from = re.search(r"\bto\s+([a-zA-Z\s]{2,25}?)\s+from\s+([a-zA-Z\s]{2,25}?)(?:\s+for|\s+with|\s+under|[.,]|$)", lower)
    if m_to_from:
        extracted["destination"] = m_to_from.group(1).strip().title()
        extracted["origin"] = m_to_from.group(2).strip().title()
    elif m_from_to:
        extracted["origin"] = m_from_to.group(1).strip().title()
        extracted["destination"] = m_from_to.group(2).strip().title()
    else:
        for place in KNOWN_PLACES:
            if re.search(rf"\bfrom\s+{re.escape(place)}\b", lower):
                extracted["origin"] = place.title()
            elif re.search(rf"\bto\s+{re.escape(place)}\b", lower) or re.search(rf"\b{re.escape(place)}\b", lower):
                if "destination" not in extracted:
                    extracted["destination"] = place.title()

    # Travel style
    if "luxury" in lower or "premium" in lower or "resort" in lower:
        extracted["travel_style"] = "luxury"
    elif "budget" in lower or "cheap" in lower or "backpack" in lower or "economical" in lower:
        extracted["travel_style"] = "budget"

    # Transport preference
    if "bus" in lower or "ksrtc" in lower:
        extracted["transport_preference"] = "bus"
    elif "train" in lower or "rail" in lower:
        extracted["transport_preference"] = "train"
    elif "cab" in lower or "car" in lower or "taxi" in lower:
        extracted["transport_preference"] = "cab"

    # Interests
    interest_keywords = [
        "nature", "adventure", "sightseeing", "beaches", "beach", "culture",
        "historical", "history", "food", "shopping", "wildlife", "trekking", "tea", "hills",
    ]
    found_interests = [kw for kw in interest_keywords if re.search(rf"\b{kw}\b", lower)]
    if found_interests:
        extracted["interests"] = normalize_interests(found_interests)

    return extracted


async def run_requirement_agent(state: TravelPlanningState) -> Dict[str, Any]:
    """Agent 1: Analyze user requirements from natural language and structured inputs."""
    updates = emit_agent_status(
        state,
        "requirement_agent",
        "processing",
        "Analyzing user prompt, validating dates, travellers, budget, and detecting constraints...",
    )
    raw = dict(state.get("raw_request") or {})
    nl_prompt = (raw.get("natural_language_prompt") or "").strip()

    nl_parsed: Dict[str, Any] = {}
    llm_used = False
    if nl_prompt:
        nl_parsed = _extract_from_natural_language(nl_prompt)
        llm_data = await invoke_llm_json(
            system_prompt=(
                "You are the Travel Requirement Analysis Agent in Sancharam. "
                "Extract structured JSON with keys: origin, destination, duration_days (int), "
                "travellers (int), budget_inr (float), travel_style ('budget'|'moderate'|'luxury'), "
                "interests (list of strings), transport_preference, accommodation_preference. "
                "Only include fields clearly specified or strongly implied."
            ),
            user_prompt=nl_prompt,
        )
        if isinstance(llm_data, dict):
            llm_used = True
            for k, v in llm_data.items():
                if v is not None and v != "" and v != []:
                    nl_parsed[k] = v

    # Merge structured form inputs with NL-parsed fields (NL overrides only when form left blank/default)
    origin = raw.get("origin") or nl_parsed.get("origin") or "Kochi"
    if nl_parsed.get("origin") and (not raw.get("origin") or raw.get("origin") == "Kochi"):
        origin = nl_parsed["origin"]

    destination = raw.get("destination") or nl_parsed.get("destination") or "Munnar"
    if nl_parsed.get("destination") and not raw.get("destination"):
        destination = nl_parsed["destination"]

    duration_days = None
    if raw.get("start_date") and raw.get("end_date"):
        try:
            d1 = datetime.fromisoformat(raw["start_date"]).date()
            d2 = datetime.fromisoformat(raw["end_date"]).date()
            if d2 >= d1:
                duration_days = max(1, min(21, (d2 - d1).days + 1))
        except Exception:
            duration_days = None
    if not duration_days:
        duration_days = raw.get("duration_days") or nl_parsed.get("duration_days") or 3

    travellers = int(nl_parsed.get("travellers") or raw.get("travellers") or 2)
    if raw.get("travellers") and not nl_parsed.get("travellers"):
        travellers = int(raw["travellers"])

    budget_inr = float(nl_parsed.get("budget_inr") or raw.get("budget_inr") or 10000.0)
    if raw.get("budget_inr") and not nl_parsed.get("budget_inr"):
        budget_inr = float(raw["budget_inr"])

    interests_raw = raw.get("interests") or nl_parsed.get("interests") or ["nature", "sightseeing"]
    if nl_parsed.get("interests") and not raw.get("interests"):
        interests_raw = nl_parsed["interests"]
    interests = normalize_interests(interests_raw)

    travel_style = (raw.get("travel_style") or nl_parsed.get("travel_style") or "moderate").lower()
    if nl_parsed.get("travel_style") and (not raw.get("travel_style") or raw.get("travel_style") == "moderate"):
        travel_style = str(nl_parsed["travel_style"]).lower()

    # Auto-infer budget travel style when per-person-per-day budget is lean
    per_person_day = budget_inr / max(1, travellers * duration_days)
    warnings: List[str] = []
    if travel_style == "luxury" and per_person_day < 3000:
        warnings.append(
            f"Conflict detected: 'luxury' style requested with ₹{int(per_person_day)}/person/day. "
            "Budget Agent will evaluate affordable adjustments."
        )
    if per_person_day < 1800 and travel_style == "moderate":
        travel_style = "budget"
        warnings.append(
            f"Adjusted effective travel style to 'budget' to match ₹{int(budget_inr):,} across {duration_days} days for {travellers} travellers."
        )

    if origin.strip().lower() == destination.strip().lower():
        warnings.append("Origin and destination are identical; planning local exploration itinerary.")

    requirements = {
        "origin": origin.strip().title(),
        "destination": destination.strip().title(),
        "start_date": raw.get("start_date"),
        "end_date": raw.get("end_date"),
        "duration_days": int(duration_days),
        "travellers": int(travellers),
        "budget_inr": round(float(budget_inr), 2),
        "travel_style": travel_style,
        "interests": interests,
        "transport_preference": raw.get("transport_preference") or nl_parsed.get("transport_preference") or "flexible",
        "accommodation_preference": raw.get("accommodation_preference") or nl_parsed.get("accommodation_preference") or (
            "budget homestay" if travel_style == "budget" else "mid-range"
        ),
        "llm_mode": get_settings().active_llm_provider if llm_used else "deterministic_nlp",
    }

    summary = (
        f"Structured trip request: {requirements['duration_days']} days to {requirements['destination']} "
        f"from {requirements['origin']} for {requirements['travellers']} travellers, "
        f"budget ₹{int(requirements['budget_inr']):,}, interests: {', '.join(interests)}."
    )
    done_updates = emit_agent_status(
        {**state, **updates},
        "requirement_agent",
        "completed",
        summary,
        details={"requirements": requirements, "warnings": warnings},
    )
    return {
        "requirements": requirements,
        "requirement_warnings": warnings,
        **done_updates,
    }
