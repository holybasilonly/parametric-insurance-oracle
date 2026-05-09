"""
Flight data adapter — FlightAware AeroAPI.
Returns departure delay (minutes) and cancellation status for a flight.
"""
import json
import logging
import urllib.request
from datetime import datetime, timezone
from .base import BaseAdapter, DataPoint

logger = logging.getLogger(__name__)


class FlightAdapter(BaseAdapter):

    BASE_URL = "https://aeroapi.flightaware.com/aeroapi"

    def __init__(self, api_key: str):
        self._api_key = api_key

    @property
    def source_id(self) -> str:
        return "flightaware"

    @property
    def product_type(self) -> str:
        return "flight"

    def fetch(self, params: dict) -> list[DataPoint]:
        """
        params: { "flight_id": "AA100", "date": "2026-05-10" }
        Returns delay in minutes + cancellation flag (1.0 = cancelled).
        """
        flight_id = params["flight_id"]
        url = f"{self.BASE_URL}/flights/{flight_id}"
        req = urllib.request.Request(url, headers={"x-apikey": self._api_key})

        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read())
        except Exception as exc:
            logger.error("FlightAdapter fetch failed for %s: %s", flight_id, exc)
            return []

        flights = data.get("flights", [])
        if not flights:
            logger.warning("No flight data found for %s", flight_id)
            return []

        flight = flights[0]
        observed_at = datetime.now(tz=timezone.utc)

        scheduled_out = flight.get("scheduled_out")
        actual_out    = flight.get("actual_out")
        delay_minutes = 0.0
        if scheduled_out and actual_out:
            from datetime import datetime as dt
            sched = dt.fromisoformat(scheduled_out.replace("Z", "+00:00"))
            actual = dt.fromisoformat(actual_out.replace("Z", "+00:00"))
            delay_minutes = max(0.0, (actual - sched).total_seconds() / 60)

        cancelled = 1.0 if flight.get("cancelled", False) else 0.0

        return [
            DataPoint(
                product_type="flight",
                source_id=self.source_id,
                value=delay_minutes,
                unit="minutes",
                observed_at=observed_at,
                location=flight_id,
                raw=flight,
            ),
            DataPoint(
                product_type="flight",
                source_id=f"{self.source_id}_cancelled",
                value=cancelled,
                unit="boolean",
                observed_at=observed_at,
                location=flight_id,
                raw=flight,
            ),
        ]
