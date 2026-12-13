"""F2: Score-only audit router."""
from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import StreamingResponse

from trace_core.audit.score_only import score_only_audit
from ..services.job_manager import job_manager

router = APIRouter(prefix="/api/f2", tags=["F2: Score-only Audit"])


@router.post("/analyze")
async def analyze_scores(
    file: UploadFile = File(...),
    protein_a_col: int = Form(0),
    protein_b_col: int = Form(1),
    score_col: int = Form(2),
    label_col: int = Form(3),
    delimiter: str = Form("\t"),
    has_header: bool = Form(True),
    alpha: float = Form(1.0),
):
    """Upload prediction file and get score-only audit with SSE progress."""
    content = (await file.read()).decode("utf-8")
    lines = content.strip().split("\n")
    if has_header:
        lines = lines[1:]

    proteins_a, proteins_b, scores, labels = [], [], [], []
    for line in lines:
        fields = line.strip().split(delimiter)
        if len(fields) <= max(protein_a_col, protein_b_col, score_col, label_col):
            continue
        proteins_a.append(fields[protein_a_col].strip())
        proteins_b.append(fields[protein_b_col].strip())
        scores.append(float(fields[score_col].strip()))
        labels.append(int(float(fields[label_col].strip())))

    job = job_manager.create_job()

    async def generate():
        task = asyncio.create_task(
            job_manager.run_in_background(
                job, score_only_audit,
                proteins_a, proteins_b, scores, labels,
                alpha=alpha,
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
