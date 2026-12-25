"""What a user sees: found, not found, and what may happen to the picture in between."""

import numpy as np
import pytest
from helpers import jpeg, picture, scaled
from PIL import Image

from pattern_detector import Detector
from pattern_detector.hypotheses import wide_search
from pattern_detector.patterns import load_info


@pytest.fixture(scope="module")
def detector():
    return Detector()


@pytest.mark.parametrize("name", [p["name"] for p in load_info()["patterns"]])
def test_finds_each_pattern_in_a_jpeg(detector, name):
    result = detector.check(jpeg(picture(1, pattern=name), 80), wide=False)

    assert (result.found, result.stage) == (name, "whole")
    assert result.z >= result.limit


@pytest.mark.parametrize("seed", range(4))
def test_finds_nothing_in_a_plain_picture(detector, seed):
    result = detector.check(jpeg(picture(seed), 85), wide=False)

    assert result.found is None


def test_shape_and_orientation_do_not_matter(detector):
    tall = scaled(picture(2, size=(1200, 700), pattern="google"), 0.8)
    turned = np.rot90(tall)[:, ::-1].copy()

    assert detector.check(tall, wide=False).found == "google"
    assert detector.check(turned, wide=False).found == "google"


def test_looks_inside_plain_borders(detector):
    framed = np.pad(
        picture(3, pattern="openai"), ((90, 40), (60, 200), (0, 0)), constant_values=255
    )

    assert detector.check(framed, wide=False).found == "openai"


def test_finds_a_crop_of_a_known_size(detector):
    whole = picture(4, size=(1024, 1024), pattern="google", strength=3.0)

    result = detector.check(jpeg(whole[140:900, 60:880].copy(), 90), wide=False)

    assert (result.found, result.stage) == ("google", "native")


def test_wide_search_finds_a_resized_crop(detector):
    whole = picture(5, size=(1024, 1024), pattern="google", strength=4.0)
    part = scaled(whole[100:950, 80:900].copy(), 0.77)

    assert detector.check(part, wide=False).found is None
    result = detector.check(part)

    assert (result.found, result.stage) == ("google", "wide")


@pytest.mark.parametrize("shape", [(1408, 768), (1376, 768), (1264, 848), (1672, 941)])
def test_wide_search_tries_the_usual_shapes(shape):
    wanted = shape[0] / shape[1]

    tried = {w / h for h, w in wide_search(600, 1000)}

    assert min(abs(t / wanted - 1) for t in tried) < 0.005


def test_very_small_pictures_are_not_judged(detector):
    result = detector.check(picture(6, size=(100, 400)))

    assert result.too_small
    assert result.found is None


def test_transparent_files_are_read_over_white(detector, tmp_path):
    rgba = np.dstack(
        [picture(7, pattern="google"), np.full((768, 1024), 255, np.uint8)]
    )
    rgba[:200, :200, 3] = 0
    Image.fromarray(rgba).save(tmp_path / "x.png")

    assert detector.check(tmp_path / "x.png", wide=False).found == "google"


def test_very_long_and_narrow_pictures_are_simply_not_found(detector):
    assert detector.check(picture(8, size=(200, 5000))).found is None
