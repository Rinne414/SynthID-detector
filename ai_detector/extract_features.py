"""
Extract CLIP ViT-L/14 features for every image in _data/{ai,real}/**.
Saves _data/features.npz with X, label (1=ai,0=real), group (model/source), path.

Two confound controls baked in:
  1. JPEG normalization — every image is re-encoded to a common JPEG quality
     before feature extraction, so the classifier can't key on compression level.
  2. Dedup by average-hash — near-duplicate images are dropped so the same picture
     can't leak across train/test splits.
"""

import io
from pathlib import Path

import numpy as np
import timm
import torch
from PIL import Image

DATA = Path("_data")
JPEG_Q = 88  # common re-encode quality applied to ALL images
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


def ahash(im: Image.Image, n: int = 8) -> int:
    g = np.asarray(
        im.convert("L").resize((n, n), Image.Resampling.LANCZOS), dtype=np.float32
    )
    bits = (g > g.mean()).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def jpeg_norm(im: Image.Image) -> Image.Image:
    buf = io.BytesIO()
    im.convert("RGB").save(buf, format="JPEG", quality=JPEG_Q)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def collect() -> list[tuple[Path, int, str]]:
    items = []
    for cls, label in [("ai", 1), ("real", 0)]:
        for group_dir in sorted((DATA / cls).iterdir()):
            if not group_dir.is_dir():
                continue
            group = group_dir.name
            for f in sorted(group_dir.rglob("*")):
                if f.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                    items.append((f, label, group))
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
    feats, labels, groups, paths = [], [], [], []
    batch, meta = [], []

    def flush():
        if not batch:
            return
        x = torch.stack(batch).to(DEVICE)
        with torch.no_grad():
            f = model(x).float().cpu().numpy()
        for i, (lab, grp, pth) in enumerate(meta):
            feats.append(f[i])
            labels.append(lab)
            groups.append(grp)
            paths.append(pth)
        batch.clear()
        meta.clear()

    dups = bad = 0
    for f, label, group in items:
        try:
            im = Image.open(f).convert("RGB")
            h = ahash(im)
            if h in seen:
                dups += 1
                continue
            seen.add(h)
            batch.append(transform(jpeg_norm(im)))
            meta.append((label, group, str(f)))
        except Exception:
            bad += 1
            continue
        if len(batch) >= 32:
            flush()
    flush()

    X = np.array(feats, dtype=np.float32)
    y = np.array(labels, dtype=np.int64)
    g = np.array(groups)
    p = np.array(paths)
    np.savez(DATA / "features.npz", X=X, y=y, group=g, path=p)
    print(f"saved {X.shape} features | dropped {dups} dups, {bad} bad")
    for grp in sorted(set(g)):
        m = g == grp
        print(f"  {grp:12s} label={y[m][0]}  n={m.sum()}")


if __name__ == "__main__":
    main()
