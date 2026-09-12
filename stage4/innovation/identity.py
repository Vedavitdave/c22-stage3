#!/usr/bin/env python3
"""Persistent person identity for campaigns 33-66.

C22's confirmed ground truth, 11 September 2026:

    Trading account ids are reused and reassigned randomly each campaign to new
    users. Email identifies the same individual across campaigns.

So:
    (campaign, accountId)   one campaign-specific trading ACCOUNT
    normalized email        one persistent PERSON across campaigns
    accountId alone         NOT persistent. Never a cross-campaign key.

EMAIL IS A JOIN KEY, NEVER A FEATURE
------------------------------------
Email exists here to establish identity and nothing else. No email-derived value --
not the domain, not the length, not a hash, not a frequency count keyed on it -- may
reach a model. A test asserts the model feature frames contain no such column.

PERSON_ID IS ANONYMOUS AND THE SALT IS NOT COMMITTED
----------------------------------------------------
person_id = SHA-256(salt || normalized_email), truncated. The salt is 32 random bytes
generated once into the out-of-repository cache directory (mode 0600) and is NEVER
committed. Without it a person_id cannot be reversed by guessing addresses, which an
unsalted hash of an email would allow immediately. No email-to-person_id mapping is
written inside the repository either.

NORMALIZATION IS CONSERVATIVE AND DOCUMENTED
---------------------------------------------
Exactly two operations, both lossless in intent and both reversible in meaning:
    1. strip surrounding whitespace
    2. lowercase
That is all. No gmail dot-folding, no plus-tag stripping, no fuzzy or edit-distance
matching, no domain canonicalisation. Inventing matches would manufacture identity,
and a manufactured identity is worse than a missing one because it is invisible.

UNMATCHED ACCOUNTS ARE NOT PEOPLE
----------------------------------
Fourteen of the 34 development campaigns have no User Data file at all, and a few
accounts within a covered campaign fail to match. Those rows are NEVER deleted and
NEVER given a persistent identity. They get a campaign-scoped singleton id of the form
`ACCT:<campaign>:<accountId>` which by construction cannot join to any other campaign.
Reported coverage, not silent loss.
"""
from __future__ import annotations

import glob
import hashlib
import os
import re
import secrets
from pathlib import Path

import numpy as np
import pandas as pd

DEV_MIN, DEV_MAX = 33, 66
CACHE = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))
SALT_FILE = CACHE / "person_salt.txt"
USER_DATA_COLUMNS = ["ACCOUNT", "EMAIL", "IP ADDRESS"]
# Columns this module refuses to read from a User Data file, whatever it contains.
REFUSED_COLUMNS = ["profit", "netProfit", "reverseProfit", "commission", "swap", "amount",
                   "closePrice", "closeDateTime", "durationSec", "slPrice", "tpPrice"]

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class IdentityError(RuntimeError):
    """Raised when the identity join cannot be trusted."""


# ---------------------------------------------------------------------------
# salt and person_id
# ---------------------------------------------------------------------------

def get_salt() -> bytes:
    """Read the person-id salt, creating it once. Never inside the repository."""
    CACHE.mkdir(parents=True, exist_ok=True)
    if not SALT_FILE.exists():
        SALT_FILE.write_text(secrets.token_hex(32), encoding="utf-8")
        os.chmod(SALT_FILE, 0o600)
    salt = SALT_FILE.read_text(encoding="utf-8").strip()
    if len(salt) < 32:
        raise IdentityError(f"person-id salt at {SALT_FILE} is too short to be a salt")
    return salt.encode()


def normalize_email(value) -> str | None:
    """Trim surrounding whitespace and lowercase. Nothing else, ever.

    Returns None for a value that is missing or does not have the shape of an address;
    those rows are reported as malformed, never guessed at.
    """
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None
    s = str(value).strip().lower()
    if not s or not _EMAIL_RE.match(s):
        return None
    return s


def person_id_of(normalized_email: str, salt: bytes) -> str:
    return "P" + hashlib.sha256(salt + b"|" + normalized_email.encode()).hexdigest()[:16]


def account_scoped_id(campaign, account_id: str) -> str:
    """A singleton id for an account with no confirmed person. Cannot join across
    campaigns, by construction: the campaign number is inside the key."""
    return f"ACCT:{int(campaign)}:{account_id}"


# ---------------------------------------------------------------------------
# loading
# ---------------------------------------------------------------------------

def campaign_of(path: str) -> int:
    m = re.search(r"Campaign (\d+)", os.path.basename(path))
    if not m:
        raise IdentityError(f"cannot read a campaign number from the filename: {path}")
    return int(m.group(1))


