"""PhysioNet / WFDB (.hea + .dat) ECG recording loader using wfdb."""

from __future__ import annotations

import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import wfdb


@dataclass
class LoadedWFDB:
    leads: dict[str, np.ndarray]
    selected_lead: str
    fs: float
    duration_s: float
    available_leads: list[str]
    record_name: str
    nan_interpolated_count: int


def _interpolate_nans(sig: np.ndarray) -> tuple[np.ndarray, int]:
    arr = np.asarray(sig, dtype=np.float64).copy()
    mask = ~np.isfinite(arr)
    count = int(np.sum(mask))
    if count == 0:
        return arr, 0
    if count == len(arr):
        raise ValueError("Selected WFDB lead contains no finite samples.")
    idx = np.arange(len(arr))
    arr[mask] = np.interp(idx[mask], idx[~mask], arr[~mask])
    return arr, count


def load_wfdb_files(
    hea_bytes: bytes,
    dat_bytes: bytes,
    hea_filename: str = "record.hea",
    dat_filename: str = "record.dat",
    lead_override: str | None = None,
    max_samples: int = 108_000,  # cap at ~5 min @ 360 Hz for interactive API responsiveness
) -> LoadedWFDB:
    """Parse an uploaded PhysioNet WFDB header (.hea) and signal (.dat) pair."""
    if not hea_bytes or not dat_bytes:
        raise ValueError("Both .hea header and .dat signal files are required.")

    # Use matching stem from the header filename so wfdb resolves the pair cleanly
    stem = Path(hea_filename).stem or "record"
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        (tmp_path / f"{stem}.hea").write_bytes(hea_bytes)
        (tmp_path / f"{stem}.dat").write_bytes(dat_bytes)
        try:
            hdr = wfdb.rdheader(str(tmp_path / stem))
            read_kwargs = {}
            if hdr.sig_len and hdr.sig_len > max_samples:
                read_kwargs["sampto"] = max_samples
            rec = wfdb.rdrecord(str(tmp_path / stem), **read_kwargs)
        except Exception as exc:
            raise ValueError(f"Unable to parse WFDB record: {exc}") from exc

    if rec.p_signal is None or rec.p_signal.size == 0:
        raise ValueError("WFDB record contains no physical signal data.")

    fs = float(rec.fs)
    raw_names = list(rec.sig_name or [f"ch_{i}" for i in range(rec.p_signal.shape[1])])
    # Ensure unique names if a header repeats a label
    unique_names: list[str] = []
    seen: dict[str, int] = {}
    for nm in raw_names:
        clean = str(nm).strip() or "lead"
        if clean in seen:
            seen[clean] += 1
            unique_names.append(f"{clean}_{seen[clean]}")
        else:
            seen[clean] = 0
            unique_names.append(clean)

    leads: dict[str, np.ndarray] = {}
    total_nans: dict[str, int] = {}
    for i, name in enumerate(unique_names):
        sig, n_nan = _interpolate_nans(rec.p_signal[:, i])
        leads[name] = sig
        total_nans[name] = n_nan

    selected = (
        lead_override
        if lead_override and lead_override in leads
        else unique_names[0]
    )
    duration_s = float(len(leads[selected]) / fs)
    return LoadedWFDB(
        leads=leads,
        selected_lead=selected,
        fs=fs,
        duration_s=duration_s,
        available_leads=unique_names,
        record_name=stem,
        nan_interpolated_count=total_nans[selected],
    )
