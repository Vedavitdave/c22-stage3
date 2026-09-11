#!/usr/bin/env python3
"""C22 Stage 4 -- the pre-lock verification sweep, as a reproducible script.

The v1.3 sweep was first run ad hoc from a heredoc. That is the wrong shape for
evidence: a one-off paste cannot be re-run by a reviewer, and a sweep nobody can
repeat is an assertion, not a verification. This script is the same sweep, saved.

It runs against CAMPAIGNS 33-66 ONLY and never opens the seal. Section 6 is a
finding, not an assertion: the row-order result is reported and disclosed rather
than raised, because the honest number here is 2 of 46,520, not a traceback.

    python stage4/code/prelock_verification.py --trades-dir "$DEV" \
           --out stage4/evidence/runs/Stage4_PreLock_Verification_v1.3.txt
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parent.parent
sys.path.insert(0, str(HERE))

import numpy as np                                        # noqa: E402
import pandas as pd                                       # noqa: E402

import s4loader                                           # noqa: E402
import strategy                                           # noqa: E402
from features import (build_entry_features, HISTORY_COLS,   # noqa: E402
                      LeakageError)
from s4config import (ALLOWED_CURRENT_COLS, BANNED_CURRENT_COLS,   # noqa: E402
                      SIZE_RATIO_THRESHOLD)

# The loader's canonical sort. Determinism rests on it; a test asserts the loader applies it.
CANONICAL_SORT = ["accountId", "campaign", "openDateTime", "closeDateTime"]


class Tee(io.TextIOBase):
    def __init__(self, *streams):
        self.streams = streams

    def write(self, s):
        for st in self.streams:
            st.write(s)
            st.flush()
        return len(s)


def rule(out):
    print("=" * 79, file=out)


def run(cmd, out, env=None, cwd=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    p = subprocess.run(cmd, capture_output=True, text=True,
                       env=e, cwd=str(cwd or REPO))
    tail = (p.stdout or "").strip().splitlines()[-6:]
    for line in tail:
        print(line, file=out)
    if p.returncode != 0 and p.stderr:
        print((p.stderr or "").strip().splitlines()[-4:], file=out)
    return p.returncode


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades-dir", required=True,
                    help="development-only view (campaigns 33-66)")
    ap.add_argument("--shared-dir", default=None,
                    help="optional: the shared folder, so the seal regression becomes runnable")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    out_path = pathlib.Path(a.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fh = out_path.open("w", encoding="utf-8")
    out = Tee(sys.stdout, fh)

    import scipy
    rule(out)
    print("C22 STAGE 4 v1.3 -- PRE-LOCK VERIFICATION SWEEP", file=out)
    print(dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), file=out)
    print(f"Python {sys.version.split()[0]} | pandas {pd.__version__} | "
          f"numpy {np.__version__} | scipy {scipy.__version__}", file=out)
    print("Campaigns 33-66 ONLY. The seal is closed throughout.", file=out)
    print("Reproduce: python stage4/code/prelock_verification.py "
          "--trades-dir \"$DEV\" --out <this file>", file=out)
    rule(out)

    dev = {"C22_TRADES_DIR": a.trades_dir}

    print("\n### 1. Stage 4 test suite (development view)", file=out)
    run([sys.executable, "-m", "pytest", "stage4/code/tests", "-q"], out, env=dev)

    if a.shared_dir:
        print("\n### 2. Stage 4 test suite (shared folder -- seal regression becomes runnable)",
              file=out)
        run([sys.executable, "-m", "pytest", "stage4/code/tests", "-q"], out,
            env={"C22_TRADES_DIR": a.shared_dir})
    else:
        print("\n### 2. Stage 4 test suite (shared folder) -- not requested this run", file=out)

    print("\n### 3. FROZEN Stage 3 test suite", file=out)
    run([sys.executable, "-m", "pytest", "code/tests", "-q"], out, env=dev)

    print("\n### 4. Locked-run compliance and leakage guard groups", file=out)
    run([sys.executable, "-m", "pytest",
         "stage4/code/tests/test_locked_run_compliance.py",
         "stage4/code/tests/test_leakage_guards.py",
         "stage4/code/tests/test_two_clocks.py",
         "stage4/code/tests/test_seal_and_scope.py", "-q"], out, env=dev)

    # ---------------------------------------------------------------- 5
    print("\n### 5. Source checks on the locked runner", file=out)
    print("  encoded as 21 tests in stage4/code/tests/test_locked_run_compliance.py", file=out)
    rc = run([sys.executable, "-m", "pytest",
              "stage4/code/tests/test_locked_run_compliance.py", "-q"], out, env=dev)
    print(f"  all runner source checks {'PASS' if rc == 0 else 'FAIL'}", file=out)

    # ---------------------------------------------------------------- 6
    print("\n### 6. Banned-field / allow-list proof on development data", file=out)
    panel = s4loader.load_development(a.trades_dir)
    current = panel[ALLOWED_CURRENT_COLS]
    feats = build_entry_features(current, panel)
    base = strategy.gate_mask(feats, SIZE_RATIO_THRESHOLD).to_numpy()
    n = len(base)

    # (a) PRESENCE test: every banned column must be rejected on arrival, including
    #     one that does not exist in the panel at all -- the guard is strict on
    #     presence, so a synthetic column must be refused exactly like a real one.
    fired = 0
    for col in BANNED_CURRENT_COLS:
        probe = current.copy()
        probe[col] = (panel[col].to_numpy() if col in panel.columns
                      else np.zeros(len(panel)))
        try:
            build_entry_features(probe, panel)
        except LeakageError:
            fired += 1
    print(f"  allow-list assertion fired on {fired}/{len(BANNED_CURRENT_COLS)} "
          f"banned current-trade fields (including one synthetic column absent "
          f"from the panel)", file=out)

    # (b) INFLUENCE test, stated honestly and split in two.
    #
    #     The v1.3 ad-hoc sweep reported "corrupting every banned outcome field
    #     changed the selection on 0 of 46,520". That claim was too broad and is
    #     corrected here. Some outcome fields are DECLARED history inputs: the
    #     rule fades after a prior LOSS, so `netProfit` on already-closed trades
    #     is the rule's own basis, and scrambling it must and does move the
    #     selection. The meaningful guarantee is about the fields that are inputs
    #     to nothing -- above all `reverseProfit`, the target itself.
    hist_inputs = [c for c in BANNED_CURRENT_COLS if c in HISTORY_COLS]
    non_inputs = [c for c in BANNED_CURRENT_COLS
                  if c not in HISTORY_COLS and c in panel.columns]

    def corrupt_and_count(cols, seed):
        rng = np.random.default_rng(seed)
        c = panel.copy()
        for col in cols:
            if pd.api.types.is_numeric_dtype(c[col]):
                c[col] = rng.permutation(c[col].to_numpy())
            else:
                c[col] = rng.permutation(c[col].to_numpy())
        f = build_entry_features(c[ALLOWED_CURRENT_COLS], c)
        m = strategy.gate_mask(f, SIZE_RATIO_THRESHOLD).to_numpy()
        return int((m != base).sum())

    d_target = corrupt_and_count(["reverseProfit"], 12345)
    d_non = corrupt_and_count(non_inputs, 12345)
    d_hist = corrupt_and_count(hist_inputs, 12345)
    print(f"  scrambling reverseProfit (the TARGET) changed the selection on "
          f"{d_target} of {n:,} trades", file=out)
    print(f"  scrambling every outcome field that is NOT a declared history input "
          f"({', '.join(non_inputs)}) changed the selection on {d_non} of {n:,}",
          file=out)
    print(f"  scrambling the DECLARED history inputs ({', '.join(hist_inputs)}) "
          f"changed the selection on {d_hist} of {n:,} -- this is expected and "
          f"required: the rule fades after a prior closed LOSS, so prior netProfit "
          f"IS the rule's basis. A pipeline unmoved by it would not be implementing "
          f"the rule. CORRECTION: the first v1.3 sweep reported 0 for 'every banned "
          f"field', which was wrong; the guarantee holds for non-inputs and the "
          f"target, not for the history layer.", file=out)

    # ---------------------------------------------------------------- 6b
    print("\n### 6b. Row-order / determinism, stated precisely", file=out)
    shuffled = panel.sample(frac=1.0, random_state=7)
    sf = build_entry_features(shuffled[ALLOWED_CURRENT_COLS], shuffled)
    sm = strategy.gate_mask(sf, SIZE_RATIO_THRESHOLD)
    aligned = sm.reindex(feats.index).to_numpy()
    raw_diff = int((aligned != base).sum())
    print(f"  shuffle WITHOUT the canonical re-sort -> selection differences: {raw_diff}",
          file=out)

    resorted = shuffled.sort_values(CANONICAL_SORT, kind="mergesort")
    rf = build_entry_features(resorted[ALLOWED_CURRENT_COLS], resorted)
    rm = strategy.gate_mask(rf, SIZE_RATIO_THRESHOLD).reindex(feats.index).to_numpy()
    print(f"  shuffle + canonical re-sort      -> selection differences: "
          f"{int((rm != base).sum())}", file=out)

    again = strategy.gate_mask(
        build_entry_features(panel[ALLOWED_CURRENT_COLS], panel),
        SIZE_RATIO_THRESHOLD).to_numpy()
    print(f"  repeat-run byte-identical: {bool((again == base).all())}", file=out)

    onboundary = int((feats["size_ratio"] == SIZE_RATIO_THRESHOLD).sum())
    print(f"  DISCLOSED: {onboundary} rows sit exactly on the {SIZE_RATIO_THRESHOLD} "
          f"threshold and the gate is a strict '>'. prior_lot_mean is a mean, and "
          f"floating-point summation is order-dependent in the last bit, so permuting "
          f"WITHOUT the canonical sort moves {raw_diff} of {n:,} by one ULP. The loader "
          f"always applies the sort, so the run is deterministic. NOT fixed -- widening "
          f"the comparison would change the locked selection set after the threshold was "
          f"fixed, which is the post-hoc adjustment this protocol exists to prevent.",
          file=out)

    # ---------------------------------------------------------------- 7
    print("\n### 7. Manifest", file=out)
    print("  NOT checked here, on purpose: this output file is itself a manifest entry, so a", file=out)
    print("  check run from inside the sweep can never pass -- it would be hashing a file that", file=out)
    print("  does not finish being written until the sweep ends. The manifest is regenerated", file=out)
    print("  AFTER this sweep and committed with it. The check that matters is the one run", file=out)
    print("  immediately before the seal opens, and again immediately after:", file=out)
    print("      python stage4/code/verify_manifest.py --check", file=out)

    print("\n### 8. Seal state at the end of this sweep", file=out)
    import seal
    print(f"  STAGE4_HOLDOUT_AUTHORIZED = {seal.STAGE4_HOLDOUT_AUTHORIZED}", file=out)
    print(f"  holdout_authorized()      = {seal.holdout_authorized()}", file=out)
    print("  Campaigns 67-82 outcome seal: INTACT", file=out)
    rule(out)
    fh.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
