"""Layer 1 endpoints: SDFT -> oSDFT comparison and benchmark evaluation."""

import numpy as np
from fastapi import APIRouter

from ..core.layer1_dsp.benchmark import run_sdft_benchmark
from ..core.layer1_dsp.comparison_lab import run_comparison_lab
from ..core.layer1_dsp.sdft import (
    ClassicSDFT,
    DampedSDFT,
    ModulatedSDFT,
    ModulatorOSDFT,
    RealResonatorSDFT,
    ResonatorOSDFT,
    single_sided_amplitude,
)
from ..schemas.ecg import BenchmarkRequest, SDFTCompareRequest

router = APIRouter(prefix="/sdft", tags=["Layer 1 — SDFT & oSDFT Engine"])


@router.post("/benchmark")
def benchmark_sdft(req: BenchmarkRequest) -> dict:
    """Benchmark FFT vs SDFT family vs oSDFT (full & Hermitian N/2+1) variants."""
    report = run_sdft_benchmark(
        fs=req.fs,
        n_window=req.n_window,
        n_samples=req.n_samples,
        damping=req.damping,
        sparse_freqs=req.sparse_freqs,
    )
    return report.to_dict()


@router.post("/comparison-lab")
def spectral_comparison_lab(req: BenchmarkRequest) -> dict:
    """Run the 6-dimension FFT vs SDFT vs oSDFT comparison dashboard benchmark."""
    report = run_comparison_lab(
        fs=req.fs,
        n_window=req.n_window,
        n_samples=req.n_samples,
        damping=req.damping,
    )
    return report.to_dict()


@router.post("/compare")
def compare_sdft_on_signal(req: SDFTCompareRequest) -> dict:
    """Compare final-window spectra across FFT, SDFT, Real-Resonator SDFT, mSDFT, and oSDFT."""
    x = np.asarray(req.signal, dtype=np.float64)
    n_win = min(req.n_window, len(x))
    seg = x[-n_win:]

    fft_spec = np.fft.fft(seg)
    classic_spec = ClassicSDFT(n_window=n_win).process(x)[-1]
    real_res_spec = RealResonatorSDFT(n_window=n_win).process(x)[-1]
    msdft_spec = ModulatedSDFT(n_window=n_win).process(x)[-1]
    damped_spec = DampedSDFT(n_window=n_win, damping=req.damping).process(x)[-1]
    obs_spec, innovations = ResonatorOSDFT(
        n_window=n_win,
        gain_scale=req.gain_scale,
        hermitian_symmetry=False,
        apply_hann=req.apply_hann,
    ).process(x, return_innovations=True)
    final_obs = obs_spec[-1]
    mod_obs = ModulatorOSDFT(n_window=n_win, hermitian_symmetry=True).process(x)[-1]

    freqs = np.fft.rfftfreq(n_win, d=1.0 / req.fs)
    rfft_ref = np.fft.rfft(seg)
    return {
        "n_window": n_win,
        "freqs_hz": [round(float(f), 4) for f in freqs],
        "fft_amplitude": [round(float(v), 6) for v in single_sided_amplitude(fft_spec, n_win)],
        "classic_sdft_amplitude": [round(float(v), 6) for v in single_sided_amplitude(classic_spec, n_win)],
        "real_resonator_sdft_amplitude": [round(float(v), 6) for v in single_sided_amplitude(real_res_spec, n_win)],
        "modulated_sdft_amplitude": [round(float(v), 6) for v in single_sided_amplitude(msdft_spec, n_win)],
        "damped_sdft_amplitude": [round(float(v), 6) for v in single_sided_amplitude(damped_spec, n_win)],
        "observer_sdft_amplitude": [round(float(v), 6) for v in single_sided_amplitude(final_obs, n_win)],
        "modulator_osdft_amplitude": [round(float(v), 6) for v in single_sided_amplitude(mod_obs, n_win)],
        "rmse_classic_vs_fft": float(np.sqrt(np.mean(np.abs(classic_spec - fft_spec) ** 2))),
        "rmse_real_resonator_vs_fft": float(np.sqrt(np.mean(np.abs(real_res_spec - fft_spec) ** 2))),
        "rmse_msdft_vs_fft": float(np.sqrt(np.mean(np.abs(msdft_spec - fft_spec) ** 2))),
        "rmse_damped_vs_fft": float(np.sqrt(np.mean(np.abs(damped_spec - fft_spec) ** 2))),
        "rmse_observer_vs_fft": float(np.sqrt(np.mean(np.abs(final_obs - fft_spec) ** 2))),
        "rmse_modulator_osdft_vs_rfft": float(np.sqrt(np.mean(np.abs(mod_obs - rfft_ref) ** 2))),
        "innovation_rms": float(np.sqrt(np.mean(innovations[-n_win:] ** 2))),
    }
