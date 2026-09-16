"""C22 Sentinel — Behavioural Risk Desk. Validated prototype for shadow-mode evaluation."""
from .engine import (  # noqa: F401
    SentinelProductError, SentinelResult, score_campaign, verify_model,
    ARTEFACT_PATH, MODEL_VERSION, PRODUCT_VERSION, PRODUCT_RELEASE, BANDS, RECOMMENDED_ACTIONS,
    DEV_BAND_REFERENCE, VALIDATED_MODEL_SHA, VALIDATED_ARTIFACT_SHA,
    NOT_AVAILABLE_LIVE, COHORT_RETURNING, COHORT_FIRST, COHORT_UNAVAILABLE,
    COHORT_SEEN_IN_PARTIAL, COHORT_UNKNOWN_PARTIAL, HISTORY_START_CAMPAIGN,
)
__all__ = ["score_campaign", "verify_model", "SentinelResult", "SentinelProductError"]
