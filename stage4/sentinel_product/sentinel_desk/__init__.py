"""C22 Sentinel — Behavioural Risk Desk. Validated prototype for shadow-mode evaluation."""
from .engine import (  # noqa: F401
    SentinelProductError, SentinelResult, score_campaign, verify_model,
    ARTEFACT_PATH, MODEL_VERSION, PRODUCT_VERSION, BANDS, RECOMMENDED_ACTIONS,
    DEV_BAND_REFERENCE, VALIDATED_MODEL_SHA, VALIDATED_ARTIFACT_SHA,
)
__all__ = ["score_campaign", "verify_model", "SentinelResult", "SentinelProductError"]
