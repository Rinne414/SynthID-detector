"""Set the thresholds in docs/patterns.json from pictures without a pattern.

    python tools/calibrate.py design_fast.csv design_wide.csv [--write]

The search makes one decision per stage and pattern. Each gets the threshold that a
Gumbel distribution, fitted to the scores of the design pictures, passes in RATE of
cases, or in RATE_ADDED for the patterns that were added later, but at least the highest
score of a camera photo. Only sets marked "design" with truth "none" in tools/sets.py are
used, other rows are skipped; GPT Image 1.5 has a pattern among the added ones.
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

RATE = 0.0001
RATE_ADDED = 0.00002
ADDED = {"openai-2-early", "openai-1.5", "openai-1"}
NOT_FOR_ADDED = "gpt15-a"
PHOTOS = {"pexels", "flickr-a", "div2k", "own-real"}
# Some Qwen-Image-2.1 pictures carry a trace of this pattern, up to 7.6 in 560 pictures.
AT_LEAST = {("whole", "openai-2-early"): 8.5}
EULER = 0.5772156649


def read_scores(paths, names):
    """({(stage, pattern): scores}, {(stage, pattern): highest score of a photo})"""
    scores, photos = defaultdict(list), defaultdict(float)
    seen = set()  # runs may overlap
    for path in paths:
        with open(path, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                source = sets.BY_NAME[row["set"]]
                if (source.split, source.truth) != ("design", "none"):
                    continue
                case = row["key"], row["condition"], row["stage"]
                for name in names:
                    if name in ADDED and row["set"] == NOT_FOR_ADDED:
                        continue
                    if not row.get(name) or (case, name) in seen:
                        continue
                    seen.add((case, name))
                    decision = row["stage"], name
                    scores[decision].append(float(row[name]))
                    if row["set"] in PHOTOS:
                        photos[decision] = max(photos[decision], scores[decision][-1])
    return scores, photos


def gumbel_limit(values, rate):
    scale = np.std(values) * math.sqrt(6) / math.pi
    return float(np.mean(values) - EULER * scale - scale * math.log(-math.log1p(-rate)))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("scores", nargs="+")
    p.add_argument("--write", action="store_true", help="store them in patterns.json")
    args = p.parse_args()
    info = load_info()
    scores, photos = read_scores(args.scores, [q["name"] for q in info["patterns"]])
    limits = defaultdict(dict)
    for (stage, name), values in sorted(scores.items()):
        rate = RATE_ADDED if name in ADDED else RATE
        limit = max(gumbel_limit(values, rate), photos[stage, name] + 0.01)
        limit = math.ceil(limit * 100) / 100
        limit = max(limit, AT_LEAST.get((stage, name), 0.0))
        limits[stage][name] = limit
        over = sum(v >= limit for v in values)
        print(
            f"{stage:7}{name:15}{len(values):6} scores, mean {np.mean(values):.2f}, "
            f"highest {max(values):.2f}, photo {photos[stage, name]:.2f}, "
            f"threshold {limit:.2f}, passed by {over}"
        )
    if args.write:
        for stage, found in limits.items():  # stages without scores keep theirs
            info["thresholds"][stage] |= found
        for found in info["thresholds"].values():
            found.pop("own", None)
            found["own"] = max(v for name, v in found.items() if name not in ADDED)
        save_info(info)


if __name__ == "__main__":
    main()
