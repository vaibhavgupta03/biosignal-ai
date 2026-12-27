"""Unified feature extraction vector from Layer 1 (SDFT) + Layer 2 (ECG) outputs."""

from __future__ import annotations

from ..layer1_dsp.spectral import SpectralAnalysis
from .hrv import HRVAnalysis
from .noise import NoiseAnalysis
from .rpeaks import RPeakResult
from .sqi import SQIReport


def extract_feature_dict(
    spectral: SpectralAnalysis,
    noise: NoiseAnalysis,
    rpeaks: RPeakResult,
    hrv: HRVAnalysis,
    sqi: SQIReport,
) -> dict[str, float]:
    """Assemble a numeric, ML-ready feature dictionary combining DSP + ECG metrics."""
    return {
        "mean_hr_bpm": float(hrv.mean_hr_bpm or 0.0),
        "hr_std_bpm": float(hrv.hr_std_bpm or 0.0),
        "mean_rr_ms": float(hrv.mean_rr_ms or 0.0),
        "sdnn_ms": float(hrv.sdnn_ms or 0.0),
        "rmssd_ms": float(hrv.rmssd_ms or 0.0),
        "pnn50_pct": float(hrv.pnn50_pct or 0.0),
        "cv_rr": float(hrv.cv_rr or 0.0),
        "outlier_rr_ratio": float(hrv.outlier_rr_ratio),
        "qrs_width_ms_est": float(rpeaks.qrs_width_ms_est),
        "mean_beat_correlation": float(rpeaks.mean_beat_correlation),
        "dominant_freq_hz": float(spectral.dominant_freq_hz),
        "spectral_centroid_hz": float(spectral.spectral_centroid_hz),
        "spectral_entropy": float(spectral.spectral_entropy),
        "qrs_band_ratio": float(spectral.band_power_ratios.get("qrs_core", 0.0)),
        "baseline_wander_ratio": float(noise.baseline_wander_ratio),
        "powerline_ratio": float(noise.powerline_ratio),
        "emg_high_freq_ratio": float(noise.emg_high_freq_ratio),
        "snr_db": float(noise.snr_db),
        "sqi_score": float(sqi.overall_score),
        "b_sqi": float(sqi.b_sqi),
        "k_sqi": float(sqi.k_sqi),
        "sdft_innovation_rms": float(spectral.sdft_innovation_rms),
    }
