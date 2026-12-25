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


def test_readme_states_the_google_rates_of_the_test():
    expected = {edit: google for edit, google, _ in RESULTS["table"]}
    assert {edit: cells(text)[1] for edit, text in ROWS.items()} == expected


def test_readme_states_the_false_finds_and_date_of_the_test():
    page = RESULTS["page"]
    photos = f"{page['realWrong']} of {page['realAll']} checks"
    other = f"{page['otherWrong']} of {page['otherAll']} checks"
    assert re.search(rf"\| Real photos \| {photos} ", README)
    assert re.search(rf"\| Other AI models[^|]*\| {other} ", README)
    assert f"Tested on {page['date']}" in README


def test_readme_states_the_openai_results_of_the_test():
    page = RESULTS["page"]
    web = f"{page['webFound']} of {page['webAll']}"
    square = f"{page['squareFound']} of {page['squareAll']}"
    assert cells("Original file")[2:] == [web, square]
    together = RESULTS["table"][0][2].replace("%", " %")
    assert f"together: {together} for original files" in README
