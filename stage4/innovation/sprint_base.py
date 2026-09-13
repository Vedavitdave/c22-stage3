#!/usr/bin/env python3
"""Build the sprint's fold-independent base matrices once and cache them.

The cache lives OUTSIDE the repository because it is keyed by account id. Nothing
account-keyed is ever written under version control.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "code"))

import identity as I                      # noqa: E402
import market as mkt                      # noqa: E402
import sprint_features as sf              # noqa: E402

CACHE = Path(os.environ.get("C22_SPRINT_CACHE", Path.home() / "c22_sprint_cache"))


def build(trades_dir: str, market_file: str, user_data_dir: str | None = None) -> pd.DataFrame:
    panel = sf.load_dev_panel(trades_dir)
    state = sf.build_state(panel)
    stats = sf.within_campaign_habit_stats(panel)
    bars = mkt.bar_features(mkt.load_m1(market_file))
    market = sf.build_market(panel, bars)
    behav = sf.within_campaign_behaviour_stats(panel, market)
    label = sf.breach_proxy_label(panel)

    hin = sf._habit_inputs(panel)
    lbl = pd.DataFrame({"lbl_has_sl": hin["has_sl"].astype(float),
                        "lbl_has_tp": hin["has_tp"].astype(float),
                        "lbl_ell_sl": hin["ell_sl"], "lbl_ell_tp": hin["ell_tp"]},
                       index=panel.index)
    base = pd.concat([
        panel[["accountId", "campaign", "amount", "openDateTime"]],
        state, stats, market, behav, lbl,
    ], axis=1)
    base["breach_proxy"] = label.astype(int)
    base["reverse_profit"] = panel["reverseProfit"]       # LABEL ONLY
    base["net_profit"] = panel["netProfit"]               # for the hand score's own inputs
    if user_data_dir:
        ident = I.load_user_data(user_data_dir)
        joined = I.attach_person_id(panel[["campaign", "accountId"]], ident)
        for c in ("person_id", "person_matched", "account_key"):
            base[c] = joined[c].to_numpy()
        print(f"[identity] persons {base.loc[base.person_matched, 'person_id'].nunique():,} | "
              f"campaign-accounts {base.account_key.nunique():,} | "
              f"trade rows matched {100*base.person_matched.mean():.2f}% | "
              f"User Data campaigns {ident.campaign.nunique()} "
              f"({ident.source_format.value_counts().to_dict()})")
    assert base["campaign"].max() == sf.DEV_MAX_CAMPAIGN
    return base


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades-dir", required=True)
    ap.add_argument("--market-file", required=True)
    ap.add_argument("--user-data-dir", default=None,
                    help="attach person_id / account_key from the identity join")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / "sprint_base.pkl"
    if out.exists() and not a.force:
        print(f"cache already present: {out}")
        return 0
    base = build(a.trades_dir, a.market_file, a.user_data_dir)
    base.to_pickle(out)
    print(f"wrote {out}  rows={len(base):,}  campaigns={base.campaign.min()}-{base.campaign.max()}")
    print(f"breach proxy positive rate: {base.breach_proxy.mean():.4f} "
          f"({int(base.breach_proxy.sum()):,} of {len(base):,})")
    print(f"loss-state rows: {int((base.prior_loss == 1).sum()):,}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
