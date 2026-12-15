import logging
from datetime import date, timedelta
from typing import Any, Dict, List
import httpx

logger = logging.getLogger(__name__)

WMO_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Misty / Fog",
    48: "Rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Light rain",
    63: "Moderate rain",
    65: "Heavy rain",
    80: "Light rain showers",
    81: "Moderate rain showers",
    82: "Heavy showers",
    95: "Thunderstorm",
}


async def fetch_weather_forecast(location: str, latitude: float, longitude: float, days: int = 3) -> Dict[str, Any]:
    """Fetch live weather forecast from Open-Meteo (free, no key required) with graceful fallback."""
    forecast_days = max(1, min(days, 7))
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
        "forecast_days": forecast_days,
        "timezone": "auto",
    }

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()

        current = data.get("current", {})
        daily = data.get("daily", {})
        dates = daily.get("time", [])
        tmax = daily.get("temperature_2m_max", [])
        tmin = daily.get("temperature_2m_min", [])
        precip = daily.get("precipitation_probability_max", [])
        codes = daily.get("weather_code", [])

        daily_list: List[Dict[str, Any]] = []
        for i, d_str in enumerate(dates):
            code = int(codes[i]) if i < len(codes) and codes[i] is not None else 2
            daily_list.append(
                {
                    "date": d_str,
                    "temp_min_c": float(tmin[i]) if i < len(tmin) else 18.0,
                    "temp_max_c": float(tmax[i]) if i < len(tmax) else 26.0,
                    "precipitation_prob": float(precip[i]) if i < len(precip) and precip[i] is not None else 15.0,
                    "condition": WMO_CODES.get(code, "Partly cloudy"),
                }
            )

        curr_code = int(current.get("weather_code", 2))
        curr_temp = current.get("temperature_2m")
        max_rain = max((d.get("precipitation_prob", 0) or 0 for d in daily_list), default=0)
        min_t = min((d.get("temp_min_c", 20) for d in daily_list), default=18)

        advisory_parts = []
        if min_t <= 16:
            advisory_parts.append("Pack a light jacket or fleece for cool mornings and evenings.")
        if max_rain >= 50:
            advisory_parts.append("Rain showers likely—carry a compact umbrella or raincoat and waterproof footwear.")
        if not advisory_parts:
            advisory_parts.append("Pleasant sightseeing conditions expected; start outdoor viewpoints early for clearest views.")

        return {
            "location": location,
            "latitude": latitude,
            "longitude": longitude,
            "source": "live_api",
            "provider": "Open-Meteo",
            "current_temp_c": float(curr_temp) if curr_temp is not None else None,
            "current_condition": WMO_CODES.get(curr_code, "Partly cloudy"),
            "advisory": " ".join(advisory_parts),
            "daily_forecast": daily_list,
        }
    except Exception as exc:
        logger.warning("Open-Meteo API unavailable for %s (%s); using seasonal fallback.", location, exc)
        today = date.today()
        is_hill = any(k in location.lower() for k in ["munnar", "ooty", "coorg", "wayanad", "manali"])
        base_min = 13.5 if is_hill else 23.0
        base_max = 22.5 if is_hill else 31.0
        fallback_days = [
            {
                "date": (today + timedelta(days=i)).isoformat(),
                "temp_min_c": round(base_min + (i % 2) * 0.8, 1),
                "temp_max_c": round(base_max + (i % 2) * 1.1, 1),
                "precipitation_prob": 20.0,
                "condition": "Cool mountain mist & sunshine" if is_hill else "Partly cloudy",
            }
            for i in range(forecast_days)
        ]
        return {
            "location": location,
            "latitude": latitude,
            "longitude": longitude,
            "source": "fallback",
            "provider": "Seasonal Fallback (Open-Meteo unreachable)",
            "current_temp_c": round((base_min + base_max) / 2, 1),
            "current_condition": fallback_days[0]["condition"],
            "advisory": (
                "Live forecast unavailable; showing seasonal climate estimates. "
                + ("Pack warm layers for cool hill mornings." if is_hill else "Stay hydrated and carry sun protection.")
            ),
            "daily_forecast": fallback_days,
        }
