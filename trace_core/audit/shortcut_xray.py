"""F1: Shortcut X-ray for benchmarks.

Upload benchmark file -> C1/C2/C3, R_degree, baseline ladder, traffic light.
"""
from __future__ import annotations

from collections import Counter
from typing import Optional

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

from .cluster_bootstrap import cluster_ci


def parse_benchmark(
    text: str,
    protein_a_col: int = 0,
    protein_b_col: int = 1,
    label_col: int = 2,
    split_col: Optional[int] = None,
    delimiter: str = "\t",
    has_header: bool = True,
) -> dict:
    """Parse a benchmark file into structured data.

    Returns dict with keys: pairs (list of (a,b,label,split)).
    """
    lines = text.strip().split("\n")
    if has_header:
        header = lines[0]
        lines = lines[1:]

    pairs = []
    for line in lines:
        fields = line.strip().split(delimiter)
        if len(fields) <= max(protein_a_col, protein_b_col, label_col):
            continue
        a = fields[protein_a_col].strip()
        b = fields[protein_b_col].strip()
        label = int(float(fields[label_col].strip()))
        split_val = fields[split_col].strip() if split_col is not None and len(fields) > split_col else None
        pairs.append({"a": a, "b": b, "label": label, "split": split_val})

    return {"pairs": pairs}


def compute_c1c2c3(pairs: list[dict]) -> dict:
    """Compute C1/C2/C3 protein overlap categories.

    C1: both proteins in test also appear in train
    C2: exactly one protein in test also appears in train
    C3: neither protein in test appears in train (truly novel)
    """
    train_pairs = [p for p in pairs if p["split"] == "train"]
    test_pairs = [p for p in pairs if p["split"] == "test"]

    if not train_pairs or not test_pairs:
        # If no split column, try to infer or report N/A
        all_proteins = set()
        for p in pairs:
            all_proteins.add(p["a"])
            all_proteins.add(p["b"])
        return {
            "c1": len(pairs), "c2": 0, "c3": 0,
            "c1_frac": 1.0, "c2_frac": 0.0, "c3_frac": 0.0,
            "n_train": 0, "n_test": len(pairs),
            "n_proteins_train": 0, "n_proteins_test": len(all_proteins),
            "note": "No train/test split detected; all pairs counted as C1.",
        }

    train_proteins = set()
    for p in train_pairs:
        train_proteins.add(p["a"])
        train_proteins.add(p["b"])

    c1, c2, c3 = 0, 0, 0
    for p in test_pairs:
        a_in = p["a"] in train_proteins
        b_in = p["b"] in train_proteins
        if a_in and b_in:
            c1 += 1
        elif a_in or b_in:
            c2 += 1
        else:
            c3 += 1

    n = len(test_pairs)
    return {
        "c1": c1, "c2": c2, "c3": c3,
        "c1_frac": c1 / n if n else 0,
        "c2_frac": c2 / n if n else 0,
        "c3_frac": c3 / n if n else 0,
        "n_train": len(train_pairs),
        "n_test": n,
        "n_proteins_train": len(train_proteins),
        "n_proteins_test": len(set(p["a"] for p in test_pairs) | set(p["b"] for p in test_pairs)),
    }


def _protein_degree(pairs: list[dict], subset: str = "train") -> dict[str, int]:
    """Count how many interactions each protein appears in within the subset."""
    deg = Counter()
    for p in pairs:
        if subset == "all" or p["split"] == subset:
            deg[p["a"]] += 1
            deg[p["b"]] += 1
    return dict(deg)


def blind_check(pairs: list[dict]) -> dict:
    """Check if benchmark is 'blind' (all test proteins have zero train degree)."""
    train_deg = _protein_degree(pairs, "train")
    test_pairs = [p for p in pairs if p["split"] == "test"]
    if not test_pairs:
        return {"is_blind": False, "note": "No test split found."}
    test_proteins = set()
    for p in test_pairs:
        test_proteins.add(p["a"])
        test_proteins.add(p["b"])
    zero_deg = sum(1 for prot in test_proteins if train_deg.get(prot, 0) == 0)
    is_blind = zero_deg == len(test_proteins)
    return {
        "is_blind": is_blind,
        "n_test_proteins": len(test_proteins),
        "n_zero_degree": zero_deg,
        "frac_zero_degree": zero_deg / len(test_proteins) if test_proteins else 0,
        "note": (
            "WARNING: All test proteins have zero training degree. "
            "AUROC=0.500 from degree_only is a blind measurement artifact, not evidence of a clean benchmark."
            if is_blind else ""
        ),
    }


