"""Orchestration: raw files -> feature table -> leakage proof -> walk-forward results."""

from __future__ import annotations

import numpy as np
import pandas as pd

from config import OUT_DIR, RULE_B_MULTIPLE
from loader import load_panel, concurrency_report
from features import build_features
import validation as V
import test_leakage


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 200, "display.max_columns", 50)

    panel = load_panel()
    conc = concurrency_report(panel)
    print(
        f"Loaded {len(panel):,} trades | {panel['campaign'].nunique()} campaigns "
        f"| {panel['accountId'].nunique()} accounts"
    )
    print(
        f"Concurrent-open trades: {int(conc.sum())} "
        f"({100*conc.mean():.3f}%) -> equity at open carries no floating P&L\n"
    )

    feats = build_features(panel)

    print("=== LEAKAGE TEST (recompute with the future deleted) ===")
    leak = test_leakage.run(panel, n_samples=150)
    print(leak.to_string(index=False))
    assert leak["passed"].all(), "LEAKAGE DETECTED"
    print("\nAll features reproduce exactly without future data.\n")

    # Universe: trades where the feature is defined at all.
    esc = feats[feats["escalation_after_loss"].notna()].copy()
    print(
        f"Universe with escalation_after_loss defined: {len(esc):,} trades "
        f"({100*len(esc)/len(feats):.1f}% of all)\n"
    )

    print("=== A. ZERO-PARAMETER RULE (threshold from C22's own rulebook) ===")
    rule = lambda d: d["escalation_after_loss"] >= RULE_B_MULTIPLE
    folds_a = V.walk_forward_fixed_rule(esc, rule, f"ruleB_escalation>={RULE_B_MULTIPLE}")
    sum_a = V.summarise(folds_a, f"Rule B escalation after loss (>={RULE_B_MULTIPLE}x)")
    print(pd.Series(sum_a).to_string(), "\n")

    print("=== B. FITTED THRESHOLD (walk-forward, expanding window) ===")
    grid = np.arange(1.0, 5.01, 0.25)
    folds_b = V.walk_forward_fitted_threshold(esc, "escalation_after_loss", grid)
    sum_b = V.summarise(folds_b, "escalation_after_loss, fitted threshold")
    print(pd.Series(sum_b).to_string(), "\n")

    print("=== C. CONTROL: size escalation WITHOUT the loss condition ===")
    sr = feats[feats["size_ratio"].notna()].copy()
    folds_c = V.walk_forward_fixed_rule(
        sr, lambda d: d["size_ratio"] >= RULE_B_MULTIPLE, "size_ratio>=2.5"
    )
    sum_c = V.summarise(folds_c, "size escalation, any prior outcome")
    print(pd.Series(sum_c).to_string(), "\n")

    feats.to_parquet(OUT_DIR / "feature_table.parquet", index=False)
    folds_a.to_csv(OUT_DIR / "walkforward_ruleB.csv", index=False)
    pd.DataFrame([sum_a, sum_b, sum_c]).to_csv(OUT_DIR / "feature_checks.csv", index=False)
    print(f"Written to {OUT_DIR}")


if __name__ == "__main__":
    main()
