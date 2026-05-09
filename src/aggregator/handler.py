"""
Data Aggregator Lambda — entry point.
Triggered by EventBridge Scheduler.

1. Reads active policy parameters from config (or optionally from DB).
2. Invokes the appropriate adapter for each active product type.
3. Submits each data point to the Chainlink node.
"""
import json
import logging
import os
import boto3
from .adapters.weather  import WeatherAdapter
from .adapters.flight   import FlightAdapter
from .adapters.seismic  import SeismicAdapter
from .adapters.crop     import CropAdapter
from .chainlink_client  import submit_to_chainlink

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

_secrets = boto3.client("secretsmanager", region_name=os.environ.get("AWS_REGION", "us-east-1"))


def _get_secret(arn: str) -> dict:
    return json.loads(_secrets.get_secret_value(SecretId=arn)["SecretString"])


def _build_adapters() -> dict:
    """Load API keys from Secrets Manager and instantiate adapters."""
    api_secrets = _get_secret(os.environ["ORACLE_API_KEYS_SECRET_ARN"])
    return {
        "weather": WeatherAdapter(api_key=api_secrets.get("openweathermap_key", "")),
        "flight":  FlightAdapter(api_key=api_secrets.get("flightaware_key", "")),
        "seismic": SeismicAdapter(),
        "crop":    CropAdapter(api_key=api_secrets.get("agriapi_key", "")),
    }


def _get_active_policy_params() -> list[dict]:
    """
    Returns the set of fetch parameters for all active policies.
    In production, this would query the database or a config stored in S3/SSM.
    For now, reads from the ORACLE_POLICY_PARAMS env var (JSON array).
    """
    raw = os.environ.get("ORACLE_POLICY_PARAMS", "[]")
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        logger.error("Failed to parse ORACLE_POLICY_PARAMS")
        return []


def lambda_handler(event: dict, context) -> dict:
    adapters = _build_adapters()
    policy_params_list = _get_active_policy_params()

    submitted = 0
    failed    = 0

    for policy_params in policy_params_list:
        product_type = policy_params.get("productType")
        adapter      = adapters.get(product_type)
        if not adapter:
            logger.warning("No adapter for product type: %s", product_type)
            continue

        try:
            data_points = adapter.fetch(policy_params.get("fetchParams", {}))
        except Exception:
            logger.exception("Adapter fetch failed for product type: %s", product_type)
            failed += 1
            continue

        for dp in data_points:
            result = submit_to_chainlink(dp)
            if result.success:
                submitted += 1
            else:
                failed += 1
                logger.error(
                    "Chainlink submission failed: %s — %s",
                    dp.product_type, result.error
                )

    logger.info("Oracle aggregation complete: submitted=%d, failed=%d", submitted, failed)
    return {"submitted": submitted, "failed": failed}
