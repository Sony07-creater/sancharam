import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from config import get_settings
from database import init_db
from rag.ingestion import build_or_load_knowledge_index
from routes import agent_router, destination_router, trip_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize SQLite tables and build/load RAG FAISS index on startup."""
    init_db()
    build_or_load_knowledge_index()
    yield


app = FastAPI(
    title="SANCHARAM API",
    description="An Intelligent Multi-Agent AI Travel Planning System powered by LangGraph, FastAPI & RAG.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(trip_router)
app.include_router(agent_router)
app.include_router(destination_router)


@app.get("/api/health")
def health_check():
    gmaps_key = settings.google_maps_api_key.strip()
    return {
        "status": "ok",
        "app": settings.app_name,
        "llm_provider": settings.active_llm_provider,
        "google_maps_configured": bool(gmaps_key),
        "google_maps_api_key": gmaps_key if gmaps_key else None,
        "geoapify_configured": bool(settings.geoapify_api_key.strip()),
        "openrouteservice_configured": bool(settings.openrouteservice_api_key.strip()),
    }
