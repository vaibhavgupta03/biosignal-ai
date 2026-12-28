"""Dedicated 6-Dimension Spectral Comparison Lab: FFT vs SDFT vs oSDFT.

Directly evaluates the six engineering dimensions requested for comparative
DSP validation:
  1. Frequency estimation error (Hz) — parabolic bin interpolation vs true tone
  2. Magnitude error (abs & %) vs exact double-precision FFT
  3. Phase error (degrees) on active spectral bins vs exact FFT
  4. Dynamic response to changing signal frequency (5 Hz -> 12 Hz step jump)
  5. Noise sensitivity sweep (SNR = 0, 10, 20, 30 dB)
  6. Computational cost (real mults / adds / memory) & live latency (us/sample)
"""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass
import numpy as np

from .sdft import (
    ClassicSDFT,
    DampedSDFT,
    ModulatedSDFT,
    ModulatorOSDFT,
    RealResonatorSDFT,
    ResonatorOSDFT,
)


@dataclass
class ComparisonRow:
    name: str
    family: str
    bins_per_sample: int
    real_mults_formula: str
    real_adds_formula: str
    delay_line_words: str
    comb_filter_required: bool
    freq_err_hz: float
    mag_rmse: float
    mag_err_pct: float
    phase_err_deg: float
    latency_us: float
    throughput_ksps: float
    f32_drift_end: float | None
    notes: str


@dataclass
class ComparisonLabReport:
    fs: float
    n_window: int
    n_samples: int
    damping: float
    test_freq_hz: float
    step_from_hz: float
    step_to_hz: float
    summary_table: list[ComparisonRow]
    # Dynamic frequency-step response curves
    step_indices: list[int]
    step_classic_err: list[float]
    step_damped_err: list[float]
    step_osdft_err: list[float]
    step_osdft_hs_err: list[float]
    # Noise sensitivity sweep (SNR dB -> RMSE vs clean FFT)
    snr_levels_db: list[int]
    noise_fft: list[float]
    noise_classic: list[float]
    noise_damped: list[float]
    noise_osdft_hs: list[float]
    # Analytical complexity curve vs N for UI bar/line plot
    cost_n_values: list[int]
    cost_fft_ops: list[int]
    cost_sdft_ops: list[int]
    cost_osdft_full_ops: list[int]
    cost_osdft_hs_ops: list[int]

    def to_dict(self) -> dict:
        return asdict(self)


def _parabolic_peak_freq(mag: np.ndarray, fs: float, n_win: int) -> float:
    """Estimate peak frequency (Hz) with 3-point parabolic interpolation."""
    half = n_win // 2 + 1
    m = mag[:half].copy()
    m[0] = 0.0  # ignore DC
    k = int(np.argmax(m))
    if 1 <= k < len(m) - 1:
        y0, y1, y2 = float(m[k - 1]), float(m[k]), float(m[k + 1])
        denom = y0 - 2.0 * y1 + y2
        delta = 0.5 * (y0 - y2) / denom if abs(denom) > 1e-18 else 0.0
        delta = float(np.clip(delta, -0.5, 0.5))
    else:
        delta = 0.0
    return float((k + delta) * fs / n_win)


def _phase_err_deg(spec: np.ndarray, ref: np.ndarray, n_win: int) -> float:
    """Mean wrapped phase error (deg) over significant bins (> 5% of peak)."""
    half = n_win // 2 + 1
    s = spec[:half]
    r = ref[:half]
    mag_r = np.abs(r)
    peak = float(np.max(mag_r)) + 1e-18
    active = mag_r > 0.05 * peak
    if not np.any(active):
        return 0.0
    diff = np.angle(s[active] * np.conj(r[active]))
    return float(np.mean(np.abs(np.degrees(diff))))


