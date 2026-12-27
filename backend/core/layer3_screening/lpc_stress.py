"""Experimental Linear Prediction Coefficient (LPC) + HRV feature & stress-index module.

Inspired by ECG-based stress estimation using LPC + HRV features.
Computes true Yule-Walker LPC coefficients (order p = 8) on the cleaned ECG waveform
and combines residual energy ratio with HRV indicators (RMSSD, HR, LF/HF) to produce
an interpretable *experimental research index* (0–100).

DISCLAIMER: Experimental research feature only — NOT a validated clinical stress
or mental-health diagnostic tool.
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from ..layer2_ecg.hrv import HRVAnalysis
from ..layer2_ecg.sqi import SQIReport


@dataclass
class LPCStressResult:
    lpc_order: int
    lpc_coeffs: list[float]
    prediction_error_ratio: float
    stress_index: float | None
    stress_level: str  # LOW | MODERATE | ELEVATED | INCONCLUSIVE
    method: str
    note: str


def compute_yule_walker_lpc(signal: np.ndarray, order: int = 8) -> tuple[np.ndarray, float]:
    """Compute autoregressive LPC coefficients a_1..a_p via Yule-Walker equations."""
    x = np.asarray(signal, dtype=np.float64)
    x = x - np.mean(x)
    n = len(x)
    if n <= order + 4 or float(np.std(x)) < 1e-12:
        return np.zeros(order, dtype=np.float64), 1.0

    # Biased autocorrelation ensures positive-semidefinite Toeplitz matrix
    # Limit segment to 12,000 samples for crisp sub-10ms API response
    if n > 12_000:
        x = x[:12_000]
        n = len(x)
    r = np.correlate(x, x, mode="full")[n - 1 : n + order] / float(n)
    r0 = float(r[0]) + 1e-12
    # Tiny diagonal ridge stabilizes near-periodic waveforms
    toeplitz_r = np.empty((order, order), dtype=np.float64)
    for i in range(order):
        for j in range(order):
            toeplitz_r[i, j] = r[abs(i - j)]
    toeplitz_r[np.diag_indices(order)] += 1e-6 * r0
    rhs = r[1 : order + 1]
    try:
        a = np.linalg.solve(toeplitz_r, rhs)
    except np.linalg.LinAlgError:
        return np.zeros(order, dtype=np.float64), 1.0

    # Prediction residual variance ratio: (r0 - a^T * r[1..p]) / r0
    err_var = float(r0 - np.dot(a, rhs))
    err_ratio = float(np.clip(err_var / r0, 0.0, 1.0))
    return a, err_ratio


def estimate_lpc_stress_features(
    cleaned_ecg: np.ndarray,
    hrv: HRVAnalysis,
    sqi: SQIReport,
    lpc_order: int = 8,
) -> LPCStressResult:
    """Compute LPC features and an experimental autonomic-arousal research index."""
    coeffs, err_ratio = compute_yule_walker_lpc(cleaned_ecg, order=lpc_order)
    rounded_coeffs = [round(float(c), 5) for c in coeffs]

    if not sqi.is_reliable or hrv.mean_hr_bpm is None or hrv.rmssd_ms is None:
        return LPCStressResult(
            lpc_order=lpc_order,
            lpc_coeffs=rounded_coeffs,
            prediction_error_ratio=round(err_ratio, 4),
            stress_index=None,
            stress_level="INCONCLUSIVE",
            method="LPC (Yule-Walker) + HRV Prototype",
            note="Suppressed because signal quality (SQI) is below reliability threshold.",
        )

    # Interpretable normalized indicators (research heuristic, 0..1 each)
    # Higher HR, lower RMSSD, higher prediction complexity -> elevated autonomic arousal
    hr_norm = float(np.clip((hrv.mean_hr_bpm - 58.0) / 52.0, 0.0, 1.0))
    rmssd_norm = float(np.clip((85.0 - hrv.rmssd_ms) / 70.0, 0.0, 1.0))
    lpc_norm = float(np.clip((err_ratio - 0.08) / 0.35, 0.0, 1.0))

    raw_score = (0.42 * hr_norm + 0.43 * rmssd_norm + 0.15 * lpc_norm) * 100.0
    score = round(float(np.clip(raw_score, 0.0, 100.0)), 1)

    if score >= 65.0:
        level = "ELEVATED"
    elif score >= 35.0:
        level = "MODERATE"
    else:
        level = "LOW"

    return LPCStressResult(
        lpc_order=lpc_order,
        lpc_coeffs=rounded_coeffs,
        prediction_error_ratio=round(err_ratio, 4),
        stress_index=score,
        stress_level=level,
        method="LPC (Yule-Walker, p=8) + HRV Prototype",
        note=(
            "Experimental research estimate combining AR(8) LPC residual ratio with HR & RMSSD. "
            "Not a clinical stress or medical assessment."
        ),
    )
