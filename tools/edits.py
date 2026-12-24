"""The everyday edits the detector is tested under. Every random choice is seeded by the image."""

import hashlib
import io

import numpy as np
from PIL import Image

BASIC = ("original", "jpeg95", "jpeg85", "jpeg75", "jpeg50", "webp80")
GEOMETRY = ("half", "share", "crop", "crop_jpeg75", "crop_share", "shot", "shot_jpeg85")
CONDITIONS = BASIC + GEOMETRY

DESCRIPTIONS = {
    "original": "the file as published in the dataset",
    "jpeg95": "saved again as JPEG 95 (also 85, 75, 50), 4:2:0 chroma",
    "webp80": "saved again as lossy WebP, quality 80",
    "half": "reduced to half the width and height, PNG",
    "share": "resized so the longer side is 0.5-1.0 of the original, then JPEG 80-90",
    "crop": "a random part that keeps 60-95 % of each side, PNG",
    "crop_jpeg75": "the same kind of crop, then JPEG 75",
    "crop_share": "a crop keeping 75-95 % of each side, resized by 0.6-1.2, JPEG 80-90",
    "shot": "shown at 0.6-1.4 times its size inside an app window, captured as PNG",
    "shot_jpeg85": "the same kind of capture, then JPEG 85",
}


def rng_for(key, condition):
    digest = hashlib.sha256(f"{condition}:{key}".encode()).hexdigest()
    return np.random.default_rng(int(digest[:15], 16))


def encode(im, fmt, quality):
    buf = io.BytesIO()
    extra = {"subsampling": 2} if fmt == "JPEG" else {}
    im.save(buf, fmt, quality=int(quality), **extra)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def resize(im, factor, method=Image.Resampling.LANCZOS):
    size = max(1, round(im.width * factor)), max(1, round(im.height * factor))
    return im.resize(size, method)


def crop(im, r, low, high):
    w, h = (round(v * r.uniform(low, high)) for v in im.size)
    x, y = int(r.integers(0, im.width - w + 1)), int(r.integers(0, im.height - h + 1))
    return im.crop((x, y, x + w, y + h))


def app_window(im, r):
    """Paste the picture into a drawn window: toolbar, side margins, lines of text."""
    im = resize(im, r.uniform(0.6, 1.4), Image.Resampling.BILINEAR)
    top, bottom = int(r.integers(40, 130)), int(r.integers(0, 120))
    left, right = int(r.integers(0, 120)), int(r.integers(0, 120))
    shade = int(r.choice([18, 32, 240, 250, 255]))
    size = im.width + left + right, im.height + top + bottom
    page = np.full((size[1], size[0], 3), shade, np.uint8)
    ink = 200 if shade < 128 else 60
    for band in ((8, top - 8), (size[1] - bottom + 8, size[1] - 8)):
        for y in range(band[0], band[1] - 10, 18):
            x = 12
            while x < size[0] * r.uniform(0.3, 0.95):
                width = int(r.integers(3, 9))
                page[y : y + int(r.integers(7, 12)), x : x + width] = ink
                x += width + int(r.integers(2, 9))
    out = Image.fromarray(page)
    out.paste(im, (left, top))
    return out


def apply(im, condition, key):
    """Edited copy of a PIL image; `key` seeds the random parameters."""
    im = im.convert("RGB")
    r = rng_for(key, condition)
    if condition == "original":
        return im
    if condition.startswith("jpeg"):
        return encode(im, "JPEG", condition[4:])
    if condition.startswith("webp"):
        return encode(im, "WEBP", condition[4:])
    if condition == "half":
        return resize(im, 0.5)
    if condition == "share":
        return encode(resize(im, r.uniform(0.5, 1.0)), "JPEG", r.integers(80, 91))
    if condition == "crop":
        return crop(im, r, 0.6, 0.95)
    if condition == "crop_jpeg75":
        return encode(crop(im, r, 0.6, 0.95), "JPEG", 75)
    if condition == "crop_share":
        part = resize(crop(im, r, 0.75, 0.95), r.uniform(0.6, 1.2))
        return encode(part, "JPEG", r.integers(80, 91))
    if condition == "shot":
        return app_window(im, r)
    if condition == "shot_jpeg85":
        return encode(app_window(im, r), "JPEG", 85)
    raise ValueError(f"unknown condition {condition!r}")
