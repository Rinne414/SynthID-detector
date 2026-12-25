"""Which original sizes and scales are tried when the image is a crop or a screenshot."""

import math

STEP = 0.005  # scale step of the wide search; the pattern is lost beyond about 0.3 %
MIN_KEPT = 0.5  # smallest part of the original (by area) the wide search looks for
MIN_SHARE = 0.2  # smallest part of the picture (by area) the original may fill
MIN_NATIVE_SIDE = 0.45  # a native-size crop must keep this much of each side

_PORTRAIT = {
    "google": (
        *((1024, 1024), (832, 1248), (848, 1264), (864, 1184), (896, 1200)),
        *((896, 1152), (928, 1152), (768, 1344), (768, 1376), (672, 1536), (672, 1584)),
        *((896, 1280), (768, 1408), (512, 2048)),
    ),
    "openai": (
        *((1024, 1024), (1254, 1254), (1024, 1536), (1086, 1448), (1122, 1402)),
        *((941, 1672), (1008, 1792), (1024, 1344), (1152, 2048), (2048, 2048)),
        *((1344, 1776), (1632, 2048)),
    ),
}
_GOOGLE_SCALES = (0.5, 1, 2, 4)

# width / height of the originals the wide search assumes, portrait half
ASPECTS = (1.0, 0.4315, 0.5455, 0.5604, 0.5714, 0.6688, 0.7297, 0.7483, 0.7778, 0.8028)


def search_info():
    """The same numbers for the web page (stored in docs/patterns.json)."""
    return {
        "native_sizes": native_sizes(),
        "aspects": ASPECTS,
        "step": STEP,
        "min_kept": MIN_KEPT,
        "min_share": MIN_SHARE,
        "min_native_side": MIN_NATIVE_SIDE,
    }


def native_sizes():
    """Sorted (width, height) list of sizes the generators deliver."""
    sizes = {(w * k, h * k) for w, h in _PORTRAIT["google"] for k in _GOOGLE_SCALES}
    sizes |= set(_PORTRAIT["openai"])
    sizes |= {(h, w) for w, h in sizes}
    return sorted((int(w), int(h)) for w, h in sizes)


def native_crops(h, w):
    """Native originals an h x w image could be an unscaled crop of."""
    return [
        (hh, ww)
        for ww, hh in native_sizes()
        if h <= hh
        and w <= ww
        and (h, w) != (hh, ww)
        and h >= MIN_NATIVE_SIDE * hh
        and w >= MIN_NATIVE_SIDE * ww
    ]


def wide_search(h, w):
    """[(height, width)] of the originals tried for crops and screenshots."""
    aspects = sorted({a for r in ASPECTS for a in (r, 1 / r)})
    low = math.floor(math.log(min(h, w) * 0.2) / STEP)
    high = math.ceil(math.log(max(h, w) * 5) / STEP)
    originals = []
    for k in range(low, high + 1):
        height = math.exp(k * STEP)
        for a in aspects:
            width = height * a
            seen = min(h, height) * min(w, width)
            if seen >= MIN_KEPT * height * width and seen >= MIN_SHARE * h * w:
                originals.append((height, width))
    return originals
