"""F6: Dark Proteome Workbench — screening for understudied proteins.

Prior-shift calibration, enrichment computation, budget-based screening.
"""
from __future__ import annotations

import numpy as np
from sklearn.metrics import roc_auc_score


def prior_shift_calibrate(
    probs: np.ndarray,
    train_prevalence: float,
    deploy_prevalence: float,
) -> np.ndarray:
    """Apply prior-shift correction to calibrated probabilities.

    p' = (p * r) / (p * r + (1 - p))
    where r = odds_deploy / odds_train
    """
    probs = np.clip(np.asarray(probs, dtype=np.float64), 1e-8, 1 - 1e-8)
    odds_train = train_prevalence / (1 - train_prevalence)
    odds_deploy = deploy_prevalence / (1 - deploy_prevalence)
    r = odds_deploy / odds_train
    return (probs * r) / (probs * r + (1 - probs))


def enrichment_analysis(
    scores: np.ndarray,
    labels: np.ndarray,
    quantiles: list[float] = None,
) -> list[dict]:
    """Compute precision and enrichment at various quantiles of the ranking."""
    if quantiles is None:
        quantiles = [0.001, 0.005, 0.01, 0.05, 0.1, 0.25, 0.5, 1.0]

    scores = np.asarray(scores)
    labels = np.asarray(labels)
    order = np.argsort(-scores)
    prevalence = float(labels.mean())

    results = []
    for q in quantiles:
        k = max(1, int(round(q * len(labels))))
        top_labels = labels[order[:k]]
        prec = float(top_labels.mean())
        enrich = prec / prevalence if prevalence > 0 else 0
        results.append({
            "quantile": q,
            "k": k,
            "precision": prec,
            "n_positive": int(top_labels.sum()),
            "enrichment": enrich,
        })

    return results


def budget_screen(
    bait_proteins: list[str],
    candidate_scores: dict[tuple[str, str], float],
    budget_n: int,
    deploy_prevalence: float = 0.01,
    train_prevalence: float = 0.5,
    progress_cb=None,
) -> dict:
    """Screen candidates for a set of bait proteins within a budget.

    candidate_scores: dict mapping (proteinA, proteinB) -> raw_score
    Returns ranked list of top-N candidates with calibrated probabilities.
    """
    if progress_cb:
        progress_cb(0.1, "Filtering candidates by bait...")

    bait_set = set(bait_proteins)
    relevant = {}
    for (a, b), score in candidate_scores.items():
        if a in bait_set or b in bait_set:
            relevant[(a, b)] = score

    if not relevant:
        return {
            "candidates": [],
            "n_screened": 0,
            "note": "No candidates found for the given bait proteins.",
        }

    if progress_cb:
        progress_cb(0.3, "Calibrating scores...")

    pairs = list(relevant.keys())
    raw_scores = np.array([relevant[p] for p in pairs])

    # Apply prior-shift calibration
    # Convert raw scores to pseudo-probabilities via sigmoid if needed
    if raw_scores.max() > 1 or raw_scores.min() < 0:
        probs = 1 / (1 + np.exp(-raw_scores))
    else:
        probs = raw_scores

    calibrated = prior_shift_calibrate(probs, train_prevalence, deploy_prevalence)

    if progress_cb:
        progress_cb(0.6, "Ranking candidates...")

    order = np.argsort(-calibrated)
    top_n = min(budget_n, len(order))

    candidates = []
    for i in range(top_n):
        idx = order[i]
        a, b = pairs[idx]
        partner = b if a in bait_set else a
        bait = a if a in bait_set else b
        candidates.append({
            "rank": i + 1,
            "bait": bait,
            "partner": partner,
            "raw_score": float(raw_scores[idx]),
            "calibrated_prob": float(calibrated[idx]),
        })

    expected_positives = float(calibrated[order[:top_n]].sum())

    if progress_cb:
        progress_cb(1.0, "Screening complete.")

    return {
        "candidates": candidates,
        "n_screened": len(relevant),
        "n_selected": top_n,
        "expected_positives": expected_positives,
        "deploy_prevalence": deploy_prevalence,
        "disclaimer": (
            "AUROC ~0.64; these scores enrich candidates several-fold "
            "but are not evidence of interaction."
        ),
    }
