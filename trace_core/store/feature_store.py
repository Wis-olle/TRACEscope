"""Parameterized feature store: no hardcoded paths."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import numpy as np


class FeatureStore:
    """Loads protein features, degrees, ESM embeddings from a data directory."""

    def __init__(self, data_dir: Optional[Path] = None):
        self.data_dir = Path(data_dir) if data_dir else None
        self._feat = None
        self._acc_idx = None
        self._degree = None
        self._esm = None
        self._esm_idx = None

    @property
    def feat(self):
        if self._feat is None and self.data_dir:
            p = self.data_dir / "features_protein.npz"
            if p.exists():
                self._feat = np.load(p, allow_pickle=True)
        return self._feat

    @property
    def acc_idx(self) -> dict:
        if self._acc_idx is None and self.feat is not None:
            self._acc_idx = {a: i for i, a in enumerate(self.feat["accessions"])}
        return self._acc_idx or {}

    @property
    def degree(self) -> dict:
        if self._degree is None and self.data_dir:
            p = self.data_dir / "protein_degree.tsv"
            if p.exists():
                self._degree = {}
                with open(p) as fh:
                    next(fh)
                    for line in fh:
                        parts = line.split()
                        if len(parts) >= 2:
                            self._degree[parts[0]] = int(parts[1])
        return self._degree or {}

    def pair_matrix_degree(self, ia, ib):
        accs = self.feat["accessions"]
        da = np.log1p([self.degree.get(accs[i], 0) for i in ia]).astype(np.float32)
        db = np.log1p([self.degree.get(accs[i], 0) for i in ib]).astype(np.float32)
        return np.column_stack([da + db, np.abs(da - db), np.minimum(da, db), np.maximum(da, db)])

    def pair_matrix_length(self, ia, ib):
        lengths = self.feat["lengths"].astype(np.float32)
        la = np.log10(lengths[ia] + 1.0)
        lb = np.log10(lengths[ib] + 1.0)
        return np.column_stack([la + lb, np.abs(la - lb), np.minimum(la, lb), np.maximum(la, lb)])

    def pair_matrix_aac_sum(self, ia, ib):
        u, v = self.feat["aac"][ia], self.feat["aac"][ib]
        return (u + v).astype(np.float32)

    def pair_matrix_full(self, ia, ib):
        blocks = ["aac", "ct", "phys"]
        u = np.concatenate([self.feat[b][ia] for b in blocks], axis=1)
        v = np.concatenate([self.feat[b][ib] for b in blocks], axis=1)
        return np.concatenate([u + v, np.abs(u - v)], axis=1).astype(np.float32)

    def pair_matrix(self, ia, ib, feature_set: str):
        dispatch = {
            "degree_only": self.pair_matrix_degree,
            "length_only": self.pair_matrix_length,
            "aac_sum_only": self.pair_matrix_aac_sum,
            "full": self.pair_matrix_full,
        }
        return dispatch[feature_set](np.asarray(ia), np.asarray(ib))
