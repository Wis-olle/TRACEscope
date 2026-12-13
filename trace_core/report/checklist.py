"""F7a: DOME/TRIPOD+AI checklist, claim tiers, badge generation.

Based on Table 13 of TRACE-PPI v4 (12-item checklist).
"""
from __future__ import annotations

import datetime
import json

CHECKLIST_ITEMS = [
    {
        "id": 1,
        "category": "Data",
        "item": "Report C1/C2/C3 composition of test set",
        "dome_map": "DOME:data_split",
        "tripod": "TRIPOD 7",
    },
    {
        "id": 2,
        "category": "Data",
        "item": "Report R_degree on test set with cluster-bootstrap CI",
        "dome_map": "DOME:baseline",
        "tripod": "TRIPOD 10a",
    },
    {
        "id": 3,
        "category": "Data",
        "item": "Report baseline ladder (degree, length, AAC sum)",
        "dome_map": "DOME:baseline",
        "tripod": "TRIPOD 10a",
    },
    {
        "id": 4,
        "category": "Model",
        "item": "Report A_add and PIS (pair-interaction share) with CI",
        "dome_map": "DOME:evaluation",
        "tripod": "TRIPOD 10d",
    },
    {
        "id": 5,
        "category": "Model",
        "item": "Report retained excess after degree-preserving rewiring",
        "dome_map": "DOME:evaluation",
        "tripod": "TRIPOD+AI 3",
    },
    {
        "id": 6,
        "category": "Model",
        "item": "Report performance on disjoint (non-overlapping) protein split",
        "dome_map": "DOME:data_split",
        "tripod": "TRIPOD 10b",
    },
    {
        "id": 7,
        "category": "Explanation",
        "item": "Report SHAP/importance stability across seeds (top-k overlap)",
        "dome_map": None,
        "tripod": "TRIPOD+AI 2",
    },
    {
        "id": 8,
        "category": "Explanation",
        "item": "Report Ghost SHAP (permuted-label model) comparison",
        "dome_map": None,
        "tripod": "TRIPOD+AI 2",
    },
    {
        "id": 9,
        "category": "Explanation",
        "item": "Report ROAR (retrain after removal) vs random removal",
        "dome_map": None,
        "tripod": "TRIPOD+AI 2",
    },
    {
        "id": 10,
        "category": "Screening",
        "item": "Report calibration method and ECE at deployment prevalence",
        "dome_map": "DOME:evaluation",
        "tripod": "TRIPOD 10e",
    },
    {
        "id": 11,
        "category": "Screening",
        "item": "Report enrichment factor at stated quantile with CI",
        "dome_map": "DOME:evaluation",
        "tripod": "TRIPOD 15b",
    },
    {
        "id": 12,
        "category": "Claim",
        "item": "Label each prediction as computational_event / hypothesis / validated",
        "dome_map": "DOME:confidence",
        "tripod": "TRIPOD 18",
    },
]


def dome_checklist() -> list[dict]:
    """Return the 12-item TRACE-PPI checklist with DOME/TRIPOD+AI mapping."""
    return [dict(item) for item in CHECKLIST_ITEMS]


def generate_report_card(
    answers: dict[int, dict],
    model_name: str = "",
    benchmark_name: str = "",
) -> dict:
    """Generate a report card from checklist answers.

    answers: dict mapping item_id -> {status: 'yes'|'no'|'partial'|'na', value: str, notes: str}
    """
    items = []
    n_yes = 0
    n_total = 0

    for item in CHECKLIST_ITEMS:
        answer = answers.get(item["id"], {})
        status = answer.get("status", "not_reported")
        entry = {
            **item,
            "status": status,
            "value": answer.get("value", ""),
            "notes": answer.get("notes", ""),
        }
        items.append(entry)
        if status in ("yes", "partial"):
            n_yes += 1
        n_total += 1

    score = n_yes / n_total if n_total > 0 else 0

    if score >= 0.9:
        grade = "A"
    elif score >= 0.7:
        grade = "B"
    elif score >= 0.5:
        grade = "C"
    else:
        grade = "D"

    return {
        "model_name": model_name,
        "benchmark_name": benchmark_name,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "items": items,
        "score": score,
        "n_reported": n_yes,
        "n_total": n_total,
        "grade": grade,
    }


def generate_badge_text(
    r_degree: float = None,
    r_degree_lo: float = None,
    r_degree_hi: float = None,
    a_add: float = None,
    grade: str = None,
) -> str:
    """Generate a badge string for README, e.g. TRACE: R_degree=0.24 [0.15,0.33], A_add=0.50"""
    parts = ["TRACE:"]
    if r_degree is not None:
        s = f"R_degree={r_degree:.2f}"
        if r_degree_lo is not None and r_degree_hi is not None:
            s += f" [{r_degree_lo:.2f},{r_degree_hi:.2f}]"
        parts.append(s)
    if a_add is not None:
        parts.append(f"A_add={a_add:.2f}")
    if grade is not None:
        parts.append(f"Grade={grade}")
    return " ".join(parts)


def report_to_json(report: dict) -> str:
    """Serialize report card to JSON."""
    return json.dumps(report, indent=2, ensure_ascii=False, default=str)
