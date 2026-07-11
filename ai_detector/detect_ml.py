"""
AI-image detector (learned, single-image, generator-agnostic).

Unlike the watermark-template detector in ../detect.py, this does NOT look for a
per-model watermark. It scores one image on its own using CLIP ViT-L/14 features
+ a logistic-regression probe trained on AI-vs-real photos. It generalizes to
generators it was never trained on (validated leave-one-generator-out).

Model lives in model.npz (coef/intercept/threshold — plain arrays). Requires:
torch, timm, numpy, Pillow.

Usage:
    python ai_detector/detect_ml.py image1.jpg image2.png
    python ai_detector/detect_ml.py --json *.jpg
"""

import argparse
import io
from pathlib import Path

import numpy as np
import timm
import torch
from PIL import Image

MODEL_PATH = Path(__file__).parent / "model.npz"


def load_model():
    d = np.load(MODEL_PATH)
    return {
        "coef": d["coef"].astype(np.float32),
        "intercept": float(d["intercept"]),
        "threshold": float(d["threshold"]),
        "jpeg_q": int(d["jpeg_q"]),
        "backbone": str(d["backbone"]),
    }


def build_backbone(name: str):
    model = timm.create_model(name, pretrained=True, num_classes=0)
    model.train(False)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)
    cfg = timm.data.resolve_data_config({}, model=model)
    transform = timm.data.create_transform(**cfg, is_training=False)
    return model, transform, device


def jpeg_norm(im: Image.Image, quality: int) -> Image.Image:
    buf = io.BytesIO()
    im.convert("RGB").save(buf, format="JPEG", quality=quality)
    buf.seek(0)
    return Image.open(buf).convert("RGB")


def score_images(paths, model, transform, device, mdl) -> dict:
    results = {}
    tensors, valid = [], []
    for p in paths:
        try:
            im = Image.open(p).convert("RGB")
            tensors.append(transform(jpeg_norm(im, mdl["jpeg_q"])))
            valid.append(p)
        except Exception as e:
            results[str(p)] = {"error": f"{type(e).__name__}: {e}"}
    if not tensors:
        return results
    with torch.no_grad():
        feats = model(torch.stack(tensors).to(device)).float().cpu().numpy()
    feats /= np.linalg.norm(feats, axis=1, keepdims=True) + 1e-8
    logits = feats @ mdl["coef"] + mdl["intercept"]
    probs = 1.0 / (1.0 + np.exp(-logits))
    for p, prob in zip(valid, probs):
        results[str(p)] = {
            "ai_probability": float(prob),
            "is_ai": bool(prob >= mdl["threshold"]),
        }
    return results


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Detect AI-generated images (learned, generator-agnostic)"
    )
    ap.add_argument("images", nargs="+")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    mdl = load_model()
    model, transform, device = build_backbone(mdl["backbone"])
    results = score_images(args.images, model, transform, device, mdl)

    if args.json:
        import json

        print(json.dumps(results, indent=2))
        return

    for path, r in results.items():
        if "error" in r:
            print(f"{path}: ERROR {r['error']}")
        else:
            verdict = "AI-GENERATED" if r["is_ai"] else "likely real"
            print(
                f"{path}: {verdict} (p_ai={r['ai_probability']:.3f}, threshold={mdl['threshold']:.3f})"
            )


if __name__ == "__main__":
    main()
