"""Make a pattern from pictures that all come from one image model.

Each picture's score maps are freed from the 16 px block grid, laid on the square frame
and added up. What the pictures show cancels out; what they share remains. Pictures must
be complete: not cropped, not screenshots.
"""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from .engine import FRAME
from .image import open_rgb
from .score import MIN_SIDE, read_planes, score_maps

GRID = 16
BORDER = 3  # outer frame pixels left empty; see pattern_from()
IMAGE_TYPES = {
    *(".png", ".jpg", ".jpeg", ".jfif", ".webp", ".avif"),
    *(".gif", ".bmp", ".tif", ".tiff"),
}


def image_files(folder):
    return sorted(
        p
        for p in Path(folder).rglob("*")
        if p.is_file() and p.suffix.lower() in IMAGE_TYPES
    )


def without_grid(plane, step):
    """Remove what repeats every `step` pixels: compression and generator tiling."""
    h, w = (n // step * step for n in plane.shape)
    tiles = plane[:h, :w].reshape(h // step, step, w // step, step)
    return (tiles - tiles.mean((0, 2), keepdims=True)).reshape(h, w)


def on_frame(engine, path):
    """Score maps of one complete picture as (3, FRAME, FRAME)."""
    rgb = open_rgb(path)
    if min(rgb.shape[:2]) < MIN_SIDE:
        raise ValueError("too small")
    planes = read_planes(engine, rgb)
    maps = score_maps(engine, planes)
    maps = [without_grid(m, GRID // k) for m, k in zip(maps, (1, 2, 2))]
    return np.stack(engine.frame(maps, *planes[0].shape)).transpose(0, 2, 1)


def average(engine, paths, threads=4, report=lambda path, error: None):
    """Sum over all readable pictures: ((3, FRAME, FRAME), number of pictures)."""
    total, used = np.zeros((3, FRAME, FRAME)), 0

    def one(path):
        try:
            return path, on_frame(engine, path), None
        except (OSError, ValueError) as error:
            return path, None, error

    with ThreadPoolExecutor(threads) as pool:
        for path, planes, error in pool.map(one, paths):
            report(path, error)
            if error is None:
                total += planes
                used += 1
    return total, used


def pattern_from(total):
    """Sum from average() -> pattern (3, FRAME, FRAME) with spread 1.

    The outer edge is cleared: blocks there mix opposite sides of a picture, and skies are
    bluer than ground in pictures of any origin, so that edge would match everything.
    """
    pattern = np.zeros_like(total)
    inner = (slice(None), slice(BORDER, -BORDER), slice(BORDER, -BORDER))
    pattern[inner] = (total - total.mean((1, 2), keepdims=True))[inner]
    return (pattern / (pattern.std() + 1e-12)).astype(np.float32)
