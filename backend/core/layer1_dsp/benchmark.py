"""Benchmarking suite across the SDFT -> oSDFT architectural evolution.

Evaluates:
  1. Sliding FFT (Reference block-oriented baseline)
  2. Classic SDFT (comb + complex resonator, |z| = 1)
  3. Real-Resonator SDFT (Lyons & Howard 2021, guaranteed stable 2nd-order real)
  4. Modulated SDFT / mSDFT (Duda 2010 / Tyagi & Sumathi 2020)
  5. Resonator oSDFT — Full N bins (Plesznik, Kollar & Park 2022, Fig. 4)
  6. Resonator oSDFT — Hermitian N/2+1 bins (Vaibhav Gupta extension)
  7. Modulator oSDFT — Full N bins (Plesznik et al. 2022, Fig. 5)
"""

from __future__ import annotations

import time
from dataclasses import dataclass, asdict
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
class EstimatorMetrics:
    name: str
    stage: str
    complexity_per_sample: str
    bins_updated: str
    pole_location: str
    rmse_vs_fft: float
    max_error_vs_fft: float
    drift_float32_end_err: float | None
    total_time_ms: float
    latency_us_per_sample: float
    throughput_samples_per_sec: float
    notes: str


@dataclass
class BenchmarkReport:
    n_samples: int
    n_window: int
    fs: float
    sparse_k: int
    metrics: list[EstimatorMetrics]
    error_trace_indices: list[int]
    classic_error_trace: list[float]
    real_res_error_trace: list[float]
    damped_error_trace: list[float]
    observer_error_trace: list[float]
    hermitian_error_trace: list[float]
    mod_osdft_error_trace: list[float]

    def to_dict(self) -> dict:
        return asdict(self)


