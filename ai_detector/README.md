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
3. **Confound controls during training**
   - *JPEG normalization*: every image is re-encoded to a common JPEG quality
     before feature extraction, so the probe can't cheat on compression level.
   - *Dedup*: near-duplicate images (average-hash) are dropped so the same picture
     can't leak across train/test.
   - *Content matching*: real photos were pulled to match the AI set's content
     (portraits, food, flowers, architecture, plus general Unsplash photos), so the
     probe learns "generated", not "portrait = AI".

## Honest benchmarks

All numbers are **held-out**, not in-sample. Dataset: **205 AI** (GPT-Image2, Nano
Banana 2 / Pro / 2 Lite) + **860 real** from three distinct pipelines — COCO/Flickr
(319, casual), Picsum/Unsplash (255, pro), Wikimedia (286, mixed). Threshold 0.392
picks the joint FP/FN optimum (max Youden's J).

**Stratified held-out set (157 imgs, mixed generators + all real sources):**

| Metric | Value |
|---|---|
| AUC | **0.994** |
| False-negative rate (missed AI) | **3.4%** |
| False-positive rate (real flagged AI) | **3.1%** |

**Cross-generator** — train on real + *one* generator, test on real + a
*different, unseen* generator (the metric that matters):

| Trained on | Tested on (unseen) | AUC |
|---|---|---|
| real + GPT-Image2 | Nano Banana 2 | 0.99 |
| real + GPT-Image2 | Nano Banana Pro | 0.96 |
| real + GPT-Image2 | Nano Banana 2 Lite | 0.91 |
| real + others | GPT-Image2 | 0.98 |

**Leave-one-real-source-out** — train on two real pipelines, test specificity on a
*third, unseen* one (predicts false positives on new cameras/pipelines):

| Held-out real source | Specificity |
|---|---|
| COCO (Flickr casual) | 1.00 |
| Picsum (Unsplash) | 0.996 |
| Wikimedia (mixed) | 0.857 |

For comparison, the watermark-template method scored **0/33** held-out AI images.

## Known limitations

- **~3% each way, not zero.** Perfect FP/FN is not achievable — adversarially
  post-processed AI images and out-of-distribution real photos will still slip
  through. Treat `ai_probability` as a score, not a verdict.
- **Real-source robustness is much improved but not solved.** Adding COCO + Wikimedia
  as extra real sources raised cross-source specificity from ~0.53 (Picsum-only) to
  0.86–1.00. The residual weak spot is polished professional portraits (Wikimedia:
  0.86). **Screenshots and phone snapshots are under-represented** in training — those
  distributions may still see elevated false positives.
- **Content is a possible cue.** The AI set skews to portraits/products/editorial;
  real sources were chosen to overlap, but a very different content domain is untested.

## Usage

```bash
pip install torch torchvision timm numpy Pillow   # CLIP weights auto-download (~1.7 GB) on first run
python ai_detector/detect_ml.py image1.jpg image2.png
python ai_detector/detect_ml.py --json *.jpg
```

```
image1.jpg: AI-GENERATED (p_ai=0.831, threshold=0.392)
photo.jpg:  likely real  (p_ai=0.097, threshold=0.392)
```

## Reproduce the model

Run from the repo root. Builds `_data/` (gitignored) then trains `model.npz`.

```bash
python ai_detector/data_prep/fetch_picsum.py _data/real/picsum 260   # real photos (Unsplash)
python ai_detector/data_prep/fetch_coco.py   _data/real/coco 320     # real photos (COCO/Flickr casual)
python ai_detector/data_prep/fetch_real.py   _data/real              # real photos (Wikimedia, 3rd source)
python ai_detector/data_prep/fetch_ai.py     _data/ai                # AI images (opennana, by model)
# plus drop any other AI images into _data/ai/<model>/
python ai_detector/extract_features.py    # -> _data/features.npz (CLIP features, GPU recommended)
python ai_detector/validate.py            # prints the honest cross-generator / cross-source report
python ai_detector/train.py               # fits + saves ai_detector/model.npz
```

## Files

- `detect_ml.py` — inference CLI (loads `model.npz` + CLIP)
- `model.npz` — trained probe (coef, intercept, threshold, backbone id)
- `extract_features.py` — CLIP feature extraction with JPEG-norm + dedup
- `validate.py` — held-out cross-generator / cross-real-source validation
- `train.py` — fit final probe, calibrate threshold, save `model.npz`
- `data_prep/` — dataset downloaders (Picsum/Unsplash, COCO/Flickr, Wikimedia, opennana)
