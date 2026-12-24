"""Set the thresholds in docs/patterns.json from pictures without a pattern.

    python tools/calibrate.py design_fast.csv design_wide.csv [--write]

The search makes one decision per stage and pattern. Each gets the threshold that a
Gumbel distribution, fitted to the scores of the design pictures, passes in RATE of
cases. Only sets marked "design" with truth "none" in tools/sets.py are used.
"""

import argparse
import csv
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).parent)]

import sets  # noqa: E402

from pattern_detector.patterns import load_info, save_info  # noqa: E402

RATE = 0.001
EULER = 0.5772156649


def read_scores(paths, names):
    scores = defaultdict(list)
    seen = set()  # runs may overlap
    for path in paths:
        with open(path, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                source = sets.BY_NAME[row["set"]]
                if (source.split, source.truth) != ("design", "none"):
                    raise SystemExit(f"{path}: {source.name} is not a design negative")
                case = row["set"], row["key"], row["condition"], row["stage"]
                if case in seen:
                    continue
                seen.add(case)
                for name in names:
                    if row["stage"] != "none" and row[name]:
                        scores[row["stage"], name].append(float(row[name]))
    return scores


def gumbel_limit(values, rate):
    scale = np.std(values) * math.sqrt(6) / math.pi
    return float(np.mean(values) - EULER * scale - scale * math.log(-math.log1p(-rate)))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("scores", nargs="+")
    p.add_argument("--write", action="store_true", help="store them in patterns.json")
    args = p.parse_args()
    info = load_info()
    scores = read_scores(args.scores, [q["name"] for q in info["patterns"]])
    limits = defaultdict(dict)
    for (stage, name), values in sorted(scores.items()):
        limit = math.ceil(gumbel_limit(values, RATE) * 100) / 100
        limits[stage][name] = limit
        over = sum(v >= limit for v in values)
        print(
            f"{stage:7}{name:13}{len(values):6} scores, mean {np.mean(values):.2f}, "
            f"highest {max(values):.2f}, threshold {limit:.2f}, passed by {over}"
        )
    if args.write:
        info["thresholds"] = {s: limits[s] for s in ("whole", "native", "wide")}
        save_info(info)


if __name__ == "__main__":
    main()
