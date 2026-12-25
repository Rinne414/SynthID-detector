"""Rebuild docs/patterns.bin from the public datasets in results/DATASETS.md.

    python tools/build_patterns.py average nano-banana   (once per source, can run in parallel)
    python tools/build_patterns.py merge                 (writes docs/patterns.bin)

Every eighth picture is left out; those are the development pictures. The thresholds
in docs/patterns.json stay as they are: run tools/calibrate.py after changing a pattern.
"""

import argparse
import hashlib
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pattern_detector.build import average, pattern_from  # noqa: E402
from pattern_detector.engine import NumpyEngine  # noqa: E402
from pattern_detector.patterns import load_info, save_patterns  # noqa: E402

DATA = ROOT / "_data" / "wm"
COREBENCH = "raw/corebench/x"
SOURCES = {
    "nano-banana": ("google", f"{COREBENCH}/Nano-Banana/*/*.png"),
    "nano-banana-2": ("google", f"{COREBENCH}/Nano-Banana-2/*/*.png"),
    "nano-banana-pro": ("google", f"{COREBENCH}/Nano-Banana-Pro/*/*.png"),
    "gpt-image-2": ("openai", "raw/synthid-research/gpt-image-2/*"),
    "gemini-2.0-flash": ("google-2024", f"{COREBENCH}/Gemini-2.0-Flash/*/*.png"),
    "gpt-image-2-early": ("openai-2-early", "raw/qwen-bench/images/gpt-image-2/*"),
    "gpt-image-2-styles": ("openai-2-early", "raw/yufan-gpt2/more/*"),
    "gpt-image-1.5": ("openai-1.5", "raw/corebench-part/GPT-Image-1.5/**/*.png"),
    "gpt-image-1": ("openai-1", "raw/qwen-bench/images/GPT-Image-1/*"),
    "gpt-4o-tall": ("openai-1", "raw/corebench-part4o/GPT-4o/*.png"),
    "gpt-4o-wide": ("openai-1", "raw/corebench-part4o/GPT-4o/*.png"),
}
SIZES = {"gpt-4o-tall": (1024, 1536), "gpt-4o-wide": (1536, 1024)}
# The older OpenAI models left another pattern in every size. Unrelated patterns can be laid
# over each other: each is still found, a little weaker, at the cost of one.
OVERLAID = {"openai-1", "openai-2-early"}
PICTURES = 900  # per source; more made no visible difference


def is_development(path):
    name = f"{path.parent.name}/{path.stem}"
    return int(hashlib.sha256(name.encode()).hexdigest(), 16) % 8 == 0


def has_size(path, size):
    with Image.open(path) as im:
        return im.size == size


def chosen(source):
    files = [p for p in sorted(DATA.glob(SOURCES[source][1])) if p.is_file()]
    files = [p for p in files if not is_development(p)]
    if source in SIZES:
        files = [p for p in files if has_size(p, SIZES[source])]
    random.Random(1).shuffle(files)
    return files[:PICTURES]


def average_source(name, threads):
    def report(path, error):
        if error:
            print(f"skipped {path}: {error}", file=sys.stderr)

    files = chosen(name)
    total, used = average(NumpyEngine({}), files, threads, report)
    (DATA / "averages").mkdir(exist_ok=True)
    np.savez(DATA / "averages" / f"{name}.npz", total=total, used=used)
    print(f"{name}: {used} pictures")


def combined(name, totals):
    if name not in OVERLAID:
        return pattern_from(sum(totals))
    return sum(p / p.std() for p in map(pattern_from, totals))


def merge():
    parts = {}
    for name, (pattern, _) in SOURCES.items():
        with np.load(DATA / "averages" / f"{name}.npz") as f:
            print(f"{pattern}: {name}, {int(f['used'])} pictures")
            parts.setdefault(pattern, []).append(f["total"])
    size = save_patterns({k: combined(k, v) for k, v in parts.items()}, load_info())
    print(f"docs/patterns.bin: {size} bytes")


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = p.add_subparsers(dest="command", required=True)
    a = commands.add_parser("average")
    a.add_argument("sources", nargs="+", choices=SOURCES)
    a.add_argument("--threads", type=int, default=3)
    commands.add_parser("merge")
    args = p.parse_args()
    if args.command == "merge":
        merge()
    else:
        for name in args.sources:
            average_source(name, args.threads)


if __name__ == "__main__":
    main()
