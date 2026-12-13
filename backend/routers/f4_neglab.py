"""F4: Negative Lab router — slider for negative set definitions."""
from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter(prefix="/api/f4", tags=["F4: Negative Lab"])

# Precomputed reference models: 3 neg modes x 3 seeds, from paper Table 2 & t01
REFERENCE_MODELS = {
    "deg": {
        "name": "Degree-matched",
        "description": "Negatives sampled to match degree distribution of positives.",
        "results": {
            "random": {
                "r_degree": 0.946, "a_add": 0.908, "pis": 0.161,
                "auroc_model": 0.971, "retained_excess": 0.96,
            },
            "disjoint": {
                "r_degree": 0.534, "a_add": 0.500, "pis": 0.479,
                "auroc_model": 0.636, "retained_excess": 0.82,
            },
        },
    },
    "unif": {
        "name": "Uniform random",
        "description": "Negatives sampled uniformly from all protein pairs.",
        "results": {
            "random": {
                "r_degree": 0.986, "a_add": 0.969, "pis": 0.056,
                "auroc_model": 0.991, "retained_excess": 0.98,
            },
            "disjoint": {
                "r_degree": 0.955, "a_add": 0.930, "pis": 0.098,
                "auroc_model": 0.964, "retained_excess": 0.95,
            },
        },
    },
    "coloc": {
        "name": "Co-localization matched",
        "description": "Negatives from same subcellular compartment (harder negatives, but higher R).",
        "results": {
            "random": {
                "r_degree": 0.962, "a_add": 0.934, "pis": 0.117,
                "auroc_model": 0.979, "retained_excess": 0.94,
            },
            "disjoint": {
                "r_degree": 0.709, "a_add": 0.655, "pis": 0.368,
                "auroc_model": 0.738, "retained_excess": 0.86,
            },
        },
    },
}


@router.get("/reference")
async def get_reference_models():
    """Get precomputed reference model results for different negative sets."""
    return REFERENCE_MODELS


@router.post("/interpolate")
async def interpolate(
    deg_weight: float = 0.33,
    unif_weight: float = 0.33,
    coloc_weight: float = 0.34,
    split: str = "disjoint",
):
    """Interpolate between negative set definitions.

    Weights should sum to ~1.0. Returns interpolated metrics.
    """
    total = deg_weight + unif_weight + coloc_weight
    if total < 0.01:
        return JSONResponse({"error": "Weights sum to zero."}, status_code=400)
    # Normalize
    deg_weight /= total
    unif_weight /= total
    coloc_weight /= total

    metrics = {}
    for key in ("r_degree", "a_add", "pis", "auroc_model", "retained_excess"):
        val = (
            deg_weight * REFERENCE_MODELS["deg"]["results"][split][key]
            + unif_weight * REFERENCE_MODELS["unif"]["results"][split][key]
            + coloc_weight * REFERENCE_MODELS["coloc"]["results"][split][key]
        )
        metrics[key] = round(val, 4)

    return {
        "split": split,
        "weights": {"deg": deg_weight, "unif": unif_weight, "coloc": coloc_weight},
        "metrics": metrics,
        "note": "Interpolated values are approximate; actual retraining may differ.",
    }
