"""The search: whole picture first, then native-size crops, then every plausible scale."""

from dataclasses import dataclass, field

import numpy as np

from .engine import FRAME, NumpyEngine, offsets
from .hypotheses import native_crops, wide_search
from .image import open_rgb
from .patterns import load_info, load_patterns
from .score import MIN_SIDE, content_box, read_planes, score_maps

STAGES = ("whole", "native", "wide")
REFINE_FROM = 4.5
REFINE_COUNT = 6
REFINE_STEPS = (-0.003, -0.0015, 0.0, 0.0015, 0.003)


@dataclass
class Result:
    found: str | None  # pattern name
    stage: str | None  # which search found it
    z: float  # strength of the match that decided, or of the nearest miss
    limit: float = 0.0  # strength that was needed
    scores: dict = field(default_factory=dict)  # {stage: {pattern: z}}
    too_small: bool = False


@dataclass
class Prepared:
    """Score maps of one image, with the sizes the search needs."""

    shape: tuple  # (height, width) of the file
    size: tuple  # after reduction; the maps belong to this size
    maps: list
    box: tuple | None  # part inside plain borders


class Detector:
    def __init__(self, engine=None, info=None):
        self.info = info or load_info()
        self.engine = engine or NumpyEngine(load_patterns(self.info))
        narrow = {p["name"] for p in self.info["patterns"] if not p.get("wide", True)}
        self.wide_names = [n for n in self.engine.names if n not in narrow]

    # -- public ---------------------------------------------------------------

    def check(self, source, wide=True):
        """Search until something is found. `wide=False` skips the slow last stage."""
        rgb = source if isinstance(source, np.ndarray) else open_rgb(source)
        if min(rgb.shape[:2]) < MIN_SIDE:
            return Result(None, None, 0.0, too_small=True)
        image = self.prepare(rgb)
        scores, nearest = {}, (-99.0, 0.0, 0.0)
        for stage in STAGES if wide else STAGES[:2]:
            scores[stage] = self.measure(image, stage)
            for name, z in scores[stage].items():
                limit = self.limit(stage, name)
                nearest = max(nearest, (z - limit, z, limit, name))
            if nearest[0] >= 0:
                _, z, limit, name = nearest
                return Result(name, stage, z, limit, scores)
        return Result(None, None, *nearest[1:3], scores)

    def limit(self, stage, name):
        """Needed strength. Patterns the user built get the strictest one of the stage."""
        limits = self.info["thresholds"][stage]
        return limits.get(name, max(limits.values()))

    def prepare(self, rgb):
        planes = read_planes(self.engine, rgb)
        maps = score_maps(self.engine, planes)
        size = tuple(planes[0].shape)
        return Prepared(rgb.shape[:2], size, maps, content_box(planes))

    def measure(self, image, stage):
        """{pattern: highest z} of one stage."""
        return getattr(self, f"_{stage}")(image)

    # -- stages ---------------------------------------------------------------

    def _whole(self, image):
        """The complete picture, also without plain borders, in all eight orientations."""
        views = [(image.maps, *image.size)]
        if image.box:
            top, bottom, left, right = image.box
            cut = [
                m[top // k : bottom // k, left // k : right // k]
                for m, k in zip(image.maps, (1, 2, 2))
            ]
            views.append((cut, bottom - top, right - left))
        near = np.ix_(*[offsets(FRAME, FRAME)] * 2)
        best = {}
        for view, height, width in views:
            planes = self.engine.frame(view, height, width)
            for turned in self._orientations(planes):
                z = self.engine.correlate(turned, self.engine.names)
                for name, c in z.items():
                    peak = max(float(m[near].max()) for m in c)
                    best[name] = max(best.get(name, -9.0), peak)
        return best

    def _native(self, image):
        """Unscaled crops of the sizes the generators deliver."""
        (h, w), (rh, rw) = image.shape, image.size
        originals = [(hh * rh / h, ww * rw / w) for hh, ww in native_crops(h, w)]
        if not originals:
            return {}
        z = self.engine.peaks(image.maps, image.size, originals, self.engine.names)
        return {name: float(v.max()) for name, v in z.items()}

    def _wide(self, image):
        """Crops and screenshots at unknown scale: coarse scan, then the best few refined."""
        maps, size = image.maps, image.size
        originals = wide_search(*size)
        if not originals:  # no known format is this long and narrow
            return {}
        z = self.engine.peaks(maps, size, originals, self.wide_names)
        best = {name: float(v.max()) for name, v in z.items()}
        ranked = sorted(
            ((float(x), name, i) for name, v in z.items() for i, x in enumerate(v)),
            reverse=True,
        )
        for coarse, name, i in ranked[:REFINE_COUNT]:
            if coarse < REFINE_FROM:
                break
            height, width = originals[i]
            near = [
                (height * (1 + a), width * (1 + b))
                for a in REFINE_STEPS
                for b in REFINE_STEPS
            ]
            fine = self.engine.peaks(maps, size, near, [name])[name]
            best[name] = max(best[name], float(fine.max()))
        return best

    # -- helpers --------------------------------------------------------------

    def _orientations(self, planes):
        xp = self.engine.xp
        for turn in (False, True):
            upright = [p.T if turn else p for p in planes]
            yield [
                xp.stack([xp.flip(p, axes) for axes in ((), (0,), (1,), (0, 1))])
                for p in upright
            ]
