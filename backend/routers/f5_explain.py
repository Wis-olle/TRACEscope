"""F5: Explanation Trust Labels router."""
from __future__ import annotations

from fastapi import APIRouter

from trace_core.explain import claim_tier

router = APIRouter(prefix="/api/f5", tags=["F5: Explanation Trust"])


# Precomputed results from t02 and t05 of the paper
PRECOMPUTED_GROUPS = {
    "deg_disjoint": {
        "name": "S model, deg negatives, disjoint split",
        "groups": [
            {"name": "aac", "n_features": 40, "shap_share": 0.231, "retrain_shapley_share": 0.218,
             "sage_share": 0.195, "roar_drop": 0.015, "auroc_alone": 0.573},
            {"name": "ct", "n_features": 686, "shap_share": 0.542, "retrain_shapley_share": 0.496,
             "sage_share": 0.511, "roar_drop": 0.047, "auroc_alone": 0.610},
            {"name": "phys", "n_features": 24, "shap_share": 0.227, "retrain_shapley_share": 0.286,
             "sage_share": 0.294, "roar_drop": 0.019, "auroc_alone": 0.595},
        ],
        "stability": {
            "within_split_spearman_range": [0.82, 0.95],
            "across_split_spearman": 0.531,
            "top20_overlap_within": [14, 18],
            "top20_overlap_across": 8,
        },
        "ghost": {
            "auroc_permuted": 0.502,
            "note": "Permuted-label model near chance; real SHAP ranking is not explained by label-independent structure.",
        },
    },
}


@router.get("/precomputed")
async def get_precomputed():
    """Get precomputed explanation audit results from the paper."""
    return PRECOMPUTED_GROUPS


@router.post("/claim-tier")
async def compute_claim_tier(
    has_validation: bool = False,
    has_experimental: bool = False,
    c_category: str = None,
):
    """Get claim tier badge for a prediction."""
    return claim_tier(has_validation, has_experimental, c_category)
