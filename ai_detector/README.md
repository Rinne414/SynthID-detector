# Learned AI-image detector (generator-agnostic)

A single-image "is this AI-generated?" detector that **generalizes to generators
it was never trained on** — the thing the watermark-template detector in
[`../detect.py`](../detect.py) provably cannot do (see the root README).

## Why this exists

The watermark-template method only scores high on the exact images baked into its
templates (self-correlation); on any *new* image it returns ~0, so it cannot tell
a new AI image from a real photo. This detector takes a completely different
approach and is validated the only way that matters: **held out**.

## Method

[UniversalFakeDetect-style](https://arxiv.org/abs/2302.10174) linear probe:

1. **Features** — a frozen **CLIP ViT-L/14** (OpenAI) encoder maps each image to a
   1024-d semantic embedding. CLIP features carry generalizable "generated vs real"
   signal far better than a from-scratch CNN, which tends to memorize one
   generator's fingerprint.
2. **Probe** — L2-normalize the embedding, then a single logistic-regression layer
   (1024 weights) scores AI-probability. That's the whole model: `model.npz` holds
   the 1024 coefficients + intercept + decision threshold (~4 KB).
3. **Confound / robustness controls during training**
   - *Augmentation*: each image is fed as several views — clean, heavy-JPEG, and
     downscaled/resized (screenshot-like) — so the probe is robust to re-compression,
     resizing and screenshotting instead of keying on one compression level.
   - *Dedup*: near-duplicate originals (average-hash) are dropped, and all augmented
     views of one image share an `image_id` so they never split across train/test.
   - *Content matching*: real photos were pulled to match the AI set's content
     (portraits, food, flowers, architecture, plus casual COCO/Flickr + Unsplash),
     so the probe learns "generated", not "portrait = AI".

## Honest benchmarks

All numbers are **held-out**, not in-sample, and the held-out set *includes degraded
views* (so these are robustness-inclusive). Dataset: **205 AI images** (GPT-Image2,
Nano Banana 2 / Pro / 2 Lite) + **1,138 real** from three distinct pipelines —
COCO/Flickr (598, casual), Picsum/Unsplash (254, pro), Wikimedia (286, mixed) —
× 3 augmented views = ~4,000 feature vectors. Threshold 0.458 = joint FP/FN optimum
(max Youden's J).

**Stratified held-out set (597 views, mixed generators + all real sources + degradations):**

| Metric | Value |
|---|---|
| AUC | **0.998** |
| False-negative rate (missed AI) | **0.0%** |
| False-positive rate (real flagged AI) | **1.8%** |

**Cross-generator** — train on real + *one* generator, test on real + a
*different, unseen* generator (the metric that matters):

| Trained on | Tested on (unseen) | AUC |
|---|---|---|
| real + GPT-Image2 | Nano Banana 2 | 1.00 |
| real + GPT-Image2 | Nano Banana Pro | 0.99 |
| real + GPT-Image2 | Nano Banana 2 Lite | 0.97 |
| real + others | GPT-Image2 | 0.99 |

**Leave-one-real-source-out** — train on two real pipelines, test on a *third,
unseen* one (AUC; predicts false positives on new cameras/pipelines): COCO 0.99,
Picsum 0.99, Wikimedia 0.97. (Was specificity 0.53 with a single real source.)

**Degradation robustness** — on 5 external held-out real photos, re-compressing
(JPEG 40/25), halving resolution, and screenshotting (PNG re-encode) produce
**0 verdict flips**. The clean-only model false-flagged 1 of them under screenshot.

For comparison, the watermark-template method scored **0/33** held-out AI images.

## Known limitations

- **Low, but not zero.** Perfect FP/FN is not achievable — adversarially
  post-processed AI images and truly out-of-distribution real photos will still slip
  through. Treat `ai_probability` as a score, not a verdict.
- **Real-source robustness is strong but content-bounded.** Cross-source AUC ~0.97–0.99
  across Picsum/COCO/Wikimedia; residual soft spot is polished professional portraits.
  A very different real domain (medical, satellite, document scans) is untested.
- **AI set is Google/OpenAI-heavy.** GPT-Image2 + Nano Banana family. Generators with
  a very different architecture (Midjourney, Seedream, Flux) are not yet in training;
  cross-generator results suggest it should transfer, but that's unverified for those.

## Usage

```bash
pip install torch torchvision timm numpy Pillow   # CLIP weights auto-download (~1.7 GB) on first run
python ai_detector/detect_ml.py image1.jpg image2.png
python ai_detector/detect_ml.py --json *.jpg
```

```
image1.jpg: AI-GENERATED (p_ai=0.831, threshold=0.458)
photo.jpg:  likely real  (p_ai=0.097, threshold=0.458)
```

## Reproduce the model

Run from the repo root. Builds `_data/` (gitignored) then trains `model.npz`.

```bash
python ai_detector/data_prep/fetch_picsum.py _data/real/picsum 260   # real photos (Unsplash)
python ai_detector/data_prep/fetch_coco.py   _data/real/coco 600     # real photos (COCO/Flickr casual)
python ai_detector/data_prep/fetch_real.py   _data/real              # real photos (Wikimedia, 3rd source)
python ai_detector/data_prep/fetch_ai.py     _data/ai                # AI images (opennana, by model)
# plus drop any other AI images into _data/ai/<model>/
python ai_detector/extract_features.py    # -> _data/features.npz (CLIP features + augmentation, GPU recommended)
python ai_detector/validate.py            # prints the honest cross-generator / cross-source report
python ai_detector/train.py               # fits + saves ai_detector/model.npz
python ai_detector/robustness_check.py img1.jpg img2.jpg   # optional: verdict stability under degradation
```

## Files

- `detect_ml.py` — inference CLI (loads `model.npz` + CLIP)
- `model.npz` — trained probe (coef, intercept, threshold, backbone id)
- `extract_features.py` — CLIP feature extraction with JPEG-norm + dedup
- `validate.py` — held-out cross-generator / cross-real-source validation
- `train.py` — fit final probe, calibrate threshold, save `model.npz`
- `robustness_check.py` — verdict stability under JPEG / resize / screenshot degradation
- `data_prep/` — dataset downloaders (Picsum/Unsplash, COCO/Flickr, Wikimedia, opennana)
