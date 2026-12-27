"""Mathematical verification tests for SDFT -> oSDFT architectures.

Covers:
  - ClassicSDFT (comb + complex resonator)
  - RealResonatorSDFT (Lyons & Howard, IEEE SPM 2021, Fig. 3)
  - ModulatedSDFT / mSDFT (Duda 2010 / Tyagi & Sumathi 2020)
  - ResonatorOSDFT full N & Hermitian N/2+1 (Plesznik et al., IEEE Access 2022)
  - ModulatorOSDFT full N & Hermitian N/2+1 (Plesznik et al., IEEE Access 2022)
  - SparseOSDFT selective-frequency tracking
"""

import numpy as np
import pytest

from backend.core.layer1_dsp.benchmark import run_sdft_benchmark
from backend.core.layer1_dsp.sdft import (
    ClassicSDFT,
    DampedSDFT,
    ModulatedSDFT,
    ModulatorOSDFT,
    RealResonatorSDFT,
    ResonatorOSDFT,
    SparseOSDFT,
    compute_fft_window,
)


def _test_signal(n: int = 800, fs: float = 200.0) -> np.ndarray:
    t = np.arange(n, dtype=np.float64) / fs
    return (
        0.5
        + 1.1 * np.sin(2 * np.pi * 2.5 * t)
        + 0.6 * np.cos(2 * np.pi * 12.0 * t)
        + 0.3 * np.sin(2 * np.pi * 50.0 * t)
    )


def test_classic_sdft_matches_fft():
    n_win = 64
    x = _test_signal(500)
    out = ClassicSDFT(n_window=n_win).process(x)
    for idx in (n_win, 150, 300, 499):
        ref = compute_fft_window(x[idx - n_win + 1 : idx + 1])
        assert np.allclose(out[idx], ref, atol=1e-9, rtol=1e-9)


def test_real_resonator_sdft_lyons_howard_matches_fft():
    """Lyons & Howard (IEEE SPM 2021 Fig. 3) 2nd-order real resonator exact equivalence."""
    n_win = 64
    x = _test_signal(500)
    out = RealResonatorSDFT(n_window=n_win).process(x)
    for idx in (n_win, 128, 256, 499):
        ref = compute_fft_window(x[idx - n_win + 1 : idx + 1])
        assert np.allclose(out[idx], ref, atol=1e-8, rtol=1e-8)


def test_modulated_sdft_matches_fft():
    """mSDFT (demod -> integrate -> mod) exact equivalence."""
    n_win = 64
    x = _test_signal(500)
    out = ModulatedSDFT(n_window=n_win).process(x)
    for idx in (n_win, 128, 256, 499):
        ref = compute_fft_window(x[idx - n_win + 1 : idx + 1])
        assert np.allclose(out[idx], ref, atol=1e-9, rtol=1e-9)


def test_resonator_osdft_full_and_hermitian_match_fft():
    """Resonator oSDFT (Plesznik 2022) + Hermitian symmetry (N/2 + 1 bins)."""
    n_win = 64
    x = _test_signal(500)
    out_full, innovations = ResonatorOSDFT(n_window=n_win, hermitian_symmetry=False).process(
        x, return_innovations=True
    )
    out_hs = ResonatorOSDFT(n_window=n_win, hermitian_symmetry=True).process(x)
    assert out_hs.shape == (len(x), n_win // 2 + 1)

    for idx in (n_win, 128, 256, 499):
        win = x[idx - n_win + 1 : idx + 1]
        ref = compute_fft_window(win)
        ref_r = np.fft.rfft(win)
        assert np.allclose(out_full[idx], ref, atol=1e-8, rtol=1e-8)
        assert np.allclose(out_hs[idx], ref_r, atol=1e-8, rtol=1e-8)

    # Streaming step() matches batch process()
    stream = ResonatorOSDFT(n_window=n_win, hermitian_symmetry=True)
    for val in x[:200]:
        last = stream.step(float(val))
    assert np.allclose(last, out_hs[199], atol=1e-10)
    assert len(innovations) == len(x)


def test_modulator_osdft_full_and_hermitian_match_fft():
    """Modulator oSDFT (Plesznik 2022 Fig. 5) + Hermitian symmetry (N/2 + 1 bins)."""
    n_win = 64
    x = _test_signal(500)
    out_full = ModulatorOSDFT(n_window=n_win, hermitian_symmetry=False).process(x)
    out_hs = ModulatorOSDFT(n_window=n_win, hermitian_symmetry=True).process(x)
    assert out_hs.shape == (len(x), n_win // 2 + 1)

    for idx in (n_win, 128, 256, 499):
        win = x[idx - n_win + 1 : idx + 1]
        assert np.allclose(out_full[idx], compute_fft_window(win), atol=1e-8, rtol=1e-8)
        assert np.allclose(out_hs[idx], np.fft.rfft(win), atol=1e-8, rtol=1e-8)


def test_damped_sdft_close_to_fft():
    n_win = 64
    x = _test_signal(400)
    out = DampedSDFT(n_window=n_win, damping=0.9995).process(x)
    ref = compute_fft_window(x[399 - n_win + 1 : 400])
    rel_err = np.linalg.norm(out[399] - ref) / np.linalg.norm(ref)
    assert rel_err < 0.05


def test_sparse_osdft_tracks_selected_frequencies():
    fs = 360.0
    n = 4000
    t = np.arange(n, dtype=np.float64) / fs
    x = 0.8 * np.sin(2 * np.pi * 10.0 * t) + 0.4 * np.cos(2 * np.pi * 50.0 * t)
    res = SparseOSDFT(fs=fs, freqs_hz=[10.0, 25.0, 50.0], tracking_rate=0.12, include_dc=False).process(x)
    assert float(np.mean(res.amplitudes[-500:, 0])) == pytest.approx(0.8, abs=0.05)
    assert float(np.mean(res.amplitudes[-500:, 1])) == pytest.approx(0.0, abs=0.05)
    assert float(np.mean(res.amplitudes[-500:, 2])) == pytest.approx(0.4, abs=0.05)


def test_osdft_float32_stability_long_horizon():
    n_win = 64
    n = 6000
    x = _test_signal(n).astype(np.float32)
    ref_r = np.fft.rfft(x[n - n_win : n])
    obs_hs = ResonatorOSDFT(n_window=n_win, hermitian_symmetry=True, dtype=np.float32).process(x)[-1]
    mod_hs = ModulatorOSDFT(n_window=n_win, hermitian_symmetry=True, dtype=np.float32).process(x)[-1]
    assert float(np.sqrt(np.mean(np.abs(obs_hs - ref_r) ** 2))) < 1e-2
    assert float(np.sqrt(np.mean(np.abs(mod_hs - ref_r) ** 2))) < 1e-2


def test_benchmark_runner():
    report = run_sdft_benchmark(n_window=64, n_samples=800)
    assert len(report.metrics) == 8
    names = [m.name for m in report.metrics]
    assert any("Real-Resonator SDFT" in n for n in names)
    assert any("Resonator oSDFT (Hermitian)" in n for n in names)
    assert any("Modulator oSDFT (Hermitian)" in n for n in names)