def run_comparison_lab(
    fs: float = 360.0,
    n_window: int = 128,
    n_samples: int = 1800,
    damping: float = 0.9995,
    test_freq_hz: float = 8.4375,  # off-bin slightly to exercise freq estimation
    step_from_hz: float = 5.0,
    step_to_hz: float = 12.0,
) -> ComparisonLabReport:
    """Execute the full 6-dimension FFT vs SDFT vs oSDFT comparative evaluation."""
    rng = np.random.default_rng(42)
    n_window = max(32, min(int(n_window), 256))
    n_samples = max(n_window * 4, min(int(n_samples), 4000))
    n_half = n_window // 2 + 1

    # 1. Stationary multi-tone signal (primary tone = test_freq_hz) for freq/mag/phase accuracy
    t = np.arange(n_samples, dtype=np.float64) / fs
    x_stat = (
        0.10
        + 1.00 * np.sin(2 * np.pi * test_freq_hz * t)
        + 0.45 * np.cos(2 * np.pi * 15.0 * t)
        + 0.25 * np.sin(2 * np.pi * 50.0 * t)
    )
    x_stat32 = x_stat.astype(np.float32)

    ref_full = np.fft.fft(x_stat[-n_window:])
    ref_rfft = ref_full[:n_half]
    ref_mag = np.abs(ref_rfft)
    ref_mag_norm = float(np.linalg.norm(ref_mag)) + 1e-18

    # Sliding FFT latency
    t0 = time.perf_counter()
    for pos in range(n_window, n_samples):
        np.fft.fft(x_stat[pos - n_window + 1 : pos + 1])
    fft_ms = (time.perf_counter() - t0) * 1000.0
    fft_lat = (fft_ms * 1000.0) / max(1, n_samples - n_window)

    def _eval_row(
        name,
        family,
        bins,
        rmult,
        radd,
        mem,
        comb,
        make64,
        make32,
        ref_cmp,
        notes,
    ) -> ComparisonRow:
        e64 = make64()
        ts = time.perf_counter()
        out64 = e64.process(x_stat)
        ms = (time.perf_counter() - ts) * 1000.0
        final = out64[-1]
        final_half = final[:n_half]
        freq_est = _parabolic_peak_freq(np.abs(final_half), fs, n_window)
        freq_err = abs(freq_est - test_freq_hz)
        mag_diff = np.abs(final_half) - np.abs(ref_rfft)
        mag_rmse = float(np.sqrt(np.mean(mag_diff ** 2)))
        mag_pct = float(np.linalg.norm(mag_diff) / ref_mag_norm * 100.0)
        ph_err = _phase_err_deg(final_half, ref_rfft, n_window)

        e32 = make32()
        final32 = e32.process(x_stat32)[-1]
        f32_drift = float(np.sqrt(np.mean(np.abs(final32[: len(ref_cmp)] - ref_cmp) ** 2)))
        lat = (ms * 1000.0) / n_samples
        return ComparisonRow(
            name=name,
            family=family,
            bins_per_sample=bins,
            real_mults_formula=rmult,
            real_adds_formula=radd,
            delay_line_words=mem,
            comb_filter_required=comb,
            freq_err_hz=round(freq_err, 5),
            mag_rmse=float(f"{mag_rmse:.3e}"),
            mag_err_pct=round(mag_pct, 5),
            phase_err_deg=round(ph_err, 5),
            latency_us=round(lat, 3),
            throughput_ksps=round((1000.0 / lat) if lat > 0 else 0.0, 1),
            f32_drift_end=float(f"{f32_drift:.3e}"),
            notes=notes,
        )

    fft_freq = _parabolic_peak_freq(ref_mag, fs, n_window)
    rows: list[ComparisonRow] = [
        ComparisonRow(
            name="Block FFT (Reference)",
            family="FFT",
            bins_per_sample=n_window,
            real_mults_formula="~2N log₂N",
            real_adds_formula="~3N log₂N",
            delay_line_words=f"N ({n_window})",
            comb_filter_required=False,
            freq_err_hz=round(abs(fft_freq - test_freq_hz), 5),
            mag_rmse=0.0,
            mag_err_pct=0.0,
            phase_err_deg=0.0,
            latency_us=round(fft_lat, 3),
            throughput_ksps=round((1000.0 / fft_lat) if fft_lat > 0 else 0.0, 1),
            f32_drift_end=None,
            notes="Exact block-oriented reference recomputed at every sliding step.",
        ),
        _eval_row(
            "Classic SDFT",
            "SDFT",
            n_window,
            "4N",
            "4N",
            f"N ({n_window})",
            True,
            lambda: ClassicSDFT(n_window, dtype=np.float64),
            lambda: ClassicSDFT(n_window, dtype=np.float32),
            ref_full,
            "Comb + complex resonator; pole sits on |z|=1 (marginally stable).",
        ),
        _eval_row(
            "Real-Resonator SDFT",
            "SDFT",
            n_window,
            "4N",
            "6N",
            f"N ({n_window})",
            True,
            lambda: RealResonatorSDFT(n_window, dtype=np.float64),
            lambda: RealResonatorSDFT(n_window, dtype=np.float32),
            ref_full,
            "Guaranteed-stable 2nd-order real resonator (Lyons & Howard 2021).",
        ),
        _eval_row(
            f"Damped SDFT (r={damping})",
            "SDFT",
            n_window,
            "4N + 1",
            "4N",
            f"N ({n_window})",
            True,
            lambda: DampedSDFT(n_window, damping=damping, dtype=np.float64),
            lambda: DampedSDFT(n_window, damping=damping, dtype=np.float32),
            ref_full,
            "Stable pole inside unit circle; introduces measurable bias.",
        ),
        _eval_row(
            "Modulated SDFT (mSDFT)",
            "SDFT",
            n_window,
            "8N",
            "6N",
            f"N ({n_window})",
            True,
            lambda: ModulatedSDFT(n_window, dtype=np.float64),
            lambda: ModulatedSDFT(n_window, dtype=np.float32),
            ref_full,
            "Comb + demod/integrator/modulator eliminates resonator drift.",
        ),
        _eval_row(
            "Resonator oSDFT (Full)",
            "oSDFT",
            n_window,
            "4N",
            "6N - 1",
            "0 (no comb)",
            False,
            lambda: ResonatorOSDFT(n_window, hermitian_symmetry=False, dtype=np.float64),
            lambda: ResonatorOSDFT(n_window, hermitian_symmetry=False, dtype=np.float32),
            ref_full,
            "Global prediction-correction feedback (Plesznik et al., IEEE Access 2022).",
        ),
        _eval_row(
            "Resonator oSDFT (Hermitian)",
            "oSDFT-HS",
            n_half,
            "2N + 2",
            "3N",
            "0 (no comb)",
            False,
            lambda: ResonatorOSDFT(n_window, hermitian_symmetry=True, dtype=np.float64),
            lambda: ResonatorOSDFT(n_window, hermitian_symmetry=True, dtype=np.float32),
            ref_rfft,
            "Halves updates via conjugate symmetry for real ECG waveforms.",
        ),
        _eval_row(
            "Modulator oSDFT (Hermitian)",
            "oSDFT-HS",
            n_half,
            "4N + 4",
            "4N",
            "0 (no comb)",
            False,
            lambda: ModulatorOSDFT(n_window, hermitian_symmetry=True, dtype=np.float64),
            lambda: ModulatorOSDFT(n_window, hermitian_symmetry=True, dtype=np.float32),
            ref_rfft,
            "Lowest fixed-point offset & variance with Hermitian reduction.",
        ),
    ]

    # 2. Dynamic response to sudden frequency jump (step_from_hz -> step_to_hz)
    step_len = max(4 * n_window, 600)
    jump_idx = step_len // 2
    t_s = np.arange(step_len, dtype=np.float64) / fs
    phase = np.where(
        np.arange(step_len) < jump_idx,
        2 * np.pi * step_from_hz * t_s,
        2 * np.pi * step_from_hz * (jump_idx / fs) + 2 * np.pi * step_to_hz * (t_s - jump_idx / fs),
    )
    x_step = np.sin(phase)

    c_step = ClassicSDFT(n_window).process(x_step)
    d_step = DampedSDFT(n_window, damping=damping).process(x_step)
    o_step = ResonatorOSDFT(n_window, hermitian_symmetry=False).process(x_step)
    h_step = ResonatorOSDFT(n_window, hermitian_symmetry=True).process(x_step)

    # Sample ~45 points centered around the step transition
    lo = max(n_window, jump_idx - n_window)
    hi = min(step_len - 1, jump_idx + 2 * n_window)
    idx_pts = np.linspace(lo, hi, num=45, dtype=int)
    step_ref = np.array([np.fft.rfft(x_step[i - n_window + 1 : i + 1]) for i in idx_pts])

    def _err_vs_step(mat):
        return [
            round(float(np.sqrt(np.mean(np.abs(mat[i, :n_half] - step_ref[j]) ** 2))), 6)
            for j, i in enumerate(idx_pts)
        ]

    # 3. Noise sensitivity sweep (0, 10, 20, 30 dB SNR)
    snr_levels = [0, 10, 20, 30]
    clean_seg = np.sin(2 * np.pi * test_freq_hz * np.arange(600, dtype=np.float64) / fs)
    clean_fft = np.fft.rfft(clean_seg[-n_window:])
    sig_pow = float(np.mean(clean_seg ** 2))

    n_fft_errs: list[float] = []
    n_cls_errs: list[float] = []
    n_dmp_errs: list[float] = []
    n_hs_errs: list[float] = []

    for snr_db in snr_levels:
        noise_std = float(np.sqrt(sig_pow / (10 ** (snr_db / 10.0))))
        noisy = clean_seg + rng.normal(0.0, noise_std, size=len(clean_seg))
        fft_n = np.fft.rfft(noisy[-n_window:])
        cls_n = ClassicSDFT(n_window).process(noisy)[-1, :n_half]
        dmp_n = DampedSDFT(n_window, damping=damping).process(noisy)[-1, :n_half]
        hs_n = ResonatorOSDFT(n_window, hermitian_symmetry=True).process(noisy)[-1]
        n_fft_errs.append(round(float(np.sqrt(np.mean(np.abs(fft_n - clean_fft) ** 2))), 4))
        n_cls_errs.append(round(float(np.sqrt(np.mean(np.abs(cls_n - clean_fft) ** 2))), 4))
        n_dmp_errs.append(round(float(np.sqrt(np.mean(np.abs(dmp_n - clean_fft) ** 2))), 4))
        n_hs_errs.append(round(float(np.sqrt(np.mean(np.abs(hs_n - clean_fft) ** 2))), 4))

    # 4. Analytical real operation counts (mults + adds per sliding sample) vs N
    cost_ns = [16, 32, 64, 128, 256, 512]
    cost_fft = [int(round(5 * n * np.log2(n))) for n in cost_ns]
    cost_sdft = [int(8 * n) for n in cost_ns]
    cost_osdft_full = [int(10 * n - 1) for n in cost_ns]
    cost_osdft_hs = [int(5 * n + 2) for n in cost_ns]

    return ComparisonLabReport(
        fs=fs,
        n_window=n_window,
        n_samples=n_samples,
        damping=damping,
        test_freq_hz=test_freq_hz,
        step_from_hz=step_from_hz,
        step_to_hz=step_to_hz,
        summary_table=rows,
        step_indices=[int(i - jump_idx) for i in idx_pts],
        step_classic_err=_err_vs_step(c_step),
        step_damped_err=_err_vs_step(d_step),
        step_osdft_err=_err_vs_step(o_step),
        step_osdft_hs_err=_err_vs_step(h_step),
        snr_levels_db=snr_levels,
        noise_fft=n_fft_errs,
        noise_classic=n_cls_errs,
        noise_damped=n_dmp_errs,
        noise_osdft_hs=n_hs_errs,
        cost_n_values=cost_ns,
        cost_fft_ops=cost_fft,
        cost_sdft_ops=cost_sdft,
        cost_osdft_full_ops=cost_osdft_full,
        cost_osdft_hs_ops=cost_osdft_hs,
    )
