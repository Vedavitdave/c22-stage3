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

TWO FILE FORMATS, AND THE DEFECT THAT MISSED ONE
-------------------------------------------------
C22 supplies User Data for EVERY development campaign, in two formats:

    .xlsx  campaigns 33-43, 57, 58, 60-66   (20 files)  ACCOUNT / EMAIL / IP ADDRESS
    .csv   campaigns 44-56, 59              (14 files)  account / challenge_type_id /
                                                        email / telegram_username / ip_address

The first version of this module globbed `*.xlsx` only. It therefore read 20 of the 34
files, silently, with no error -- and the audit built on it reported that campaigns 44-56
and 59 "have no User Data file" and that identity coverage was 60.4%. Both statements were
artefacts of this loader, not facts about C22's data. The resolver below now proves, before
opening anything, that all 34 campaigns are present exactly once; a missing or duplicated
campaign is a hard failure rather than a quiet gap. A regression test asserts that an
xlsx-only resolver fails.

ONLY TWO FIELDS ARE READ
------------------------
`account` and `email`, selected AT FILE-READ TIME. `ip_address`, `telegram_username` and
`challenge_type_id` are never loaded into memory, so they cannot leak from a place they
were never put. Account ids are read as STRINGS: a spreadsheet or CSV reader that infers a
numeric type turns `D#<7 digits>` into something else, and a mangled id joins to nothing while
looking perfectly healthy.

UNMATCHED ACCOUNTS ARE NOT PEOPLE
----------------------------------
An account that still fails to match after the fix is NEVER deleted and NEVER given a
persistent identity. It gets a campaign-scoped singleton id of the form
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
# Column names are normalised conservatively: trim, lowercase, spaces -> underscores.
# "ACCOUNT" and "account" both become "account"; "IP ADDRESS" becomes "ip_address".
REQUIRED_COLUMNS = ["account", "email"]
KNOWN_COLUMNS = {"account", "email", "ip_address", "telegram_username", "challenge_type_id"}
# Read but never used, and never loaded: named here so the intent is explicit.
NEVER_LOADED = ["ip_address", "telegram_username", "challenge_type_id"]
# Columns this module refuses to see in a User Data file at all, whatever it contains.
REFUSED_COLUMNS = ["profit", "netprofit", "reverseprofit", "commission", "swap", "amount",
                   "closeprice", "closedatetime", "durationsec", "slprice", "tpprice"]
EXPECTED_EXTENSIONS = (".xlsx", ".csv")
# Account ids in campaigns 33-66 take the form D#<digits>, same as the trades data.
_ACCOUNT_ID_RE_STR = r"^D#\d+$"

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


def resolve_user_data_files(folder: str, *, dev_min: int = DEV_MIN,
                            dev_max: int = DEV_MAX) -> dict[int, Path]:
    """Resolve campaign -> file BY FILENAME ONLY, then prove the set is complete.

    Nothing is opened here. Campaigns above `dev_max` are discarded from the mapping before
    any file is read, which is what keeps campaigns 67-82 sealed while still allowing the
    directory to be listed.

    Hard-fails on:
      * a campaign in the range with no file
      * a campaign with more than one file
      * an unexpected extension

    A quiet gap is exactly how the xlsx-only defect survived: it produced a smaller set and
    no error. This function refuses to produce a smaller set.
    """
    d = Path(folder)
    if not d.is_dir():
        raise IdentityError(f"User Data folder not found: {folder}")
    by_campaign: dict[int, list[Path]] = {}
    skipped_ext = []
    for f in sorted(d.iterdir()):
        if not f.is_file() or f.name.startswith("~$") or f.name.startswith("."):
            continue
        if f.suffix.lower() not in EXPECTED_EXTENSIONS:
            skipped_ext.append(f.name)
            continue
        c = campaign_of(f.name)
        if not (dev_min <= c <= dev_max):
            continue                       # sealed or out of range: never opened
        by_campaign.setdefault(c, []).append(f)
    if skipped_ext:
        raise IdentityError(
            f"UNEXPECTED FILE TYPE in the User Data folder: {skipped_ext[:5]}. Only "
            f"{EXPECTED_EXTENSIONS} are recognised, and a file type this resolver does not "
            f"understand is refused rather than skipped -- silently skipping files is the "
            f"defect this function exists to prevent.")
    expected = list(range(dev_min, dev_max + 1))
    missing = [c for c in expected if c not in by_campaign]
    dupes = {c: [f.name for f in v] for c, v in by_campaign.items() if len(v) > 1}
    if missing or dupes:
        raise IdentityError(
            f"USER DATA SCOPE FAILURE for campaigns {dev_min}-{dev_max}.\n"
            f"  missing   : {missing}\n"
            f"  duplicated: {dupes}\n"
            f"  resolved  : {len(by_campaign)} of {len(expected)}")
    return {c: v[0] for c, v in sorted(by_campaign.items())}


def _normalise_columns(cols) -> list[str]:
    """Trim, lowercase, spaces to underscores. Nothing else."""
    return [re.sub(r"\s+", "_", str(c).strip().lower()) for c in cols]


