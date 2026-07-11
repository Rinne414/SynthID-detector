"""
Train a logistic-regression probe on CLIP features and validate HONESTLY.

Reports three things, because in-distribution accuracy is the number that lies:
  A. Random split — in-distribution ceiling.
  B. Cross-GENERATOR held-out — train on real + one AI model, test on real + a
     DIFFERENT AI model the classifier never saw. Does it detect a generator it
     wasn't trained on?
  C. Leave-one-REAL-SOURCE-out — train on all-but-one real pipeline (Picsum /
     Wikimedia / COCO), test specificity on the unseen one. Predicts false
     positives on real photos from pipelines the model never saw.

All splits are grouped by image_id so augmented views of one image never leak
across train/test. AI recall and real specificity are reported separately.
"""

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

D = np.load("_data/features.npz")
X, y, group, image_id = D["X"], D["y"], D["group"].astype(str), D["image_id"]
Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-8)

AI_GROUPS = sorted(set(group[y == 1]))
print(
    f"features {X.shape} | {len(set(image_id))} images | AI {AI_GROUPS} | real {sorted(set(group[y == 0]))}\n"
)


def pick_ids(mask, frac, seed):
    """Boolean row-mask selecting `frac` of the unique image_ids present in `mask`."""
    ids = np.unique(image_id[mask])
    rng = np.random.RandomState(seed)
    rng.shuffle(ids)
    chosen = set(ids[: int(frac * len(ids))].tolist())
    return mask & np.isin(image_id, list(chosen))


def run_split(tr, te, label):
    clf = LogisticRegression(max_iter=2000, C=1.0, class_weight="balanced")
    clf.fit(Xn[tr], y[tr])
    prob = clf.predict_proba(Xn[te])[:, 1]
    yt = y[te]
    auc = roc_auc_score(yt, prob) if len(set(yt)) > 1 else float("nan")
    pred = (prob >= 0.5).astype(int)
    rec = (pred[yt == 1] == 1).mean() if (yt == 1).any() else float("nan")
    spec = (pred[yt == 0] == 0).mean() if (yt == 0).any() else float("nan")
    print(
        f"{label:42s} AUC={auc:.3f}  AI_recall={rec:.3f}  real_spec={spec:.3f}  "
        f"(train {int(tr.sum())}, test {int(te.sum())})"
    )


# --- A. Random split by image_id ---
print("=== A. Random split (in-distribution — the optimistic number) ===")
tr = pick_ids(np.ones(len(y), bool), 0.7, 0)
run_split(tr, ~tr, "random 70/30")

# --- B. Cross-generator (train real+GPT, test real+unseen generator) ---
print("\n=== B. Cross-generator held-out (THE honest metric) ===")
real = y == 0
gpt = group == "gpt"
te_real = pick_ids(real, 0.5, 1)  # disjoint real half for testing, by image_id
tr_real = real & ~te_real
for held in [g for g in AI_GROUPS if g != "gpt"]:
    run_split(
        tr_real | gpt, (group == held) | te_real, f"train real+gpt -> test {held}"
    )
non_gpt_ai = (y == 1) & (group != "gpt")
run_split(tr_real | non_gpt_ai, gpt | te_real, "train real+others -> test gpt")

# --- C. Leave-one-real-source-out ---
print("\n=== C. Leave-one-real-source-out (FP robustness on unseen real pipelines) ===")
WIKI = {"portrait", "food", "flowers", "landscape", "architecture"}
source = np.where(
    group == "picsum",
    "picsum",
    np.where(
        group == "coco", "coco", np.where(np.isin(group, list(WIKI)), "wikimedia", "")
    ),
)
ai = y == 1
te_ai = pick_ids(ai, 0.5, 2)
tr_ai = ai & ~te_ai
for held in [s for s in ["picsum", "coco", "wikimedia"] if (source == s).sum() > 5]:
    held_real = source == held
    run_split(
        (real & ~held_real) | tr_ai,
        held_real | te_ai,
        f"train real=others -> test real={held}",
    )
