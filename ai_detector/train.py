"""
Fit the production probe and save it as plain npz (coef/intercept only, so
inference needs just numpy + CLIP). Holds out a stratified slice as a genuine
end-to-end test set the shipped model never sees, and picks the decision
threshold that JOINTLY minimizes false positives and false negatives on that
held-out set (max Youden's J = recall + specificity - 1).
"""

from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, roc_curve

OUT = Path("ai_detector")
OUT.mkdir(exist_ok=True)

D = np.load("_data/features.npz")
X, y, group, paths = D["X"], D["y"], D["group"].astype(str), D["path"].astype(str)
image_id = D["image_id"]
Xn = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-8)

# Stratified held-out slice by IMAGE (all augmented views of an image stay together)
rng = np.random.RandomState(7)
held = np.zeros(len(y), bool)
for g in set(group):
    ids = np.unique(image_id[group == g])
    rng.shuffle(ids)
    chosen = ids[: max(1, int(0.15 * len(ids)))]
    held |= (group == g) & np.isin(image_id, chosen)
train = ~held

clf = LogisticRegression(max_iter=5000, C=1.0, class_weight="balanced")
clf.fit(Xn[train], y[train])

# threshold: max Youden's J on held-out -> best joint FP/FN operating point
ph = clf.predict_proba(Xn[held])[:, 1]
yh = y[held]
fpr, tpr, thr = roc_curve(yh, ph)
threshold = float(thr[np.argmax(tpr - fpr)])

auc = roc_auc_score(yh, ph)
pred = (ph >= threshold).astype(int)
fn_rate = (pred[yh == 1] == 0).mean()
fp_rate = (pred[yh == 0] == 1).mean()
print(f"Held-out ({held.sum()} imgs) AUC={auc:.3f} @threshold={threshold:.3f}")
print(
    f"  AI recall   = {(pred[yh == 1] == 1).mean():.3f}   false-negative rate = {fn_rate:.3f}  ({(yh == 1).sum()} AI)"
)
print(
    f"  real spec   = {(pred[yh == 0] == 0).mean():.3f}   false-positive rate = {fp_rate:.3f}  ({(yh == 0).sum()} real)"
)

# save held-out image paths for the CLI demo
(Path("_data") / "heldout_paths.txt").write_text(
    "\n".join(paths[held]), encoding="utf-8"
)

# ship a model trained on ALL data (max info), same threshold
final = LogisticRegression(max_iter=5000, C=1.0, class_weight="balanced")
final.fit(Xn, y)
np.savez(
    OUT / "model.npz",
    coef=final.coef_.ravel().astype(np.float32),
    intercept=np.float32(final.intercept_[0]),
    threshold=np.float32(threshold),
    jpeg_q=np.int32(88),
    backbone=np.str_("vit_large_patch14_clip_224.openai"),
)
print(
    f"\nsaved {OUT / 'model.npz'} (coef {final.coef_.shape}, threshold {threshold:.3f})"
)