def _degree_baseline(pairs: list[dict], mode: str = "inductive") -> dict:
    """Compute AUROC using only protein degree as features.

    mode='inductive': degree counted only from training pairs.
    mode='transductive': degree counted from all pairs (including test).
    """
    if mode == "inductive":
        deg = _protein_degree(pairs, "train")
    else:
        deg = _protein_degree(pairs, "all")

    test_pairs = [p for p in pairs if p["split"] == "test"]
    if not test_pairs:
        return {"auroc": None, "mode": mode, "note": "No test set."}

    scores = []
    labels = []
    prot_a_list = []
    prot_b_list = []
    for p in test_pairs:
        da = np.log1p(deg.get(p["a"], 0))
        db = np.log1p(deg.get(p["b"], 0))
        scores.append(da + db)
        labels.append(p["label"])
        prot_a_list.append(p["a"])
        prot_b_list.append(p["b"])

    y = np.array(labels)
    s = np.array(scores)
    if y.min() == y.max():
        return {"auroc": 0.5, "mode": mode, "note": "Single class in test set."}

    auroc = float(roc_auc_score(y, s))

    # Cluster bootstrap CI
    prot_set = sorted(set(prot_a_list + prot_b_list))
    prot_idx = {p: i for i, p in enumerate(prot_set)}
    A = np.array([prot_idx[p] for p in prot_a_list])
    B = np.array([prot_idx[p] for p in prot_b_list])
    ci = cluster_ci(A, B, y, s)

    return {
        "auroc": auroc,
        "auroc_lo": ci.get("auroc_lo"),
        "auroc_hi": ci.get("auroc_hi"),
        "mode": mode,
    }


def baseline_ladder(pairs: list[dict], progress_cb=None) -> list[dict]:
    """Compute baseline ladder: degree, length_proxy, aac_sum_proxy, identity_proxy.

    For uploaded benchmarks without features, we use degree (inductive + transductive)
    and simple sequence-derived proxies where available.
    """
    results = []

    if progress_cb:
        progress_cb(0.1, "Computing degree baselines...")

    # Degree inductive
    r_ind = _degree_baseline(pairs, "inductive")
    r_ind["baseline"] = "degree_inductive"
    results.append(r_ind)

    if progress_cb:
        progress_cb(0.3, "Computing transductive degree...")

    # Degree transductive
    r_trans = _degree_baseline(pairs, "transductive")
    r_trans["baseline"] = "degree_transductive"
    results.append(r_trans)

    if progress_cb:
        progress_cb(0.5, "Computing HistGB degree model...")

    # HistGB on degree features (4-dim: sum, abs_diff, min, max of log1p degree)
    deg_train = _protein_degree(pairs, "train")
    train_pairs = [p for p in pairs if p["split"] == "train"]
    test_pairs = [p for p in pairs if p["split"] == "test"]

    if train_pairs and test_pairs:
        def _deg_features(pair_list, deg_dict):
            X = []
            for p in pair_list:
                da = np.log1p(deg_dict.get(p["a"], 0))
                db = np.log1p(deg_dict.get(p["b"], 0))
                X.append([da + db, abs(da - db), min(da, db), max(da, db)])
            return np.array(X, dtype=np.float32)

        Xtr = _deg_features(train_pairs, deg_train)
        ytr = np.array([p["label"] for p in train_pairs])
        Xte = _deg_features(test_pairs, deg_train)
        yte = np.array([p["label"] for p in test_pairs])

        if len(Xtr) > 60000:
            rng = np.random.default_rng(42)
            idx = rng.choice(len(Xtr), 60000, replace=False)
            Xtr, ytr = Xtr[idx], ytr[idx]

        sc = StandardScaler().fit(Xtr)
        clf = HistGradientBoostingClassifier(
            max_iter=200, learning_rate=0.1, early_stopping=False, random_state=42
        )
        clf.fit(sc.transform(Xtr), ytr)
        p_te = clf.predict_proba(sc.transform(Xte))[:, 1]

        if yte.min() != yte.max():
            auroc_histgb = float(roc_auc_score(yte, p_te))
            prot_set = sorted(set(p["a"] for p in test_pairs) | set(p["b"] for p in test_pairs))
            prot_idx = {pr: i for i, pr in enumerate(prot_set)}
            A = np.array([prot_idx[p["a"]] for p in test_pairs])
            B = np.array([prot_idx[p["b"]] for p in test_pairs])
            ci = cluster_ci(A, B, yte, p_te)
            results.append({
                "baseline": "degree_histgb",
                "auroc": auroc_histgb,
                "auroc_lo": ci.get("auroc_lo"),
                "auroc_hi": ci.get("auroc_hi"),
                "mode": "inductive",
            })

    if progress_cb:
        progress_cb(1.0, "Baseline ladder complete.")

    return results


