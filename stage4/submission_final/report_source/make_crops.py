#!/usr/bin/env python3
"""Cut the report's dashboard figures out of the full-page screenshots.

`capture_screenshots.py` drives a real browser against the EXTRACTED package and writes
full-page PNGs at device_scale_factor=2 (3360x2300). The report needs the interesting part of
each page, not the whole scroll, so the crop boxes live here rather than in somebody's shell
history -- otherwise a re-capture silently reframes every figure.

Boxes are (left, top, width, height) in screenshot pixels.

    python make_crops.py [--shots DIR] [--out DIR]
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent

# shot stem -> (asset name, left, top, width, height)
CROPS = {
    "post_1_live":                     ("post_1_live_crop",      600,  760, 1900, 1040),
    "post_2_account":                  ("post_2_account_crop",   600,  690, 2660, 1460),
    "live_3_campaign":                 ("live_3_campaign_crop",  600,  980, 1900, 1190),
    "post_4_failure":                  ("post_4_failure_crop",   600,  690, 2660, 1210),
    "post_5b_cohort_complete_history": ("post_5b_cohort_crop",   600,  690, 2660, 1410),
    "post_6_model":                    ("post_6_model_crop",     600,  760, 1900, 1200),
    "post_7_pilot":                    ("post_7_pilot_crop",     600,  690, 2660, 1330),
    "post_8_refusal":                  ("post_8_refusal_crop",   600,  380, 1900,  740),
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default="/tmp/pkgverify/shots")
    ap.add_argument("--out", default=str(HERE / "assets"))
    a = ap.parse_args()
    shots, out = Path(a.shots), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for stem, (name, x, y, w, h) in CROPS.items():
        src = shots / f"{stem}.png"
        if not src.is_file():
            raise SystemExit(f"MISSING SHOT: {src}")
        im = Image.open(src).convert("RGB")
        if (x + w, y + h) > im.size:
            raise SystemExit(f"{stem}: crop {x+w}x{y+h} exceeds shot {im.size}")
        im.crop((x, y, x + w, y + h)).save(out / f"{name}.png")
        print(f"{name}.png  {w}x{h}  from {stem}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
