"""Run another detector on the same images and edits as tools/measure.py.

    python tools/compare_other.py --package PATH/src --split test --out other.csv
    python tools/compare_other.py --addon PATH --split test --out addon.csv

--package: a copy of https://github.com/ArthurWarlop/SynthID-AI-Watermark-Detector
(Apache-2.0). --addon: a copy of https://github.com/s-gehring/ai-watermark-addon (MIT),
which needs Node 24. Both are used as they are, with their own patterns and thresholds.
Nothing of them is part of this repository. One CSV row per image and edit.

The add-on searches for crops only when its AI model finds the picture suspicious. Here it
always searches, so it can find more than in a browser, not less. Its other checks
(metadata, visible logos, the AI model) are not used.
"""

import csv
import json
import struct
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import measure  # noqa: E402

FIELDS = ("set", "key", "name", "condition", "found", "pattern", "abstained", "seconds")


def package_detector(path):
    sys.path.insert(0, path)
    from synthid_detector import Detector

    detector = Detector()

    def detect(rgb):
        result = detector.detect(rgb)
        return {
            "found": result.company or "",
            "pattern": result.pattern or "",
            "abstained": result.abstained or "",
        }

    return detect


def addon_detector(path):
    worker = subprocess.Popen(
        ["node", str(Path(__file__).with_name("addon_worker.mjs")), path],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    )

    def detect(rgb):
        height, width = rgb.shape[:2]
        worker.stdin.write(struct.pack("<II", width, height))
        worker.stdin.write(rgb.tobytes())
        worker.stdin.flush()
        return json.loads(worker.stdout.readline())

    return detect


def main():
    p = measure.job_arguments(__doc__.split("\n")[0])
    which = p.add_mutually_exclusive_group(required=True)
    which.add_argument("--package", help="src folder of ArthurWarlop's detector")
    which.add_argument("--addon", help="folder of ai-watermark-addon")
    args = p.parse_args()
    detect = (
        package_detector(args.package) if args.package else addon_detector(args.addon)
    )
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
            result = detect(rgb)
            seconds = f"{time.perf_counter() - start:.2f}"
            about = {"set": image_set.name, "key": key, "name": name}
            writer.writerow(
                about | {"condition": condition, "seconds": seconds} | result
            )
            f.flush()


if __name__ == "__main__":
    main()
