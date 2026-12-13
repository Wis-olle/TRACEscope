"""F5: Explanation Trust Labels.

Ghost SHAP, ROAR, seed stability, claim tier badges.
"""
from __future__ import annotations

from typing import Optional

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler


def ghost_shap_analysis(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_test: np.ndarray,
    y_test: np.ndarray,
    feature_names: Optional[list[str]] = None,
    n_background: int = 100,
    n_explain: int = 500,
    seed: int = 42,
    progress_cb=None,
) -> dict:
    """Compare real model SHAP with permuted-label (ghost) model SHAP.

    Returns per-feature: real |SHAP|, ghost |SHAP|, and ratio.
    """
    rng = np.random.default_rng(seed)
    n_features = X_train.shape[1]
    if feature_names is None:
        feature_names = [f"f{i}" for i in range(n_features)]

    sc = StandardScaler().fit(X_train)
    Xtr = sc.transform(X_train).astype(np.float32)
    Xte = sc.transform(X_test).astype(np.float32)

    if progress_cb:
        progress_cb(0.1, "Training real model...")

    clf_real = HistGradientBoostingClassifier(
        max_iter=400, learning_rate=0.1, early_stopping=False, random_state=seed
    )
    clf_real.fit(Xtr, y_train)

    if progress_cb:
        progress_cb(0.3, "Training ghost (permuted-label) model...")

    y_perm = rng.permutation(y_train)
    clf_ghost = HistGradientBoostingClassifier(
        max_iter=400, learning_rate=0.1, early_stopping=False, random_state=seed
    )
    clf_ghost.fit(Xtr, y_perm)

    if progress_cb:
        progress_cb(0.5, "Computing SHAP values...")

    try:
        import shap
        bg = Xtr[rng.choice(len(Xtr), min(n_background, len(Xtr)), replace=False)]
        sub = rng.choice(len(Xte), min(n_explain, len(Xte)), replace=False)
        Xs = Xte[sub]

        exp_real = shap.TreeExplainer(clf_real, data=bg, feature_perturbation="interventional")
        sv_real = np.asarray(exp_real.shap_values(Xs, check_additivity=False))
        if sv_real.ndim == 3:
            sv_real = sv_real[:, :, -1]
        real_importance = np.abs(sv_real).mean(0)

        if progress_cb:
            progress_cb(0.7, "Computing ghost SHAP...")

        exp_ghost = shap.TreeExplainer(clf_ghost, data=bg, feature_perturbation="interventional")
        sv_ghost = np.asarray(exp_ghost.shap_values(Xs, check_additivity=False))
        if sv_ghost.ndim == 3:
            sv_ghost = sv_ghost[:, :, -1]
        ghost_importance = np.abs(sv_ghost).mean(0)

    except ImportError:
        # Fallback: use feature_importances_ from HistGB
        real_importance = clf_real.feature_importances_
        ghost_importance = clf_ghost.feature_importances_

    if progress_cb:
        progress_cb(0.9, "Building results...")

    features = []
    for i in range(n_features):
        ratio = (real_importance[i] / ghost_importance[i]) if ghost_importance[i] > 1e-10 else float("inf")
        features.append({
            "name": feature_names[i],
            "real_shap": float(real_importance[i]),
            "ghost_shap": float(ghost_importance[i]),
            "ratio": float(ratio),
        })

    features.sort(key=lambda x: x["real_shap"], reverse=True)

    auroc_real = float(roc_auc_score(y_test, clf_real.predict_proba(Xte)[:, 1]))
    auroc_ghost = float(roc_auc_score(y_test, clf_ghost.predict_proba(Xte)[:, 1]))

    if progress_cb:
        progress_cb(1.0, "Ghost SHAP analysis complete.")

    return {
        "auroc_real": auroc_real,
        "auroc_ghost": auroc_ghost,
        "features": features[:50],
        "n_features_total": n_features,
    }


def seed_stability(
    X_train: np.ndarray,
    y_train: np.ndarray,
    X_test: np.ndarray,
    seeds: list[int] = None,
    n_background: int = 100,
    n_explain: int = 500,
    top_k: int = 20,
    progress_cb=None,
) -> dict:
    """Measure SHAP ranking stability across seeds.

    Returns overlap of top-k features across seed pairs.
    """
    if seeds is None:
        seeds = [42, 43, 44]

    sc = StandardScaler().fit(X_train)
    Xtr = sc.transform(X_train).astype(np.float32)
    Xte = sc.transform(X_test).astype(np.float32)
    rankings = {}

    for i, seed in enumerate(seeds):
        if progress_cb:
            progress_cb(i / len(seeds), f"Seed {seed}...")

        rng = np.random.default_rng(seed)
        clf = HistGradientBoostingClassifier(
            max_iter=400, learning_rate=0.1, early_stopping=False, random_state=seed
        )
        clf.fit(Xtr, y_train)

        try:
            import shap
            bg = Xtr[rng.choice(len(Xtr), min(n_background, len(Xtr)), replace=False)]
            sub = rng.choice(len(Xte), min(n_explain, len(Xte)), replace=False)
            exp = shap.TreeExplainer(clf, data=bg, feature_perturbation="interventional")
            sv = np.asarray(exp.shap_values(Xte[sub], check_additivity=False))
            if sv.ndim == 3:
                sv = sv[:, :, -1]
            importance = np.abs(sv).mean(0)
        except ImportError:
            importance = clf.feature_importances_

        rankings[seed] = np.argsort(-importance)[:top_k]

    pairs = []
    seed_list = list(rankings.keys())
    for i in range(len(seed_list)):
        for j in range(i + 1, len(seed_list)):
            s1, s2 = seed_list[i], seed_list[j]
            overlap = len(set(rankings[s1]) & set(rankings[s2]))
            pairs.append({
                "seed_a": s1,
                "seed_b": s2,
                f"top_{top_k}_overlap": overlap,
                f"top_{top_k}_jaccard": overlap / (2 * top_k - overlap) if (2 * top_k - overlap) > 0 else 0,
            })

    if progress_cb:
        progress_cb(1.0, "Seed stability analysis complete.")

    return {"top_k": top_k, "seeds": seed_list, "pairwise": pairs}


def claim_tier(
    has_validation: bool = False,
    has_experimental: bool = False,
    c_category: Optional[str] = None,
) -> dict:
    """Assign claim tier badge per Table 13 item 12 of TRACE-PPI v4.

    - computational_event: a score or feature value (no validation)
    - hypothesis: validated computationally but not experimentally
    - validated: experimentally confirmed
    """
    if has_experimental:
        tier = "validated"
        badge = "VALIDATED"
        color = "green"
    elif has_validation:
        tier = "hypothesis"
        badge = "HYPOTHESIS"
        color = "blue"
    else:
        tier = "computational_event"
        badge = "COMPUTATIONAL"
        color = "gray"

    warning = None
    if c_category == "C3" and tier != "validated":
        warning = (
            "This pair belongs to C3 (neither protein seen in training). "
            "Explanations from training-label-dependent sources should be treated with extra caution."
        )

    return {"tier": tier, "badge": badge, "color": color, "warning": warning}
