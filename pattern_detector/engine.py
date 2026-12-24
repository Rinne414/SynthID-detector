"""Array backends and the correlation of score maps with the stored patterns.

A pattern is stretched together with its image, so it is stored once in a square
FRAME x FRAME grid. To test "this image shows (part of) an original of Ht x Wt
pixels", the score map is dropped onto that grid at scale FRAME/Ht, FRAME/Wt,
wrapped around, and correlated with the pattern at every offset by FFT. The result
is divided by its own spread, so it reads as standard deviations (z).
"""

import math
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from .score import DCT

FRAME = 512
SLACK = 3  # frame pixels an aligned pattern may be off
MAX_THREADS = 12


def offsets(size, original):
    """Mask of the offsets (frame pixels) at which image and original overlap fully."""
    span = (original - size) * FRAME / original
    low, high = math.floor(min(0, span)) - SLACK, math.ceil(max(0, span)) + SLACK
    mask = np.zeros(FRAME, bool)
    mask[np.arange(low, min(high + 1, low + FRAME)) % FRAME] = True
    return mask


def triangle(size_in, scale, size_out=None):
    """Taps of a triangle filter from `size_in` samples to a grid `scale` times as fine.

    Returns (rows, cols, weights). With size_out the filter is a normal antialiased
    reduction; without it the samples are added onto the FRAME grid, wrapping around.
    """
    reach = max(1.0, scale) if size_out is None else 1.0 / scale
    if size_out is None:
        centre = (np.arange(size_in) + 0.5) * scale - 0.5
        low = np.floor(centre - reach).astype(int) + 1
        taps = int(math.ceil(2 * reach))
        rows = low[:, None] + np.arange(taps)
        weights = np.clip(1 - np.abs(rows - centre[:, None]) / reach, 0, None) / reach
        cols = np.repeat(np.arange(size_in)[:, None], taps, 1)
        return rows.ravel() % FRAME, cols.ravel(), weights.ravel()
    centre = (np.arange(size_out) + 0.5) / scale - 0.5
    low = np.floor(centre - reach).astype(int) + 1
    taps = int(math.ceil(2 * reach))
    cols = low[:, None] + np.arange(taps)
    weights = np.clip(1 - np.abs(cols - centre[:, None]) / reach, 0, None)
    weights *= (cols >= 0) & (cols < size_in)
    weights /= weights.sum(1, keepdims=True)
    rows = np.repeat(np.arange(size_out)[:, None], taps, 1)
    return rows.ravel(), np.clip(cols, 0, size_in - 1).ravel(), weights.ravel()


