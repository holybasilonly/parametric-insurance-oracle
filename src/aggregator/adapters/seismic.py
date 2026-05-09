"""
Seismic data adapter — USGS Earthquake Hazards Program API.
Returns magnitude and depth of the most recent earthquake in a region.
"""
import json
import logging
import urllib.request
from datetime import datetime, timezone, timedelta
from .base import BaseAdapter, DataPoint

logger = logging.getLogger(__name__)


class SeismicAdapter(BaseAdapter):

    BASE_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"

    @property
    def source_id(self) -> str:
        return "usgs"

    @property
    def product_type(self) -> str:
        return "seismic"

    def fetch(self, params: dict) -> list[DataPoint]:
        """
        params: {
            "lat": float, "lon": float,
            "radius_km": float (default 200),
            "min_magnitude": float (default 0)
        }
        Returns magnitude + depth of most recent event in region.
        """
        lat       = params["lat"]
        lon       = params["lon"]
        radius    = params.get("radius_km", 200)
        min_mag   = params.get("min_magnitude", 0)
        lookback  = params.get("lookback_hours", 24)

        start_time = (datetime.now(timezone.utc) - timedelta(hours=lookback)).strftime("%Y-%m-%dT%H:%M:%S")
        url = (
            f"{self.BASE_URL}?format=geojson"
            f"&latitude={lat}&longitude={lon}&maxradiuskm={radius}"
            f"&minmagnitude={min_mag}&starttime={start_time}&orderby=time"
        )

        try:
            with urllib.request.urlopen(url, timeout=15) as resp:
                data = json.loads(resp.read())
        except Exception as exc:
            logger.error("SeismicAdapter fetch failed: %s", exc)
            return []

        features = data.get("features", [])
        if not features:
            logger.info("No seismic events found in region (lat=%s, lon=%s)", lat, lon)
            return [
                DataPoint(
                    product_type="seismic",
                    source_id=self.source_id,
                    value=0.0,
                    unit="richter",
                    observed_at=datetime.now(timezone.utc),
                    location=f"{lat},{lon}",
                    raw={},
                )
            ]

        event = features[0]
        props = event["properties"]
        observed_at = datetime.fromtimestamp(props["time"] / 1000, tz=timezone.utc)

        return [
            DataPoint(
                product_type="seismic",
                source_id=self.source_id,
                value=float(props.get("mag", 0)),
                unit="richter",
                observed_at=observed_at,
                location=props.get("place", f"{lat},{lon}"),
                raw=props,
            ),
            DataPoint(
                product_type="seismic",
                source_id=f"{self.source_id}_depth",
                value=float(event["geometry"]["coordinates"][2]),
                unit="km",
                observed_at=observed_at,
                location=props.get("place", f"{lat},{lon}"),
                raw=props,
            ),
        ]
