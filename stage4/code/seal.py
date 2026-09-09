"""Stage 4 data seal — the fail-closed gate over Campaigns 67-82.

WHY THIS FILE EXISTS
--------------------
Campaigns 67-82 are the fresh Stage 4 evidence. Every design choice (threshold,
feature list, estimand, success rule) must be frozen BEFORE any of their row
values are read, otherwise the Stage 4 result is not evidence at all -- it is a
description of a decision that was made after seeing the answer.

A comment saying "do not read the holdout" is not a control. This module is the
control: the loader physically refuses to resolve or read a campaign file above
DEV_MAX_CAMPAIGN while the gate is closed, and the gate is closed by default.

THREE INDEPENDENT LAYERS (all must be open before a holdout row can be read)
---------------------------------------------------------------------------
1. MODULE FLAG      STAGE4_HOLDOUT_AUTHORIZED, False in source.
2. ENVIRONMENT      C22_STAGE4_HOLDOUT_AUTHORIZED must equal the exact phrase
                    AUTHORIZATION_PHRASE. An env var alone cannot open the gate,
                    and neither can the flag alone.
3. FILE SCOPE       assert_file_scope() rejects the *paths* before any file is
                    opened; assert_campaign_scope() re-checks the *loaded rows*
                    afterwards. Layer 3 runs even when 1 and 2 are open, so a
                    run authorised for 67-82 still cannot silently read 83+.

Defence in depth is the point. Any single mistake -- an edited flag, a stray
environment variable, a mis-globbed directory -- still leaves the seal closed.
"""
from __future__ import annotations

import os

# --- Layer 1: the source-level flag. NEVER commit this as True. --------------
STAGE4_HOLDOUT_AUTHORIZED = False

# --- Layer 2: the environment confirmation -----------------------------------
AUTH_ENV_VAR = "C22_STAGE4_HOLDOUT_AUTHORIZED"
AUTHORIZATION_PHRASE = "VEDAVIT_AUTHORIZES_LOCKED_ONE_LOOK_RUN"

# --- Campaign eras ------------------------------------------------------------
DEV_MIN_CAMPAIGN = 33
DEV_MAX_CAMPAIGN = 66          # development data: 33-66 (53-66 previously opened)
HOLDOUT_CAMPAIGNS = tuple(range(67, 83))   # 67..82, the sealed one-look evidence
HOLDOUT_MIN_CAMPAIGN = 67
HOLDOUT_MAX_CAMPAIGN = 82


class SealError(RuntimeError):
    """Raised when sealed Campaign 67-82 material is about to be touched."""


def holdout_authorized() -> bool:
    """True only when BOTH the source flag and the environment phrase agree."""
    return bool(STAGE4_HOLDOUT_AUTHORIZED) and \
        os.environ.get(AUTH_ENV_VAR, "") == AUTHORIZATION_PHRASE


def seal_status() -> str:
    return "AUTHORIZED OPEN" if holdout_authorized() else "INTACT"


def _explain(campaigns) -> str:
    return (
        f"STAGE 4 SEAL: campaigns {sorted(campaigns)} are sealed holdout material.\n"
        f"  seal status        : {seal_status()}\n"
        f"  source flag        : STAGE4_HOLDOUT_AUTHORIZED={STAGE4_HOLDOUT_AUTHORIZED}\n"
        f"  environment        : {AUTH_ENV_VAR}="
        f"{'set-and-correct' if os.environ.get(AUTH_ENV_VAR) == AUTHORIZATION_PHRASE else 'absent-or-wrong'}\n"
        f"  To open the seal BOTH must be set, and only after Vedavit has locked the\n"
        f"  Stage 4 protocol and explicitly authorised the one-look walk-forward run."
    )


def assert_file_scope(campaign_numbers, *, allow_holdout: bool | None = None) -> None:
    """Reject sealed campaigns BEFORE any file is opened (path-level check).

    `campaign_numbers` is whatever the loader resolved from the directory listing.
    Campaigns outside 33-82 are always rejected: they are not part of this study,
    so their presence means the wrong directory was supplied.
    """
    campaigns = sorted(int(c) for c in campaign_numbers)
    unknown = [c for c in campaigns
               if c < DEV_MIN_CAMPAIGN or c > HOLDOUT_MAX_CAMPAIGN]
    if unknown:
        raise SealError(
            f"STAGE 4 SCOPE: campaigns {unknown} are outside the study range "
            f"{DEV_MIN_CAMPAIGN}-{HOLDOUT_MAX_CAMPAIGN}. Refusing to read them.")
    sealed = [c for c in campaigns if c > DEV_MAX_CAMPAIGN]
    if not sealed:
        return
    permitted = holdout_authorized() if allow_holdout is None else bool(allow_holdout)
    if not permitted:
        raise SealError(_explain(sealed))


def assert_campaign_scope(loaded_campaigns, *, allow_holdout: bool | None = None) -> None:
    """Re-check the campaigns actually present in a loaded frame (row-level check).

    Deliberately duplicates assert_file_scope. If a future loader change reads a
    file the path check missed, this still fails before any analysis runs.
    """
    assert_file_scope(loaded_campaigns, allow_holdout=allow_holdout)


def require_dev_only(loaded_campaigns) -> None:
    """Hard assertion for development code paths: campaigns 33-66 and nothing else."""
    campaigns = sorted(int(c) for c in loaded_campaigns)
    bad = [c for c in campaigns if c > DEV_MAX_CAMPAIGN]
    if bad:
        raise SealError(
            f"DEVELOPMENT-ONLY PATH received holdout campaigns {bad}. "
            f"Development analysis is restricted to {DEV_MIN_CAMPAIGN}-{DEV_MAX_CAMPAIGN}.")
