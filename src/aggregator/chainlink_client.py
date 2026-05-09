"""
Chainlink oracle node client.
Submits signed data payloads to the Chainlink node HTTP API.
The node verifies the signature and submits an on-chain fulfillOracleRequest() tx.
"""
import hashlib
import hmac
import json
import logging
import os
import time
import urllib.request
from dataclasses import dataclass
from .adapters.base import DataPoint

logger = logging.getLogger(__name__)

CHAINLINK_NODE_URL    = os.environ.get("CHAINLINK_NODE_URL", "")
CHAINLINK_JOB_ID      = os.environ.get("CHAINLINK_JOB_ID", "")
CHAINLINK_SIGNING_KEY = os.environ.get("CHAINLINK_SIGNING_KEY", "")

# Mapping from product_type → on-chain bytes32 key (keccak256 of the name)
PRODUCT_TYPE_KEYS = {
    "weather":  "0x" + hashlib.sha3_256(b"weather").hexdigest(),
    "flight":   "0x" + hashlib.sha3_256(b"flight").hexdigest(),
    "seismic":  "0x" + hashlib.sha3_256(b"seismic").hexdigest(),
    "crop":     "0x" + hashlib.sha3_256(b"crop").hexdigest(),
}


@dataclass
class SubmissionResult:
    product_type: str
    value_scaled: int          # value * 1e6 as integer for on-chain storage
    job_run_id: str | None
    success: bool
    error: str | None = None


def scale_value(value: float) -> int:
    """Scale a float to integer with 6 decimal places for on-chain storage."""
    return int(round(value * 1_000_000))


def _sign_payload(payload: dict, key: str) -> str:
    msg = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return hmac.new(key.encode(), msg, hashlib.sha256).hexdigest()


def submit_to_chainlink(data_point: DataPoint) -> SubmissionResult:
    """
    Submit a single DataPoint to the Chainlink node.
    The node job picks up this request and fulfils the on-chain oracle contract.
    """
    product_type_key = PRODUCT_TYPE_KEYS.get(data_point.product_type)
    if not product_type_key:
        return SubmissionResult(
            product_type=data_point.product_type,
            value_scaled=0,
            job_run_id=None,
            success=False,
            error=f"Unknown product type: {data_point.product_type}",
        )

    value_scaled = scale_value(data_point.value)
    payload = {
        "jobId":       CHAINLINK_JOB_ID,
        "productType": product_type_key,
        "value":       value_scaled,
        "timestamp":   int(data_point.observed_at.timestamp()),
        "sourceId":    data_point.source_id,
        "nonce":       int(time.time() * 1000),
    }

    signature = _sign_payload(payload, CHAINLINK_SIGNING_KEY) if CHAINLINK_SIGNING_KEY else ""
    payload["signature"] = signature

    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        f"{CHAINLINK_NODE_URL}/v2/jobs/{CHAINLINK_JOB_ID}/runs",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            response_data = json.loads(resp.read())
        job_run_id = response_data.get("data", {}).get("id")
        logger.info(
            "Submitted to Chainlink: type=%s value=%d jobRunId=%s",
            data_point.product_type, value_scaled, job_run_id
        )
        return SubmissionResult(
            product_type=data_point.product_type,
            value_scaled=value_scaled,
            job_run_id=job_run_id,
            success=True,
        )
    except Exception as exc:
        logger.error("Chainlink submission failed for %s: %s", data_point.product_type, exc)
        return SubmissionResult(
            product_type=data_point.product_type,
            value_scaled=value_scaled,
            job_run_id=None,
            success=False,
            error=str(exc),
        )
