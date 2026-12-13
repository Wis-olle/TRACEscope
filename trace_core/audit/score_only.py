"""F2: Score-only audit — assess model bias from prediction scores alone.

Fits additive model s_AB ~ mu + alpha_A + alpha_B via ridge cross-fitting.
"""
from __future__ import annotations

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import roc_auc_score


def _build_indicator_matrix(proteins_a, proteins_b, protein_list):
    """Build sparse-like indicator matrix for additive model."""
    idx = {p: i for i, p in enumerate(protein_list)}
    n = len(proteins_a)
    k = len(protein_list)
    # X: n x k, where X[i, idx[a]] += 1 and X[i, idx[b]] += 1
    X = np.zeros((n, k), dtype=np.float32)
    for i in range(n):
        X[i, idx[proteins_a[i]]] += 1
        X[i, idx[proteins_b[i]]] += 1
    return X


def score_only_audit(
    proteins_a: list[str],
    proteins_b: list[str],
    scores: list[float],
    labels: list[int],
    alpha: float = 1.0,
    n_folds: int = 2,
    seed: int = 42,
    progress_cb=None,
) -> dict:
    """Score-only audit via ridge cross-fitting.

    Fits s_AB ~ mu + alpha_A + alpha_B on half the data, predicts the other half.
    Returns A_add (AUROC of additive component) and estimated additive fraction.
    """
    proteins_a = list(proteins_a)
    proteins_b = list(proteins_b)
    scores = np.asarray(scores, dtype=np.float64)
    labels = np.asarray(labels, dtype=int)
    n = len(scores)

    all_proteins = sorted(set(proteins_a + proteins_b))
    X = _build_indicator_matrix(proteins_a, proteins_b, all_proteins)

    if progress_cb:
        progress_cb(0.1, "Cross-fitting additive model...")

    rng = np.random.default_rng(seed)
    idx = np.arange(n)
    rng.shuffle(idx)
    fold_size = n // n_folds

    additive_pred = np.zeros(n)
    for fold in range(n_folds):
        start = fold * fold_size
        end = start + fold_size if fold < n_folds - 1 else n
        test_mask = np.zeros(n, dtype=bool)
        test_mask[idx[start:end]] = True
        train_mask = ~test_mask

        ridge = Ridge(alpha=alpha, fit_intercept=True)
        ridge.fit(X[train_mask], scores[train_mask])
        additive_pred[test_mask] = ridge.predict(X[test_mask])

        if progress_cb:
            progress_cb(0.1 + 0.5 * (fold + 1) / n_folds, f"Fold {fold+1}/{n_folds} done.")

    # Decomposition
    mu = np.mean(scores)
    residual = scores - additive_pred

    # Metrics
    var_total = np.var(scores - mu)
    var_add = np.var(additive_pred - mu)
    var_resid = np.var(residual)
    additive_fraction = var_add / var_total if var_total > 0 else 0

    if progress_cb:
        progress_cb(0.7, "Computing AUROCs...")

    result = {
        "mu": float(mu),
        "var_total": float(var_total),
        "var_additive": float(var_add),
        "var_residual": float(var_resid),
        "additive_fraction": float(additive_fraction),
    }

    if labels.min() != labels.max():
        auroc_model = float(roc_auc_score(labels, scores))
        auroc_add = float(roc_auc_score(labels, additive_pred))
        auroc_resid = float(roc_auc_score(labels, residual))
        result.update({
            "auroc_model": auroc_model,
            "auroc_additive": auroc_add,
            "auroc_residual": auroc_resid,
        })

    if progress_cb:
        progress_cb(0.8, "Running canary check...")

    canary = _canary_check(proteins_a, proteins_b, scores, labels, alpha, seed)
    result["canary"] = canary

    if progress_cb:
        progress_cb(1.0, "Score-only audit complete.")

    return result


def _canary_check(
    proteins_a: list[str],
    proteins_b: list[str],
    scores: list[float],
    labels: list[int],
    alpha: float = 1.0,
    seed: int = 42,
) -> dict:
    """Canary: inject a known degree-based shortcut, verify pipeline detects it."""
    scores = np.asarray(scores, dtype=np.float64).copy()
    labels = np.asarray(labels, dtype=int)

    # Count protein frequency as a proxy for degree
    from collections import Counter
    deg = Counter(proteins_a) + Counter(proteins_b)

    # Inject shortcut: add degree_a + degree_b to positive scores
    canary_scores = scores.copy()
    for i in range(len(scores)):
        da = deg.get(proteins_a[i], 0)
        db = deg.get(proteins_b[i], 0)
        canary_scores[i] += (da + db) * 0.1 * labels[i]

    all_proteins = sorted(set(list(proteins_a) + list(proteins_b)))
    X = _build_indicator_matrix(proteins_a, proteins_b, all_proteins)

    ridge = Ridge(alpha=alpha, fit_intercept=True)
    ridge.fit(X, canary_scores)
    canary_add = ridge.predict(X)

    if labels.min() != labels.max():
        canary_auroc_add = float(roc_auc_score(labels, canary_add))
        orig_ridge = Ridge(alpha=alpha, fit_intercept=True)
        orig_ridge.fit(X, scores)
        orig_add = orig_ridge.predict(X)
        orig_auroc_add = float(roc_auc_score(labels, orig_add))

        detected = canary_auroc_add > orig_auroc_add + 0.02
        return {
            "canary_auroc_add": canary_auroc_add,
            "original_auroc_add": orig_auroc_add,
            "delta": canary_auroc_add - orig_auroc_add,
            "detected": detected,
            "note": "Canary shortcut detected." if detected else "Canary NOT detected — pipeline may have low sensitivity.",
        }

    return {"note": "Cannot run canary: single class in labels."}
