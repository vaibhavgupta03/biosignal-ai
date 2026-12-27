"""Layer 1 ECG preprocessing filters (zero-phase Butterworth, notch, baseline wander)."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy.signal import butter, filtfilt, iirnotch, medfilt


@dataclass
class FilterResult:
    """Intermediate and final waveforms from ECG preprocessing."""

    raw: np.ndarray
    dc_removed: np.ndarray
    baseline_estimate: np.ndarray
    notch_filtered: np.ndarray
    cleaned: np.ndarray
    qrs_band: np.ndarray
    powerline_removed_hz: float | None
    applied_steps: list[str]


def remove_dc(signal: np.ndarray) -> np.ndarray:
    x = np.asarray(signal, dtype=np.float64)
    return x - np.median(x)


def estimate_baseline_wander(signal: np.ndarray, fs: float) -> np.ndarray:
    """Estimate slow baseline drift (< 0.5 Hz) using dual median smoothing."""
    x = np.asarray(signal, dtype=np.float64)
    # 200 ms removes QRS complexes; 600 ms removes T waves (de Chazal et al.)
    w1 = max(3, int(round(0.2 * fs)) | 1)
    w2 = max(5, int(round(0.6 * fs)) | 1)
    if len(x) < w2 + 2:
        # Fallback to constant mean for very short snippets
        return np.full_like(x, float(np.mean(x)))
    stage1 = medfilt(x, kernel_size=w1)
    return medfilt(stage1, kernel_size=w2)


def detect_powerline_frequency(signal: np.ndarray, fs: float) -> float | None:
    """Detect whether 50 Hz or 60 Hz power-line interference dominates."""
    x = np.asarray(signal, dtype=np.float64)
    nyq = fs / 2.0
    if nyq <= 52.0 or len(x) < int(fs * 0.5):
        return None

    win = np.hanning(len(x))
    spec = np.abs(np.fft.rfft((x - np.mean(x)) * win)) ** 2
    freqs = np.fft.rfftfreq(len(x), d=1.0 / fs)

    def local_snr(target_hz: float) -> float:
        if target_hz >= nyq - 1.0:
            return 0.0
        tone_mask = (freqs >= target_hz - 1.0) & (freqs <= target_hz + 1.0)
        bg_mask = (
            ((freqs >= target_hz - 6.0) & (freqs < target_hz - 2.0))
            | ((freqs > target_hz + 2.0) & (freqs <= target_hz + 6.0))
        )
        if not np.any(tone_mask) or not np.any(bg_mask):
            return 0.0
        tone_peak = float(np.max(spec[tone_mask]))
        bg_med = float(np.median(spec[bg_mask])) + 1e-18
        return tone_peak / bg_med

    snr_50 = local_snr(50.0)
    snr_60 = local_snr(60.0)
    threshold = 8.0  # Strong tonal peak relative to adjacent noise floor
    if max(snr_50, snr_60) < threshold:
        return None
    return 50.0 if snr_50 >= snr_60 else 60.0


def apply_notch_filter(signal: np.ndarray, fs: float, freq_hz: float, q: float = 30.0) -> np.ndarray:
    """Zero-phase IIR notch filter for power-line interference (and safe Nyquist check)."""
    x = np.asarray(signal, dtype=np.float64)
    if freq_hz <= 0 or freq_hz >= fs / 2.0 or len(x) < 18:
        return x.copy()
    b, a = iirnotch(w0=freq_hz, Q=q, fs=fs)
    padlen = min(3 * max(len(a), len(b)), len(x) - 1)
    return filtfilt(b, a, x, padlen=padlen)


def apply_bandpass_filter(
    signal: np.ndarray,
    fs: float,
    low_hz: float = 0.5,
    high_hz: float = 40.0,
    order: int = 3,
) -> np.ndarray:
    """Zero-phase Butterworth bandpass filter safe for short or low-fs recordings."""
    x = np.asarray(signal, dtype=np.float64)
    nyq = fs / 2.0
    lo = max(0.05, min(low_hz, nyq * 0.4))
    hi = min(high_hz, nyq * 0.92)
    if hi <= lo or len(x) < 24:
        return x.copy()
    b, a = butter(order, [lo / nyq, hi / nyq], btype="band")
    padlen = min(3 * max(len(a), len(b)), len(x) - 1)
    return filtfilt(b, a, x, padlen=padlen)


def preprocess_ecg(
    signal: np.ndarray,
    fs: float,
    low_hz: float = 0.5,
    high_hz: float = 40.0,
    powerline_freq: float | None = 50.0,
    auto_detect_powerline: bool = True,
    notch_q: float = 30.0,
) -> FilterResult:
    """Run full Layer 1 ECG preprocessing cascade."""
    raw = np.asarray(signal, dtype=np.float64)
    steps: list[str] = []

    dc_removed = remove_dc(raw)
    steps.append("DC offset removal (median subtraction)")

    baseline_est = estimate_baseline_wander(dc_removed, fs)
    detrended = dc_removed - baseline_est
    steps.append("Baseline wander estimation (dual median filter 200ms/600ms)")

    detected_pli = detect_powerline_frequency(raw, fs) if auto_detect_powerline else None
    notch_target = detected_pli if auto_detect_powerline else powerline_freq
    if notch_target is not None and notch_target < fs / 2.0:
        notch_filtered = apply_notch_filter(detrended, fs, notch_target, q=notch_q)
        steps.append(f"Zero-phase IIR notch filter at {notch_target:.0f} Hz (Q={notch_q:.0f})")
        # Also remove second harmonic if inside Nyquist (e.g., 100 Hz / 120 Hz)
        if 2.0 * notch_target < fs / 2.0 - 2.0:
            notch_filtered = apply_notch_filter(notch_filtered, fs, 2.0 * notch_target, q=notch_q)
            steps.append(f"Harmonic notch filter at {2.0 * notch_target:.0f} Hz")
    else:
        notch_filtered = detrended.copy()
        notch_target = None

    cleaned = apply_bandpass_filter(notch_filtered, fs, low_hz=low_hz, high_hz=high_hz, order=3)
    steps.append(f"Zero-phase 3rd-order Butterworth bandpass ({low_hz:.2f}-{min(high_hz, fs*0.46):.2f} Hz)")

    qrs_band = apply_bandpass_filter(notch_filtered, fs, low_hz=5.0, high_hz=15.0, order=3)
    steps.append("QRS-emphasis bandpass filter (5.0-15.0 Hz)")

    return FilterResult(
        raw=raw,
        dc_removed=dc_removed,
        baseline_estimate=baseline_est,
        notch_filtered=notch_filtered,
        cleaned=cleaned,
        qrs_band=qrs_band,
        powerline_removed_hz=notch_target,
        applied_steps=steps,
    )
