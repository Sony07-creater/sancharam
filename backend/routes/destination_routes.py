from fastapi import APIRouter, Query
from schemas.destination import DestinationSearchItem, DestinationSearchResponse, WeatherResponse
from services.maps_service import geocode_location
from services.places_service import fetch_destination_and_attractions
from services.weather_service import fetch_weather_forecast
from utils.fallbacks import search_curated_destinations

router = APIRouter(prefix="/api", tags=["Destinations & Weather"])


@router.get("/destinations/search", response_model=DestinationSearchResponse)
async def search_destinations(q: str = Query(default="", description="Search destination name, region, or interest")):
    """Search destinations and attractions using curated knowledge + live Geoapify/OSM when available."""
    curated = search_curated_destinations(q)
    items = [
        DestinationSearchItem(
            name=d["name"],
            region=d["region"],
            country=d["country"],
            latitude=d["latitude"],
            longitude=d["longitude"],
            summary=d["summary"],
            categories=d["categories"],
            best_season=d.get("best_season"),
            source="curated_fallback",
        )
        for d in curated
    ]

    attractions = []
    source = "curated_fallback"
    if q.strip():
        places_res = await fetch_destination_and_attractions(q.strip(), ["sightseeing", "nature", "culture"])
        attractions = places_res["attractions"]
        source = places_res["data_source"]
        if not items:
            info = places_res["destination_info"]
            items.append(
                DestinationSearchItem(
                    name=info["name"],
                    region=info.get("region", "India"),
                    country=info.get("country", "India"),
                    latitude=info["latitude"],
                    longitude=info["longitude"],
                    summary=info["summary"],
                    categories=["sightseeing", "nature"],
                    best_season=info.get("best_season"),
                    source=info.get("source", "live_api"),
                )
            )

    return DestinationSearchResponse(
        query=q,
        results=items,
        attractions=attractions,
        source=source,
    )


@router.get("/weather", response_model=WeatherResponse)
async def get_weather(
    location: str = Query(default="Munnar", description="Location name"),
    days: int = Query(default=3, ge=1, le=7),
):
    """Retrieve live Open-Meteo weather forecast (with graceful fallback) for a location."""
    geo = await geocode_location(location)
    forecast = await fetch_weather_forecast(
        location=geo["name"],
        latitude=geo["latitude"],
        longitude=geo["longitude"],
        days=days,
    )
    return WeatherResponse(
        location=forecast["location"],
        latitude=forecast["latitude"],
        longitude=forecast["longitude"],
        source=forecast["source"],
        current_temp_c=forecast.get("current_temp_c"),
        current_condition=forecast.get("current_condition"),
        advisory=forecast.get("advisory", ""),
        daily_forecast=forecast.get("daily_forecast", []),
    )
