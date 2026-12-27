"""Noise and artifact analysis for ECG recordings."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass
class NoiseAnalysis:
    snr_db: float
    baseline_wander_ratio: float
    powerline_ratio: float
    powerline_freq_hz: float | None
    emg_high_freq_ratio: float
    flatline_ratio: float
    clipping_ratio: float
    motion_burst_ratio: float
    raw_rms: float
    noise_rms: float
    noise_level: str  # LOW | MODERATE | HIGH | SEVERE
    warnings: list[str]


def analyze_noise(
    raw: np.ndarray,
    cleaned: np.ndarray,
    baseline_estimate: np.ndarray,
    fs: float,
    band_power_ratios: dict[str, float],
    powerline_50_ratio: float,
    powerline_60_ratio: float,
    detected_powerline_hz: float | None,
) -> NoiseAnalysis:
    """Quantify baseline wander, power-line, EMG, clipping, flatline, and motion artifacts."""
    r = np.asarray(raw, dtype=np.float64)
    c = np.asarray(cleaned, dtype=np.float64)
    r_centered = r - np.median(r)

    # Estimated noise residual = centered raw - cleaned diagnostic ECG
    residual = r_centered - c
    signal_power = float(np.mean(c ** 2)) + 1e-18
    noise_power = float(np.mean(residual ** 2)) + 1e-18
    snr_db = float(10.0 * np.log10(signal_power / noise_power))
    snr_db = float(np.clip(snr_db, -30.0, 60.0))

    raw_rms = float(np.sqrt(np.mean(r_centered ** 2)))
    noise_rms = float(np.sqrt(noise_power))

    # Flatline / lead-off detection via tiny sample-to-sample derivative
    diff = np.abs(np.diff(r))
    scale = float(np.percentile(np.abs(r_centered), 99)) + 1e-12
    flat_thresh = max(1e-7, scale * 1e-4)
    win = max(5, int(round(0.1 * fs)))
    if len(diff) >= win:
        is_flat = diff <= flat_thresh
        kernel = np.ones(win, dtype=np.float64) / win
        flat_conv = np.convolve(is_flat.astype(np.float64), kernel, mode="same")
        flatline_ratio = float(np.mean(flat_conv >= 0.95))
    else:
        flatline_ratio = float(np.mean(diff <= flat_thresh)) if len(diff) else 1.0

    # Clipping / ADC saturation detection (repeated min/max extreme values)
    r_min, r_max = float(np.min(r)), float(np.max(r))
    span = r_max - r_min
    if span > 1e-12:
        tol = span * 0.002
        near_ext = (r <= r_min + tol) | (r >= r_max - tol)
        # Only count as clipping if >= 1% of samples pin at exact rail with low variance
        pinned_runs = (np.abs(np.diff(r)) <= flat_thresh) & (near_ext[:-1] | near_ext[1:])
        clipping_ratio = float(np.mean(pinned_runs))
    else:
        clipping_ratio = 0.0

    # Motion artifact burst ratio (windows whose RMS exceeds 3.5x median window RMS)
    seg_len = max(10, int(round(0.5 * fs)))
    n_segs = len(c) // seg_len
    if n_segs >= 4:
        trimmed = c[: n_segs * seg_len].reshape(n_segs, seg_len)
        seg_rms = np.sqrt(np.mean(trimmed ** 2, axis=1))
        med_rms = float(np.median(seg_rms)) + 1e-12
        motion_burst_ratio = float(np.mean(seg_rms > 3.5 * med_rms))
    else:
        motion_burst_ratio = 0.0

    bw_ratio = float(band_power_ratios.get("baseline_wander", 0.0))
    emg_ratio = float(band_power_ratios.get("emg_high_freq", 0.0))
    pli_ratio = float(max(powerline_50_ratio, powerline_60_ratio))

    warnings: list[str] = []
    if flatline_ratio > 0.05:
        warnings.append(f"Flatline / possible lead-off detected ({flatline_ratio * 100:.1f}% of recording).")
    if clipping_ratio > 0.01:
        warnings.append(f"Signal clipping / saturation detected ({clipping_ratio * 100:.1f}% of samples).")
    if bw_ratio > 0.25:
        warnings.append(f"Elevated baseline wander (<0.5 Hz accounts for {bw_ratio * 100:.1f}% of raw power).")
    if detected_powerline_hz is not None or pli_ratio > 0.08:
        freq_lbl = f"{detected_powerline_hz:.0f} Hz" if detected_powerline_hz else "50/60 Hz"
        warnings.append(f"Significant power-line interference detected ({freq_lbl}, {pli_ratio * 100:.1f}% raw power).")
    if emg_ratio > 0.20:
        warnings.append(f"High-frequency EMG / muscle artifact detected ({emg_ratio * 100:.1f}% raw power).")
    if motion_burst_ratio > 0.12:
        warnings.append(f"Intermittent motion artifact bursts ({motion_burst_ratio * 100:.1f}% of 0.5 s windows).")

    # Categorical noise severity
    if flatline_ratio > 0.30 or clipping_ratio > 0.10 or snr_db < -2.0:
        level = "SEVERE"
    elif snr_db < 3.0 or bw_ratio > 0.45 or emg_ratio > 0.35 or motion_burst_ratio > 0.25:
        level = "HIGH"
    elif snr_db < 10.0 or len(warnings) >= 1:
        level = "MODERATE"
    else:
        level = "LOW"

    return NoiseAnalysis(
        snr_db=round(snr_db, 2),
        baseline_wander_ratio=round(bw_ratio, 4),
        powerline_ratio=round(pli_ratio, 4),
        powerline_freq_hz=detected_powerline_hz,
        emg_high_freq_ratio=round(emg_ratio, 4),
        flatline_ratio=round(flatline_ratio, 4),
        clipping_ratio=round(clipping_ratio, 4),
        motion_burst_ratio=round(motion_burst_ratio, 4),
        raw_rms=round(raw_rms, 6),
        noise_rms=round(noise_rms, 6),
        noise_level=level,
        warnings=warnings,
    )
