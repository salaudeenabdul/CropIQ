from datetime import datetime
from functools import lru_cache

import httpx


@lru_cache(maxsize=128)
def geocode(location: str) -> dict | None:
    with httpx.Client(timeout=12) as client:
        response = client.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": location, "count": 1, "language": "en", "format": "json"},
        )
        response.raise_for_status()
        results = response.json().get("results") or []
        return results[0] if results else None


def classify_hour(hour: dict) -> str:
    wind = hour.get("wind_speed_10m", 0) or 0
    rain_probability = hour.get("rain_probability_3h", 0) or 0
    rain = hour.get("precipitation", 0) or 0
    temperature = hour.get("temperature_2m", 0) or 0

    if wind > 15 or rain_probability >= 40 or rain > 0 or temperature > 32:
        return "Avoid"
    if 10 <= wind <= 15 or 20 <= rain_probability <= 39 or 30 <= temperature <= 32:
        return "Caution"
    return "Optimal"


def forecast(location: str | None, lat: float | None, lon: float | None) -> dict:
    if lat is None or lon is None:
        if not location:
            raise ValueError("location or lat/lon is required")
        place = geocode(location)
        if not place:
            raise ValueError("Location not found")
        lat, lon = place["latitude"], place["longitude"]
        resolved_name = place["name"]
    else:
        resolved_name = location or f"{lat:.3f}, {lon:.3f}"

    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "precipitation_probability,precipitation,wind_speed_10m,temperature_2m,"
                  "relative_humidity_2m,soil_moisture_0_to_1cm,et0_fao_evapotranspiration",
        "forecast_days": 7,
        "timezone": "Africa/Lagos",
    }
    with httpx.Client(timeout=15) as client:
        response = client.get("https://api.open-meteo.com/v1/forecast", params=params)
        response.raise_for_status()
        data = response.json()

    hourly = data["hourly"]
    times = hourly["time"]
    windows = []
    for i, time in enumerate(times):
        next_rain = [
            hourly["precipitation_probability"][j]
            for j in range(i, min(i + 3, len(times)))
            if hourly["precipitation_probability"][j] is not None
        ]
        hour = {
            "time": time,
            "precipitation_probability": hourly["precipitation_probability"][i],
            "rain_probability_3h": max(next_rain) if next_rain else 0,
            "precipitation": hourly["precipitation"][i],
            "wind_speed_10m": hourly["wind_speed_10m"][i],
            "temperature_2m": hourly["temperature_2m"][i],
            "relative_humidity_2m": hourly["relative_humidity_2m"][i],
            "soil_moisture_0_to_1cm": hourly["soil_moisture_0_to_1cm"][i],
            "et0_fao_evapotranspiration": hourly["et0_fao_evapotranspiration"][i],
        }
        hour["classification"] = classify_hour(hour)
        windows.append(hour)

    optimal = [w for w in windows if w["classification"] == "Optimal"]
    earliest = next(
        (w for w in optimal if 6 <= datetime.fromisoformat(w["time"]).hour <= 18),
        None,
    )
    return {
        "resolved_location": resolved_name,
        "latitude": lat,
        "longitude": lon,
        "timezone": "Africa/Lagos",
        "earliest_optimal": earliest,
        "windows": windows,
    }
