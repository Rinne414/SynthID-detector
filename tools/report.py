"""Turn the CSV files of a test run into results/RESULTS.md and docs/results.json.

    python tools/report.py test_*.csv --other other_*.csv --addon addon_*.csv \
        --design design_*.csv --date 2026-12-26

Applies nothing but the thresholds in docs/patterns.json. docs/results.json holds the
few numbers the page shows.
"""

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(Path(__file__).parent)]

import edits  # noqa: E402
import sets  # noqa: E402

from pattern_detector.detector import STAGES  # noqa: E402
from pattern_detector.patterns import load_info  # noqa: E402

COMPANY = {
    p["name"]: "google" if p["name"].startswith("google") else "openai"
    for p in load_info()["patterns"]
}
OLDER = "gpt image 1, 1.5"  # shown apart: patterns of their own
MADE = ("google", "openai", OLDER)
NEGATIVES = ("photos", "other AI", "web pages")
QUICK = ("whole", "native")  # the searches every picture goes through
SLOW = ("wide",)
PAGE_ROWS = ("original", "jpeg75", "jpeg50", "crop_jpeg75", "share", "shot_jpeg85")


def interval(k, n):
    """95 % Wilson interval of a share."""
    if not n:
        return 0.0, 1.0
    z, p = 1.96, k / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def read_scores(paths):
    """{(set, key, condition): {stage: {pattern: score}}}. A score that is in several files
    counts with its highest value; patterns may be spread over files."""
    scores = {}
    for path in paths:
        with open(path, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                if sets.BY_NAME[row["set"]].split in ("used", "design"):
                    continue
                at = row["set"], row["key"], row["condition"]
                stage = scores.setdefault(at, {}).setdefault(row["stage"], {})
                for name in COMPANY:
                    if row.get(name):
                        stage[name] = max(float(row[name]), stage.get(name, -99.0))
    return scores


def decide(stages, limits, searches=STAGES):
    """Company or None, as the detector does: the first search with a find decides."""
    for stage in searches:
        margins = [(z - limits[stage][n], n) for n, z in stages.get(stage, {}).items()]
        if margins and max(margins)[0] >= 0:
            return COMPANY[max(margins)[1]]
    return None


def read_ours(paths):
    """{(set, key, condition): company or None}"""
    limits = load_info()["thresholds"]
    return {at: decide(stages, limits) for at, stages in read_scores(paths).items()}


def false_finds(paths, kept):
    """The finds of the quick and of the slow searches in pictures without a pattern.
    The slow search is counted only where it was run."""
    limits = load_info()["thresholds"]
    quick, slow = {}, {}
    for at, stages in read_scores(paths).items():
        if at not in kept or sets.BY_NAME[at[0]].truth != "none":
            continue
        quick[at] = decide(stages, limits, QUICK)
        if "wide" in stages:
            slow[at] = decide(stages, limits, SLOW)
    return quick, slow


def read_other(paths):
    found = {}
    for path in paths:
        with open(path, encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                at = row["set"], row["key"], row["condition"]
                found[at] = row["found"].lower() or None
    return found


def without_repeats(found, design):
    """Use a picture once: not if it set a threshold, and only in the first set it is in."""
    order = {s.name: i for i, s in enumerate(sets.SETS)}
    seen = {}
    for path in design:
        with open(path, encoding="utf-8", newline="") as f:
            seen.update((row["key"], None) for row in csv.DictReader(f))
    kept = {}
    for at in sorted(found, key=lambda at: order[at[0]]):
        if seen.setdefault(at[1], at[0]) == at[0]:
            kept[at] = found[at]
    print(
        f"{len(found) - len(kept)} rows of repeated pictures left out", file=sys.stderr
    )
    return kept


def count(found, group_of):
    """{(group, condition): [right answers or false finds, images]}"""
    table = defaultdict(lambda: [0, 0])
    for (name, _, condition), company in found.items():
        truth = COMPANY.get(sets.BY_NAME[name].truth)
        hit = company == truth if truth else company is not None
        cell = table[group_of(name), condition]
        cell[0] += hit
        cell[1] += 1
    return table


def kind(name):
    truth = sets.BY_NAME[name].truth
    if truth in COMPANY:
        return OLDER if truth.startswith("openai-") else COMPANY[truth]
    if name.startswith("flickr"):
        return "photos"
    return "web pages" if name.startswith("web-pages") else "other AI"


def percent(cell, digits=0):
    k, n = cell
    return f"{100 * k / n:.{digits}f}%" if n else ""


def full(cell):
    low, high = interval(*cell)
    return f"{percent(cell, 1)} ({cell[0]}/{cell[1]}, {100 * low:.1f}-{100 * high:.1f})"


def markdown(rows):
    lines = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * len(rows[0])]
    return "\n".join(lines + ["| " + " | ".join(r) + " |" for r in rows[1:]])


def by_group(found, group_of, wanted, form=full):
    table = count(found, group_of)
    conditions = [c for c in edits.CONDITIONS if any((g, c) in table for g in wanted)]
    rows = [["", *wanted]]
    for c in conditions:
        rows.append(
            [c, *(form(table[g, c]) if (g, c) in table else "" for g in wanted)]
        )
    return markdown(rows)


def by_set(found):
    table = count(found, lambda name: name)
    names = [s.name for s in sets.SETS if any(k[0] == s.name for k in table)]
    conditions = [c for c in edits.CONDITIONS if any((n, c) in table for n in names)]
    rows = [["Set", "Truth", *conditions]]
    for n in names:
        cells = [table[n, c] if (n, c) in table else [0, 0] for c in conditions]
        shown = [f"{k}/{m}" if m else "" for k, m in cells]
        rows.append([n, sets.BY_NAME[n].truth, *shown])
    return markdown(rows)


def together(found, wanted):
    """[hits, checks] of one kind of picture over all edits."""
    cells = [v for (g, _), v in count(found, kind).items() if g == wanted]
    return [sum(c[0] for c in cells), sum(c[1] for c in cells)]


def wrong_company(found):
    """Pictures with a pattern for which the other company was named, as table rows."""
    rows = defaultdict(list)
    checks = 0
    for (name, key, condition), company in found.items():
        truth = COMPANY.get(sets.BY_NAME[name].truth)
        checks += truth is not None
        if truth and company and company != truth:
            rows[name, key, company].append(condition)
    table = [["Set", "Picture", "Named", "Edits"]]
    table += [[n, f"`{k}`", c, ", ".join(e)] for (n, k, c), e in sorted(rows.items())]
    return sum(map(len, rows.values())), checks, markdown(table)


def comparison(ours, other, name):
    shared = ours.keys() & other.keys()
    a, b = ({k: v for k, v in f.items() if k in shared} for f in (ours, other))
    a, b = count(a, kind), count(b, kind)
    rows = [["Pictures", "Edit", "This version", name]]
    order = {c: i for i, c in enumerate(edits.CONDITIONS)}
    kinds = (*MADE, *NEGATIVES)
    for group, condition in sorted(a, key=lambda k: (kinds.index(k[0]), order[k[1]])):
        cell = group, condition
        rows.append([group, condition, full(a[cell]), full(b[cell])])
    return markdown(rows)


def page_numbers(found, quick, slow, date):
    table = count(found, kind)
    real, other = together(quick, "photos"), together(quick, "other AI")
    searched = [sum(x) for x in zip(*(together(slow, g) for g in NEGATIVES))]
    rows = [[c, *(percent(table[made, c]) for made in MADE)] for c in PAGE_ROWS]
    images = len({(s, k) for s, k, _ in found if kind(s) in MADE})
    page = {
        **{"realWrong": f"{real[0]}", "realAll": f"{real[1]:,}"},
        **{"otherWrong": f"{other[0]}", "otherAll": f"{other[1]:,}"},
        **{"slowWrong": f"{searched[0]}", "slowAll": f"{searched[1]:,}"},
        "images": f"{images:,}",
        "date": date,
    }
    return {"page": page, "table": rows}


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("ours", nargs="+")
    p.add_argument("--other", nargs="*", default=[], help="ArthurWarlop's detector")
    p.add_argument("--addon", nargs="*", default=[], help="ai-watermark-addon")
    p.add_argument(
        "--design", nargs="*", default=[], help="CSV files of the calibration"
    )
    p.add_argument("--date", required=True)
    args = p.parse_args()
    ours = without_repeats(read_ours(args.ours), args.design)
    seen = {k: v for k, v in ours.items() if sets.BY_NAME[k[0]].split == "seen"}
    ours = {k: v for k, v in ours.items() if k not in seen}
    quick, slow = false_finds(args.ours, ours)
    wrong = wrong_company(ours)
    parts = [
        "# Test results",
        f"Scored {args.date} as laid down in [PROTOCOL.md](PROTOCOL.md). Made by "
        "`tools/report.py`; in brackets: count and 95 % interval.",
        "## Pattern found, by company",
        by_group(ours, kind, MADE),
        "## False finds in pictures without a pattern",
        "The first two searches, which every picture goes through:",
        by_group(quick, kind, NEGATIVES),
        "All together: "
        + "; ".join(f"{g} {full(together(quick, g))}" for g in NEGATIVES)
        + ".",
        "The slow search for crops and screenshots, on some of these pictures:",
        by_group(slow, kind, NEGATIVES),
        "## Wrong company named",
        "In {} of {:,} checks of pictures with a pattern:".format(*wrong[:2]),
        wrong[2],
        "## Every set",
        "Pictures found / pictures tested. For sets without a pattern these are false finds.",
        by_set(ours),
    ]
    if seen:
        parts += [
            "## Looked at before, so not a test",
            "`viralio-nb3`: during development. `yufan-gpt2`: other pictures of the same "
            "dataset are in the pattern. The other two: in the first test, which led to a "
            "change (see the protocol); their scores are from before the change.",
            by_group(seen, str, tuple(sorted({k[0] for k in seen}))),
        ]
    parts += [
        "## Side by side with other detectors",
        "Same pictures, same edits. Found means the right company was named; for "
        "pictures without a pattern, that any was named. This version ran its slow "
        "search on some of the pictures without a pattern only, see above.",
    ]
    for name, paths in (
        ("ai-watermark-addon 0.8.0", args.addon),
        ("ArthurWarlop v0.3", args.other),
    ):
        parts.append(comparison(ours, read_other(paths), name))
    parts += [
        "## The edits",
        "\n".join(f"- `{k}`: {v}" for k, v in edits.DESCRIPTIONS.items()),
    ]
    (ROOT / "results" / "RESULTS.md").write_text("\n\n".join(parts) + "\n", "utf-8")
    page = json.dumps(
        page_numbers(ours, quick, slow, args.date), indent=1, ensure_ascii=False
    )
    (ROOT / "docs" / "results.json").write_text(page + "\n", "utf-8")
    print("\n\n".join(parts))


if __name__ == "__main__":
    main()
