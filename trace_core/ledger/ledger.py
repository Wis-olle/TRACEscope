"""F7b: Prospective Ledger — SHA256 timestamps and BioGRID auto-scoring."""
from __future__ import annotations

import datetime
import hashlib
import json
from pathlib import Path


def create_ledger_entry(
    predictions: list[dict],
    model_name: str = "",
    description: str = "",
) -> dict:
    """Create a ledger entry with SHA256 hash and timestamp.

    predictions: list of dicts with keys protein_a, protein_b, score
    Returns ledger entry with hash, timestamp, and metadata.
    """
    # Canonical sort for deterministic hash
    canonical = sorted(predictions, key=lambda x: (x["protein_a"], x["protein_b"]))
    payload = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
    sha256 = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    timestamp = datetime.datetime.now(datetime.timezone.utc).isoformat()

    return {
        "sha256": sha256,
        "timestamp": timestamp,
        "model_name": model_name,
        "description": description,
        "n_predictions": len(predictions),
        "predictions": canonical,
    }


def verify_ledger(entry: dict) -> dict:
    """Verify a ledger entry's SHA256 hash matches its predictions."""
    canonical = sorted(entry["predictions"], key=lambda x: (x["protein_a"], x["protein_b"]))
    payload = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
    computed = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    matches = computed == entry["sha256"]
    return {
        "valid": matches,
        "stored_hash": entry["sha256"],
        "computed_hash": computed,
        "timestamp": entry.get("timestamp"),
    }


def score_against_biogrid(
    ledger_entry: dict,
    biogrid_pairs: set[tuple[str, str]],
    biogrid_version: str = "",
) -> dict:
    """Score ledger predictions against a BioGRID release.

    biogrid_pairs: set of (proteinA, proteinB) tuples (canonical order: A <= B)
    Returns confirmation counts and rates.
    """
    predictions = ledger_entry["predictions"]
    confirmed = []
    unconfirmed = []

    for pred in predictions:
        a, b = pred["protein_a"], pred["protein_b"]
        key = (a, b) if a <= b else (b, a)
        if key in biogrid_pairs:
            confirmed.append({**pred, "status": "confirmed"})
        else:
            unconfirmed.append({**pred, "status": "unconfirmed"})

    # Sort confirmed by score descending
    confirmed.sort(key=lambda x: x.get("score", 0), reverse=True)
    unconfirmed.sort(key=lambda x: x.get("score", 0), reverse=True)

    n = len(predictions)
    n_confirmed = len(confirmed)

    return {
        "biogrid_version": biogrid_version,
        "n_predictions": n,
        "n_confirmed": n_confirmed,
        "confirmation_rate": n_confirmed / n if n > 0 else 0,
        "confirmed": confirmed[:100],
        "unconfirmed_top": unconfirmed[:20],
        "ledger_hash": ledger_entry["sha256"],
        "ledger_timestamp": ledger_entry.get("timestamp"),
    }


def save_ledger(entry: dict, path: Path) -> None:
    """Save ledger entry to JSON file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(entry, fh, indent=2, ensure_ascii=False)


def load_ledger(path: Path) -> dict:
    """Load ledger entry from JSON file."""
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)
