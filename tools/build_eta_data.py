#!/usr/bin/env python3
"""Build data/eta_sweep.json for the interactive field-magnitude explorer.

    python3 tools/build_eta_data.py --rows <paper>/analysis/rebuttal/E21_eta_rd/flare_rows.csv

The source holds one row per (protocol, eta, image) for the lam32 rung on the
40-image subjective-study set. This script takes the arithmetic mean over the
images at each (protocol, eta) -- the same aggregation as the experiment's own
summary table, which --check reproduces so the page cannot quietly disagree
with the paper.

WHAT THE TWO PROTOCOLS ARE
--------------------------
  sparse   the localized field: excess fidelity is requested only where the
           field points.
  uniform  the control: the same field magnitude requested everywhere.

Both sweep eta from 0 (the realism floor, no excess) to 1, from ONE checkpoint;
eta is an inference-time control, not a retrained operating point. The grids
differ because the two protocols were swept at the points that mattered for
each, so the file records each protocol's own eta list.

A NOTE ON AXES
--------------
Rate and quality are plotted against eta, each on its own panel, and never
against each other on a shared axis. Attended quality read against a
whole-image rate axis is a misleading pairing -- the rate axis includes bits
spent outside the region the metric looks at -- and it is not a comparison this
page makes.
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean

# Column in the CSV -> key in the JSON. Everything else is dropped.
FIELDS = {
    "bpp": "bpp",
    "bpp_msg": "bpp_msg",
    "psnr": "psnr",
    "psnr_att": "psnr_att",
    "psnr_bg": "psnr_bg",
    "lpips": "lpips",
    "lpips_att": "lpips_att",
    "lpips_bg": "lpips_bg",
    "active_frac": "active_frac",
}

# The experiment's published summary, study40, used to check the aggregation.
# (proto, eta) -> (bpp, psnr, att psnr, bg psnr)
EXPECTED = {
    ("uniform", 0.00): (0.0055, 19.46, 16.66, 19.69),
    ("uniform", 0.20): (0.1407, 26.27, 24.10, 26.44),
    ("uniform", 1.00): (0.5333, 30.46, 28.29, 30.63),
    ("sparse", 0.20): (0.0129, 19.84, 22.01, 19.79),
    ("sparse", 0.60): (0.0160, 19.80, 23.75, 19.70),
    ("sparse", 1.00): (0.0206, 19.72, 24.51, 19.61),
}


def aggregate(rows_path: Path) -> dict:
    rows = list(csv.DictReader(rows_path.open()))
    if not rows:
        raise SystemExit(f"no rows in {rows_path}")

    rungs = {r["rung"] for r in rows}
    if len(rungs) != 1:
        raise SystemExit(f"expected a single rung, found {sorted(rungs)}")

    buckets: dict[tuple[str, float], list[dict]] = defaultdict(list)
    for r in rows:
        buckets[(r["proto"], float(r["eta"]))].append(r)

    n_images = len({r["image"] for r in rows})
    counts = {len(v) for v in buckets.values()}
    if counts != {n_images}:
        raise SystemExit(
            f"uneven image coverage across (proto, eta): sizes {sorted(counts)}, "
            f"{n_images} distinct images"
        )

    series: dict[str, list[dict]] = defaultdict(list)
    for (proto, eta) in sorted(buckets, key=lambda k: (k[0], k[1])):
        g = buckets[(proto, eta)]
        point = {"eta": eta}
        for col, key in FIELDS.items():
            point[key] = round(mean(float(x[col]) for x in g), 6)
        series[proto].append(point)

    return {
        "source": rows_path.name,
        "rung": rungs.pop(),
        "n_images": n_images,
        "protocols": {
            "sparse": "the localized field: excess fidelity requested only where the field points",
            "uniform": "the control: the same field magnitude requested everywhere",
        },
        "series": dict(series),
    }


def check(data: dict) -> int:
    """Reproduce the experiment summary's study40 table to 2 decimals."""
    index = {(p, round(pt["eta"], 2)): pt for p, pts in data["series"].items() for pt in pts}
    bad = 0
    print(f"{'proto':<9}{'eta':>5} {'bpp':>18} {'PSNR':>14} {'attPSNR':>14} {'bgPSNR':>14}")
    for key, (bpp, psnr, att, bg) in EXPECTED.items():
        pt = index.get(key)
        if pt is None:
            print(f"{key[0]:<9}{key[1]:>5.2f}   MISSING")
            bad += 1
            continue
        got = (pt["bpp"], pt["psnr"], pt["psnr_att"], pt["psnr_bg"])
        want = (bpp, psnr, att, bg)
        cells, ok = [], True
        for g, w, dp in zip(got, want, (4, 2, 2, 2)):
            match = round(g, dp) == w
            ok &= match
            cells.append(f"{g:.{dp}f} vs {w:.{dp}f}{'' if match else ' X'}")
        bad += not ok
        print(f"{key[0]:<9}{key[1]:>5.2f} " + " ".join(f"{c:>14}" for c in cells))
    print("\nall checked points reproduce the summary" if not bad
          else f"\n{bad} point(s) DISAGREE with the summary")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rows", required=True, type=Path,
                    help="E21_eta_rd/flare_rows.csv from the paper's analysis tree")
    ap.add_argument("--out", type=Path, default=Path("data/eta_sweep.json"))
    ap.add_argument("--check", action="store_true",
                    help="verify against the experiment summary and exit")
    args = ap.parse_args()

    data = aggregate(args.rows.expanduser().resolve())

    if args.check:
        return 1 if check(data) else 0

    if check(data):
        print("\nrefusing to write: the aggregation does not match the summary")
        return 1

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, indent=1) + "\n")
    total = sum(len(v) for v in data["series"].values())
    print(f"\nwrote {args.out} - {total} points over "
          f"{len(data['series'])} protocols, {args.out.stat().st_size/1e3:.1f} kB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
