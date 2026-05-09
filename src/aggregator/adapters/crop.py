"""
Crop / vegetation index adapter.
Fetches NDVI (Normalized Difference Vegetation Index) from a remote sensing API.
Placeholder implementation — replace with actual AgriAPI / NASA EarthData integration.
"""
import logging
from datetime import datetime, timezone
from .base import BaseAdapter, DataPoint

logger = logging.getLogger(__name__)


class CropAdapter(BaseAdapter):
    """
    Fetches vegetation index data for a polygon / region.
    value: NDVI (0.0 – 1.0; < 0.2 typically indicates crop stress / failure)
    """

    def __init__(self, api_key: str):
        self._api_key = api_key

    @property
    def source_id(self) -> str:
        return "agriapi"

    @property
    def product_type(self) -> str:
        return "crop"

    def fetch(self, params: dict) -> list[DataPoint]:
        """
        params: {
            "region_id": str,          # region/polygon identifier
            "lat": float,
            "lon": float,
        }
        TODO: integrate with AgriAPI or NASA EarthData NDVI endpoint.
        """
        region_id = params.get("region_id", "unknown")
        logger.warning("CropAdapter.fetch() is not yet fully implemented for region %s", region_id)

        # Placeholder value — replace with real API call
        ndvi_value = 0.5

        return [
            DataPoint(
                product_type="crop",
                source_id=self.source_id,
                value=ndvi_value,
                unit="ndvi",
                observed_at=datetime.now(timezone.utc),
                location=region_id,
                raw={"placeholder": True, "region_id": region_id},
            )
        ]
