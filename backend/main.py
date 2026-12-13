"""TRACEscope FastAPI backend."""
from __future__ import annotations

import sys
from pathlib import Path

# Ensure trace_core is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import f1_xray, f2_score_audit, f3_pairmap, f4_neglab, f5_explain, f6_workbench, f7_report

app = FastAPI(
    title="TRACEscope",
    description="Shortcut audit and screening for protein-protein interaction benchmarks and models.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(f1_xray.router)
app.include_router(f2_score_audit.router)
app.include_router(f3_pairmap.router)
app.include_router(f4_neglab.router)
app.include_router(f5_explain.router)
app.include_router(f6_workbench.router)
app.include_router(f7_report.router)


@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


@app.get("/api/info")
async def info():
    return {
        "name": "TRACEscope",
        "tagline": (
            "Before you trust a PPI candidate list, TRACEscope shows how much of the score "
            "comes from shortcuts, how much is truly pair-dependent, and with a budget of N "
            "experiments, how many positives to expect."
        ),
        "features": [
            {"id": "f1", "name": "Shortcut X-ray", "path": "/f1",
             "description": "Upload benchmark → C1/C2/C3, R_degree, baseline ladder, traffic light"},
            {"id": "f2", "name": "Score-only Audit", "path": "/f2",
             "description": "Upload prediction scores → additive model decomposition, canary check"},
            {"id": "f3", "name": "Pair Map", "path": "/f3",
             "description": "Heatmap protein×partner, scatter g(A)+g(B) vs h(A,B)"},
            {"id": "f4", "name": "Negative Lab", "path": "/f4",
             "description": "Slider between neg sets → see how R_degree and A_add change"},
            {"id": "f5", "name": "Explanation Trust", "path": "/f5",
             "description": "Ghost SHAP, ROAR, seed stability, claim tier badges"},
            {"id": "f6", "name": "Dark Proteome Workbench", "path": "/f6",
             "description": "Protein screening with prior-shift calibration and enrichment"},
            {"id": "f7", "name": "Report Card & Ledger", "path": "/f7",
             "description": "DOME/TRIPOD+AI checklist, PDF/JSON export, SHA256 timestamp ledger"},
        ],
    }
