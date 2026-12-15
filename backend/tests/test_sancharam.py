import os
import sys
from pathlib import Path

# Ensure backend directory is importable
BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Use isolated test SQLite DB
os.environ["DATABASE_URL"] = f"sqlite:///{(BACKEND_DIR / 'test_sancharam.db').as_posix()}"

from fastapi.testclient import TestClient  # noqa: E402
from database import init_db  # noqa: E402
from main import app  # noqa: E402
from rag.retriever import retrieve_travel_knowledge  # noqa: E402
from services.budget_service import optimize_budget_allocation  # noqa: E402


def setup_module():
    db_file = BACKEND_DIR / "test_sancharam.db"
    if db_file.exists():
        db_file.unlink()
    init_db()


def teardown_module():
    db_file = BACKEND_DIR / "test_sancharam.db"
    if db_file.exists():
        try:
            db_file.unlink()
        except Exception:
            pass


def test_rag_retrieval_munnar():
    results = retrieve_travel_knowledge("Munnar", ["nature", "adventure"], top_k=3)
    assert len(results) > 0
    combined = " ".join(r["content"].lower() for r in results)
    assert "munnar" in combined or "eravikulam" in combined or "ksrtc" in combined


def test_budget_optimization_reduces_cost_preserving_essentials():
    sample_attractions = [
        {"name": "Eravikulam National Park", "estimated_entry_cost_inr": 200.0, "is_essential": True},
        {"name": "Tea Museum", "estimated_entry_cost_inr": 150.0, "is_essential": True},
        {"name": "Mattupetty Dam", "estimated_entry_cost_inr": 50.0, "is_essential": True},
        {"name": "Top Station", "estimated_entry_cost_inr": 50.0, "is_essential": True},
        {"name": "Kolukkumalai Jeep Trek", "estimated_entry_cost_inr": 650.0, "is_essential": False},
        {"name": "Kundala Boating", "estimated_entry_cost_inr": 250.0, "is_essential": False},
    ]
    res = optimize_budget_allocation(
        user_budget_inr=7000.0,
        duration_days=3,
        travellers=2,
        intercity_distance_km=128.0,
        attractions=sample_attractions,
        travel_style="budget",
        transport_preference="flexible",
        accommodation_preference="budget homestay",
        preserve_essential=True,
    )
    budget = res["budget"]
    selected_names = {a["name"] for a in res["selected_attractions"]}
    assert budget["within_budget"] is True
    assert budget["total_estimated_inr"] <= 7000.0
    assert "Eravikulam National Park" in selected_names
    assert "Top Station" in selected_names


def test_end_to_end_munnar_scenario_and_budget_drop():
    with TestClient(app) as client:
        # 1. Health check
        h = client.get("/api/health")
        assert h.status_code == 200
        assert h.json()["app"] == "SANCHARAM"

        # 2. Generate initial 3-day Munnar trip from Kochi for 2 people, ₹10,000
        gen_resp = client.post(
            "/api/trips/generate",
            json={
                "natural_language_prompt": (
                    "Plan a 3-day trip to Munnar from Kochi for 2 people with a total budget of ₹10,000. "
                    "We prefer nature, sightseeing and adventure."
                ),
                "sync": True,
            },
        )
        assert gen_resp.status_code == 200
        trip = gen_resp.json()
        trip_id = trip["trip_id"]
        assert trip["status"] == "completed"
        assert trip["destination"] == "Munnar"
        assert trip["origin"] == "Kochi"
        assert trip["duration_days"] == 3
        assert trip["travellers"] == 2
        assert trip["budget_breakdown"]["within_budget"] is True
        assert trip["budget_breakdown"]["total_estimated_inr"] <= 10000.0
        assert len(trip["itinerary"]) >= 8
        assert len(trip["rag_insights"]) > 0
        assert trip["route_summary"]["intercity_google_maps_url"].startswith("https://www.google.com/maps/dir/")
        assert len(trip["route_summary"]["daily_briefings"]) == 3
        assert trip["route_summary"]["day_routes"]["day_1"]["google_maps_url"].startswith("https://www.google.com/maps/dir/")

        # Check agent status endpoint
        st_resp = client.get(f"/api/agents/status/{trip_id}")
        assert st_resp.status_code == 200
        st_data = st_resp.json()
        assert len(st_data["agents"]) == 5
        assert all(a["status"] == "completed" for a in st_data["agents"])

        # 3. Dynamic modification: budget drops to ₹7,000 without removing essential attractions
        mod_resp = client.post(
            "/api/trips/modify",
            json={
                "trip_id": trip_id,
                "modification_prompt": "My budget has decreased to ₹7,000. Modify the trip without removing the most important attractions.",
                "preserve_essential_attractions": True,
                "sync": True,
            },
        )
        assert mod_resp.status_code == 200
        mod_trip = mod_resp.json()
        assert mod_trip["status"] == "completed"
        assert mod_trip["budget_inr"] == 7000.0
        assert mod_trip["budget_breakdown"]["total_estimated_inr"] <= 7000.0
        assert mod_trip["budget_breakdown"]["within_budget"] is True
        essential_names = [d["name"] for d in mod_trip["destinations"] if d["is_essential"]]
        assert len(essential_names) >= 3

        # 4. Destination search & weather & list endpoints
        search_resp = client.get("/api/destinations/search?q=Munnar")
        assert search_resp.status_code == 200
        assert len(search_resp.json()["results"]) >= 1

        weather_resp = client.get("/api/weather?location=Munnar&days=3")
        assert weather_resp.status_code == 200
        assert len(weather_resp.json()["daily_forecast"]) == 3

        list_resp = client.get("/api/trips")
        assert list_resp.status_code == 200
        assert any(t["trip_id"] == trip_id for t in list_resp.json())