class NumpyEngine:
    """Default backend: numpy and scipy, one hypothesis at a time on several threads."""

    def __init__(self, patterns, threads=None):
        import scipy.fft
        import scipy.sparse

        self.xp, self._fft, self._sparse = np, scipy.fft, scipy.sparse
        self.dct = DCT
        self.threads = threads or max(1, min(MAX_THREADS, (os.cpu_count() or 2) // 2))
        self.load(patterns)

    def load(self, patterns):
        # transposed: the correlation below works on transposed score maps
        self.names = list(patterns)
        self.spectra = {
            k: self._fft.rfft2(self.array(p.transpose(0, 2, 1)))
            for k, p in patterns.items()
        }

    def array(self, a):
        return np.ascontiguousarray(a, dtype=np.float32)

    def number(self, a):
        return np.asarray(a)

    def matrix(self, taps, shape):
        rows, cols, weights = taps
        return self._sparse.csr_matrix(
            (weights.astype(np.float32), (rows, cols)), shape=shape
        )

    def shrink(self, size_in, size_out):
        return self.matrix(
            triangle(size_in, size_out / size_in, size_out), (size_out, size_in)
        )

    def fold(self, size_in, scale):
        return self.matrix(triangle(size_in, scale), (FRAME, size_in))

    def frame(self, maps, height, width):
        """The score maps on the FRAME grid for one original size, transposed (x, y)."""
        return [
            self.fold(m.shape[1], FRAME / width * step)
            @ (self.fold(m.shape[0], FRAME / height * step) @ m).T
            for m, step in zip(maps, (1, 2, 2))
        ]

    def correlate(self, planes, names):
        """planes: 3 arrays (k, FRAME, FRAME). Returns {name: z maps (k, FRAME, FRAME)}."""
        f = [self._fft.rfft2(p).conj() for p in planes]
        out = {}
        for name in names:
            t = self.spectra[name]
            c = self._fft.irfft2(sum(f[i] * t[i] for i in range(3)), s=(FRAME, FRAME))
            out[name] = c / self.xp.sqrt((c * c).mean((1, 2), keepdims=True) + 1e-20)
        return out

    def peaks(self, maps, size, originals, names):
        """Highest z per pattern and hypothesis: {name: array}.

        size: (h, w) of the image the maps belong to; originals: [(height, width)].
        Only offsets at which image and original overlap as far as they can count.
        """
        groups = {}
        for i, (height, width) in enumerate(originals):
            groups.setdefault(height, []).append((i, width))
        best = {n: np.full(len(originals), -9.0) for n in names}

        def one(item):
            height, members = item
            half = [
                np.ascontiguousarray(
                    (self.fold(m.shape[0], FRAME / height * step) @ m).T
                )
                for m, step in zip(maps, (1, 2, 2))
            ]
            down = offsets(size[0], height)
            for i, width in members:
                planes = [
                    self.fold(p.shape[0], FRAME / width * step) @ p
                    for p, step in zip(half, (1, 2, 2))
                ]
                spectra = [self._fft.rfft2(p, overwrite_x=True) for p in planes]
                for f in spectra:
                    np.conjugate(f, out=f)
                across = offsets(size[1], width)
                for name in names:
                    best[name][i] = self._peak(spectra, name, across, down)

        with ThreadPoolExecutor(self.threads) as pool:
            list(pool.map(one, groups.items()))
        return best

    def _peak(self, spectra, name, across, down):
        """Highest z of one pattern at the allowed offsets, without spare copies."""
        t = self.spectra[name]
        product = spectra[0] * t[0]
        part = np.empty_like(product)
        for f, x in zip(spectra[1:], t[1:]):
            product += np.multiply(f, x, out=part)
        c = self._fft.irfft2(product, s=(FRAME, FRAME), overwrite_x=True)
        flat = c.ravel()
        return c[across][:, down].max() * FRAME / (np.sqrt(flat @ flat) + 1e-10)


class TorchEngine(NumpyEngine):
    """Same arithmetic on a GPU, for measuring thousands of images."""

    def __init__(self, patterns, device="cuda", batch=32):
        import torch

        self.xp, self._fft, self.device = torch, torch.fft, device
        self.batch = batch
        self.dct = torch.as_tensor(DCT, device=device)
        self.load(patterns)

    def array(self, a):
        a = np.array(a, order="C")  # own, writable copy
        return self.xp.as_tensor(a, device=self.device).float()

    def number(self, a):
        return a.cpu().numpy()

    def matrix(self, taps, shape):
        rows, cols, weights = taps
        flat = np.bincount(rows * shape[1] + cols, weights, shape[0] * shape[1])
        return self.xp.as_tensor(
            flat.reshape(shape).astype(np.float32), device=self.device
        )

    def _folds(self, size_in, scales):
        """`fold` for many scales at once: (k, FRAME, size_in), half precision."""
        xp = self.xp
        numbers = dict(device=self.device, dtype=xp.float32)
        scale = xp.tensor(scales, **numbers)[:, None, None]
        reach = xp.clip(scale, 1.0, None)
        centre = (xp.arange(size_in, **numbers) + 0.5) * scale - 0.5
        away = centre - xp.arange(FRAME, **numbers)[:, None]
        away -= FRAME * xp.round(away / FRAME)  # the frame wraps around
        return (xp.clip(1 - away.abs() / reach, 0.0, None) / reach).half()

    def peaks(self, maps, size, originals, names):
        order = sorted(range(len(originals)), key=lambda i: originals[i][0])
        maps = [m.half() for m in maps]
        found = {n: [] for n in names}
        for at in range(0, len(order), self.batch):
            part = [originals[i] for i in order[at : at + self.batch]]
            heights = sorted({h for h, _ in part})
            pick = [heights.index(h) for h, _ in part]
            planes = []
            for m, step in zip(maps, (1, 2, 2)):
                down = self._folds(m.shape[0], [FRAME / h * step for h in heights])
                across = self._folds(m.shape[1], [FRAME / w * step for _, w in part])
                planes.append((across @ (down @ m)[pick].transpose(1, 2)).float())
            across = np.stack([offsets(size[1], w) for _, w in part])
            down = np.stack([offsets(size[0], h) for h, _ in part])
            across, down = (self.array(x) for x in (across, down))
            spectra = [self._fft.rfft2(p).conj() for p in planes]
            for name in names:
                t = self.spectra[name]
                product = spectra[0] * t[0]
                for f, x in zip(spectra[1:], t[1:]):
                    product.addcmul_(f, x)
                c = self._fft.irfft2(product, s=(FRAME, FRAME))
                spread = self.xp.linalg.vector_norm(c, dim=(1, 2)) / FRAME + 1e-10
                top = ((c * down[:, None, :]).amax(2) * across).amax(1)
                found[name].append(top / spread)
        best = {}
        for name, parts in found.items():
            best[name] = np.empty(len(order))
            best[name][order] = self.number(self.xp.concatenate(parts))
        return best
