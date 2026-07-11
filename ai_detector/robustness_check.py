"""Measure detector stability under re-compression / resize / screenshot-style
degradation. Runs the CURRENT ai_detector/model.npz on clean vs degraded versions
of the given images and reports how the AI-probability moves. Real images should
stay below threshold under all degradations (no new false positives)."""

import io
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, "ai_detector")
import detect_ml as dm  # noqa: E402


def jpeg(im, q):
    b = io.BytesIO()
    im.convert("RGB").save(b, format="JPEG", quality=q)
    b.seek(0)
    return Image.open(b).convert("RGB")


def resize_rt(im, f):
    w, h = im.size
    return im.resize((int(w * f), int(h * f)), Image.Resampling.LANCZOS)


def png_shot(im, f):
    b = io.BytesIO()
    resize_rt(im, f).save(b, format="PNG")
    b.seek(0)
    return Image.open(b).convert("RGB")


DEGRADATIONS = {
    "clean": lambda im: im,
    "jpeg40": lambda im: jpeg(im, 40),
    "jpeg25": lambda im: jpeg(im, 25),
    "resize0.5": lambda im: jpeg(resize_rt(im, 0.5), 85),
    "screenshot": lambda im: png_shot(im, 0.6),
}


def main():
    paths = sys.argv[1:]
    mdl = dm.load_model()
    model, transform, device = dm.build_backbone(mdl["backbone"])
    thr = mdl["threshold"]
    print(f"threshold={thr:.3f}  (columns = AI-probability under each degradation)")
    print("image                         " + "".join(f"{k:>11s}" for k in DEGRADATIONS))
    flips = {k: 0 for k in DEGRADATIONS}
    for p in paths:
        try:
            im = Image.open(p).convert("RGB")
        except Exception:
            continue
        row, base = [], None
        for k, fn in DEGRADATIONS.items():
            b = io.BytesIO()
            fn(im).save(b, format="PNG")
            b.seek(0)
            r = dm.score_images([b], model, transform, device, mdl)
            prob = next(iter(r.values()))["ai_probability"]
            if k == "clean":
                base = prob >= thr
            elif (prob >= thr) != base:
                flips[k] += 1
            row.append(prob)
        print(f"{Path(p).name[:28]:28s} " + "".join(f"{v:>11.3f}" for v in row))
    print("\nverdict flips vs clean (out of {} imgs):".format(len(paths)))
    for k in DEGRADATIONS:
        if k != "clean":
            print(f"  {k:12s} {flips[k]}")


if __name__ == "__main__":
    main()
