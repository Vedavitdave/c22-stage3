#!/usr/bin/env python3
"""Score trades with the frozen Stage 3 policy. Every decision is NO_ACTION.

    python run_model.py --trades-dir "/path/to/User Trades" --output "./predictions.csv"
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from model import build_history, load_artifact, predict_decisions  # noqa: E402
from loader import load_panel  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="C22 Stage 3 frozen abstention policy")
    ap.add_argument("--trades-dir", required=True, help="directory of campaign trade files")
    ap.add_argument("--output", required=True, help="path for the predictions CSV")
    ap.add_argument("--model-artifact", default=None,
                    help="model_artifact.json (default: ../model/model_artifact.json)")
    ap.add_argument("--max-campaign", type=int, default=None,
                    help="optional: score only campaigns at or below this number")
    a = ap.parse_args(argv)

    art_path = Path(a.model_artifact) if a.model_artifact else \
        Path(__file__).resolve().parent.parent / "model" / "model_artifact.json"
    artifact = load_artifact(art_path)

    panel = build_history(load_panel(a.trades_dir, max_campaign=a.max_campaign))
    out = predict_decisions(panel, panel, artifact)

    Path(a.output).parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(a.output, index=False)
    print(f"scored {len(out):,} trades -> {a.output}")
    print(f"decisions: {out['decision'].value_counts().to_dict()}  (frozen policy: NO_ACTION)")
    print(f"monitoring flags (not actions): "
          f"C2={int(out.monitor_C2_X1both.sum())} C1={int(out.monitor_C1_X1all.sum())} "
          f"C3={int(out.monitor_C3_X5.sum())} C4={int(out.monitor_C4_X7.sum())} "
          f"P1={int(out.monitor_P1.sum())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
