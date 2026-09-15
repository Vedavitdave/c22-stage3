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

TWO ACCOUNT-COLUMN NAMES, CONFIRMED BY C22
-------------------------------------------
C22 renamed the User Data account column partway through the holdout and confirmed on
15 September 2026, verbatim: "Yes that's correct. It's simply renamed."

    campaigns 33-77   `account`
    campaigns 78-82   `account_id`

Same meaning, same values, same within-campaign join to `accountId` in User Trades. Both
are normalised to the canonical internal field `account` and nothing downstream can tell
which spelling a file used.

EXACTLY ONE of the two may be present. Neither is a hard failure; BOTH is also a hard
failure, because a file carrying two account-shaped columns is a file whose identity column
we would have to pick, and picking is guessing. The rename is a fact C22 supplied; a
precedence rule would be a fact we invented.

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

ONLY TWO COLUMN *VALUES* ARE MATERIALISED -- AND THE CLAIM THAT WAS ONCE WRONG
------------------------------------------------------------------------------
Be precise, because an earlier version of this docstring was not.

  * COLUMN NAMES may be inspected. They must be: the file has to be asked which account
    spelling it uses and whether it carries a refused column, and that question is answered
    from the header alone.
  * Only the VALUES of the detected account column and of `email` are ever materialised
    into the returned DataFrame -- in BOTH formats.

The earlier version said `ip_address`, `telegram_username` and `challenge_type_id` were
"never loaded into memory". For the `.csv` path that was true: it read the header, then
re-read with `usecols`. For the `.xlsx` path it was FALSE. That branch ran
`pd.read_excel(path, dtype=str)` -- materialising the ENTIRE SHEET -- and only then selected
two columns. Every other column, IP addresses among them, was in process memory for the
lifetime of that call. Nothing was printed, retained, written or used, but the claim in this
docstring did not match the code, and a privacy claim that does not match the code is worse
than no claim: it stops anyone looking.

Both paths now do header-then-body with an explicit column list, so the statement above is
true of the code rather than of the intention. `ip_address` and its split variants,
`telegram_username`, `challenge_type_id`, `device_id`, `platform` and `device_type` are
named, expected, and never materialised. Account ids are read as STRINGS: a reader that
infers a numeric type turns `D#<7 digits>` into something else, and a mangled id joins to
nothing while looking perfectly healthy.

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
import openpyxl
import pandas as pd

DEV_MIN, DEV_MAX = 33, 66
CACHE = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))
SALT_FILE = CACHE / "person_salt.txt"
# Column names are normalised conservatively: trim, lowercase, spaces -> underscores.
# "ACCOUNT" and "account" both become "account"; "IP ADDRESS" becomes "ip_address".
# The canonical internal field name. Whichever spelling a file uses, the frame this module
# returns calls it `account`, so nothing downstream can depend on the spelling.
CANONICAL_ACCOUNT = "account"
# Exactly one of these may appear in a User Data file. C22 renamed the column at campaign
# 78 and confirmed the two are the same field with the same meaning.
ACCOUNT_COLUMN_ALIASES = ("account", "account_id")
REQUIRED_COLUMNS = [CANONICAL_ACCOUNT, "email"]
# Every column name this module expects to SEE. Seeing a name is not reading its values.
KNOWN_COLUMNS = {
    "account", "account_id", "email",
    "ip_address", "telegram_username", "challenge_type_id",
    # the campaign 78+ schema
    "ip_address_(sign_up)", "ip_address_(tl_user_activity)",
    "device_id", "platform", "device_type",
}
# Named so the intent is explicit: these column NAMES are expected in the header, and their
# VALUES are never materialised into any frame this module returns.
NEVER_MATERIALISED = ["ip_address", "telegram_username", "challenge_type_id",
                      "ip_address_(sign_up)", "ip_address_(tl_user_activity)",
                      "device_id", "platform", "device_type"]
# Retained under its old name for callers and tests that already import it.
NEVER_LOADED = NEVER_MATERIALISED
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


