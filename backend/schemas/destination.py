from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DestinationSearchItem(BaseModel):
    name: str
    region: str
    country: str = "India"
    latitude: float
    longitude: float
    summary: str
    categories: List[str] = Field(default_factory=list)
    best_season: Optional[str] = None
    source: str = "curated_fallback"


class DestinationSearchResponse(BaseModel):
    query: str
    results: List[DestinationSearchItem] = Field(default_factory=list)
    attractions: List[Dict[str, Any]] = Field(default_factory=list)
    source: str = "hybrid"


class WeatherForecastDay(BaseModel):
    date: str
    temp_min_c: float
    temp_max_c: float
    precipitation_prob: Optional[float] = None
    condition: str


class WeatherResponse(BaseModel):
    location: str
    latitude: float
    longitude: float
    source: str  # live_api | fallback
    current_temp_c: Optional[float] = None
    current_condition: Optional[str] = None
    advisory: str = ""
    daily_forecast: List[WeatherForecastDay] = Field(default_factory=list)