def _generate_benchmark_signal(n_samples: int, fs: float, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.arange(n_samples, dtype=np.float64) / fs
    return (
        0.15 * np.sin(2 * np.pi * 0.3 * t)
        + 0.85 * np.sin(2 * np.pi * 1.2 * t)
        + 0.60 * np.sin(2 * np.pi * 8.0 * t)
        + 0.35 * np.sin(2 * np.pi * 15.0 * t)
        + 0.25 * np.sin(2 * np.pi * 50.0 * t)
        + 0.05 * rng.normal(size=n_samples)
    )


def run_sdft_benchmark(
    signal: np.ndarray | None = None,
    fs: float = 360.0,
    n_window: int = 128,
    n_samples: int = 2000,
    damping: float = 0.9995,
    sparse_freqs: list[float] | None = None,
) -> BenchmarkReport:
    """Run controlled accuracy, float32 stability, and latency benchmarks."""
    if signal is None:
        x64 = _generate_benchmark_signal(n_samples, fs)
    else:
        x64 = np.asarray(signal, dtype=np.float64)
        n_samples = len(x64)

    n_window = max(16, min(int(n_window), n_samples // 2))
    n_half = n_window // 2 + 1
    x32 = x64.astype(np.float32)

    n_eval_points = min(60, n_samples - n_window)
    check_indices = np.linspace(n_window, n_samples - 1, num=n_eval_points, dtype=int)
    ref_ffts = np.array([np.fft.fft(x64[i - n_window + 1 : i + 1]) for i in check_indices])
    ref_rffts = ref_ffts[:, :n_half]

    # 1. Sliding FFT baseline
    t0 = time.perf_counter()
    for pos in range(n_window, n_samples):
        np.fft.fft(x64[pos - n_window + 1 : pos + 1])
    fft_ms = (time.perf_counter() - t0) * 1000.0
    n_fft_steps = max(1, n_samples - n_window)

    def _run_timed(factory64, factory32, ref_arr):
        m64 = factory64()
        t_start = time.perf_counter()
        out64 = m64.process(x64)
        elapsed_ms = (time.perf_counter() - t_start) * 1000.0
        errs = np.sqrt(np.mean(np.abs(out64[check_indices] - ref_arr) ** 2, axis=1))
        mx = float(np.max(np.abs(out64[check_indices] - ref_arr)))

        m32 = factory32()
        out32 = m32.process(x32)
        f32_end = float(np.sqrt(np.mean(np.abs(out32[check_indices[-1]] - ref_arr[-1]) ** 2)))
        return elapsed_ms, errs, mx, f32_end

    # Stage 1: SDFT architectures
    classic_ms, classic_errs, classic_max, classic_f32 = _run_timed(
        lambda: ClassicSDFT(n_window, dtype=np.float64),
        lambda: ClassicSDFT(n_window, dtype=np.float32),
        ref_ffts,
    )
    real_ms, real_errs, real_max, real_f32 = _run_timed(
        lambda: RealResonatorSDFT(n_window, dtype=np.float64),
        lambda: RealResonatorSDFT(n_window, dtype=np.float32),
        ref_ffts,
    )
    damped_ms, damped_errs, damped_max, damped_f32 = _run_timed(
        lambda: DampedSDFT(n_window, damping=damping, dtype=np.float64),
        lambda: DampedSDFT(n_window, damping=damping, dtype=np.float32),
        ref_ffts,
    )
    msdft_ms, msdft_errs, msdft_max, msdft_f32 = _run_timed(
        lambda: ModulatedSDFT(n_window, dtype=np.float64),
        lambda: ModulatedSDFT(n_window, dtype=np.float32),
        ref_ffts,
    )

    # Stage 2: oSDFT architectures (no comb filter, global error feedback)
    res_osdft_ms, res_osdft_errs, res_osdft_max, res_osdft_f32 = _run_timed(
        lambda: ResonatorOSDFT(n_window, hermitian_symmetry=False, dtype=np.float64),
        lambda: ResonatorOSDFT(n_window, hermitian_symmetry=False, dtype=np.float32),
        ref_ffts,
    )
    hs_osdft_ms, hs_osdft_errs, hs_osdft_max, hs_osdft_f32 = _run_timed(
        lambda: ResonatorOSDFT(n_window, hermitian_symmetry=True, dtype=np.float64),
        lambda: ResonatorOSDFT(n_window, hermitian_symmetry=True, dtype=np.float32),
        ref_rffts,
    )
    mod_osdft_ms, mod_osdft_errs, mod_osdft_max, mod_osdft_f32 = _run_timed(
        lambda: ModulatorOSDFT(n_window, hermitian_symmetry=True, dtype=np.float64),
        lambda: ModulatorOSDFT(n_window, hermitian_symmetry=True, dtype=np.float32),
        ref_rffts,
    )

    def _entry(name, stage, comp, bins, pole, rmse, mx, f32, ms, steps, notes) -> EstimatorMetrics:
        lat = (ms * 1000.0) / max(1, steps)
        tput = (steps / (ms / 1000.0)) if ms > 0 else 0.0
        return EstimatorMetrics(
            name=name,
            stage=stage,
            complexity_per_sample=comp,
            bins_updated=bins,
            pole_location=pole,
            rmse_vs_fft=float(rmse),
            max_error_vs_fft=float(mx),
            drift_float32_end_err=f32,
            total_time_ms=round(ms, 3),
            latency_us_per_sample=round(lat, 3),
            throughput_samples_per_sec=round(tput, 1),
            notes=notes,
        )

    metrics = [
        _entry(
            "Sliding FFT (Reference)",
            "Baseline",
            "O(N log N)",
            f"N ({n_window})",
            "Block-oriented",
            0.0,
            0.0,
            None,
            fft_ms,
            n_fft_steps,
            "Cooley-Tukey block FFT recomputed at every sliding sample.",
        ),
        _entry(
            "Classic SDFT",
            "SDFT",
            "O(N)",
            f"N ({n_window})",
            "|z| = 1 (marginal)",
            float(np.mean(classic_errs)),
            classic_max,
            classic_f32,
            classic_ms,
            n_samples,
            "Comb filter + complex resonator (Jacobsen & Lyons / Tyagi 2020).",
        ),
        _entry(
            "Real-Resonator SDFT",
            "SDFT",
            "4 mult / 6 add per bin",
            f"N ({n_window})",
            "|z| = 1 (guaranteed)",
            float(np.mean(real_errs)),
            real_max,
            real_f32,
            real_ms,
            n_samples,
            "2nd-order real resonator guaranteed stable under quantization (Lyons & Howard 2021).",
        ),
        _entry(
            f"Damped SDFT (r={damping})",
            "SDFT",
            "O(N)",
            f"N ({n_window})",
            f"|z| = {damping}",
            float(np.mean(damped_errs)),
            damped_max,
            damped_f32,
            damped_ms,
            n_samples,
            "Stabilized SDFT; trades damping bias for pole margin (Tyagi 2020).",
        ),
        _entry(
            "Modulated SDFT (mSDFT)",
            "SDFT",
            "O(N)",
            f"N ({n_window})",
            "z = 1 (integrator)",
            float(np.mean(msdft_errs)),
            msdft_max,
            msdft_f32,
            msdft_ms,
            n_samples,
            "Comb + demodulator/integrator/modulator removes resonator drift.",
        ),
        _entry(
            "Resonator oSDFT (Full)",
            "oSDFT",
            "O(N) · no comb",
            f"N ({n_window})",
            "Global observer FB",
            float(np.mean(res_osdft_errs)),
            res_osdft_max,
            res_osdft_f32,
            res_osdft_ms,
            n_samples,
            "No comb filter or delay line (Plesznik, Kollar & Park, IEEE Access 2022).",
        ),
        _entry(
            "Resonator oSDFT (Hermitian)",
            "oSDFT-HS",
            "O(N/2) · no comb",
            f"N/2+1 ({n_half})",
            "Global observer FB",
            float(np.mean(hs_osdft_errs)),
            hs_osdft_max,
            hs_osdft_f32,
            hs_osdft_ms,
            n_samples,
            "Halves branches via conjugate symmetry for real-valued ECG signals.",
        ),
        _entry(
            "Modulator oSDFT (Hermitian)",
            "oSDFT-HS",
            "O(N/2) · no comb",
            f"N/2+1 ({n_half})",
            "Global observer + int.",
            float(np.mean(mod_osdft_errs)),
            mod_osdft_max,
            mod_osdft_f32,
            mod_osdft_ms,
            n_samples,
            "Lower fixed-point variance & offset (Plesznik 2022 Fig. 5 + Hermitian).",
        ),
    ]

    return BenchmarkReport(
        n_samples=n_samples,
        n_window=n_window,
        fs=fs,
        sparse_k=len(sparse_freqs or [0.5, 1.2, 8.0, 15.0, 50.0]),
        metrics=metrics,
        error_trace_indices=[int(i) for i in check_indices],
        classic_error_trace=[float(v) for v in classic_errs],
        real_res_error_trace=[float(v) for v in real_errs],
        damped_error_trace=[float(v) for v in damped_errs],
        observer_error_trace=[float(v) for v in res_osdft_errs],
        hermitian_error_trace=[float(v) for v in hs_osdft_errs],
        mod_osdft_error_trace=[float(v) for v in mod_osdft_errs],
    )
