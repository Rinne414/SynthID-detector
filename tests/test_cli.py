"""detect.py: output, exit codes, building a pattern of one's own."""

import json
import sys
from pathlib import Path

import detect
import numpy as np
import pytest
from helpers import picture
from PIL import Image

import pattern_detector.patterns as patterns


@pytest.fixture
def run(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(patterns, "CUSTOM_DIR", tmp_path / "patterns")

    def call(*arguments):
        monkeypatch.setattr(sys, "argv", ["detect.py", *map(str, arguments)])
        with pytest.raises(SystemExit) as stop:
            detect.main()
        return stop.value.code, capsys.readouterr().out

    return call


@pytest.fixture
def files(tmp_path):
    folder = tmp_path / "pictures"
    folder.mkdir()
    for name, pattern in (("g", "google"), ("o", "openai"), ("plain", None)):
        Image.fromarray(picture(11, pattern=pattern)).save(folder / f"{name}.png")
    (folder / "broken.png").write_bytes(b"not a picture")
    return folder


@pytest.mark.parametrize(
    ("name", "code", "text"),
    [
        ("g.png", 2, "FOUND Google pattern"),
        ("o.png", 3, "FOUND OpenAI pattern"),
        ("plain.png", 0, "not found"),
        ("broken.png", 1, ""),
        ("missing.png", 1, ""),
    ],
)
def test_check_reports_and_sets_the_exit_code(run, files, name, code, text):
    got, out = run("check", "--quick", files / name)

    assert got == code
    assert text in out


def test_json_covers_a_whole_folder(run, files):
    _, out = run("check", "--quick", "--json", files)

    found = {Path(key).name: value["found"] for key, value in json.loads(out).items()}
    assert found == {"g.png": "google", "o.png": "openai", "plain.png": None}


def test_a_too_large_file_does_not_end_the_run(run, files, monkeypatch):
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 1000)
    code, out = run("check", "--quick", "--json", files / "g.png", files / "o.png")

    assert code == 1
    assert json.loads(out) == {}


def test_a_folder_of_gif_files_is_checked(run, tmp_path):
    Image.fromarray(picture(12)).save(tmp_path / "a.gif")

    assert "a.gif: not found" in run("check", "--quick", tmp_path)[1]


def test_threshold_option_replaces_the_measured_ones(run, files):
    assert run("check", "--quick", "-t", "500", files / "g.png")[0] == 0


def test_own_pattern_is_built_and_used(run, tmp_path):
    mark = np.random.default_rng(5).normal(0, 6, (768, 1024, 1))
    folder = tmp_path / "model"
    folder.mkdir()
    marked = [
        np.clip(picture(20 + i) + mark, 0, 255).astype(np.uint8) for i in range(9)
    ]
    for i, rgb in enumerate(marked[:8]):
        Image.fromarray(rgb).save(folder / f"{i}.png")
    Image.fromarray(marked[8]).save(tmp_path / "new.png")

    assert run("build", "--source", f"mine={folder}")[0] == 0
    code, out = run("check", "--quick", tmp_path / "new.png")

    assert code == detect.EXIT_OWN_PATTERN
    assert "pattern 'mine'" in out


def test_bundled_names_cannot_be_overwritten(run, tmp_path):
    assert run("build", "--source", f"google={tmp_path}")[0] == 1