def load_user_data(folder: str) -> pd.DataFrame:
    """Campaigns 33-66 only. Files above 66 are refused by filename, unopened.

    Returns one row per (campaign, ACCOUNT) with the normalized email hashed into a
    person_id. The raw email is never returned, so a caller cannot leak what it never
    receives.
    """
    salt = get_salt()
    files = sorted(glob.glob(os.path.join(folder, "*.xlsx")), key=campaign_of)
    keep = [p for p in files if DEV_MIN <= campaign_of(p) <= DEV_MAX]
    if not keep:
        raise IdentityError(f"no User Data files in campaigns {DEV_MIN}-{DEV_MAX} under {folder}")
    frames = []
    for p in keep:
        c = campaign_of(p)
        d = pd.read_excel(p)
        d.columns = [str(x).strip() for x in d.columns]
        bad = [x for x in d.columns if x in REFUSED_COLUMNS]
        if bad:
            raise IdentityError(f"REFUSED COLUMN in User Data {p}: {bad}")
        unexpected = [x for x in d.columns if x not in USER_DATA_COLUMNS]
        if unexpected:
            raise IdentityError(f"UNEXPECTED User Data columns in {p}: {unexpected}")
        norm = d["EMAIL"].map(normalize_email)
        frames.append(pd.DataFrame({
            "campaign": c,
            "accountId": d["ACCOUNT"].astype(str).str.strip(),
            "email_ok": norm.notna(),
            "person_id": [person_id_of(e, salt) if e else None for e in norm],
        }))
    u = pd.concat(frames, ignore_index=True)
    mx = int(u["campaign"].max())
    if mx > DEV_MAX:
        raise IdentityError(f"SCOPE ERROR: User Data campaign {mx} was loaded")
    return u


# ---------------------------------------------------------------------------
# the join
# ---------------------------------------------------------------------------

def attach_person_id(panel: pd.DataFrame, user_data: pd.DataFrame) -> pd.DataFrame:
    """Attach person_id to a trade panel. Many trades to ONE identity row.

    Hard-fails on an unexplained many-to-many expansion: if the identity table has a
    duplicate (campaign, accountId), the merge would silently multiply trade rows and
    every downstream count would be wrong in a way no metric would reveal.
    """
    if len(panel) == 0:
        raise IdentityError("empty trade panel")
    ident = user_data.copy()
    dup = ident.duplicated(subset=["campaign", "accountId"], keep=False)
    if dup.any():
        n = int(dup.sum())
        # A duplicate is tolerable ONLY if every duplicate row agrees on the person.
        conflict = (ident[dup].groupby(["campaign", "accountId"])["person_id"]
                    .nunique(dropna=False) > 1)
        if conflict.any():
            raise IdentityError(
                f"IDENTITY JOIN FAILURE: {int(conflict.sum())} (campaign, accountId) keys map "
                f"to more than one person. A many-to-many join would multiply trade rows and "
                f"silently corrupt every count downstream, so the load is refused. Resolve the "
                f"identity table with C22 before continuing.")
        ident = ident.drop_duplicates(subset=["campaign", "accountId"], keep="first")
        print(f"[identity] {n} exactly-duplicated identity rows collapsed (same person, no conflict)")

    before = len(panel)
    out = panel.merge(ident[["campaign", "accountId", "person_id", "email_ok"]],
                      on=["campaign", "accountId"], how="left", validate="many_to_one")
    if len(out) != before:
        raise IdentityError(
            f"IDENTITY JOIN FAILURE: the panel changed from {before:,} to {len(out):,} rows. "
            f"The join must be many-trades-to-one-identity-row.")
    out.index = panel.index

    unmatched = out["person_id"].isna()
    out["person_matched"] = ~unmatched
    out.loc[unmatched, "person_id"] = [
        account_scoped_id(c, a) for c, a in
        zip(out.loc[unmatched, "campaign"], out.loc[unmatched, "accountId"])]
    # explicit bool cast rather than fillna on an object column: pandas is deprecating
    # the silent downcast, and a silently-object "boolean" column is a real hazard here
    # because `~out["email_ok"]` on object dtype does not mean what it looks like.
    out["email_ok"] = out["email_ok"].astype("boolean").fillna(False).astype(bool)
    # campaign-local account key, for everything that is legitimately campaign-local
    out["account_key"] = (out["campaign"].astype(str) + ":" + out["accountId"].astype(str))
    return out


def assert_no_email_derived_column(df: pd.DataFrame) -> pd.DataFrame:
    """Identity columns must never reach a model. Strict on presence, not use."""
    banned = {"email", "EMAIL", "email_ok", "person_id", "normalized_email", "email_domain",
              "email_hash", "accountId", "ACCOUNT", "account_key", "IP ADDRESS", "person_matched"}
    hit = [c for c in df.columns if c in banned or "email" in c.lower()]
    if hit:
        raise IdentityError(
            f"IDENTITY LEAKAGE GUARD: identity column(s) reached a model feature frame: {hit}. "
            f"Email and person_id are join keys and grouping keys. They are never features.")
    return df
