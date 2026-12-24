"""Pattern files, shared by the command line and the web page (docs/patterns.*)."""

import gzip
import json
import re
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
BUNDLED = ROOT / "docs" / "patterns.json"
CUSTOM_DIR = ROOT / "patterns"
FRAME = 512


def load_info(path=BUNDLED):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_patterns(info=None, path=BUNDLED, custom=True):
    """{name: float32 array (3, FRAME, FRAME)}, channels Y, Cb, Cr."""
    info = info or load_info(path)
    raw = gzip.decompress((Path(path).parent / info["file"]).read_bytes())
    data = np.frombuffer(raw, np.int8).reshape(-1, 3, FRAME, FRAME)
    patterns = {
        p["name"]: data[i].astype(np.float32) for i, p in enumerate(info["patterns"])
    }
    if custom and CUSTOM_DIR.is_dir():
        for f in sorted(CUSTOM_DIR.glob("*.npy")):
            patterns[f.stem] = np.load(f, allow_pickle=False)
    return patterns


def quantise(pattern, levels=2.5):
    """Round to whole steps of std/levels. The loss is about 1 % and the file is small."""
    step = float(np.sqrt((pattern**2).mean())) / levels
    return np.clip(np.rint(pattern / step), -127, 127).astype(np.int8)


def save_patterns(patterns, info, path=BUNDLED):
    """patterns: {name: float array}; info: the JSON document, whose order is used."""
    data = np.stack([quantise(patterns[p["name"]]) for p in info["patterns"]])
    target = Path(path).parent / info["file"]
    target.write_bytes(gzip.compress(data.tobytes(), 9, mtime=0))
    save_info(info, path)
    return target.stat().st_size


def save_info(info, path=BUNDLED):
    """JSON with one line per innermost list."""
    text = json.dumps(info, indent=1, ensure_ascii=False)
    text = re.sub(
        r"\[[^\[\]{}]*\]",
        lambda m: re.sub(r"\s*\n\s*", " ", m[0]).replace("[ ", "["),
        text,
    )
    Path(path).write_text(text.replace(" ]", "]") + "\n", encoding="utf-8")
