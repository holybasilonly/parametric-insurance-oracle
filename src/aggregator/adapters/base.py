"""
Abstract base class for all parametric data source adapters.
Each adapter fetches and normalizes data from one external source.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass
class DataPoint:
    product_type: str       # "weather" | "flight" | "seismic" | "crop"
    source_id: str          # e.g. "openweathermap", "flightaware", "usgs"
    value: float            # normalized value (unit depends on product_type)
    unit: str               # e.g. "km/h", "minutes", "richter", "ndvi"
    observed_at: datetime   # when the observation was recorded (from the source)
    location: str | None    # e.g. flight number, coordinates, region
    raw: dict               # original API response (for debugging)


class BaseAdapter(ABC):

    @property
    @abstractmethod
    def source_id(self) -> str:
        """Unique identifier for this data source."""

    @property
    @abstractmethod
    def product_type(self) -> str:
        """The parametric product type this adapter serves."""

    @abstractmethod
    def fetch(self, params: dict) -> list[DataPoint]:
        """
        Fetch data from the external source.
        params: product-specific parameters (e.g. location, flight number)
        Returns a list of DataPoints.
        """
