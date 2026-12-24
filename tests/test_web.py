"""The page: same numbers as Python, complete texts, nothing loaded from or sent elsewhere."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
from helpers import jpeg, picture, scaled

from pattern_detector import Detector
from pattern_detector.hypotheses import native_crops, wide_search

TESTS = Path(__file__).parent
DOCS = TESTS.parent / "docs"
EVERY = 131  # share of the wide search that is compared
TOLERANCE = 0.05


def cases():
    google = picture(31, size=(1024, 1024), pattern="google", strength=3.0)
    openai = picture(32, size=(900, 700), pattern="openai")
    yield "crop", jpeg(scaled(google[100:900, 150:850].copy(), 0.8), 85)
    yield (
        "borders",
        np.pad(openai, ((100, 50), (30, 200), (0, 0)), constant_values=255),
    )
    yield "turned", np.rot90(openai).copy()
    yield "large", scaled(google, 1.7)


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    folder = tmp_path_factory.mktemp("web")
    pictures = []
    for name, rgb in cases():
        alpha = np.full((*rgb.shape[:2], 1), 255, np.uint8)
        np.concatenate([rgb, alpha], 2).tofile(folder / name)
        height, width = rgb.shape[:2]
        pictures.append(dict(file=name, height=height, width=width, every=EVERY))
    (folder / "pictures.json").write_text(json.dumps(pictures))
    run = subprocess.run(
        [node, str(TESTS / "web_parity.mjs"), str(folder), str(DOCS)],
        capture_output=True,
        encoding="utf-8",
    )
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


@pytest.mark.parametrize("index", range(4))
def test_page_and_python_get_the_same_strengths(page, index):
    detector = Detector()
    name, rgb = list(cases())[index]
    image = detector.prepare(rgb)
    got = page["results"][index]
    hypotheses = wide_search(*image.size)
    wide = detector.engine.peaks(
        image.maps, image.size, hypotheses[::EVERY], detector.wide_names
    )

    assert got["box"] == (list(image.box) if image.box else None), name
    assert got["whole"] == pytest.approx(
        detector.measure(image, "whole"), abs=TOLERANCE
    )
    native = {k: max(v, default=None) for k, v in got["native"].items()}
    expected = detector.measure(image, "native")
    assert len(got["native"]["google"]) == len(native_crops(*rgb.shape[:2]))
    assert (native if expected else {}) == pytest.approx(expected, abs=TOLERANCE)
    assert got["wideCount"] == len(hypotheses)
    for pattern, z in wide.items():
        assert got["wide"][pattern] == pytest.approx(z.tolist(), abs=TOLERANCE)


def test_every_language_has_every_text(page):
    texts = page["texts"]
    html = (DOCS / "index.html").read_text(encoding="utf-8")
    script = (DOCS / "app.js").read_text(encoding="utf-8")
    used = set(re.findall(r'data-(?:text|touch)="([^"]+)"', html))
    used |= set(re.findall(r"\b(?:text|notify)\('([\w.]+)'", script))

    assert used <= set(texts["en"])
    for strings in texts.values():
        assert set(strings) == set(texts["en"])
        assert all(strings.values())
        for key, value in strings.items():
            holes = re.findall(r"\{\w+\}", value)
            assert sorted(holes) == sorted(re.findall(r"\{\w+\}", texts["en"][key]))


def test_page_neither_loads_nor_sends_anything_elsewhere():
    html = (DOCS / "index.html").read_text(encoding="utf-8")
    policy = re.search(r'Content-Security-Policy" content="([^"]+)"', html)[1]

    assert "default-src 'none'" in policy
    assert "connect-src 'self'" in policy
    assert "http" not in policy
    assert not re.search(r'(?:src|link[^>]+href)="(?:https?:)?//', html)
    for file in DOCS.glob("*.js"):
        code = file.read_text(encoding="utf-8")
        assert not re.search(r"https?://|sendBeacon|XMLHttpRequest|WebSocket", code), (
            file
        )


def test_failed_and_dropped_pictures_do_not_block_the_page():
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    run = subprocess.run(
        [node, str(TESTS / "web_checker.mjs"), str(DOCS)],
        capture_output=True,
        encoding="utf-8",
        timeout=60,
    )
    assert run.returncode == 0, run.stderr