def traffic_light(c1c2c3: dict, ladder: list[dict]) -> dict:
    """Assign traffic light label based on Table 1 of TRACE-PPI v4.

    RED: R_degree (inductive) > 0.80 or C3 fraction < 0.05
    YELLOW: R_degree > 0.65 or C3 fraction < 0.20
    GREEN: R_degree <= 0.65 and C3 fraction >= 0.20
    """
    r_degree = None
    for r in ladder:
        if r["baseline"] == "degree_inductive" and r["auroc"] is not None:
            r_degree = r["auroc"]
            break

    c3_frac = c1c2c3.get("c3_frac", 0)

    if r_degree is None:
        return {"label": "UNKNOWN", "reason": "Could not compute degree baseline."}

    if r_degree > 0.80 or c3_frac < 0.05:
        return {
            "label": "RED",
            "r_degree": r_degree,
            "c3_frac": c3_frac,
            "reason": f"R_degree={r_degree:.3f}, C3={c3_frac:.1%}. High shortcut leakage.",
        }
    elif r_degree > 0.65 or c3_frac < 0.20:
        return {
            "label": "YELLOW",
            "r_degree": r_degree,
            "c3_frac": c3_frac,
            "reason": f"R_degree={r_degree:.3f}, C3={c3_frac:.1%}. Moderate leakage concern.",
        }
    else:
        return {
            "label": "GREEN",
            "r_degree": r_degree,
            "c3_frac": c3_frac,
            "reason": f"R_degree={r_degree:.3f}, C3={c3_frac:.1%}. Acceptable leakage level.",
        }


def shortcut_xray(
    text: str,
    protein_a_col: int = 0,
    protein_b_col: int = 1,
    label_col: int = 2,
    split_col: Optional[int] = None,
    delimiter: str = "\t",
    has_header: bool = True,
    progress_cb=None,
) -> dict:
    """Full F1 pipeline: parse -> C1/C2/C3 -> baseline ladder -> traffic light."""
    if progress_cb:
        progress_cb(0.05, "Parsing benchmark file...")

    parsed = parse_benchmark(
        text, protein_a_col, protein_b_col, label_col, split_col, delimiter, has_header
    )
    pairs = parsed["pairs"]
    n_pos = sum(1 for p in pairs if p["label"] == 1)
    n_neg = sum(1 for p in pairs if p["label"] == 0)

    if progress_cb:
        progress_cb(0.1, "Computing protein overlap (C1/C2/C3)...")

    c1c2c3 = compute_c1c2c3(pairs)

    if progress_cb:
        progress_cb(0.15, "Checking for blind measurement...")

    blind = blind_check(pairs)

    if progress_cb:
        progress_cb(0.2, "Computing baseline ladder...")

    ladder = baseline_ladder(pairs, progress_cb=lambda f, m: progress_cb(0.2 + f * 0.7, m) if progress_cb else None)

    if progress_cb:
        progress_cb(0.95, "Assigning traffic light...")

    light = traffic_light(c1c2c3, ladder)

    return {
        "n_pairs": len(pairs),
        "n_positive": n_pos,
        "n_negative": n_neg,
        "c1c2c3": c1c2c3,
        "blind_check": blind,
        "baseline_ladder": ladder,
        "traffic_light": light,
    }
