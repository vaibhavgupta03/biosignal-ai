"""Heart rate (HR), RR interval cleaning, and HRV analysis (time, Poincare, frequency)."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy.interpolate import interp1d
from scipy.signal import welch


@dataclass
class HRVAnalysis:
    beat_count: int
    mean_hr_bpm: float | None
    median_hr_bpm: float | None
    min_hr_bpm: float | None
    max_hr_bpm: float | None
    hr_std_bpm: float | None
    rr_raw_ms: list[float]
    rr_clean_ms: list[float]
    rr_times_s: list[float]
    hr_series_bpm: list[float]
    outlier_rr_count: int
    outlier_rr_ratio: float
    # Time-domain HRV
    mean_rr_ms: float | None
    sdnn_ms: float | None
    rmssd_ms: float | None
    pnn50_pct: float | None
    pnn20_pct: float | None
    cv_rr: float | None
    # Poincare nonlinear geometry
    sd1_ms: float | None
    sd2_ms: float | None
    sd1_sd2_ratio: float | None
    # Frequency-domain HRV
    freq_domain_valid: bool
    vlf_power: float | None
    lf_power: float | None
    hf_power: float | None
    lf_hf_ratio: float | None


def analyze_hr_and_rr(r_peak_times_s: np.ndarray, recording_duration_s: float) -> HRVAnalysis:
    """Compute HR, RR intervals, outlier filtering, and HRV metrics."""
    times = np.asarray(r_peak_times_s, dtype=np.float64)
    beat_count = int(len(times))

    if beat_count < 2:
        return HRVAnalysis(
            beat_count=beat_count,
            mean_hr_bpm=None,
            median_hr_bpm=None,
            min_hr_bpm=None,
            max_hr_bpm=None,
            hr_std_bpm=None,
            rr_raw_ms=[],
            rr_clean_ms=[],
            rr_times_s=[],
            hr_series_bpm=[],
            outlier_rr_count=0,
            outlier_rr_ratio=0.0,
            mean_rr_ms=None,
            sdnn_ms=None,
            rmssd_ms=None,
            pnn50_pct=None,
            pnn20_pct=None,
            cv_rr=None,
            sd1_ms=None,
            sd2_ms=None,
            sd1_sd2_ratio=None,
            freq_domain_valid=False,
            vlf_power=None,
            lf_power=None,
            hf_power=None,
            lf_hf_ratio=None,
        )

    rr_raw = np.diff(times) * 1000.0
    rr_mid_t = 0.5 * (times[:-1] + times[1:])

    # Physiological bounds: 30 - 220 bpm => 272 - 2000 ms
    phys_ok = (rr_raw >= 272.0) & (rr_raw <= 2000.0)
    if np.count_nonzero(phys_ok) >= 3:
        med_rr = float(np.median(rr_raw[phys_ok]))
        mad_rr = float(np.median(np.abs(rr_raw[phys_ok] - med_rr))) * 1.4826
        tol = max(0.35 * med_rr, 3.5 * mad_rr)
        clean_mask = phys_ok & (np.abs(rr_raw - med_rr) <= tol)
    else:
        clean_mask = phys_ok

    rr_clean = rr_raw[clean_mask]
    clean_t = rr_mid_t[clean_mask]
    outlier_count = int(len(rr_raw) - len(rr_clean))
    outlier_ratio = float(outlier_count / max(1, len(rr_raw)))

    # Fall back to physiological subset if cleaning was too aggressive on irregular rhythms (e.g. AFib)
    use_rr = rr_clean if len(rr_clean) >= 2 else rr_raw[phys_ok]
    use_t = clean_t if len(rr_clean) >= 2 else rr_mid_t[phys_ok]
    if len(use_rr) < 2:
        use_rr = rr_raw
        use_t = rr_mid_t

    hr_series = 60000.0 / np.clip(use_rr, 200.0, 3000.0)

    mean_rr = float(np.mean(use_rr))
    sdnn = float(np.std(use_rr, ddof=1)) if len(use_rr) >= 2 else 0.0
    diff_rr = np.diff(use_rr)
    rmssd = float(np.sqrt(np.mean(diff_rr ** 2))) if len(diff_rr) >= 1 else 0.0
    pnn50 = float(np.mean(np.abs(diff_rr) > 50.0) * 100.0) if len(diff_rr) >= 1 else 0.0
    pnn20 = float(np.mean(np.abs(diff_rr) > 20.0) * 100.0) if len(diff_rr) >= 1 else 0.0
    cv_rr = float(sdnn / mean_rr) if mean_rr > 0 else 0.0

    # Poincare geometry
    if len(diff_rr) >= 1:
        sd1 = float(np.sqrt(0.5 * (np.std(diff_rr, ddof=1) ** 2))) if len(diff_rr) >= 2 else float(abs(diff_rr[0]) / np.sqrt(2.0))
        sd2_sq = max(0.0, 2.0 * (sdnn ** 2) - sd1 ** 2)
        sd2 = float(np.sqrt(sd2_sq))
        sd1_sd2 = float(sd1 / sd2) if sd2 > 1e-9 else None
    else:
        sd1 = sd2 = sd1_sd2 = None

    # Frequency-domain HRV (requires >= 30 s tachogram for meaningful LF/HF estimation)
    freq_valid = bool(recording_duration_s >= 30.0 and len(use_t) >= 16)
    vlf_p = lf_p = hf_p = lf_hf = None
    if freq_valid:
        fs_rr = 4.0
        t_uniform = np.arange(use_t[0], use_t[-1], 1.0 / fs_rr)
        if len(t_uniform) >= 64:
            interp_fn = interp1d(use_t, use_rr - np.mean(use_rr), kind="linear", fill_value="extrapolate")
            rr_u = interp_fn(t_uniform)
            f_rr, p_rr = welch(rr_u, fs=fs_rr, nperseg=min(len(rr_u), 256))
            vlf_p = float(np.trapezoid(p_rr[(f_rr >= 0.003) & (f_rr < 0.04)], f_rr[(f_rr >= 0.003) & (f_rr < 0.04)])) if np.count_nonzero((f_rr >= 0.003) & (f_rr < 0.04)) >= 2 else 0.0
            lf_p = float(np.trapezoid(p_rr[(f_rr >= 0.04) & (f_rr < 0.15)], f_rr[(f_rr >= 0.04) & (f_rr < 0.15)])) if np.count_nonzero((f_rr >= 0.04) & (f_rr < 0.15)) >= 2 else 0.0
            hf_p = float(np.trapezoid(p_rr[(f_rr >= 0.15) & (f_rr <= 0.40)], f_rr[(f_rr >= 0.15) & (f_rr <= 0.40)])) if np.count_nonzero((f_rr >= 0.15) & (f_rr <= 0.40)) >= 2 else 0.0
            lf_hf = round(lf_p / hf_p, 3) if hf_p > 1e-12 else None
        else:
            freq_valid = False

    return HRVAnalysis(
        beat_count=beat_count,
        mean_hr_bpm=round(float(np.mean(hr_series)), 2),
        median_hr_bpm=round(float(np.median(hr_series)), 2),
        min_hr_bpm=round(float(np.min(hr_series)), 2),
        max_hr_bpm=round(float(np.max(hr_series)), 2),
        hr_std_bpm=round(float(np.std(hr_series, ddof=1)) if len(hr_series) >= 2 else 0.0, 2),
        rr_raw_ms=[round(float(v), 2) for v in rr_raw],
        rr_clean_ms=[round(float(v), 2) for v in use_rr],
        rr_times_s=[round(float(v), 3) for v in use_t],
        hr_series_bpm=[round(float(v), 2) for v in hr_series],
        outlier_rr_count=outlier_count,
        outlier_rr_ratio=round(outlier_ratio, 4),
        mean_rr_ms=round(mean_rr, 2),
        sdnn_ms=round(sdnn, 2),
        rmssd_ms=round(rmssd, 2),
        pnn50_pct=round(pnn50, 2),
        pnn20_pct=round(pnn20, 2),
        cv_rr=round(cv_rr, 4),
        sd1_ms=round(sd1, 2) if sd1 is not None else None,
        sd2_ms=round(sd2, 2) if sd2 is not None else None,
        sd1_sd2_ratio=round(sd1_sd2, 3) if sd1_sd2 is not None else None,
        freq_domain_valid=freq_valid,
        vlf_power=round(vlf_p, 2) if vlf_p is not None else None,
        lf_power=round(lf_p, 2) if lf_p is not None else None,
        hf_power=round(hf_p, 2) if hf_p is not None else None,
        lf_hf_ratio=lf_hf,
    )
