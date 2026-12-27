"""Spectral estimation, clinical ECG band powers, and Hermitian oSDFT analysis."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy.signal import welch

from .sdft import ResonatorOSDFT, SparseOSDFT, single_sided_amplitude


CLINICAL_ECG_BANDS: dict[str, tuple[float, float]] = {
    "baseline_wander": (0.0, 0.5),
    "low_freq_p_t_wave": (0.5, 5.0),
    "qrs_core": (5.0, 15.0),
    "high_freq_ecg": (15.0, 40.0),
    "emg_high_freq": (40.0, 100.0),
}


@dataclass
class SpectralAnalysis:
    freqs_hz: np.ndarray
    fft_amplitude: np.ndarray
    sdft_amplitude: np.ndarray
    welch_freqs_hz: np.ndarray
    welch_psd: np.ndarray
    dominant_freq_hz: float
    spectral_centroid_hz: float
    spectral_entropy: float
    band_power_ratios: dict[str, float]
    powerline_50_ratio: float
    powerline_60_ratio: float
    sdft_freqs_tracked: list[float]
    sdft_time_s: list[float]
    sdft_band_envelope: dict[str, list[float]]
    sdft_innovation_rms: float


def _band_power(freqs: np.ndarray, psd: np.ndarray, lo: float, hi: float) -> float:
    mask = (freqs >= lo) & (freqs < hi)
    if np.count_nonzero(mask) < 2:
        return float(np.sum(psd[mask]))
    return float(np.trapezoid(psd[mask], freqs[mask]))


def analyze_spectrum(
    raw_signal: np.ndarray,
    cleaned_signal: np.ndarray,
    fs: float,
    window_sec: float = 2.0,
    tracked_freqs: list[float] | None = None,
    max_spectrogram_points: int = 200,
) -> SpectralAnalysis:
    """Compare FFT and Hermitian-symmetric oSDFT spectra and track ECG frequencies."""
    raw = np.asarray(raw_signal, dtype=np.float64)
    clean = np.asarray(cleaned_signal, dtype=np.float64)
    n_total = len(clean)

    # Power-of-two friendly oSDFT window capped for crisp frequency resolution & low latency
    n_win = min(int(round(fs * window_sec)), n_total)
    n_win = max(64, min(n_win, 512))

    # Run Hermitian-symmetric Resonator oSDFT (N/2 + 1 bins for real-valued ECG)
    segment = clean[-n_win:]
    observer = ResonatorOSDFT(n_window=n_win, gain_scale=1.0, hermitian_symmetry=True)
    osdft_out, innovations = observer.process(segment, return_innovations=True)
    final_osdft = osdft_out[-1]
    final_fft = np.fft.rfft(segment)

    freqs = np.fft.rfftfreq(n_win, d=1.0 / fs)
    fft_amp = single_sided_amplitude(final_fft, n_win)
    osdft_amp = single_sided_amplitude(final_osdft, n_win)

    nperseg = min(len(raw), max(64, int(fs * 2.0)))
    w_freqs_raw, w_psd_raw = welch(raw - np.mean(raw), fs=fs, nperseg=nperseg)
    w_freqs_clean, w_psd_clean = welch(clean, fs=fs, nperseg=nperseg)

    total_raw_power = _band_power(w_freqs_raw, w_psd_raw, 0.0, fs / 2.0) + 1e-18
    band_ratios: dict[str, float] = {}
    for name, (lo, hi) in CLINICAL_ECG_BANDS.items():
        if lo >= fs / 2.0:
            band_ratios[name] = 0.0
        else:
            band_ratios[name] = _band_power(w_freqs_raw, w_psd_raw, lo, min(hi, fs / 2.0)) / total_raw_power

    pli_50 = _band_power(w_freqs_raw, w_psd_raw, 48.5, 51.5) / total_raw_power if fs > 104 else 0.0
    pli_60 = _band_power(w_freqs_raw, w_psd_raw, 58.5, 61.5) / total_raw_power if fs > 124 else 0.0

    diag_mask = (w_freqs_clean >= 0.5) & (w_freqs_clean <= min(40.0, fs / 2.0))
    if np.any(diag_mask):
        df = w_freqs_clean[diag_mask]
        dp = w_psd_clean[diag_mask]
        dom_freq = float(df[int(np.argmax(dp))])
        dp_sum = float(np.sum(dp)) + 1e-18
        centroid = float(np.sum(df * dp) / dp_sum)
        p_norm = dp / dp_sum
        p_norm = p_norm[p_norm > 0]
        entropy = float(-np.sum(p_norm * np.log2(p_norm)) / np.log2(max(2, len(df))))
    else:
        dom_freq, centroid, entropy = 0.0, 0.0, 0.0

    target_freqs = tracked_freqs or [0.5, 1.0, 2.0, 5.0, 10.0, 15.0, 20.0, 30.0, 40.0, 50.0, 60.0]
    sparse_targets = [f for f in target_freqs if 0.0 < f < fs / 2.0] or [min(10.0, fs / 4.0)]

    sparse_obs = SparseOSDFT(fs=fs, freqs_hz=sparse_targets, tracking_rate=0.06, include_dc=False)
    sparse_res = sparse_obs.process(raw - np.mean(raw))

    stride = max(1, n_total // max_spectrogram_points)
    idx = np.arange(0, n_total, stride)
    time_s = [round(float(i / fs), 4) for i in idx]
    band_env: dict[str, list[float]] = {
        f"{float(f):g} Hz": [round(float(v), 6) for v in sparse_res.amplitudes[idx, j]]
        for j, f in enumerate(sparse_res.freqs_hz)
    }

    return SpectralAnalysis(
        freqs_hz=freqs,
        fft_amplitude=fft_amp,
        sdft_amplitude=osdft_amp,
        welch_freqs_hz=w_freqs_clean,
        welch_psd=w_psd_clean,
        dominant_freq_hz=dom_freq,
        spectral_centroid_hz=centroid,
        spectral_entropy=entropy,
        band_power_ratios=band_ratios,
        powerline_50_ratio=pli_50,
        powerline_60_ratio=pli_60,
        sdft_freqs_tracked=[float(f) for f in sparse_res.freqs_hz],
        sdft_time_s=time_s,
        sdft_band_envelope=band_env,
        sdft_innovation_rms=float(np.sqrt(np.mean(innovations ** 2))),
    )
