"""Persistent raw signal cache (.npz) enabling lossless reprocessing and lead switching."""

from __future__ import annotations

from pathlib import Path
import numpy as np

from ..config import RAW_SIGNALS_DIR


def _path_for(analysis_id: str) -> Path:
    safe_id = "".join(c for c in analysis_id if c.isalnum() or c in "-_")
    return RAW_SIGNALS_DIR / f"{safe_id}.npz"


def save_raw_signals(
    analysis_id: str,
    leads: dict[str, np.ndarray],
    fs: float,
) -> None:
    """Save full-resolution raw lead arrays keyed by analysis_id."""
    payload: dict[str, np.ndarray] = {"__fs__": np.array([float(fs)], dtype=np.float64)}
    for name, arr in leads.items():
        payload[f"lead::{name}"] = np.asarray(arr, dtype=np.float64)
    np.savez_compressed(_path_for(analysis_id), **payload)


def load_raw_signals(analysis_id: str) -> tuple[dict[str, np.ndarray], float] | None:
    """Load saved raw leads + sampling rate for an analysis, or None if unavailable."""
    p = _path_for(analysis_id)
    if not p.exists():
        return None
    with np.load(p, allow_pickle=False) as data:
        fs = float(data["__fs__"][0])
        leads: dict[str, np.ndarray] = {}
        for key in data.files:
            if key.startswith("lead::"):
                leads[key[len("lead::"):]] = data[key].astype(np.float64)
    return leads, fs


def delete_raw_signals(analysis_id: str) -> None:
    p = _path_for(analysis_id)
    if p.exists():
        try:
            p.unlink()
        except OSError:
            pass