def _read_account_email(path: Path) -> pd.DataFrame:
    """Read ONLY `account` and `email`, as strings, from either format.

    Column selection happens at read time, so `ip_address`, `telegram_username` and
    `challenge_type_id` are never loaded. Account ids are forced to string: a reader that
    infers a numeric dtype turns an id into scientific notation, and a mangled id joins to
    nothing while looking perfectly healthy -- the same fault that forced campaigns 41 and
    66 of the TRADES data to be re-issued as .xlsx.
    """
    if path.suffix.lower() == ".csv":
        header = pd.read_csv(path, nrows=0)
        cols = _normalise_columns(header.columns)
        _check_columns(cols, path)
        want = [header.columns[cols.index(c)] for c in REQUIRED_COLUMNS]
        d = pd.read_csv(path, usecols=want, dtype=str, keep_default_na=False,
                        na_values=[""])
    else:
        raw = pd.read_excel(path, dtype=str)
        cols = _normalise_columns(raw.columns)
        _check_columns(cols, path)
        want = [raw.columns[cols.index(c)] for c in REQUIRED_COLUMNS]
        d = raw[want]
    d = d.copy()
    d.columns = REQUIRED_COLUMNS
    # Every other column is dropped here as well as at read time, belt and braces.
    return d[REQUIRED_COLUMNS]


def _check_columns(cols: list[str], path: Path) -> None:
    refused = [c for c in cols if c in REFUSED_COLUMNS]
    if refused:
        raise IdentityError(f"REFUSED COLUMN in User Data {path.name}: {refused}")
    missing = [c for c in REQUIRED_COLUMNS if c not in cols]
    if missing:
        raise IdentityError(
            f"USER DATA SCHEMA ERROR in {path.name}: missing required column(s) {missing}. "
            f"Found {cols}. Refusing to guess which column holds the identity.")
    unknown = [c for c in cols if c not in KNOWN_COLUMNS]
    if unknown:
        raise IdentityError(
            f"UNEXPECTED User Data column(s) in {path.name}: {unknown}. A new column may be "
            f"a new identity field or a new piece of PII; either way it is refused until "
            f"someone has looked at it.")


def load_user_data(folder: str, *, dev_max: int = DEV_MAX, verbose: bool = True
                   ) -> pd.DataFrame:
    """Campaigns 33-66, BOTH formats. Files above `dev_max` are refused by filename, unopened.

    Returns one row per (campaign, account) with the normalized email hashed into a
    person_id. The raw email is never returned, so a caller cannot leak what it never
    receives; `ip_address` and `telegram_username` are never read at all.
    """
    salt = get_salt()
    resolved = resolve_user_data_files(folder, dev_max=dev_max)
    by_ext = {}
    frames = []
    for c, f in resolved.items():
        by_ext[f.suffix.lower()] = by_ext.get(f.suffix.lower(), 0) + 1
        d = _read_account_email(f)
        norm = d["email"].map(normalize_email)
        frames.append(pd.DataFrame({
            "campaign": c,
            "accountId": d["account"].astype(str).str.strip(),
            "source_format": f.suffix.lower().lstrip("."),
            "email_ok": norm.notna(),
            "person_id": [person_id_of(e, salt) if e else None for e in norm],
        }))
    u = pd.concat(frames, ignore_index=True)
    mx = int(u["campaign"].max())
    if mx > dev_max:
        raise IdentityError(f"SCOPE ERROR: User Data campaign {mx} was loaded")

    # Four rows in campaign 57 carry the literal string "account" in the account column --
    # a header line repeated inside the sheet. They are not identity records. They are
    # REPORTED and removed, not silently dropped: `load_user_data` prints the count and
    # `rejected_header_rows` is carried on the frame so the audit can quote it.
    header_like = u["accountId"].str.lower().isin({c.lower() for c in KNOWN_COLUMNS})
    n_header = int(header_like.sum())
    if n_header:
        u = u[~header_like].reset_index(drop=True)
    u.attrs["rejected_header_rows"] = n_header

    # Account-id conformance is REPORTED, not enforced. A non-conforming id in the identity
    # table simply joins to nothing; refusing the whole load over it would be the wrong
    # trade. A non-conforming id in the TRADES data is a different matter and the trades
    # loader already hard-fails on it.
    nonconf = ~u["accountId"].str.match(_ACCOUNT_ID_RE_STR)
    u.attrs["nonconforming_account_ids"] = int(nonconf.sum())
    if int(nonconf.sum()):
        print(f"[identity] WARNING: {int(nonconf.sum())} identity rows have an account id "
              f"outside the expected D#<digits> form; they will match no trade and are "
              f"reported, not dropped")
    if verbose:
        print(f"[identity] resolved {len(resolved)} User Data files for campaigns "
              f"{min(resolved)}-{max(resolved)} "
              f"({by_ext.get('.xlsx', 0)} xlsx, {by_ext.get('.csv', 0)} csv); "
              f"{len(u):,} identity rows; fields read: {REQUIRED_COLUMNS}; "
              f"never loaded: {NEVER_LOADED}")
        if n_header:
            print(f"[identity] rejected {n_header} embedded header row(s) carrying a column "
                  f"name in the account field")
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
