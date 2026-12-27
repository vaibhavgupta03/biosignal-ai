"""Signal Quality Index (SQI) assessment combining time-domain and spectral cues."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy.stats import kurtosis, skew

from .noise import NoiseAnalysis
from .rpeaks import RPeakResult


@dataclass
class SQIReport:
    overall_score: float       # 0 - 100
    grade: str                 # EXCELLENT | GOOD | FAIR | POOR | UNUSABLE
    is_reliable: bool
    b_sqi: float               # Dual R-peak detector agreement (F1, 0-1)
    p_sqi: float               # Relative QRS band energy (5-15 Hz / 5-40 Hz, 0-1)
    bas_sqi: float             # Baseline stability (1 - BW ratio, 0-1)
    k_sqi: float               # Kurtosis (raw value)
    s_sqi: float               # Skewness (raw value)
    morph_sqi: float           # Beat-to-template correlation (0-1)
    reasons: list[str]


def _dual_detector_f1(peaks_a: np.ndarray, peaks_b: np.ndarray, tol_samples: int) -> float:
    if len(peaks_a) == 0 or len(peaks_b) == 0:
        return 0.0
    matched = 0
    j = 0
    for pa in peaks_a:
        while j < len(peaks_b) and peaks_b[j] < pa - tol_samples:
            j += 1
        if j < len(peaks_b) and abs(int(peaks_b[j]) - int(pa)) <= tol_samples:
            matched += 1
            j += 1
    return float(2.0 * matched / (len(peaks_a) + len(peaks_b)))


def assess_signal_quality(
    cleaned: np.ndarray,
    fs: float,
    band_power_ratios: dict[str, float],
    noise: NoiseAnalysis,
    rpeaks: RPeakResult,
) -> SQIReport:
    """Compute composite ECG Signal Quality Index (0-100) and reliability tier."""
    c = np.asarray(cleaned, dtype=np.float64)
    duration_s = len(c) / fs

    # 1. bSQI: dual-detector agreement within 150 ms
    tol = max(2, int(round(0.15 * fs)))
    b_sqi = _dual_detector_f1(rpeaks.r_peaks, rpeaks.secondary_peaks, tol_samples=tol)

    # 2. pSQI: QRS spectral concentration (5-15 Hz vs 5-40 Hz)
    qrs_p = float(band_power_ratios.get("qrs_core", 0.0))
    hi_ecg_p = float(band_power_ratios.get("high_freq_ecg", 0.0))
    p_sqi = float(qrs_p / (qrs_p + hi_ecg_p + 1e-12))
    # Typical clean ECG has pSQI ~ 0.5-0.85
    p_score = float(np.clip((p_sqi - 0.20) / 0.55, 0.0, 1.0))

    # 3. basSQI: baseline stability
    bas_sqi = float(np.clip(1.0 - noise.baseline_wander_ratio, 0.0, 1.0))

    # 4. kSQI & sSQI (higher kurtosis reflects sharp QRS spikes vs Gaussian noise)
    k_val = float(kurtosis(c, fisher=False)) if len(c) >= 8 and np.std(c) > 1e-12 else 0.0
    s_val = float(skew(c)) if len(c) >= 8 and np.std(c) > 1e-12 else 0.0
    k_score = float(np.clip((k_val - 3.0) / 8.0, 0.0, 1.0))

    # 5. Template morphology consistency
    morph_sqi = float(np.clip(rpeaks.mean_beat_correlation, 0.0, 1.0))

    # Weighted composite before artifact penalties
    base_score = (
        0.30 * b_sqi
        + 0.22 * morph_sqi
        + 0.18 * p_score
        + 0.15 * bas_sqi
        + 0.15 * k_score
    ) * 100.0

    # Artifact penalties
    penalty = 0.0
    reasons: list[str] = []

    if noise.flatline_ratio > 0.05:
        p = min(55.0, noise.flatline_ratio * 120.0)
        penalty += p
        reasons.append(f"Flatline/lead-off reduced score by {p:.0f} pts.")
    if noise.clipping_ratio > 0.01:
        p = min(35.0, noise.clipping_ratio * 200.0)
        penalty += p
        reasons.append(f"Signal clipping reduced score by {p:.0f} pts.")
    if noise.emg_high_freq_ratio > 0.20:
        p = min(25.0, (noise.emg_high_freq_ratio - 0.15) * 60.0)
        penalty += p
        reasons.append(f"High-frequency EMG noise reduced score by {p:.0f} pts.")
    if noise.motion_burst_ratio > 0.15:
        p = min(25.0, (noise.motion_burst_ratio - 0.10) * 65.0)
        penalty += p
        reasons.append(f"Motion artifact bursts reduced score by {p:.0f} pts.")
    if len(rpeaks.r_peaks) < max(2, int(duration_s * 0.35)):
        penalty += 30.0
        reasons.append("Too few reliable R-peaks detected for recording duration.")
    if b_sqi < 0.6:
        reasons.append(f"Low inter-detector R-peak agreement (bSQI={b_sqi:.2f}).")
    if morph_sqi >= 0.85 and not reasons:
        reasons.append("Strong beat morphology consistency and clean QRS peaks.")

    score = float(np.clip(base_score - penalty, 0.0, 100.0))

    if score >= 85.0:
        grade = "EXCELLENT"
    elif score >= 70.0:
        grade = "GOOD"
    elif score >= 50.0:
        grade = "FAIR"
    elif score >= 30.0:
        grade = "POOR"
    else:
        grade = "UNUSABLE"

    return SQIReport(
        overall_score=round(score, 1),
        grade=grade,
        is_reliable=bool(score >= 50.0),
        b_sqi=round(b_sqi, 4),
        p_sqi=round(p_sqi, 4),
        bas_sqi=round(bas_sqi, 4),
        k_sqi=round(k_val, 3),
        s_sqi=round(s_val, 3),
        morph_sqi=round(morph_sqi, 4),
        reasons=reasons,
    )
