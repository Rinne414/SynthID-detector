"""README and page must state the numbers of the same test run."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text("utf-8")
RESULTS = json.loads((ROOT / "docs" / "results.json").read_text("utf-8"))
ROWS = {
    "original": "Original file",
    "jpeg75": "Saved as JPEG 75",
    "jpeg50": "Saved as JPEG 50",
    "share": "Resized to 50-100 %, JPEG 80-90",
    "crop_jpeg75": "Cropped, JPEG 75",
    "shot_jpeg85": "Screenshot, JPEG 85",
}


def cells(first):
    """The cells of the README table row that starts with this text."""
    line = next(x for x in README.splitlines() if x.startswith(f"| {first} |"))
    return [c.strip() for c in line.strip("|").split("|")]


def test_readme_states_the_rates_of_the_test():
    expected = {edit: rates for edit, *rates in RESULTS["table"]}
    assert {edit: cells(text)[1:] for edit, text in ROWS.items()} == expected


def test_readme_states_the_false_finds_and_date_of_the_test():
    page = RESULTS["page"]
    photos = f"{page['realWrong']} of {page['realAll']} checks"
    other = f"{page['otherWrong']} of {page['otherAll']} checks"
    slow = f"{page['slowWrong']} of {page['slowAll']} checks"
    assert re.search(rf"\| Real photos \| {photos} ", README)
    assert re.search(rf"\| Other AI models[^|]*\| {other} ", README)
    assert re.search(rf"\| Slow search[^|]*\| {slow} ", README)
    assert f"Tested on {page['date']}" in README


def test_readme_states_the_rates_of_both_kinds_of_google_pictures():
    report = (ROOT / "results" / "RESULTS.md").read_text("utf-8")
    sums = {"Public datasets": [], "The maintainer's collection": []}
    for line in report.split("## Every set")[1].split("## ")[0].splitlines():
        name, truth, *counts = [c.strip() for c in line.strip("|").split("|")] + [""]
        if truth == "google":
            kind = list(sums)[name.startswith("own-")]
            sums[kind].append([[int(x) for x in c.split("/")] for c in counts if c])
    for kind, sets in sums.items():
        # columns of the report: original, jpeg75, jpeg50, share, crop_jpeg75, shot_jpeg85
        totals = [[sum(x) for x in zip(*column)] for column in zip(*sets)]
        expected = [f"{100 * found / tested:.0f}%" for found, tested in totals]
        assert cells(f"{kind} ({totals[0][1]})")[1:] == expected