def detect_account_column(cols: list[str], path: Path) -> str:
    """Return the ONE normalised account-column name this file uses.

    Neither present  -> refuse. Both present -> refuse, rather than pick.

    Refusing when both appear is the part that matters. A precedence rule ("prefer
    `account`") would be a fact this module invented about C22's data; the rename is a fact
    C22 supplied. A file carrying both is a file we do not understand, and a silently
    wrong identity column merges or splits traders' histories invisibly.
    """
    present = [c for c in ACCOUNT_COLUMN_ALIASES if c in cols]
    if not present:
        raise IdentityError(
            f"USER DATA SCHEMA ERROR in {path.name}: no account column. Expected exactly "
            f"one of {list(ACCOUNT_COLUMN_ALIASES)}. Found {cols}. Refusing to guess which "
            f"column holds the identity.")
    if len(present) > 1:
        raise IdentityError(
            f"USER DATA SCHEMA ERROR in {path.name}: {present} are BOTH present. Exactly "
            f"one account column is permitted. C22 confirmed `account_id` is a rename of "
            f"`account`, not a second field, so a file carrying both is not a file this "
            f"module understands. Choosing between them would be guessing, and a wrong "
            f"identity column merges or splits trader histories invisibly. Refusing.")
    return present[0]


def _read_account_email(path: Path) -> pd.DataFrame:
    """Materialise ONLY the account column and `email`, as strings, from either format.

    Two reads in both branches:
      1. HEADER ONLY -- column NAMES, no values. This is how the file is asked which
         account spelling it uses and whether it carries a refused column.
      2. BODY, with an explicit two-column list. No other column's values are ever
         materialised into the returned frame.

    The `.xlsx` branch previously ran `pd.read_excel(path, dtype=str)` and subset
    afterwards, which pulled the whole sheet -- IP addresses included -- into memory while
    the docstring claimed those columns were "never loaded". `usecols` is passed to the
    reader now, so the claim is a property of the code.

    Account ids are forced to string: a reader that infers a numeric dtype turns an id into
    scientific notation, and a mangled id joins to nothing while looking perfectly healthy
    -- the fault that forced campaigns 41 and 66 of the TRADES data to be re-issued.
    """
    is_csv = path.suffix.lower() == ".csv"

    # --- 1. header only: names, never values -----------------------------------------
    original = _read_header_names(path)
    cols = _normalise_columns(original)
    _check_columns(cols, path)
    acct = detect_account_column(cols, path)
    i_acct, i_email = cols.index(acct), cols.index("email")

    # --- 2. body: exactly two columns -------------------------------------------------
    if is_csv:
        # pandas passes usecols down to the C parser, which skips the other fields.
        d = pd.read_csv(path, usecols=[original[i_acct], original[i_email]], dtype=str,
                        keep_default_na=False, na_values=[""])
    else:
        d = _read_xlsx_two_columns(path, i_acct, i_email, original)

    got = _normalise_columns(d.columns)
    if sorted(got) != sorted([acct, "email"]):
        raise IdentityError(
            f"USER DATA READ ERROR in {path.name}: asked for the account and email "
            f"columns and received "
            f"{list(d.columns)}. The body read must materialise the account column and "
            f"email and nothing else; a reader that returned more has already defeated the "
            f"guarantee. Refusing.")

    d = d.copy()
    d.columns = [CANONICAL_ACCOUNT if c == acct else c for c in got]
    out = d[REQUIRED_COLUMNS]
    assert_no_pii_columns(out, path)
    return out


def _read_header_names(path: Path) -> list[str]:
    """Column NAMES only. No row of values is materialised by this call.

    TRAILING EMPTY HEADER CELLS ARE DROPPED, AND ONLY TRAILING ONES
    ---------------------------------------------------------------
    C22's `.xlsx` files carry a trailing empty column: campaign 33's header is
    `('ACCOUNT', 'EMAIL', 'IP ADDRESS', None)` with no data under the fourth. `pandas`
    hides that; `openpyxl` reports it faithfully. Reading the header through openpyxl
    therefore surfaced a column the old path never showed, and the unknown-column guard
    correctly refused every real file -- a regression the synthetic tests could not see,
    because a frame written by `to_excel` has no stray trailing column. The development
    data caught it.

    An empty header at the END is a spreadsheet artefact and is dropped. An empty header
    BEFORE a populated one is not: that is a real column whose name is missing, it could be
    anything including a new identity field or new PII, and it is left in place so the
    unknown-column guard refuses the file. Dropping those too would be the convenient fix
    and the wrong one.
    """
    if path.suffix.lower() == ".csv":
        return list(pd.read_csv(path, nrows=0).columns)
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        ws = wb[wb.sheetnames[0]]
        for row in ws.iter_rows(min_row=1, max_row=1, values_only=True):
            names = ["" if v is None else str(v) for v in row]
            while names and not names[-1].strip():
                names.pop()
            return names
        return []
    finally:
        wb.close()


