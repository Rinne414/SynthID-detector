"""Score image sets and write one CSV row per image, edit and search stage.

    python tools/measure.py --split design --conditions original,jpeg75 --out design.csv

Rows already in the file are skipped, so a run can be continued. The thresholds are
applied later (tools/report.py). --unless-found leaves out what earlier files already
found, so the slow search can run on the rest only, as in normal use.
"""

import argparse
import csv
import sys
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent.parent), str(Path(__file__).parent)]

import edits  # noqa: E402
import sets  # noqa: E402

from pattern_detector.detector import STAGES, Detector  # noqa: E402
from pattern_detector.image import open_rgb  # noqa: E402
from pattern_detector.patterns import load_info, load_patterns  # noqa: E402
from pattern_detector.score import MIN_SIDE  # noqa: E402

PATTERNS = tuple(p["name"] for p in load_info()["patterns"])
FIELDS = ("set", "key", "name", "condition", "width", "height", "stage", *PATTERNS)
AHEAD = 12  # images prepared in advance


def make_detector(threads, only=None):
    from pattern_detector.engine import NumpyEngine, TorchEngine

    patterns = load_patterns(custom=False)
    if only:
        patterns = {name: patterns[name] for name in only.split(",")}
    return Detector(
        NumpyEngine(patterns, threads) if threads else TorchEngine(patterns)
    )


def prepare(job):
    image_set, key, name, blob, condition = job
    try:
        im = edits.apply(open_flat(blob, image_set.max_side), condition, key)
    except OSError as error:
        print("unreadable:", image_set.name, name, error, file=sys.stderr)
        return None
    return image_set, key, name, condition, open_rgb(im)


def open_flat(blob, max_side):
    from PIL import Image

    return Image.fromarray(open_rgb(sets.open_image(blob, max_side)))


def jobs(args, done):
    chosen = [sets.BY_NAME[n] for n in args.sets.split(",")] if args.sets else sets.SETS
    for image_set in chosen:
        if not args.sets and image_set.split != args.split:
            continue
        for i, (key, name, blob) in enumerate(sets.images(image_set, args.limit)):
            if i % args.shards != args.shard:
                continue
            conditions = args.conditions.split(",")
            if args.rotate:
                conditions = [conditions[i % len(conditions)]]
            for condition in conditions:
                if (image_set.name, key, condition) not in done:
                    yield image_set, key, name, blob, condition


def ahead(pool, items):
    """Run prepare() in threads, a few images in advance, in order."""
    queue = deque()
    for item in items:
        queue.append(pool.submit(prepare, item))
        if len(queue) >= AHEAD:
            yield queue.popleft().result()
    while queue:
        yield queue.popleft().result()


def scores_of(detector, rgb, stages):
    if min(rgb.shape[:2]) < MIN_SIDE:
        return {}
    image = detector.prepare(rgb)
    return {s: detector.measure(image, s) for s in stages}


def job_arguments(description):
    """The options that choose images and edits, shared with compare_other.py."""
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--split", choices=("design", "test", "seen"), default="design")
    p.add_argument("--sets", help="comma-separated set names (default: whole split)")
    p.add_argument("--conditions", default="original")
    p.add_argument(
        "--rotate", action="store_true", help="one condition per image, taking turns"
    )
    p.add_argument("--limit", type=int, help="images per set")
    p.add_argument("--shard", type=int, default=0)
    p.add_argument("--shards", type=int, default=1)
    p.add_argument("--out", required=True)
    return p


def finished(out):
    """(set, key, condition) of the rows already in the file."""
    if not out.exists():
        return set()
    with out.open(encoding="utf-8", newline="") as f:
        return {(r["set"], r["key"], r["condition"]) for r in csv.DictReader(f)}


def already_found(paths):
    from report import read_ours

    return {case for case, company in read_ours(paths).items() if company}


def main():
    p = job_arguments(__doc__.split("\n")[0])
    p.add_argument("--stages", default=",".join(STAGES))
    p.add_argument("--patterns", help="comma-separated names (default: all)")
    p.add_argument("--unless-found", nargs="*", default=[], metavar="CSV")
    p.add_argument(
        "--threads", type=int, help="use numpy with this many threads, no GPU"
    )
    args = p.parse_args()
    out = Path(args.out)
    done = finished(out) | already_found(args.unless_found)
    detector, stages = (
        make_detector(args.threads, args.patterns),
        args.stages.split(","),
    )
    with (
        out.open("a", encoding="utf-8", newline="") as f,
        ThreadPoolExecutor(4) as pool,
    ):
        writer = csv.DictWriter(f, FIELDS)
        if out.stat().st_size == 0:
            writer.writeheader()
        for item in ahead(pool, jobs(args, done)):
            if item is None:
                continue
            image_set, key, name, condition, rgb = item
            h, w = rgb.shape[:2]
            found = scores_of(detector, rgb, stages) or {"none": {}}
            about = image_set.name, key, name, condition, w, h
            writer.writerows(
                dict(zip(FIELDS, (*about, stage)))
                | {n: f"{z[n]:.3f}" for n in PATTERNS if n in z}
                for stage, z in found.items()
            )
            f.flush()


if __name__ == "__main__":
    main()
