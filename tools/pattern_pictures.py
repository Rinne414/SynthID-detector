"""Draw the page's backgrounds, docs/*.webp, from docs/patterns.bin.

    python tools/pattern_pictures.py [folder]

Each one is a real pattern, smoothed until its structure shows and cut so that it
repeats without a seam. The files hold only transparency; docs/style.css adds the colour.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pattern_detector.patterns import load_patterns  # noqa: E402

SIDE = 512
# channel, smoothing in pixels, first pixel, height and width, fade at the seam
PICTURES = {
    "google": (2, 4.5, 52, (404, 404), 30),
    "openai": (0, 3.4, 40, (430, 430), 36),
    "google-2024": (0, 3.8, 40, (430, 430), 30),
    "openai-2-early": (0, 3.4, 40, (430, 430), 36),
    "openai-1.5": (0, 3.4, 40, (430, 430), 36),
    "openai-1": (0, 3.4, 40, (430, 430), 36),
}
CONTRAST = 2.6


def smooth(pattern, sigma):
    frequency = np.fft.fftfreq(SIDE)
    square = frequency[None] ** 2 + frequency[:, None] ** 2
    blur = np.exp(-2 * (np.pi * sigma) ** 2 * square)
    return np.fft.ifft2(np.fft.fft2(pattern) * blur).real


def cut(picture, axis, first, size, fade):
    """Keep `size` pixels; the last ones fade into what comes before the first."""
    rows = np.moveaxis(picture, axis, 0)
    kept = rows[first : first + size].copy()
    t = (np.arange(fade) + 0.5) / fade
    t = (t * t * (3 - 2 * t))[:, None]
    kept[-fade:] = kept[-fade:] * (1 - t) + rows[first - fade : first] * t
    return np.moveaxis(kept, 0, axis)


def draw(pattern, sigma, first, size, fade):
    picture = smooth(pattern, sigma)
    for axis in (0, 1):
        picture = cut(picture, axis, first, size[axis], fade)
    alpha = 1 / (1 + np.exp(-CONTRAST * picture / picture.std()))
    image = Image.new("RGBA", alpha.shape[::-1])
    image.putalpha(Image.fromarray((alpha * 255).astype(np.uint8)))
    return image


def main():
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs"
    patterns = load_patterns()
    for name, (channel, *how) in PICTURES.items():
        image = draw(patterns[name][channel], *how)
        image.save(folder / f"{name}.webp", quality=1, alpha_quality=55, method=6)
        print(name, image.size)


if __name__ == "__main__":
    main()
