"""F1: Shortcut X-ray router."""
from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, File, Form, UploadFile
from fastapi.responses import StreamingResponse

from trace_core.audit.shortcut_xray import shortcut_xray
from ..services.job_manager import job_manager

router = APIRouter(prefix="/api/f1", tags=["F1: Shortcut X-ray"])


@router.post("/analyze")
async def analyze_benchmark(
    file: UploadFile = File(...),
    protein_a_col: int = Form(0),
    protein_b_col: int = Form(1),
    label_col: int = Form(2),
    split_col: int = Form(-1),
    delimiter: str = Form("\t"),
    has_header: bool = Form(True),
):
    """Upload benchmark file and get shortcut analysis with SSE progress."""
    content = (await file.read()).decode("utf-8")
    split_col_val = split_col if split_col >= 0 else None

    job = job_manager.create_job()

    async def generate():
        task = asyncio.create_task(
            job_manager.run_in_background(
                job, shortcut_xray,
                content,
                protein_a_col=protein_a_col,
                protein_b_col=protein_b_col,
                label_col=label_col,
                split_col=split_col_val,
                delimiter=delimiter,
                has_header=has_header,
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


PRECOMPUTED_BENCHMARKS = {
    "heldout50": {
        "name": "HeldOut50 (MaTPIP)",
        "r_degree_transductive": 0.944,
        "note": "Leave-pair-out; transductive degree only.",
        "traffic_light": {"label": "RED", "reason": "R_degree=0.944 (transductive). Extreme degree leakage."},
    },
    "bernett_gold": {
        "name": "Bernett Gold (Intra2)",
        "r_degree_inductive": 0.534,
        "traffic_light": {"label": "YELLOW", "reason": "R_degree=0.534."},
    },
    "huang_random": {
        "name": "Huang (random split)",
        "r_degree_inductive": 0.946,
        "traffic_light": {"label": "RED", "reason": "R_degree=0.946."},
    },
    "huang_disjoint": {
        "name": "Huang (protein-disjoint split)",
        "r_degree_inductive": 0.613,
        "traffic_light": {"label": "YELLOW", "reason": "R_degree=0.613."},
    },
}


@router.get("/precomputed")
async def get_precomputed():
    """Get precomputed benchmark audit results from the paper."""
    return PRECOMPUTED_BENCHMARKS