def _read_xlsx_two_columns(path: Path, i_a: int, i_e: int, original: list[str]
                           ) -> pd.DataFrame:
    """Read two columns out of a worksheet without building the rest of the sheet.

    WHY NOT `pd.read_excel(usecols=...)`
    ------------------------------------
    Because it does not do what it looks like it does. pandas reads the whole sheet through
    the engine into Python lists and applies `usecols` afterwards, so every IP address and
    device id in the file is materialised and then thrown away. Measured, not assumed:
    instrumenting `OpenpyxlReader.get_sheet_data` shows every cell value present. Passing
    `usecols` would have let this module repeat its old false claim in a milder form.

    WHAT THIS DOES INSTEAD, AND THE RESIDUAL, STATED EXACTLY
    --------------------------------------------------------
    openpyxl in read-only mode, restricted to the column window that spans the two wanted
    columns, keeping only those two cells per row.

      * Cells OUTSIDE that window are never yielded and never become Python values.
      * Cells INSIDE the window but between the two wanted columns are yielded by the row
        parser and discarded immediately, un-retained. In C22's files the account and email
        columns are adjacent, so this window is the two wanted columns and nothing else.

    The honest limit: a zip-backed XML row parser must walk a row's cells to reach the ones
    it wants. "Never materialised" is a claim about the returned frame and about retained
    values, and that is the claim this module now makes. It does not claim a byte of the
    file is untouched by a parser, because that would not be true of any reader.
    """
    lo, hi = min(i_a, i_e), max(i_a, i_e)
    ka, ke = i_a - lo, i_e - lo
    accounts: list[str | None] = []
    emails: list[str | None] = []
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        ws = wb[wb.sheetnames[0]]
        for n, row in enumerate(ws.iter_rows(min_col=lo + 1, max_col=hi + 1,
                                             values_only=True)):
            if n == 0:
                continue                      # header, already inspected by name
            a = row[ka] if ka < len(row) else None
            e = row[ke] if ke < len(row) else None
            if a is None and e is None:
                continue                      # trailing blank row
            accounts.append(None if a is None else str(a))
            emails.append(None if e is None else str(e))
    finally:
        wb.close()
    return pd.DataFrame({original[i_a]: pd.Series(accounts, dtype="object"),
                         original[i_e]: pd.Series(emails, dtype="object")})


def assert_no_pii_columns(frame: pd.DataFrame, path: Path | None = None) -> None:
    """The returned frame carries the canonical account and email, and nothing else.

    Belt and braces over the explicit `usecols`: if a future reader change, a merged cell,
    or an unnamed index column ever widened the body read, this catches it at the boundary
    rather than letting a PII column travel downstream.
    """
    cols = _normalise_columns(frame.columns)
    leaked = [c for c in cols if c in NEVER_MATERIALISED]
    if leaked:
        raise IdentityError(
            f"PII LEAK{f' in {path.name}' if path else ''}: {leaked} reached a returned "
            f"frame. Only the account column and email may be materialised.")
    unexpected = [c for c in cols if c not in REQUIRED_COLUMNS]
    if unexpected:
        raise IdentityError(
            f"UNEXPECTED COLUMN{f' in {path.name}' if path else ''}: {unexpected}. The "
            f"identity frame carries exactly {REQUIRED_COLUMNS}.")


def _check_columns(cols: list[str], path: Path) -> None:
    refused = [c for c in cols if c in REFUSED_COLUMNS]
    if refused:
        raise IdentityError(f"REFUSED COLUMN in User Data {path.name}: {refused}")
    if "email" not in cols:
        raise IdentityError(
            f"USER DATA SCHEMA ERROR in {path.name}: missing required column 'email'. "
            f"Found {cols}. Email is the only persistent person identifier; without it "
            f"this file cannot be joined to a person at all.")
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
    receives. Either account spelling -- `account` or the campaign-78-onward `account_id` --
    is accepted and normalised to the canonical `account`; the returned frame is identical
    either way. IP, Telegram, challenge-type, device, platform and device-type column
    VALUES are never materialised in either format.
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
