"""F6: Dark Proteome Workbench router."""
from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import StreamingResponse, JSONResponse

from trace_core.screen.workbench import budget_screen, enrichment_analysis
from ..services.job_manager import job_manager

router = APIRouter(prefix="/api/f6", tags=["F6: Dark Proteome Workbench"])

# Precomputed enrichment data from s17_calibration
PRECOMPUTED_ENRICHMENT = {
    "model": "S + E35 + DDI, HistGB, deg/disjoint, Platt+prior",
    "train_prevalence": 0.5,
    "enrichment_by_ratio": {
        "1:1": {"auroc": 0.636, "auprc": 0.646, "enrichment_1pct": 1.8, "ece": 0.012},
        "1:10": {"auroc": 0.636, "auprc": 0.183, "enrichment_1pct": 2.4, "ece": 0.005},
        "1:100": {"auroc": 0.636, "auprc": 0.028, "enrichment_1pct": 2.9, "ece": 0.001},
        "1:1000": {"auroc": 0.636, "auprc": 0.003, "enrichment_1pct": 2.7, "ece": 0.001},
    },
    "disclaimer": "AUROC ~0.64; scores enrich candidates several-fold but are not evidence of interaction.",
}


@router.get("/precomputed")
async def get_precomputed():
    """Get precomputed enrichment and calibration results from the paper."""
    return PRECOMPUTED_ENRICHMENT


@router.post("/screen")
async def screen_proteins(
    file: UploadFile = File(...),
    bait_proteins: str = Form(""),
    budget_n: int = Form(100),
    deploy_prevalence: float = Form(0.01),
    protein_a_col: int = Form(0),
    protein_b_col: int = Form(1),
    score_col: int = Form(2),
    delimiter: str = Form("\t"),
    has_header: bool = Form(True),
):
    """Upload scored pairs + bait proteins -> budget-based screening."""
    content = (await file.read()).decode("utf-8")
    lines = content.strip().split("\n")
    if has_header:
        lines = lines[1:]

    candidate_scores = {}
    for line in lines:
        fields = line.strip().split(delimiter)
        if len(fields) <= max(protein_a_col, protein_b_col, score_col):
            continue
        a = fields[protein_a_col].strip()
        b = fields[protein_b_col].strip()
        s = float(fields[score_col].strip())
        candidate_scores[(a, b)] = s

    baits = [b.strip() for b in bait_proteins.split(",") if b.strip()]
    if not baits:
        return JSONResponse({"error": "No bait proteins specified."}, status_code=400)

    job = job_manager.create_job()

    async def generate():
        task = asyncio.create_task(
            job_manager.run_in_background(
                job, budget_screen,
                baits, candidate_scores, budget_n,
                deploy_prevalence=deploy_prevalence,
            )
        )
        while job.status.value in ("pending", "running"):
            yield f"data: {json.dumps({'progress': job.progress, 'message': job.message})}\n\n"
            await asyncio.sleep(0.3)
        if job.result is not None:
            yield f"data: {json.dumps({'progress': 1.0, 'message': 'Complete', 'result': job.result})}\n\n"
        elif job.error:
            yield f"data: {json.dumps({'progress': job.progress, 'error': job.error})}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")
