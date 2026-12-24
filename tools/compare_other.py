"""Run another detector on the same images and edits as tools/measure.py.

    python tools/compare_other.py --package PATH/src --split test --out other.csv

PATH is a copy of https://github.com/ArthurWarlop/SynthID-AI-Watermark-Detector
(Apache-2.0), used as it is, with its own patterns and thresholds. Nothing of it is part
of this repository. One CSV row per image and edit.
"""

import csv
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import measure  # noqa: E402

FIELDS = ("set", "key", "name", "condition", "found", "pattern", "abstained", "seconds")


def main():
    p = measure.job_arguments(__doc__.split("\n")[0])
    p.add_argument("--package", required=True, help="its src folder")
    args = p.parse_args()
    sys.path.insert(0, args.package)
    from synthid_detector import Detector

    detector = Detector()
    out = Path(args.out)
    done = measure.finished(out)
    with (
        out.open("a", encoding="utf-8", newline="") as f,
        ThreadPoolExecutor(1) as pool,
    ):
        writer = csv.DictWriter(f, FIELDS)
        if out.stat().st_size == 0:
            writer.writeheader()
        for item in measure.ahead(pool, measure.jobs(args, done)):
            if item is None:
                continue
            image_set, key, name, condition, rgb = item
            start = time.perf_counter()
            result = detector.detect(rgb)
            writer.writerow(
                {
                    "set": image_set.name,
                    "key": key,
                    "name": name,
                    "condition": condition,
                    "found": result.company or "",
                    "pattern": result.pattern or "",
                    "abstained": result.abstained or "",
                    "seconds": f"{time.perf_counter() - start:.2f}",
                }
            )
            f.flush()


if __name__ == "__main__":
    main()
