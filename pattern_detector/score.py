"""Turn an image into a score map in which a faint added pattern stands out.

Every 8x8 DCT coefficient is replaced by the score a weak additive signal has when
image content follows a Laplace distribution: sign(C) / (local scale). Coefficients
that JPEG or WebP rounded to nothing carry no information and count as zero. The
block grid of the file is unknown (a PNG may hold an old JPEG), so four shifted
grids are averaged.

The code is written once for numpy and torch arrays; docs/engine.js is the same
arithmetic for the browser.
"""

import math

import numpy as np

MAX_PIXELS = 2_100_000  # larger images are reduced first: faster, and better on JPEG
MIN_SIDE = 128
BLOCK_SHIFTS = ((0, 0), (2, 6), (4, 4), (6, 2))
DEAD_ZONE = 1.501  # at or below: zero. Not 1.5, which flat areas hit exactly
SCALE_FLOOR = 0.5
SCALE_SELF = 0.3  # share of a coefficient's own size in its scale
SCALE_MIN = 0.05
ENERGY_CAP = 3.0  # one block may weigh at most this many times the average block

EDGE_SPREAD = 12  # how much a line of a plain border may vary (0-255)
EDGE_MIN = 20  # borders thinner than this in total do not matter
MIN_CONTENT = 0.2  # smallest share of the image the part inside the borders may have

RGB_TO_YCC = (
    (0.299, 0.587, 0.114),
    (-0.168736, -0.331264, 0.5),
    (0.5, -0.418688, -0.081312),
)
DCT = np.array(
    [
        [
            (math.sqrt(1 / 8) if u == 0 else 0.5)
            * math.cos((2 * x + 1) * u * math.pi / 16)
            for x in range(8)
        ]
        for u in range(8)
    ],
    dtype=np.float32,
)


def permute(x, axes):
    return x.permute(*axes) if hasattr(x, "permute") else x.transpose(axes)


def to_blocks(plane):
    """(h, w) -> (h/8, w/8, 8, 8)"""
    h, w = plane.shape
    return permute(plane.reshape(h // 8, 8, w // 8, 8), (0, 2, 1, 3))


def from_blocks(blocks):
    h, w = blocks.shape[:2]
    return permute(blocks, (0, 2, 1, 3)).reshape(h * 8, w * 8)


def smooth3(xp, a):
    """3x3 mean that ignores positions outside the array."""
    h, w = a.shape

    def pass_rows(x):
        out = x + 0
        out[1:] += x[:-1]
        out[:-1] += x[1:]
        return out

    total = pass_rows(permute(pass_rows(permute(a, (1, 0))), (1, 0)))
    rows = [3 - (i == 0) - (i == h - 1) for i in range(h)]
    cols = [3 - (i == 0) - (i == w - 1) for i in range(w)]
    count = np.outer(rows, cols).astype(np.float32)
    if xp is not np:
        count = xp.as_tensor(count, device=a.device)
    return total / count


def score_grid(xp, plane, dct):
    """Score one plane on one block grid."""
    coeff = dct @ to_blocks(plane) @ dct.T
    size = xp.abs(coeff)
    typical = size.mean((0, 1)) + SCALE_MIN
    relative = size / typical
    relative[..., 0, 0] = 0
    activity = smooth3(xp, relative.mean((2, 3)))[..., None, None]
    scale = typical * activity + SCALE_FLOOR + SCALE_SELF * size
    score = xp.sign(coeff) * (size > DEAD_ZONE) / scale
    score[..., 0, 0] = 0
    energy = xp.sqrt((score * score).sum((2, 3)))
    limit = energy.mean() * ENERGY_CAP
    score = score * xp.clip(limit / (energy + 1e-6), 0.0, 1.0)[..., None, None]
    return from_blocks(dct.T @ score @ dct)


def score_plane(xp, plane, dct, step):
    """Average over the four block grids. `step` is 1 for luma, 2 for half-size chroma."""
    total = None
    for dy, dx in BLOCK_SHIFTS:
        dy, dx = dy // step, dx // step
        s = score_grid(xp, xp.roll(plane, (-dy, -dx), (0, 1)), dct)
        s = xp.roll(s, (dy, dx), (0, 1))
        total = s if total is None else total + s
    return total / len(BLOCK_SHIFTS)


def reduced_size(h, w):
    """Size after limiting to MAX_PIXELS."""
    f = math.sqrt(MAX_PIXELS / (h * w))
    if f >= 1:
        return h, w
    return int(math.floor(h * f + 0.5)), int(math.floor(w * f + 0.5))


def read_planes(engine, rgb):
    """rgb (h, w, 3) uint8 -> [luma, cb, cr] at the reduced size."""
    h, w = rgb.shape[:2]
    channels = [engine.array(rgb[..., c]) for c in range(3)]
    size = reduced_size(h, w)
    if size != (h, w):
        down, across = engine.shrink(h, size[0]), engine.shrink(w, size[1])
        channels = [(across @ (down @ c).T).T for c in channels]
    return [sum(k * c for k, c in zip(row, channels)) for row in RGB_TO_YCC]


def content_box(planes):
    """(top, bottom, left, right) without plain borders, or None if there are none.

    A border line may vary by EDGE_SPREAD in each plane. The numbers are even, so the
    half-size chroma maps can be cut at the same place.
    """

    def ends(axis):
        busy = np.zeros(planes[0].shape[1 - axis], bool)
        for p in planes:
            spread = p.max(axis) - p.min(axis)
            busy |= spread > EDGE_SPREAD
        at = np.flatnonzero(busy)
        return (at[0] // 2 * 2, (at[-1] + 2) // 2 * 2) if len(at) else (0, 0)

    planes = [np.asarray(p.cpu() if hasattr(p, "cpu") else p) for p in planes]
    h, w = planes[0].shape[0] // 16 * 16, planes[0].shape[1] // 16 * 16
    (top, bottom), (left, right) = ends(1), ends(0)
    box = int(top), int(min(bottom, h)), int(left), int(min(right, w))
    height, width = box[1] - box[0], box[3] - box[2]
    if min(height, width) < MIN_SIDE or height * width < MIN_CONTENT * h * w:
        return None
    if h - height < EDGE_MIN and w - width < EDGE_MIN:
        return None
    return box


def score_maps(engine, planes):
    """[luma, cb, cr] score maps of the planes; chroma has half the size."""
    h, w = (n // 16 * 16 for n in planes[0].shape)
    luma = planes[0][:h, :w] - 128
    chroma = [p[:h, :w].reshape(h // 2, 2, w // 2, 2).mean((1, 3)) for p in planes[1:]]
    return [score_plane(engine.xp, luma, engine.dct, 1)] + [
        score_plane(engine.xp, c, engine.dct, 2) for c in chroma
    ]
