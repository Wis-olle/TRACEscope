"""Two-endpoint protein (cluster) bootstrap CI for PPI metrics."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import roc_auc_score, average_precision_score

METRICS = {"auroc": roc_auc_score, "auprc": average_precision_score}


def cluster_ci(
    A: np.ndarray,
    B: np.ndarray,
    y: np.ndarray,
    p: np.ndarray,
    n: int = 500,
    seed: int = 42,
) -> dict:
    """Two-endpoint protein bootstrap CI95 for AUROC and AUPRC."""
    A, B = np.asarray(A), np.asarray(B)
    pop, inv = np.unique(np.concatenate([A, B]), return_inverse=True)
    ia, ib = inv[: len(A)], inv[len(A) :]
    rng = np.random.default_rng(seed)
    vals = {"auroc": [], "auprc": []}
    for _ in range(n):
        c = rng.multinomial(len(pop), np.full(len(pop), 1.0 / len(pop))).astype(float)
        w = c[ia] * c[ib]
        m = w > 0
        if m.sum() < 2 or y[m].min() == y[m].max():
            continue
        for k, fn in METRICS.items():
            vals[k].append(fn(y[m], p[m], sample_weight=w[m]))
    out = {
        "auroc": float(roc_auc_score(y, p)),
        "auprc": float(average_precision_score(y, p)),
    }
    for k, v in vals.items():
        if v:
            out[f"{k}_lo"], out[f"{k}_hi"] = (
                float(x) for x in np.percentile(v, [2.5, 97.5])
            )
        else:
            out[f"{k}_lo"], out[f"{k}_hi"] = float("nan"), float("nan")
    out["n_boot_ok"] = len(vals["auroc"])
    return out
