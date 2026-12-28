"""End-to-end ECG Analysis Pipeline orchestrating Layer 1, Layer 2, and Layer 3."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any
import numpy as np

from .layer1_dsp.filters import preprocess_ecg
from .layer1_dsp.spectral import analyze_spectrum
from .layer2_ecg.features import extract_feature_dict
from .layer2_ecg.hrv import analyze_hr_and_rr
from .layer2_ecg.noise import analyze_noise
from .layer2_ecg.rpeaks import detect_r_peaks
from .layer2_ecg.sqi import assess_signal_quality
from .layer2_ecg.validation import validate_rpeaks
from .layer3_screening.classifier import screen_ecg_patterns
from .layer3_screening.lpc_stress import estimate_lpc_stress_features
from ..config import settings


def _downsample(arr: np.ndarray, max_points: int) -> tuple[np.ndarray, np.ndarray]:
    """Return index array and downsampled values preserving peaks for display."""
    n = len(arr)
    if n <= max_points:
        idx = np.arange(n, dtype=np.int64)
        return idx, arr
    # Min/max bucket downsampling preserves sharp QRS spikes in ECG plots!
    buckets = max(1, max_points // 2)
    edges = np.linspace(0, n, buckets + 1, dtype=int)
    chosen: list[int] = []
    for i in range(buckets):
        lo, hi = int(edges[i]), int(edges[i + 1])
        if hi <= lo:
            continue
        seg = arr[lo:hi]
        i_min = lo + int(np.argmin(seg))
        i_max = lo + int(np.argmax(seg))
        if i_min <= i_max:
            chosen.extend([i_min, i_max])
        else:
            chosen.extend([i_max, i_min])
    idx = np.asarray(sorted(set(chosen)), dtype=np.int64)
    return idx, arr[idx]


def run_ecg_analysis(
    signal: np.ndarray,
    fs: float,
    filename: str = "recording.csv",
    lead_name: str = "ecg",
    inferred_fs: bool = False,
    nan_interpolated_count: int = 0,
    low_hz: float | None = None,
    high_hz: float | None = None,
    powerline_freq: float | None = None,
    auto_detect_powerline: bool = True,
    max_preview_points: int | None = None,
    reference_rpeaks: list[int] | None = None,
    dataset_source: str | None = None,
) -> dict[str, Any]:
    """Execute the full BioSignal AI proposed architecture on one ECG recording."""
    raw = np.asarray(signal, dtype=np.float64)
    duration_s = float(len(raw) / fs)
    lo = low_hz if low_hz is not None else settings.dsp.bandpass_low_hz
    hi = high_hz if high_hz is not None else settings.dsp.bandpass_high_hz
    pli_cfg = powerline_freq if powerline_freq is not None else settings.dsp.powerline_freq
    preview_cap = max_preview_points or settings.max_preview_points

    # 1. Preprocessing (DC removal, baseline wander, notch, bandpass, QRS band)
    filt = preprocess_ecg(
        raw,
        fs=fs,
        low_hz=lo,
        high_hz=hi,
        powerline_freq=pli_cfg,
        auto_detect_powerline=auto_detect_powerline,
        notch_q=settings.dsp.notch_q,
    )

    # 2. Layer 1 — Hermitian-symmetric Observer-Based Sliding DFT (oSDFT) & spectral estimation
    spectral = analyze_spectrum(
        raw_signal=filt.raw,
        cleaned_signal=filt.cleaned,
        fs=fs,
        window_sec=settings.dsp.sdft_window_sec,
        tracked_freqs=settings.dsp.sdft_tracked_freqs,
    )

    # 3. Noise & Artifact Analysis
    noise = analyze_noise(
        raw=filt.raw,
        cleaned=filt.cleaned,
        baseline_estimate=filt.baseline_estimate,
        fs=fs,
        band_power_ratios=spectral.band_power_ratios,
        powerline_50_ratio=spectral.powerline_50_ratio,
        powerline_60_ratio=spectral.powerline_60_ratio,
        detected_powerline_hz=filt.powerline_removed_hz,
    )

    # 4. Layer 2 — R-peak detection & morphology
    rpeaks = detect_r_peaks(cleaned=filt.cleaned, qrs_band=filt.qrs_band, fs=fs)

    # 5. Layer 2 — Heart Rate & RR interval / HRV analysis
    hrv = analyze_hr_and_rr(r_peak_times_s=rpeaks.r_peak_times_s, recording_duration_s=duration_s)

    # 6. Layer 2 — Signal Quality Assessment (SQI)
    sqi = assess_signal_quality(
        cleaned=filt.cleaned,
        fs=fs,
        band_power_ratios=spectral.band_power_ratios,
        noise=noise,
        rpeaks=rpeaks,
    )

    # 7. Unified Feature Extraction
    features = extract_feature_dict(spectral=spectral, noise=noise, rpeaks=rpeaks, hrv=hrv, sqi=sqi)

    # 8. Layer 3 — Quality-gated Research Pattern Screening & LPC+HRV Prototype
    screening = screen_ecg_patterns(hrv=hrv, rpeaks=rpeaks, sqi=sqi)
    lpc_stress = estimate_lpc_stress_features(cleaned_ecg=filt.cleaned, hrv=hrv, sqi=sqi)

    # 9. Optional AAMI EC57 validation against reference annotations (e.g., MIT-BIH)
    rpeak_validation = (
        validate_rpeaks(rpeaks.r_peaks, reference_rpeaks, fs=fs, tolerance_ms=150.0).to_dict()
        if reference_rpeaks is not None and len(reference_rpeaks) > 0
        else None
    )
    sec_idx = rpeaks.secondary_peaks
    sec_times = [round(float(i / fs), 4) for i in sec_idx]
    sec_amps = [round(float(filt.cleaned[i]), 5) for i in sec_idx]
    ref_times = (
        [round(float(i / fs), 4) for i in reference_rpeaks if 0 <= i < len(filt.cleaned)]
        if reference_rpeaks is not None
        else None
    )
    ref_amps = (
        [round(float(filt.cleaned[i]), 5) for i in reference_rpeaks if 0 <= i < len(filt.cleaned)]
        if reference_rpeaks is not None
        else None
    )

    # Peak-preserving waveform downsampling for API responses / frontend plots
    ds_idx, _ = _downsample(filt.cleaned, preview_cap)
    t_ds = np.round(ds_idx.astype(np.float64) / fs, 5)

    return {
        "id": str(uuid.uuid4()),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "metadata": {
            "filename": filename,
            "lead_name": lead_name,
            "fs": round(float(fs), 3),
            "inferred_fs": inferred_fs,
            "sample_count": int(len(raw)),
            "duration_s": round(duration_s, 3),
            "nan_interpolated_count": int(nan_interpolated_count),
            "preview_points": int(len(ds_idx)),
            "dataset_source": dataset_source,
        },
        "preprocessing": {
            "bandpass_low_hz": lo,
            "bandpass_high_hz": hi,
            "powerline_removed_hz": filt.powerline_removed_hz,
            "applied_steps": filt.applied_steps,
        },
        "waveforms": {
            "time_s": t_ds.tolist(),
            "raw": [round(float(v), 5) for v in filt.raw[ds_idx]],
            "baseline": [round(float(v), 5) for v in filt.baseline_estimate[ds_idx]],
            "cleaned": [round(float(v), 5) for v in filt.cleaned[ds_idx]],
            "qrs_band": [round(float(v), 5) for v in filt.qrs_band[ds_idx]],
        },
        "spectral": {
            "freqs_hz": [round(float(v), 4) for v in spectral.freqs_hz],
            "fft_amplitude": [round(float(v), 6) for v in spectral.fft_amplitude],
            "sdft_amplitude": [round(float(v), 6) for v in spectral.sdft_amplitude],
            "welch_freqs_hz": [round(float(v), 4) for v in spectral.welch_freqs_hz],
            "welch_psd": [round(float(v), 8) for v in spectral.welch_psd],
            "dominant_freq_hz": round(spectral.dominant_freq_hz, 3),
            "spectral_centroid_hz": round(spectral.spectral_centroid_hz, 3),
            "spectral_entropy": round(spectral.spectral_entropy, 4),
            "band_power_ratios": {k: round(float(v), 4) for k, v in spectral.band_power_ratios.items()},
            "powerline_50_ratio": round(spectral.powerline_50_ratio, 4),
            "powerline_60_ratio": round(spectral.powerline_60_ratio, 4),
            "sdft_freqs_tracked": spectral.sdft_freqs_tracked,
            "sdft_time_s": spectral.sdft_time_s,
            "sdft_band_envelope": spectral.sdft_band_envelope,
            "sdft_innovation_rms": round(spectral.sdft_innovation_rms, 6),
        },
        "noise": {
            "snr_db": noise.snr_db,
            "baseline_wander_ratio": noise.baseline_wander_ratio,
            "powerline_ratio": noise.powerline_ratio,
            "powerline_freq_hz": noise.powerline_freq_hz,
            "emg_high_freq_ratio": noise.emg_high_freq_ratio,
            "flatline_ratio": noise.flatline_ratio,
            "clipping_ratio": noise.clipping_ratio,
            "motion_burst_ratio": noise.motion_burst_ratio,
            "raw_rms": noise.raw_rms,
            "noise_rms": noise.noise_rms,
            "noise_level": noise.noise_level,
            "warnings": noise.warnings,
        },
        "rpeaks": {
            "detector_name": rpeaks.detector_name,
            "indices": [int(i) for i in rpeaks.r_peaks],
            "times_s": [round(float(v), 4) for v in rpeaks.r_peak_times_s],
            "amplitudes": [round(float(v), 5) for v in rpeaks.r_amplitudes],
            "secondary_times_s": sec_times,
            "secondary_amplitudes": sec_amps,
            "reference_times_s": ref_times,
            "reference_amplitudes": ref_amps,
            "validation": rpeak_validation,
            "polarity_inverted": rpeaks.polarity_inverted,
            "mean_beat_correlation": rpeaks.mean_beat_correlation,
            "qrs_width_ms_est": rpeaks.qrs_width_ms_est,
            "median_beat_time_ms": [round(float(v), 2) for v in rpeaks.median_beat_time_ms],
            "median_beat_voltage": [round(float(v), 5) for v in rpeaks.median_beat_voltage],
        },
        "hrv": {
            "beat_count": hrv.beat_count,
            "mean_hr_bpm": hrv.mean_hr_bpm,
            "median_hr_bpm": hrv.median_hr_bpm,
            "min_hr_bpm": hrv.min_hr_bpm,
            "max_hr_bpm": hrv.max_hr_bpm,
            "hr_std_bpm": hrv.hr_std_bpm,
            "rr_raw_ms": hrv.rr_raw_ms,
            "rr_clean_ms": hrv.rr_clean_ms,
            "rr_times_s": hrv.rr_times_s,
            "hr_series_bpm": hrv.hr_series_bpm,
            "outlier_rr_count": hrv.outlier_rr_count,
            "outlier_rr_ratio": hrv.outlier_rr_ratio,
            "mean_rr_ms": hrv.mean_rr_ms,
            "sdnn_ms": hrv.sdnn_ms,
            "rmssd_ms": hrv.rmssd_ms,
            "pnn50_pct": hrv.pnn50_pct,
            "pnn20_pct": hrv.pnn20_pct,
            "cv_rr": hrv.cv_rr,
            "sd1_ms": hrv.sd1_ms,
            "sd2_ms": hrv.sd2_ms,
            "sd1_sd2_ratio": hrv.sd1_sd2_ratio,
            "freq_domain_valid": hrv.freq_domain_valid,
            "vlf_power": hrv.vlf_power,
            "lf_power": hrv.lf_power,
            "hf_power": hrv.hf_power,
            "lf_hf_ratio": hrv.lf_hf_ratio,
        },
        "sqi": {
            "overall_score": sqi.overall_score,
            "grade": sqi.grade,
            "is_reliable": sqi.is_reliable,
            "b_sqi": sqi.b_sqi,
            "p_sqi": sqi.p_sqi,
            "bas_sqi": sqi.bas_sqi,
            "k_sqi": sqi.k_sqi,
            "s_sqi": sqi.s_sqi,
            "morph_sqi": sqi.morph_sqi,
            "reasons": sqi.reasons,
        },
        "features": {k: round(float(v), 6) for k, v in features.items()},
        "lpc_stress": {
            "lpc_order": lpc_stress.lpc_order,
            "lpc_coeffs": lpc_stress.lpc_coeffs,
            "prediction_error_ratio": lpc_stress.prediction_error_ratio,
            "stress_index": lpc_stress.stress_index,
            "stress_level": lpc_stress.stress_level,
            "method": lpc_stress.method,
            "note": lpc_stress.note,
        },
        "screening": {
            "primary_label": screening.primary_label,
            "primary_code": screening.primary_code,
            "primary_confidence": screening.primary_confidence,
            "reliability_gated": screening.reliability_gated,
            "model_version": screening.model_version,
            "disclaimer": screening.disclaimer,
            "findings": [
                {
                    "code": f.code,
                    "label": f.label,
                    "confidence": f.confidence,
                    "severity": f.severity,
                    "rationale": f.rationale,
                }
                for f in screening.findings
            ],
        },
    }
