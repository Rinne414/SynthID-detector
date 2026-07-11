"""
Train a logistic-regression probe on CLIP features and validate HONESTLY.

Reports three things, because in-distribution accuracy is the number that lies:
  A. Random stratified split — in-distribution ceiling.
  B. Cross-GENERATOR held-out — train on real + one AI model, test on real + a
     DIFFERENT AI model the classifier never saw. This is the real metric: does it
     detect a generator it wasn't trained on?
  C. Leave-one-REAL-SOURCE-out — train on all-but-one real pipeline (Picsum /
     Wikimedia / COCO), test specificity on the unseen one. Predicts false
     positives on real photos from pipelines the model never saw.

AI recall and real specificity are reported separately (accuracy alone hides which
side fails).
"""

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score

D = np.load("_data/features.npz")
X, y, group = D["X"], D["y"], D["group"].astype(str)
Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-8)

AI_GROUPS = sorted(set(group[y == 1]))
print(
    f"features {X.shape} | AI groups {AI_GROUPS} | real groups {sorted(set(group[y == 0]))}\n"
)


def run_split(tr_mask, te_mask, label):
    clf = LogisticRegression(max_iter=2000, C=1.0, class_weight="balanced")
    clf.fit(Xn[tr_mask], y[tr_mask])
    prob = clf.predict_proba(Xn[te_mask])[:, 1]
    yt = y[te_mask]
    auc = roc_auc_score(yt, prob) if len(set(yt)) > 1 else float("nan")
    pred = (prob >= 0.5).astype(int)
    ai_recall = (pred[yt == 1] == 1).mean() if (yt == 1).any() else float("nan")
    real_spec = (pred[yt == 0] == 0).mean() if (yt == 0).any() else float("nan")
    print(
        f"{label:42s} AUC={auc:.3f}  AI_recall={ai_recall:.3f}  real_spec={real_spec:.3f}  "
        f"(train n={int(tr_mask.sum())}, test n={int(te_mask.sum())})"
    )
    return auc


# --- A. Random stratified split (in-distribution ceiling) ---
print("=== A. Random split (in-distribution — the optimistic number) ===")
rng = np.random.RandomState(0)
idx = rng.permutation(len(y))
cut = int(0.7 * len(y))
tr = np.zeros(len(y), bool)
tr[idx[:cut]] = True
run_split(tr, ~tr, "random 70/30")

# --- B. Cross-generator: train on real+GPT, test on real+each unseen generator ---
print("\n=== B. Cross-generator held-out (THE honest metric) ===")
real = y == 0
gpt = group == "gpt"
ridx = np.where(real)[0]
te_real = np.zeros(len(y), bool)
te_real[ridx[len(ridx) // 2 :]] = True  # disjoint real half for testing
for held in [g for g in AI_GROUPS if g != "gpt"]:
    tr = (real & ~te_real) | gpt
    te = (group == held) | te_real
    run_split(tr, te, f"train real+gpt -> test {held}")
# reverse: train on real + all non-GPT AI, test on GPT
non_gpt_ai = (y == 1) & (group != "gpt")
run_split(
    (real & ~te_real) | non_gpt_ai, gpt | te_real, "train real+others -> test gpt"
)

# --- C. Leave-one-real-source-out (the FP-robustness confound check) ---
# Real photos come from distinct pipelines; group the Wikimedia content folders
# into one source. Train on all-but-one source, test specificity on the held-out
# source the classifier never saw — this is what predicts false positives on new
# real-photo pipelines (phones, screenshots, other cameras).
print("\n=== C. Leave-one-real-source-out (FP robustness on unseen real pipelines) ===")
WIKI = {"portrait", "food", "flowers", "landscape", "architecture"}
source = np.where(
    group == "picsum",
    "picsum",
    np.where(
        group == "coco", "coco", np.where(np.isin(group, list(WIKI)), "wikimedia", "")
    ),
)
sources = [s for s in ["picsum", "coco", "wikimedia"] if (source == s).sum() > 5]
ai = y == 1
aidx = np.where(ai)[0]
te_ai = np.zeros(len(y), bool)
te_ai[aidx[len(aidx) // 2 :]] = True  # disjoint AI half for testing
for held in sources:
    held_real = source == held
    train_real = real & ~held_real
    run_split(
        train_real | (ai & ~te_ai),
        held_real | te_ai,
        f"train real=others -> test real={held}",
    )
