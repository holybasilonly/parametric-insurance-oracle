"""
Weather data adapter — OpenWeatherMap API.
Fetches current conditions and derives the parametric observable value.
"""
import json
import logging
import os
import urllib.request
from datetime import datetime, timezone
from .base import BaseAdapter, DataPoint

logger = logging.getLogger(__name__)


class WeatherAdapter(BaseAdapter):
    """
    Fetches wind speed and precipitation for a given lat/lon from OpenWeatherMap.
    Supports multiple observables:
      - wind_speed (km/h)
      - rainfall_24h (mm)
      - temperature (°C)
    """

    BASE_URL = "https://api.openweathermap.org/data/2.5/weather"

    def __init__(self, api_key: str):
        self._api_key = api_key

    @property
    def source_id(self) -> str:
        return "openweathermap"

    @property
    def product_type(self) -> str:
        return "weather"

    def fetch(self, params: dict) -> list[DataPoint]:
        lat      = params["lat"]
        lon      = params["lon"]
        location = params.get("location_name", f"{lat},{lon}")

        url = f"{self.BASE_URL}?lat={lat}&lon={lon}&appid={self._api_key}&units=metric"
        try:
            with urllib.request.urlopen(url, timeout=10) as resp:
                data = json.loads(resp.read())
        except Exception as exc:
            logger.error("WeatherAdapter fetch failed for %s: %s", location, exc)
            return []

        observed_at = datetime.fromtimestamp(data.get("dt", 0), tz=timezone.utc)
        wind_speed  = data.get("wind", {}).get("speed", 0) * 3.6  # m/s → km/h
        rain_1h     = data.get("rain", {}).get("1h", 0)
        temperature = data.get("main", {}).get("temp", 0)

        return [
            DataPoint(
                product_type="weather",
                source_id=self.source_id,
                value=wind_speed,
                unit="km/h",
                observed_at=observed_at,
                location=location,
                raw=data,
            ),
            DataPoint(
                product_type="weather",
                source_id=f"{self.source_id}_rain",
                value=rain_1h,
                unit="mm/h",
                observed_at=observed_at,
                location=location,
                raw=data,
            ),
            DataPoint(
                product_type="weather",
                source_id=f"{self.source_id}_temp",
                value=temperature,
                unit="celsius",
                observed_at=observed_at,
                location=location,
                raw=data,
            ),
        ]
