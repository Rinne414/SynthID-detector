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
IMAGE_TYPES = {".png", ".jpg", ".jpeg", ".webp"}


@dataclass(frozen=True)
class ImageSet:
    name: str
    split: str  # "design", "test" or "seen"
    truth: str  # "google", "google-2024", "openai" or "none"
    where: str  # folder/glob below DATA (or ROOT when it starts with "/"), .zip or .parquet
    half: int | None = None  # keep only one half, chosen by content hash
    skip: str = ""  # leave out names containing this
    max_side: int | None = None  # reduce larger pictures first, as sharing sites do
    start: int = 0  # leave out this many pictures at the beginning


def _bench(folder, truth):
    return ImageSet(f"bench/{folder}", "test", truth, f"qwen-bench/images/{folder}/*")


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
    _bench("gpt-image-2", "openai"),
    ImageSet("own-gpt", "test", "openai", "/_data/ai/gpt/*"),
    _bench("FLUX.2-pro", "none"),
    _bench("FLUX.2_max", "none"),
    _bench("Seedream-4.5", "none"),
    _bench("Seedream-5.0", "none"),
    _bench("HunyuanImage-3.0", "none"),
    _bench("GLM-Image", "none"),
    _bench("kling_v2_1", "none"),
    _bench("Qwen-Image-2.0-pro", "none"),
    _bench("GPT-Image-1", "none"),
    _bench("GPT-Image-1.5", "none"),
    ImageSet("midjourney-b", "test", "none", "mj-saq1b/*"),
    ImageSet("div2k", "test", "none", "div2k/*.zip"),
    ImageSet("own-real", "test", "none", "/_data/real/**/*"),
    ImageSet("web-pages-b", "test", "none", "webshots/**/*.parquet", half=1),
    # the only public pictures of Nano Banana 3, so they could not be kept for the test
    ImageSet("viralio-nb3", "seen", "google", "viralio-nb3/*"),
    # in the first test; its result led to a change, so new pictures took their place
    ImageSet("kaupane", "seen", "google", "kaupane/**/*.parquet"),
    ImageSet("saunak", "seen", "google", "saunak/*.zip"),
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
