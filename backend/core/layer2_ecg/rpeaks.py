"""Time-domain R-peak detection, polarity handling, and beat morphology extraction."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy.signal import find_peaks


@dataclass
class RPeakResult:
    r_peaks: np.ndarray            # Sample indices of detected R-peaks
    r_peak_times_s: np.ndarray     # Timestamps of detected R-peaks (s)
    r_amplitudes: np.ndarray       # Amplitudes on cleaned ECG
    secondary_peaks: np.ndarray    # Independent detector peaks (for bSQI agreement)
    polarity_inverted: bool
    median_beat_time_ms: np.ndarray
    median_beat_voltage: np.ndarray
    mean_beat_correlation: float
    qrs_width_ms_est: float
    detector_name: str


def _moving_average(x: np.ndarray, window: int) -> np.ndarray:
    if window <= 1:
        return x.copy()
    kernel = np.ones(window, dtype=np.float64) / float(window)
    return np.convolve(x, kernel, mode="same")


def _detect_pan_tompkins(qrs_band: np.ndarray, cleaned: np.ndarray, fs: float) -> np.ndarray:
    """Pan-Tompkins-inspired QRS detector with adaptive thresholding and refinement."""
    if len(qrs_band) < int(fs * 0.5):
        return np.array([], dtype=np.int64)

    # 1. Derivative (5-point slope emphasis)
    deriv = np.gradient(qrs_band) * fs
    # 2. Squaring
    squared = deriv ** 2
    # 3. Moving window integration (~150 ms)
    mwi_win = max(3, int(round(0.15 * fs)))
    integrated = _moving_average(squared, mwi_win)

    # Robust adaptive threshold based on integrated energy envelope
    noise_floor = float(np.percentile(integrated, 40))
    peak_level = float(np.percentile(integrated, 98.5))
    if peak_level <= noise_floor + 1e-18:
        return np.array([], dtype=np.int64)

    threshold = noise_floor + 0.25 * (peak_level - noise_floor)
    refractory = max(1, int(round(0.24 * fs)))  # ~250 bpm physiological ceiling

    candidates, props = find_peaks(
        integrated,
        height=threshold,
        distance=refractory,
        prominence=0.15 * (peak_level - noise_floor),
    )
    if len(candidates) == 0:
        return np.array([], dtype=np.int64)

    # Refine each candidate to the local absolute extremum on the cleaned ECG (+/- 90 ms)
    search_rad = max(2, int(round(0.09 * fs)))
    refined: list[int] = []
    n = len(cleaned)
    for c in candidates:
        lo = max(0, int(c) - search_rad)
        hi = min(n, int(c) + search_rad + 1)
        local_idx = lo + int(np.argmax(np.abs(cleaned[lo:hi])))
        if not refined or local_idx - refined[-1] >= refractory:
            refined.append(local_idx)
        else:
            # Keep whichever peak has stronger cleaned magnitude
            if abs(cleaned[local_idx]) > abs(cleaned[refined[-1]]):
                refined[-1] = local_idx

    return np.asarray(refined, dtype=np.int64)


def _detect_secondary_peaks(cleaned: np.ndarray, fs: float, inverted: bool) -> np.ndarray:
    """Independent amplitude-prominence detector used to compute dual-detector bSQI."""
    if len(cleaned) < int(fs * 0.5):
        return np.array([], dtype=np.int64)
    sig = -cleaned if inverted else cleaned
    mad = float(np.median(np.abs(sig - np.median(sig)))) * 1.4826 + 1e-12
    refractory = max(1, int(round(0.24 * fs)))
    peaks, _ = find_peaks(
        sig,
        height=max(float(np.percentile(sig, 96)) * 0.45, 2.5 * mad),
        distance=refractory,
        prominence=2.0 * mad,
    )
    return peaks.astype(np.int64)


def _extract_median_beat(
    cleaned: np.ndarray, r_peaks: np.ndarray, fs: float
) -> tuple[np.ndarray, np.ndarray, float, float]:
    """Build median aligned heartbeat template, beat correlation, and QRS width estimate."""
    pre = int(round(0.25 * fs))
    post = int(round(0.40 * fs))
    win_len = pre + post
    time_ms = (np.arange(win_len, dtype=np.float64) - pre) / fs * 1000.0

    beats = [
        cleaned[p - pre : p + post]
        for p in r_peaks
        if p - pre >= 0 and p + post <= len(cleaned)
    ]
    if len(beats) < 2:
        return time_ms, np.zeros(win_len, dtype=np.float64), 0.0, 0.0

    beat_mat = np.vstack(beats)
    template = np.median(beat_mat, axis=0)
    t_std = float(np.std(template)) + 1e-12
    t_norm = (template - np.mean(template)) / t_std

    corrs: list[float] = []
    for b in beat_mat:
        b_std = float(np.std(b)) + 1e-12
        b_norm = (b - np.mean(b)) / b_std
        corrs.append(float(np.dot(b_norm, t_norm) / win_len))
    mean_corr = float(np.clip(np.median(corrs), -1.0, 1.0))

    # Estimate QRS width as contiguous span around R-peak above 25% of peak height
    peak_val = float(abs(template[pre])) + 1e-12
    qrs_half = int(round(0.10 * fs))
    local = np.abs(template[max(0, pre - qrs_half) : min(win_len, pre + qrs_half + 1)])
    center = min(pre, qrs_half)
    thresh = 0.20 * peak_val
    left = center
    while left > 0 and local[left] >= thresh:
        left -= 1
    right = center
    while right < len(local) - 1 and local[right] >= thresh:
        right += 1
    qrs_width_ms = float((right - left) / fs * 1000.0)
    return time_ms, template, round(mean_corr, 4), round(qrs_width_ms, 1)


def detect_r_peaks(cleaned: np.ndarray, qrs_band: np.ndarray, fs: float) -> RPeakResult:
    """Detect R-peaks, check lead polarity, and compute template beat morphology."""
    c = np.asarray(cleaned, dtype=np.float64)
    q = np.asarray(qrs_band, dtype=np.float64)

    peaks = _detect_pan_tompkins(q, c, fs)
    polarity_inverted = False
    if len(peaks) >= 2:
        med_amp = float(np.median(c[peaks]))
        if med_amp < 0:
            polarity_inverted = True

    sec_peaks = _detect_secondary_peaks(c, fs, inverted=polarity_inverted)
    t_ms, template, mean_corr, qrs_ms = _extract_median_beat(c, peaks, fs)

    return RPeakResult(
        r_peaks=peaks,
        r_peak_times_s=peaks.astype(np.float64) / fs,
        r_amplitudes=c[peaks] if len(peaks) else np.array([], dtype=np.float64),
        secondary_peaks=sec_peaks,
        polarity_inverted=polarity_inverted,
        median_beat_time_ms=t_ms,
        median_beat_voltage=template,
        mean_beat_correlation=mean_corr,
        qrs_width_ms_est=qrs_ms,
        detector_name="Pan-Tompkins Adaptive + Local Refinement",
    )
