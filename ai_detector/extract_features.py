"""
Extract CLIP ViT-L/14 features for every image in _data/{ai,real}/**.
Saves _data/features.npz with X, label (1=ai,0=real), group (model/source), path,
and image_id (so augmented views of one image never split across train/test).

Confound / robustness controls:
  1. Dedup by average-hash — near-duplicate ORIGINALS are dropped first.
  2. Augmentation — each kept image yields several views (clean, heavy-JPEG,
     downscale/resize) so the probe becomes robust to re-compression, resizing and
     screenshotting, and can't key on one compression level. All views share an
     image_id and are kept together when splitting.
"""

import io
from pathlib import Path

import numpy as np
import timm
import torch
from PIL import Image

DATA = Path("_data")
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
RNG = np.random.RandomState(12)  # deterministic augmentation


def ahash(im: Image.Image, n: int = 8) -> int:
    g = np.asarray(
        im.convert("L").resize((n, n), Image.Resampling.LANCZOS), dtype=np.float32
    )
    return int("".join("1" if b else "0" for b in (g > g.mean()).flatten()), 2)


def jpeg(im: Image.Image, q: int) -> Image.Image:
    buf = io.BytesIO()
    im.convert("RGB").save(buf, format="JPEG", quality=int(q))
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def downscale(im: Image.Image, factor: float) -> Image.Image:
    w, h = im.size
    return im.resize(
        (max(32, int(w * factor)), max(32, int(h * factor))), Image.Resampling.LANCZOS
    )


def views(im: Image.Image) -> list[Image.Image]:
    """Clean view (matches inference) + degraded views for robustness."""
    return [
        jpeg(im, 88),  # clean / inference-matching
        jpeg(im, RNG.randint(48, 68)),  # heavy re-compression
        jpeg(
            downscale(im, RNG.uniform(0.45, 0.7)), RNG.randint(78, 92)
        ),  # resize / screenshot-ish
    ]


def collect() -> list[tuple[Path, int, str]]:
    items = []
    for cls, label in [("ai", 1), ("real", 0)]:
        for group_dir in sorted((DATA / cls).iterdir()):
            if not group_dir.is_dir():
                continue
            for f in sorted(group_dir.rglob("*")):
                if f.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                    items.append((f, label, group_dir.name))
    return items


def main() -> None:
    model = timm.create_model(
        "vit_large_patch14_clip_224.openai", pretrained=True, num_classes=0
    )
    model.train(False)
    model.to(DEVICE)
    cfg = timm.data.resolve_data_config({}, model=model)
    transform = timm.data.create_transform(**cfg, is_training=False)

    items = collect()
    print(f"{len(items)} images found")

    seen: set[int] = set()
    feats, labels, groups, paths, ids = [], [], [], [], []
    batch, meta = [], []

    def flush():
        if not batch:
            return
        x = torch.stack(batch).to(DEVICE)
        with torch.no_grad():
            f = model(x).float().cpu().numpy()
        for i, (lab, grp, pth, iid) in enumerate(meta):
            feats.append(f[i])
            labels.append(lab)
            groups.append(grp)
            paths.append(pth)
            ids.append(iid)
        batch.clear()
        meta.clear()

    dups = bad = image_id = 0
    for f, label, group in items:
        try:
            im = Image.open(f).convert("RGB")
            h = ahash(im)
            if h in seen:
                dups += 1
                continue
            seen.add(h)
            for v in views(im):
                batch.append(transform(v))
                meta.append((label, group, str(f), image_id))
            image_id += 1
        except Exception:
            bad += 1
            continue
        if len(batch) >= 48:
            flush()
    flush()

    X = np.array(feats, dtype=np.float32)
    y = np.array(labels, dtype=np.int64)
    g = np.array(groups)
    p = np.array(paths)
    iid = np.array(ids, dtype=np.int64)
    np.savez(DATA / "features.npz", X=X, y=y, group=g, path=p, image_id=iid)
    print(
        f"saved {X.shape} features from {image_id} images | dropped {dups} dups, {bad} bad"
    )
    for grp in sorted(set(g)):
        m = g == grp
        print(
            f"  {grp:12s} label={y[m][0]}  imgs={len(set(iid[m]))}  views={int(m.sum())}"
        )


if __name__ == "__main__":
    main()
