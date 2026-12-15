from routes.trip_routes import router as trip_router
from routes.agent_routes import router as agent_router
from routes.destination_routes import router as destination_router

__all__ = ["trip_router", "agent_router", "destination_router"]
