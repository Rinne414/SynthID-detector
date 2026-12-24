"""Synthetic pictures: smooth random content, with or without a bundled pattern on top."""

import io

import numpy as np
from PIL import Image

from pattern_detector.patterns import load_patterns

PATTERNS = load_patterns(custom=False)


def resized(plane, size):
    """float (h, w) -> (height, width) with a smooth filter."""
    im = Image.fromarray(plane.astype(np.float32))
    return np.asarray(im.resize(size[::-1], Image.Resampling.BICUBIC))


def picture(seed, size=(768, 1024), pattern=None, strength=2.0):
    """RGB picture like a soft photo. `strength`: rms of the added pattern in grey levels."""
    r = np.random.default_rng(seed)
    rgb = np.zeros((*size, 3), np.float32)
    for scale, weight in ((8, 45), (32, 18), (128, 7)):
        for c in range(3):
            rgb[..., c] += weight * resized(r.normal(size=(scale, scale)), size)
    rgb += 128 + r.normal(0, 1.5, rgb.shape)
    if pattern:
        luma = resized(PATTERNS[pattern][0], size)
        rgb += (strength * luma / luma.std())[..., None]
    return np.clip(np.rint(rgb), 0, 255).astype(np.uint8)


def jpeg(rgb, quality):
    buf = io.BytesIO()
    Image.fromarray(rgb).save(buf, "JPEG", quality=quality)
    return np.asarray(Image.open(buf).convert("RGB"))


def scaled(rgb, factor):
    im = Image.fromarray(rgb)
    size = round(im.width * factor), round(im.height * factor)
    return np.asarray(im.resize(size, Image.Resampling.LANCZOS))
