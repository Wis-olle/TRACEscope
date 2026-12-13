# TRACEscope

**Shortcut audit and screening for protein-protein interaction benchmarks and models.**

Before trusting a PPI candidate list, TRACEscope shows how much of the prediction score comes from shortcuts (degree, overlap), how much is truly pair-dependent, and with a budget of N experiments, how many positives to expect.

## Features

| Feature | Description |
|---------|-------------|
| **F1: Shortcut X-ray** | Upload benchmark → C1/C2/C3, R_degree, baseline ladder, traffic light |
| **F2: Score-only Audit** | Upload prediction scores → additive model decomposition, canary check |
| **F3: Pair Map** | Heatmap protein×partner, scatter g(A)+g(B) vs h(A,B) |
| **F4: Negative Lab** | Slider between neg sets → see how R_degree and A_add change |
| **F5: Explanation Trust** | Ghost SHAP, ROAR, seed stability, claim tier badges |
| **F6: Dark Proteome Workbench** | Protein screening with prior-shift calibration and enrichment |
| **F7: Report Card & Ledger** | DOME/TRIPOD+AI checklist, JSON export, SHA256-stamped ledger |

## Quick Start

### Backend

```bash
cd app_ppi/tracescope
pip install -e ".[explain]"
uvicorn backend.main:app --reload --port 8000
```

### Frontend

```bash
cd app_ppi/tracescope/frontend
npm install
npm run dev
```

Then open http://localhost:5173.

## File Format

### F1: Benchmark file (TSV)
```
protein_A	protein_B	label	split
P12345	Q67890	1	train
P11111	Q22222	0	test
```

### F2: Prediction file (TSV)
```
protein_A	protein_B	score	label
P12345	Q67890	0.95	1
P11111	Q22222	0.12	0
```

### F3/F6: Scored pairs (TSV)
```
protein_A	protein_B	score
P12345	Q67890	0.95
```

## Architecture

```
tracescope/
├── trace_core/          # Python library (pip installable)
│   ├── audit/           # F1: shortcut X-ray; F2: score-only audit
│   ├── explain/         # F5: Ghost SHAP, ROAR, seed stability
│   ├── screen/          # F6: prior-shift calibration, enrichment
│   ├── ledger/          # F7b: SHA256 hash + timestamp
│   ├── report/          # F7a: DOME/TRIPOD+AI checklist
│   └── store/           # feature store
├── backend/             # FastAPI with SSE progress
│   ├── main.py
│   ├── routers/         # one router per feature F1-F7
│   └── services/        # job manager
├── frontend/            # React + Vite + TypeScript + Plotly
│   ├── src/
│   │   ├── components/  # FileUpload, ProgressBar, TrafficLight, etc.
│   │   └── pages/       # one page per feature
│   └── package.json
├── pyproject.toml
└── README.md
```

## Author

Bui Quang Minh — TRACE-PPI framework
