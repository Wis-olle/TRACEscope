"""F3: Pair Map router — heatmap and scatter plot data."""
from __future__ import annotations

import json

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import JSONResponse

import numpy as np

router = APIRouter(prefix="/api/f3", tags=["F3: Pair Map"])


@router.post("/compute")
async def compute_pairmap(
    file: UploadFile = File(...),
    protein_a_col: int = Form(0),
    protein_b_col: int = Form(1),
    score_col: int = Form(2),
    delimiter: str = Form("\t"),
    has_header: bool = Form(True),
    max_proteins: int = Form(50),
):
    """Upload prediction file -> compute pair map data for visualization.

    Returns heatmap matrix and scatter plot data for g(A)+g(B) vs h(A,B).
    """
    content = (await file.read()).decode("utf-8")
    lines = content.strip().split("\n")
    if has_header:
        lines = lines[1:]

    pairs = []
    for line in lines:
        fields = line.strip().split(delimiter)
        if len(fields) <= max(protein_a_col, protein_b_col, score_col):
            continue
        pairs.append({
            "a": fields[protein_a_col].strip(),
            "b": fields[protein_b_col].strip(),
            "score": float(fields[score_col].strip()),
        })

    if not pairs:
        return JSONResponse({"error": "No valid pairs found."}, status_code=400)

    # Collect all proteins and their scores
    protein_scores = {}
    for p in pairs:
        protein_scores.setdefault(p["a"], []).append(p["score"])
        protein_scores.setdefault(p["b"], []).append(p["score"])

    # Select top proteins by number of interactions
    protein_counts = {p: len(s) for p, s in protein_scores.items()}
    top_proteins = sorted(protein_counts, key=protein_counts.get, reverse=True)[:max_proteins]
    prot_set = set(top_proteins)
    prot_idx = {p: i for i, p in enumerate(top_proteins)}

    # Build score matrix
    n = len(top_proteins)
    matrix = [[None] * n for _ in range(n)]
    for p in pairs:
        if p["a"] in prot_set and p["b"] in prot_set:
            i, j = prot_idx[p["a"]], prot_idx[p["b"]]
            matrix[i][j] = p["score"]
            matrix[j][i] = p["score"]

    # Compute g(P) = mean score of protein P across all partners
    g = {}
    for prot in top_proteins:
        g[prot] = float(np.mean(protein_scores[prot]))

    # Compute scatter data: g(A)+g(B) vs h(A,B)=score-g(A)-g(B)+mu
    mu = float(np.mean([p["score"] for p in pairs]))
    scatter = []
    for p in pairs:
        if p["a"] in prot_set and p["b"] in prot_set:
            ga_gb = g[p["a"]] + g[p["b"]]
            h = p["score"] - ga_gb + mu
            scatter.append({
                "pair": f"{p['a']}-{p['b']}",
                "g_sum": float(ga_gb),
                "h": float(h),
                "score": p["score"],
                "is_hub": protein_counts.get(p["a"], 0) > np.percentile(list(protein_counts.values()), 90)
                         or protein_counts.get(p["b"], 0) > np.percentile(list(protein_counts.values()), 90),
            })

    return {
        "proteins": top_proteins,
        "matrix": matrix,
        "g_values": {p: g[p] for p in top_proteins},
        "scatter": scatter[:2000],
        "mu": mu,
        "n_total_pairs": len(pairs),
        "n_total_proteins": len(protein_scores),
    }
