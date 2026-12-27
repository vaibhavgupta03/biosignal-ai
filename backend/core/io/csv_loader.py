"""Flexible CSV ECG parser with auto-detection of signal/time columns and sampling rate."""

from __future__ import annotations

import io
from dataclasses import dataclass
import numpy as np
import pandas as pd


@dataclass
class LoadedECG:
    signal: np.ndarray
    fs: float
    inferred_fs: bool
    time_s: np.ndarray
    duration_s: float
    lead_name: str
    available_columns: list[str]
    nan_interpolated_count: int
    leads: dict[str, np.ndarray] | None = None


_TIME_TOKENS = ("time", "t_s", "timestamp", "sec", "seconds", "sample", "index", "idx")
_ECG_TOKENS = ("ecg", "voltage", "mlii", "lead", "signal", "mv", "uv", "amp", "val", "ch1", "i", "ii")


def load_ecg_csv(
    raw_bytes: bytes,
    fs_override: float | None = None,
    column_override: str | None = None,
    default_fs: float = 360.0,
) -> LoadedECG:
    """Parse an uploaded CSV file containing an ECG recording.

    Handles:
      - Headered CSVs like ``time_s,ecg_mv`` or ``sample,MLII``
      - Multi-lead CSVs (picks requested ``column_override`` or best matching ECG column)
      - Single-column headerless numeric CSVs
      - Missing/NaN samples (linearly interpolated)
    """
    if not raw_bytes or not raw_bytes.strip():
        raise ValueError("Uploaded CSV file is empty.")

    text = raw_bytes.decode("utf-8-sig", errors="replace").rstrip("\r\n")
    # Sniff whether first row looks numeric (headerless) or text (headered)
    first_line = next((ln.strip() for ln in text.splitlines() if ln.strip()), "")
    first_tokens = [tok.strip() for tok in first_line.split(",")]
    has_header = False
    for tok in first_tokens:
        try:
            float(tok)
        except ValueError:
            has_header = True
            break

    df = pd.read_csv(
        io.StringIO(text),
        header=0 if has_header else None,
        skip_blank_lines=False,
    )
    df.columns = [str(c).strip() for c in df.columns]
    if not has_header:
        if len(df.columns) == 1:
            df.columns = ["ecg"]
        elif len(df.columns) == 2:
            df.columns = ["time_s", "ecg"]
        else:
            df.columns = [f"col_{i}" for i in range(len(df.columns))]

    numeric_cols: list[str] = []
    for col in df.columns:
        coerced = pd.to_numeric(df[col], errors="coerce")
        if coerced.notna().sum() >= max(10, int(0.5 * len(df))):
            df[col] = coerced
            numeric_cols.append(col)

    if not numeric_cols:
        raise ValueError("CSV contains no numeric columns with sufficient ECG samples.")

    # Detect optional time column
    time_col: str | None = None
    for col in numeric_cols:
        low = col.lower()
        if any(low == tok or tok in low for tok in _TIME_TOKENS):
            vals = df[col].dropna().to_numpy(dtype=np.float64)
            if len(vals) >= 4 and np.all(np.diff(vals) > 0):
                time_col = col
                break

    # Detect ECG signal column
    sig_col: str | None = None
    if column_override and column_override in numeric_cols:
        sig_col = column_override
    else:
        candidates = [c for c in numeric_cols if c != time_col]
        if not candidates:
            raise ValueError("Only a time/index column was found; no ECG signal column detected.")
        for col in candidates:
            low = col.lower()
            if any(tok in low for tok in _ECG_TOKENS):
                sig_col = col
                break
        if sig_col is None:
            sig_col = candidates[0]

    series = df[sig_col].astype(np.float64)
    nan_count = int(series.isna().sum())
    if nan_count > 0:
        series = series.interpolate(method="linear", limit_direction="both")
    signal = series.to_numpy(dtype=np.float64)

    if len(signal) < 64:
        raise ValueError(f"ECG recording too short ({len(signal)} samples). Minimum 64 samples required.")
    if not np.all(np.isfinite(signal)):
        raise ValueError("ECG signal contains non-finite values after interpolation.")

    # Determine sampling rate
    inferred_fs = False
    if fs_override is not None and fs_override > 0:
        fs = float(fs_override)
    elif time_col is not None:
        t_vals = df[time_col].interpolate(method="linear", limit_direction="both").to_numpy(dtype=np.float64)
        dt = float(np.median(np.diff(t_vals)))
        # Heuristic: if dt > 0.5 and col looks like milliseconds
        if "ms" in time_col.lower() and dt > 0.1:
            dt /= 1000.0
        # If column is sample index (dt == 1.0), fall back to default_fs
        if 1e-5 < dt < 0.25 and "sample" not in time_col.lower() and "index" not in time_col.lower():
            fs = round(1.0 / dt, 2)
            inferred_fs = True
        else:
            fs = float(default_fs)
    else:
        fs = float(default_fs)

    # Build dictionary of all valid numeric signal leads for instant lead switching
    all_leads: dict[str, np.ndarray] = {}
    for col in numeric_cols:
        if col == time_col:
            continue
        s_col = df[col].astype(np.float64).interpolate(method="linear", limit_direction="both")
        arr_col = s_col.to_numpy(dtype=np.float64)
        if np.all(np.isfinite(arr_col)):
            all_leads[col] = arr_col

    time_s = np.arange(len(signal), dtype=np.float64) / fs
    return LoadedECG(
        signal=signal,
        fs=fs,
        inferred_fs=inferred_fs,
        time_s=time_s,
        duration_s=float(len(signal) / fs),
        lead_name=sig_col,
        available_columns=[c for c in numeric_cols if c != time_col],
        nan_interpolated_count=nan_count,
        leads=all_leads,
    )
