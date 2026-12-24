"""Open images the way the web page does: upright, but without colour conversion."""

import numpy as np
from PIL import Image, ImageOps


def open_rgb(source):
    """Path, file object or PIL image -> (h, w, 3) uint8, transparency over white."""
    try:
        im = source if isinstance(source, Image.Image) else Image.open(source)
    except Image.DecompressionBombError as error:
        raise OSError(f"too large to open: {error}") from error
    im = ImageOps.exif_transpose(im)
    if im.mode.startswith("I;16"):
        im = Image.fromarray((np.asarray(im) >> 8).astype(np.uint8))
    if im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info:
        im = im.convert("RGBA")
        base = Image.new("RGBA", im.size, (255, 255, 255, 255))
        im = Image.alpha_composite(base, im)
    return np.asarray(im.convert("RGB"))
