# SANCHARAM
**Your Journey, Intelligently Planned.**  
*An Intelligent Multi-Agent AI Travel Planning System*

SANCHARAM is a full-stack multi-agent AI travel planner built with **Python, FastAPI, LangGraph, FAISS + Sentence-Transformers RAG, SQLite, React, Vite, Tailwind CSS, and Leaflet (OpenStreetMap)**.

---

## Architecture Overview

```
React + Vite + Tailwind + Leaflet Frontend (http://localhost:5173)
                         │  REST + Live Polling (/api/agents/status/{trip_id})
                         ▼
FastAPI Backend (http://127.0.0.1:8000)
   ├── LangGraph StateGraph Orchestrator (max 2 revision cycles)
   │     ├── 1. Requirement Analysis Agent (NLP + conflict detection)
   │     ├── 2. Destination Research Agent (RAG + Geoapify/OSM + Open-Meteo)
   │     ├── 3. Budget Planning Agent (Deterministic Python INR calculator)
   │     ├── 4. Itinerary Planning Agent (Geographic clustering + OpenRouteService)
   │     └── 5. Travel Optimization Agent (Feasibility audit + conditional revisions)
   ├── FAISS Vector Store + Sentence-Transformers (rag/knowledge_base/*.md)
   └── SQLite Database (sancharam.db via SQLAlchemy)
```

---

## Project Structure

```
sancharam/
├── .env.example
├── README.md
├── backend/
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── requirements.txt
│   ├── models/
│   ├── schemas/
│   ├── agents/
│   ├── orchestration/
│   ├── rag/
│   │   └── knowledge_base/
│   ├── services/
│   ├── routes/
│   ├── utils/
│   └── tests/
└── frontend/
    ├── package.json
    ├── vite.config.js
    ├── tailwind.config.js
    └── src/
        ├── components/
        ├── pages/
        ├── services/
        └── hooks/
```

---

## API Keys & Configuration

Copy `.env.example` to `.env` at the project root (`sancharam/.env`):

- `OPENAI_API_KEY` *(Optional)* — Enables live OpenAI reasoning in agents (`gpt-4o-mini` default).
- `GEMINI_API_KEY` *(Optional)* — Enables live Google Gemini reasoning in agents (`gemini-2.0-flash` default).
- `GOOGLE_MAPS_API_KEY` *(Optional)* — Enables Google Maps Directions API, Geocoding API, and interactive Google Maps JS rendering on the dashboard.
- `GEOAPIFY_API_KEY` *(Optional)* — Enables live Geoapify Places API attraction discovery.
- `OPENROUTESERVICE_API_KEY` *(Optional)* — Enables live OpenRouteService driving route geometry & distances.

> **No-Key / Hybrid Mode:** Even without paid API keys, SANCHARAM uses **live Open-Meteo weather** (no key required), **live OSRM road routing & turn-by-turn directions**, **direct Google Maps route links**, **live OpenStreetMap Nominatim geocoding**, **FAISS + `all-MiniLM-L6-v2` RAG**, deterministic Python budget math, and curated regional attraction datasets—clearly labeled so live API responses are never fabricated.

---

## Setup & Running Locally

### 1. Backend (FastAPI + LangGraph)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Frontend (React + Vite + Tailwind + Leaflet / Google Maps)

```powershell
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## Running Backend Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest tests/test_sancharam.py -v
```

---

## Key REST Endpoints

- `POST /api/trips/generate` — Launch multi-agent travel planning workflow
- `POST /api/trips/modify` — Modify budget/stops/order and re-invoke relevant agents
- `GET /api/trips/{trip_id}` — Retrieve full saved trip plan
- `GET /api/trips` — List all saved travel plans
- `GET /api/agents/status/{trip_id}` — Live per-agent status & execution logs
- `GET /api/destinations/search?q=...` — Search destinations and attractions
- `GET /api/weather?location=...&days=3` — Retrieve weather forecast
- `GET /api/health` — Backend and API configuration health check
