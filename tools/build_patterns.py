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
    "gpt-image-1.5": ("openai-1.5", "raw/corebench-part/GPT-Image-1.5/**/*.png"),
    "gpt-image-1": ("openai-1", "raw/qwen-bench/images/GPT-Image-1/*"),
}
PICTURES = 900  # per source; more made no visible difference


def is_development(path):
    name = f"{path.parent.name}/{path.stem}"
    return int(hashlib.sha256(name.encode()).hexdigest(), 16) % 8 == 0


def chosen(where):
    files = [p for p in sorted(DATA.glob(where)) if p.is_file()]
    files = [p for p in files if not is_development(p)]
    random.Random(1).shuffle(files)
    return files[:PICTURES]


def average_source(name, threads):
    def report(path, error):
        if error:
            print(f"skipped {path}: {error}", file=sys.stderr)

    files = chosen(SOURCES[name][1])
    total, used = average(NumpyEngine({}), files, threads, report)
    (DATA / "averages").mkdir(exist_ok=True)
    np.savez(DATA / "averages" / f"{name}.npz", total=total, used=used)
    print(f"{name}: {used} pictures")


def merge():
    parts = {}
    for name, (pattern, _) in SOURCES.items():
        with np.load(DATA / "averages" / f"{name}.npz") as f:
            print(f"{pattern}: {name}, {int(f['used'])} pictures")
            parts.setdefault(pattern, []).append(f["total"])
    size = save_patterns(
        {k: pattern_from(sum(v)) for k, v in parts.items()}, load_info()
    )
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
