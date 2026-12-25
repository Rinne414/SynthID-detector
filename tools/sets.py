"""Image sets for calibration ("design") and for the final test ("test").

The split "seen" is for pictures that were looked at during development: no test.

Nothing here is stored in the repository. DATA points at the local downloads; the
sources and licences are listed in results/DATASETS.md.
"""

import hashlib
import io
import zipfile
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "_data" / "wm" / "raw"
BENCH = "qwen-bench/images"
IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".webp"}


@dataclass(frozen=True)
class ImageSet:
    name: str
    split: str  # "design", "test", "seen" or "used" (no longer reported)
    truth: str  # name of the pattern, or "none"
    where: str  # folder/glob below DATA (or ROOT when it starts with "/"), .zip or .parquet
    half: int | None = None  # keep only one half, chosen by content hash
    skip: str = ""  # leave out names containing this
    max_side: int | None = None  # reduce larger pictures first, as sharing sites do
    start: int = 0  # leave out this many pictures at the beginning


def _bench(folder, truth):
    return ImageSet(f"bench/{folder}", "test", truth, f"{BENCH}/{folder}/*")


def _others(folder, first=25):
    """Pictures of another AI model: the first ones for the design, the rest for the test."""
    where = f"{BENCH}/{folder}/*"
    return (
        ImageSet(f"bench/{folder}", "design", "none", where),
        ImageSet(f"more/{folder}", "test", "none", where, start=first),
    )


SETS = [
    # design: thresholds are set on these and nothing else
    ImageSet("pexels", "design", "none", "pexels/**/*.parquet", max_side=2560),
    ImageSet("midjourney-a", "design", "none", "mj-ehri/images/*", skip="thumb"),
    ImageSet("flux2-a", "design", "none", "synthid-research/flux.2/*"),
    ImageSet("qwen-image-a", "design", "none", "synthid-research/qwen-image-2.1/*"),
    ImageSet("flux2-dev-a", "design", "none", "corebench-part/FLUX.2-dev/**/*"),
    ImageSet("seedream-a", "design", "none", "corebench-part/Seedream-4.5/**/*"),
    ImageSet("gpt15-a", "design", "none", "corebench-part/GPT-Image-1.5/**/*"),
    ImageSet("web-pages-a", "design", "none", "webshots/**/*.parquet", half=0),
    ImageSet("flickr-a", "design", "none", "flickr/design.parquet", max_side=2560),
    # test: not looked at before the thresholds were frozen
    _bench("nano-banana-2.0", "google"),
    _bench("nano-banana-pro", "google"),
    _bench("Imagen-4.0", "google"),
    _bench("Imagen-4.0-Ultra", "google"),
    ImageSet("kaupane-b", "test", "google", "kaupane/**/*.parquet", start=100),
    ImageSet("exdysa", "test", "google", "exdysa/*"),
    ImageSet("saunak-b", "test", "google", "saunak/*.zip", start=100),
    ImageSet("own-banana", "test", "google", "/test_images/extra/banana/*"),
    ImageSet("own-nb2", "test", "google", "/_data/ai/nb2/*"),
    ImageSet("own-nbp", "test", "google", "/_data/ai/nbp/*"),
    ImageSet("own-nb2lite", "test", "google", "/_data/ai/nb2lite/*"),
    ImageSet("own-gpt", "test", "openai", "/_data/ai/gpt/*"),
    ImageSet(
        "weathon-gpt15", "test", "openai-1.5", "weathon-gpt15/images/*_original.png"
    ),
    ImageSet("tungtom-gpt1", "test", "openai-1", "tungtom-gpt1/*.png"),
    ImageSet("mega-gpt1", "test", "openai-1", "mega-gpt1/*.png"),
    ImageSet("flickr-b", "test", "none", "flickr/test.parquet", max_side=2560),
    ImageSet("web-pages-c", "test", "none", "webshots/**/*.parquet", half=1, start=25),
    # The first 25 of each of these were in the test of version 2.1 and are design
    # pictures since then, like the sets below.
    *_others("FLUX.2-pro"),
    *_others("FLUX.2_max"),
    *_others("Seedream-4.5"),
    *_others("Seedream-5.0"),
    *_others("HunyuanImage-3.0"),
    *_others("GLM-Image"),
    *_others("kling_v2_1"),
    *_others("Qwen-Image-2.0-pro"),
    ImageSet("midjourney-b", "design", "none", "mj-saq1b/*"),
    ImageSet("more/midjourney", "test", "none", "mj-saq1b/*", start=25),
    ImageSet("jorge-dalle3", "design", "none", "jorge-gpt1/*.png"),
    ImageSet("div2k", "design", "none", "div2k/*.zip"),
    ImageSet("own-real", "design", "none", "/_data/real/**/*"),
    ImageSet("web-pages-b", "design", "none", "webshots/**/*.parquet", half=1),
    # the only public pictures of Nano Banana 3, so they could not be kept for the test
    ImageSet("viralio-nb3", "seen", "google", "viralio-nb3/*"),
    # in the first test; its result led to a change, so new pictures took their place
    ImageSet("kaupane", "seen", "google", "kaupane/**/*.parquet"),
    ImageSet("saunak", "seen", "google", "saunak/*.zip"),
    # other pictures of this dataset are in the pattern
    ImageSet("yufan-gpt2", "seen", "openai-2-early", "yufan-gpt2/images/*"),
    # in the first test; now sources of patterns or looked at too closely
    ImageSet("bench/gpt-image-2", "used", "openai-2-early", f"{BENCH}/gpt-image-2/*"),
    ImageSet("bench/GPT-Image-1", "used", "openai-1", f"{BENCH}/GPT-Image-1/*"),
    ImageSet("bench/GPT-Image-1.5", "used", "openai-1.5", f"{BENCH}/GPT-Image-1.5/*"),
]
BY_NAME = {s.name: s for s in SETS}


