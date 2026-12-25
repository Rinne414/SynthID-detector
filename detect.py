"""Look for the fixed patterns that Google and OpenAI image models leave in pictures.

    python detect.py check picture.jpg folder/
    python detect.py build --source mymodel=folder/

"Not found" does not mean that a picture is real. Method, tests and limits: README.md.
"""

import argparse
import json
import re
import sys
from pathlib import Path

LABELS = {
    "google": "Google pattern",
    "openai": "OpenAI pattern",
    "google-2024": "Google pattern (older models)",
    "openai-2-early": "OpenAI pattern (GPT Image 2, early pictures)",
    "openai-1.5": "OpenAI pattern (GPT Image 1.5)",
    "openai-1": "OpenAI pattern (GPT-4o or GPT Image 1)",
}
EXIT_CODES = {name: 2 if name.startswith("google") else 3 for name in LABELS}
EXIT_OWN_PATTERN = 4
EXIT_FILE_ERROR = 1
STAGE_TEXT = {
    "whole": "whole picture",
    "native": "crop of a larger picture",
    "wide": "cropped, resized or captured from a screen",
}
FEW_IMAGES = 30


def fail(message: str) -> None:
    print(f"ERROR: {message}", file=sys.stderr)
    sys.exit(EXIT_FILE_ERROR)


def collect(arguments: list[str]) -> list[Path]:
    from pattern_detector.build import image_files

    files = []
    for argument in arguments:
        path = Path(argument)
        if path.is_dir():
            found = image_files(path)
            if not found:
                print(f"no pictures in {path}", file=sys.stderr)
            files += found
        else:
            files.append(path)
    return files


def make_detector(threshold: float | None):
    from pattern_detector import Detector

    detector = Detector()
    if threshold is not None:
        for limits in detector.info["thresholds"].values():
            limits.update(dict.fromkeys(limits, threshold))
    return detector


def describe(result) -> str:
    if result.too_small:
        return "too small to check"
    if not result.found:
        return "not found"
    label = LABELS.get(result.found, f"pattern '{result.found}'")
    return (
        f"FOUND {label}, {STAGE_TEXT[result.stage]} "
        f"(strength {result.z:.1f}, needed {result.limit:.1f})"
    )


def as_json(result) -> dict:
    return {
        "found": result.found,
        "stage": result.stage,
        "strength": round(result.z, 3),
        "needed": result.limit,
        "too_small": result.too_small,
        "scores": {
            stage: {name: round(z, 3) for name, z in scores.items()}
            for stage, scores in result.scores.items()
        },
    }


def print_scores(detector, result) -> None:
    for stage, scores in result.scores.items():
        for name, z in sorted(scores.items(), key=lambda item: -item[1]):
            limit = detector.limit(stage, name)
            mark = "  <-- found" if z >= limit else ""
            print(f"    {stage:7} {name:12} {z:6.2f}  (needed {limit:.2f}){mark}")


def check(args: argparse.Namespace) -> int:
    detector = make_detector(args.threshold)
    report, code, had_error = {}, 0, False
    for path in collect(args.images):
        try:
            result = detector.check(path, wide=not args.quick)
        except OSError as error:
            print(f"ERROR: {path}: {error}", file=sys.stderr)
            had_error = True
            continue
        report[str(path)] = as_json(result)
        if result.found and not code:
            code = EXIT_CODES.get(result.found, EXIT_OWN_PATTERN)
        if not args.json:
            print(f"{path}: {describe(result)}", flush=True)
            if args.verbose:
                print_scores(detector, result)
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    return code or (EXIT_FILE_ERROR if had_error else 0)


def sources_of(args: argparse.Namespace) -> list[tuple[str, Path]]:
    named = [
        ("synthid", args.synthid),
        ("gptimage2", args.gptimage),
        ("nanobanana2", args.nb2),
    ]
    sources = [(name, folder) for name, folder in named if folder]
    for spec in args.source or []:
        name, _, folder = spec.partition("=")
        if not folder or not re.fullmatch(r"[\w.-]+", name):
            fail(f"invalid --source '{spec}', expected NAME=FOLDER")
        if name in LABELS:
            fail(f"'{name}' is the name of a bundled pattern, choose another one")
        sources.append((name, folder))
    if not sources:
        fail("no sources given. Use --source NAME=FOLDER")
    for _, folder in sources:
        if not Path(folder).is_dir():
            fail(f"{folder} is not a folder")
    return [(name, Path(folder)) for name, folder in sources]


def build(args: argparse.Namespace) -> int:
    import numpy as np

    from pattern_detector.build import average, image_files, pattern_from
    from pattern_detector.engine import NumpyEngine
    from pattern_detector.patterns import CUSTOM_DIR

    def report(path: Path, error: Exception | None) -> None:
        if error:
            print(f"  skipped {path.name}: {error}", file=sys.stderr)

    engine = NumpyEngine({})
    for name, folder in sources_of(args):
        files = image_files(folder)
        print(f"Building '{name}' from {len(files)} pictures in {folder} ...")
        total, used = average(engine, files, report=report)
        if not used:
            fail(f"no usable pictures in {folder}")
        if used < FEW_IMAGES:
            print(f"  Only {used} pictures. JPEG files need a pattern from 50 or more.")
        CUSTOM_DIR.mkdir(exist_ok=True)
        np.save(CUSTOM_DIR / f"{name}.npy", pattern_from(total))
        print(f"  Saved {CUSTOM_DIR / name}.npy; 'check' uses it from now on.")
    return 0


def parse() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Look for the fixed patterns of Google and OpenAI image models"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    c = commands.add_parser("check", help="check pictures")
    c.add_argument("images", nargs="+", help="picture files or folders")
    c.add_argument("-v", "--verbose", action="store_true", help="show every score")
    c.add_argument("--json", action="store_true", help="print JSON")
    c.add_argument(
        "--quick",
        action="store_true",
        help="skip the slow search for screenshots and resized crops",
    )
    c.add_argument(
        "-t",
        "--threshold",
        type=float,
        help="needed strength for all searches, instead of the measured ones",
    )
    c.set_defaults(run=check)

    b = commands.add_parser("build", help="make a pattern of your own from a folder")
    b.add_argument(
        "--source",
        action="append",
        metavar="NAME=FOLDER",
        help="complete pictures of one image model (repeatable)",
    )
    b.add_argument(
        "--synthid", metavar="FOLDER", help="same as --source synthid=FOLDER"
    )
    b.add_argument(
        "--gptimage", metavar="FOLDER", help="same as --source gptimage2=FOLDER"
    )
    b.add_argument(
        "--nb2", metavar="FOLDER", help="same as --source nanobanana2=FOLDER"
    )
    b.set_defaults(run=build)
    return parser.parse_args()


def main() -> None:
    args = parse()
    sys.exit(args.run(args))


if __name__ == "__main__":
    main()
