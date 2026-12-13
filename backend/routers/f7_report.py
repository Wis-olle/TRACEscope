"""F7: Report Card + Prospective Ledger router."""
from __future__ import annotations

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import JSONResponse

from trace_core.report.checklist import (
    dome_checklist, generate_report_card, generate_badge_text, report_to_json,
)
from trace_core.ledger.ledger import (
    create_ledger_entry, verify_ledger, save_ledger, load_ledger,
)

router = APIRouter(prefix="/api/f7", tags=["F7: Report Card & Ledger"])


@router.get("/checklist")
async def get_checklist():
    """Get the 12-item TRACE-PPI checklist."""
    return dome_checklist()


@router.post("/report")
async def create_report(
    answers: str = Form("{}"),
    model_name: str = Form(""),
    benchmark_name: str = Form(""),
):
    """Create a report card from checklist answers.

    answers: JSON string mapping item_id -> {status, value, notes}
    """
    import json
    try:
        ans = json.loads(answers)
        ans = {int(k): v for k, v in ans.items()}
    except (json.JSONDecodeError, ValueError) as e:
        return JSONResponse({"error": f"Invalid answers JSON: {e}"}, status_code=400)

    report = generate_report_card(ans, model_name, benchmark_name)
    return report


@router.post("/badge")
async def create_badge(
    r_degree: float = Form(None),
    r_degree_lo: float = Form(None),
    r_degree_hi: float = Form(None),
    a_add: float = Form(None),
    grade: str = Form(None),
):
    """Generate a badge string for README."""
    return {"badge": generate_badge_text(r_degree, r_degree_lo, r_degree_hi, a_add, grade)}


@router.post("/ledger/create")
async def create_ledger(
    file: UploadFile = File(...),
    model_name: str = Form(""),
    description: str = Form(""),
    protein_a_col: int = Form(0),
    protein_b_col: int = Form(1),
    score_col: int = Form(2),
    delimiter: str = Form("\t"),
    has_header: bool = Form(True),
):
    """Upload prediction file -> create SHA256-stamped ledger entry."""
    content = (await file.read()).decode("utf-8")
    lines = content.strip().split("\n")
    if has_header:
        lines = lines[1:]

    predictions = []
    for line in lines:
        fields = line.strip().split(delimiter)
        if len(fields) <= max(protein_a_col, protein_b_col, score_col):
            continue
        predictions.append({
            "protein_a": fields[protein_a_col].strip(),
            "protein_b": fields[protein_b_col].strip(),
            "score": float(fields[score_col].strip()),
        })

    if not predictions:
        return JSONResponse({"error": "No valid predictions found."}, status_code=400)

    entry = create_ledger_entry(predictions, model_name, description)
    # Don't return all predictions in the response (could be huge)
    summary = {k: v for k, v in entry.items() if k != "predictions"}
    summary["n_predictions"] = len(entry["predictions"])
    summary["top_predictions"] = sorted(entry["predictions"], key=lambda x: x["score"], reverse=True)[:20]

    return summary


@router.post("/ledger/verify")
async def verify(
    ledger_json: str = Form(...),
):
    """Verify a ledger entry's hash."""
    import json
    try:
        entry = json.loads(ledger_json)
    except json.JSONDecodeError as e:
        return JSONResponse({"error": f"Invalid JSON: {e}"}, status_code=400)
    return verify_ledger(entry)