def _files(where):
    base = ROOT if where.startswith("/") else DATA
    for path in sorted(base.glob(where.lstrip("/"))):
        if ".cache" in path.parts or not path.is_file():
            continue
        if path.suffix == ".zip":
            with zipfile.ZipFile(path) as z:
                for name in sorted(z.namelist()):
                    if Path(name).suffix.lower() in IMAGE_TYPES:
                        yield name, z.read(name)
        elif path.suffix == ".parquet":
            import pyarrow.parquet as pq

            table = pq.ParquetFile(path)
            for i, batch in enumerate(table.iter_batches(16, columns=["image"])):
                for j, row in enumerate(batch.column(0).to_pylist()):
                    yield f"{path.stem}/{i * 16 + j}", row["bytes"]
        elif path.suffix.lower() in IMAGE_TYPES:
            yield path.relative_to(base).as_posix(), path.read_bytes()


def content_key(blob):
    return hashlib.sha256(blob).hexdigest()[:16]


def pattern_sources():
    """Hashes of the pictures behind the first version's patterns; never used for testing."""
    return {content_key(b) for _, b in _files("/test_images/opennana.com/**/*")}


def images(image_set, limit=None):
    """Yield (key, name, file bytes), without duplicates and first-version sources."""
    seen = pattern_sources()
    count = 0
    for name, blob in _files(image_set.where):
        key = content_key(blob)
        if key in seen or (image_set.skip and image_set.skip in name):
            continue
        if image_set.half is not None and int(key[-1], 16) % 2 != image_set.half:
            continue
        seen.add(key)
        count += 1
        if count <= image_set.start:
            continue
        yield key, name, blob
        if limit and count - image_set.start >= limit:
            return


def open_image(blob, max_side=None):
    from PIL import Image

    im = Image.open(io.BytesIO(blob))
    if max_side and max(im.size) > max_side:
        im.draft("RGB", (max_side, max_side))
        im = im.convert("RGB")
        im.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    return im
