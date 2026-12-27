"""Sliding DFT (SDFT) and Observer-Based Sliding DFT (oSDFT) DSP engine.

Implements the complete SDFT -> oSDFT architectural progression grounded in:
  [1] P. Sumathi & P. A. Janakiraman, "Integrated Phase-Locking Scheme for
      SDFT-Based Harmonic Analysis of Periodic Signals," IEEE TCAS-II, 2008.
  [2] T. Tyagi & P. Sumathi, "Comprehensive Performance Evaluation of
      Computationally Efficient DFTs for Frequency Estimation," IEEE TIM, 2020.
  [3] R. Lyons & C. Howard, "Improvements to the Sliding Discrete Fourier
      Transform Algorithm," IEEE Signal Processing Magazine, July 2021.
  [4] P. Plesznik, Z. Kollar & D. Park, "FPGA Realization of the Observer-Based
      Sliding Discrete Fourier Transform," IEEE Access, vol. 10, 2022.

Plus Hermitian-symmetry extension (Vaibhav Gupta, IIT Roorkee): for real-valued
signals such as ECG, only N/2 + 1 bins are computed and updated per sample,
halving branch count and arithmetic while preserving exact observer feedback.

Sign & normalization convention:
  For the sliding window w[n] = [x[n - N + 1], ..., x[n]], full-grid estimators
  match ``np.fft.fft(w[n])``; Hermitian-symmetric estimators match
  ``np.fft.rfft(w[n])``:
      X_k[n] = sum_{m=0}^{N-1} x[n - N + 1 + m] * exp(-j * 2*pi * k * m / N)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

import numpy as np


def compute_fft_window(window: np.ndarray) -> np.ndarray:
    """Reference N-point DFT computed via FFT."""
    return np.fft.fft(np.asarray(window, dtype=np.float64))


def apply_hann_window_dft(spectrum: np.ndarray) -> np.ndarray:
    """Apply frequency-domain Hann windowing to suppress spectral leakage."""
    s = np.asarray(spectrum, dtype=np.complex128)
    left = np.roll(s, 1)
    right = np.roll(s, -1)
    return s - 0.5 * (left + right)


def single_sided_amplitude(spectrum: np.ndarray, n_window: int) -> np.ndarray:
    """Convert a complex N-point (or rfft N/2+1) DFT vector to single-sided amplitude."""
    half = n_window // 2 + 1
    mag = np.abs(spectrum[:half]) / float(n_window)
    if n_window > 2:
        if n_window % 2 == 0:
            mag[1:-1] *= 2.0
        else:
            mag[1:] *= 2.0
    return mag


class ClassicSDFT:
    """Traditional marginally-stable SDFT (comb filter + complex resonator).

    Recurrence (Plesznik 2022 Eq. 2 / Tyagi 2020 Eq. 2):
        X_k[n] = W_N^k * (X_k[n-1] + x[n] - x[n-N]),   W_N^k = exp(j * 2*pi*k / N)

    Pole lies on the unit circle (|z| = 1) -> marginal stability under quantization.
    """

    def __init__(
        self,
        n_window: int,
        bins: Sequence[int] | None = None,
        dtype: type[np.floating] = np.float64,
    ) -> None:
        if n_window < 2:
            raise ValueError("n_window must be >= 2")
        self.n_window = int(n_window)
        self.dtype = np.dtype(dtype)
        self.complex_dtype = np.complex64 if self.dtype == np.float32 else np.complex128
        self.bins = (
            np.arange(self.n_window, dtype=np.int64)
            if bins is None
            else np.asarray(bins, dtype=np.int64)
        )
        self.twiddles = np.exp(
            1j * 2.0 * np.pi * self.bins / self.n_window
        ).astype(self.complex_dtype)
        self.reset()

    def reset(self) -> None:
        self._buffer = np.zeros(self.n_window, dtype=self.dtype)
        self._idx = 0
        self._state = np.zeros(len(self.bins), dtype=self.complex_dtype)

    def step(self, x_n: float) -> np.ndarray:
        val = self.dtype.type(x_n)
        x_old = self._buffer[self._idx]
        self._buffer[self._idx] = val
        self._idx = (self._idx + 1) % self.n_window
        self._state = self.twiddles * (self._state + (val - x_old))
        return self._state.copy()

    def process(self, signal: np.ndarray) -> np.ndarray:
        x = np.asarray(signal, dtype=self.dtype)
        out = np.empty((len(x), len(self.bins)), dtype=self.complex_dtype)
        tw, buf, state, n, idx = self.twiddles, self._buffer, self._state, self.n_window, self._idx
        for i in range(len(x)):
            val = x[i]
            x_old = buf[idx]
            buf[idx] = val
            idx += 1
            if idx == n:
                idx = 0
            state = tw * (state + (val - x_old))
            out[i] = state
        self._idx, self._state = idx, state
        return out


class DampedSDFT:
    """Stabilized (damped) SDFT with pole radius r < 1 (Tyagi & Sumathi 2020 Eq. 3).

    Recurrence:
        X_k[n] = r * W_N^k * (X_k[n-1] + x[n] - r^N * x[n-N])
    """

    def __init__(
        self,
        n_window: int,
        damping: float = 0.9995,
        bins: Sequence[int] | None = None,
        dtype: type[np.floating] = np.float64,
    ) -> None:
        if n_window < 2:
            raise ValueError("n_window must be >= 2")
        if not (0.0 < damping < 1.0):
            raise ValueError("damping must satisfy 0 < damping < 1")
        self.n_window = int(n_window)
        self.damping = float(damping)
        self.dtype = np.dtype(dtype)
        self.complex_dtype = np.complex64 if self.dtype == np.float32 else np.complex128
        self.bins = (
            np.arange(self.n_window, dtype=np.int64)
            if bins is None
            else np.asarray(bins, dtype=np.int64)
        )
        self.r_pow_n = self.dtype.type(self.damping ** self.n_window)
        self.twiddles = (
            self.damping * np.exp(1j * 2.0 * np.pi * self.bins / self.n_window)
        ).astype(self.complex_dtype)
        self.reset()

    def reset(self) -> None:
        self._buffer = np.zeros(self.n_window, dtype=self.dtype)
        self._idx = 0
        self._state = np.zeros(len(self.bins), dtype=self.complex_dtype)

    def process(self, signal: np.ndarray) -> np.ndarray:
        x = np.asarray(signal, dtype=self.dtype)
        out = np.empty((len(x), len(self.bins)), dtype=self.complex_dtype)
        tw, r_n, buf, state, n, idx = (
            self.twiddles,
            self.r_pow_n,
            self._buffer,
            self._state,
            self.n_window,
            self._idx,
        )
        for i in range(len(x)):
            val = x[i]
            x_old = buf[idx]
            buf[idx] = val
            idx += 1
            if idx == n:
                idx = 0
            state = tw * (state + (val - r_n * x_old))
            out[i] = state
        self._idx, self._state = idx, state
        return out


class RealResonatorSDFT:
    """Guaranteed-stable integer-k SDFT (Lyons & Howard, IEEE SPM July 2021, Fig. 3).

    Converts the complex resonator into a second-order real-valued resonator:
        d[n]   = x[n] - x[n-N]
        r_k[n] = d[n] + 2*cos(2*pi*k/N)*r_k[n-1] - r_k[n-2]
        X_k[n] = W_N^k * r_k[n] - r_k[n-1]

    Proof of guaranteed stability (Eqs. S5-S9): for any quantized p = cos(2*pi*k/N)
    in [-1, 1], conjugate poles satisfy |z| = sqrt(p^2 + (1 - p^2)) = 1 identically.
    Cost per real input sample & single bin: 4 real multiplies, 6 real adds, 0 divides.
    """

    def __init__(
        self,
        n_window: int,
        bins: Sequence[int] | None = None,
        dtype: type[np.floating] = np.float64,
    ) -> None:
        if n_window < 2:
            raise ValueError("n_window must be >= 2")
        self.n_window = int(n_window)
        self.dtype = np.dtype(dtype)
        self.complex_dtype = np.complex64 if self.dtype == np.float32 else np.complex128
        self.bins = (
            np.arange(self.n_window, dtype=np.int64)
            if bins is None
            else np.asarray(bins, dtype=np.int64)
        )
        angles = 2.0 * np.pi * self.bins / self.n_window
        self.c2 = (2.0 * np.cos(angles)).astype(self.dtype)
        self.twiddles = np.exp(1j * angles).astype(self.complex_dtype)
        self.reset()

    def reset(self) -> None:
        self._buffer = np.zeros(self.n_window, dtype=self.dtype)
        self._idx = 0
        self._r1 = np.zeros(len(self.bins), dtype=self.dtype)
        self._r2 = np.zeros(len(self.bins), dtype=self.dtype)

    def process(self, signal: np.ndarray) -> np.ndarray:
        x = np.asarray(signal, dtype=self.dtype)
        out = np.empty((len(x), len(self.bins)), dtype=self.complex_dtype)
        buf, idx, n = self._buffer, self._idx, self.n_window
        r1, r2, c2, tw = self._r1, self._r2, self.c2, self.twiddles
        for i in range(len(x)):
            val = x[i]
            d = val - buf[idx]
            buf[idx] = val
            idx += 1
            if idx == n:
                idx = 0
            r0 = d + c2 * r1 - r2
            out[i] = tw * r0 - r1
            r2 = r1
            r1 = r0
        self._idx, self._r1, self._r2 = idx, r1, r2
        return out


class ModulatedSDFT:
    """Modulated Sliding DFT (mSDFT) (Duda 2010 / Tyagi & Sumathi 2020 Fig. 4).

    Eliminates resonator pole error by demodulating the comb output to DC,
    accumulating with a pure integrator, and modulating back:
        X_0[n] = X_0[n-1] + W_N^{-k*n} * (x[n] - x[n-N])
        X_k[n] = W_N^{k*(n+1)} * X_0[n]
    """

    def __init__(
        self,
        n_window: int,
        bins: Sequence[int] | None = None,
        dtype: type[np.floating] = np.float64,
    ) -> None:
        if n_window < 2:
            raise ValueError("n_window must be >= 2")
        self.n_window = int(n_window)
        self.dtype = np.dtype(dtype)
        self.complex_dtype = np.complex64 if self.dtype == np.float32 else np.complex128
        self.bins = (
            np.arange(self.n_window, dtype=np.int64)
            if bins is None
            else np.asarray(bins, dtype=np.int64)
        )
        # Precomputed periodic N-entry LUT avoids cumulative phasor drift
        n_idx = np.arange(self.n_window, dtype=np.float64)[:, None]
        k_idx = self.bins[None, :].astype(np.float64)
        self._demod_lut = np.exp(-1j * 2.0 * np.pi * k_idx * n_idx / self.n_window).astype(
            self.complex_dtype
        )
        self._mod_lut = np.exp(1j * 2.0 * np.pi * k_idx * (n_idx + 1.0) / self.n_window).astype(
            self.complex_dtype
        )
        self.reset()

    def reset(self) -> None:
        self._buffer = np.zeros(self.n_window, dtype=self.dtype)
        self._idx = 0
        self._step = 0
        self._x0 = np.zeros(len(self.bins), dtype=self.complex_dtype)

    def process(self, signal: np.ndarray) -> np.ndarray:
        x = np.asarray(signal, dtype=self.dtype)
        out = np.empty((len(x), len(self.bins)), dtype=self.complex_dtype)
        buf, idx, n, step = self._buffer, self._idx, self.n_window, self._step
        x0, demod_lut, mod_lut = self._x0, self._demod_lut, self._mod_lut
        for i in range(len(x)):
            val = x[i]
            d = val - buf[idx]
            buf[idx] = val
            idx += 1
            if idx == n:
                idx = 0
            p = step % n
            x0 = x0 + demod_lut[p] * d
            out[i] = mod_lut[p] * x0
            step += 1
        self._idx, self._step, self._x0 = idx, step, x0
        return out


class ResonatorOSDFT:
    """Resonator-Based Observer SDFT (oSDFT) — Plesznik, Kollar & Park (IEEE Access 2022).

    Architecture (Figs. 3 & 4, Eqs. 6-7):
      - NO comb filter and NO N-tap delay line.
      - Global prediction-correction observer loop:
            z_pred[n] = W_N^k * z[n-1]
            y[n]      = sum_k z_pred[n]
            e[n]      = x[n] - y[n]
            z[n]      = z_pred[n] + (alpha / N) * e[n]
            X_k[n]    = N * W_N^k * z[n]

    Hermitian-Symmetry Extension (Vaibhav Gupta, IIT Roorkee):
      When ``hermitian_symmetry=True`` for real-valued signals (e.g., ECG),
      only k = 0..N//2 (N/2 + 1 bins) are evaluated per sample update, halving
      arithmetic & hardware branches while preserving exact feedback y[n].
    """

    def __init__(
        self,
        n_window: int,
        gain_scale: float = 1.0,
        hermitian_symmetry: bool = False,
        apply_hann: bool = False,
        dtype: type[np.floating] = np.float64,
    ) -> None:
        if n_window < 2:
            raise ValueError("n_window must be >= 2")
        if not (0.0 < gain_scale <= 1.0):
            raise ValueError("gain_scale must satisfy 0 < gain_scale <= 1.0")
        self.n_window = int(n_window)
        self.gain_scale = float(gain_scale)
        self.hermitian_symmetry = bool(hermitian_symmetry)
        self.apply_hann = bool(apply_hann)
        self.dtype = np.dtype(dtype)
        self.complex_dtype = np.complex64 if self.dtype == np.float32 else np.complex128
        self.gain = self.dtype.type(self.gain_scale / self.n_window)

        self.n_bins = (self.n_window // 2 + 1) if self.hermitian_symmetry else self.n_window
        k = np.arange(self.n_bins, dtype=np.float64)
        self.twiddles = np.exp(1j * 2.0 * np.pi * k / self.n_window).astype(self.complex_dtype)
        self._fft_scale = (float(self.n_window) * self.twiddles).astype(self.complex_dtype)

        # Weights for real-valued global feedback reconstruction under Hermitian symmetry
        weights = np.ones(self.n_bins, dtype=self.dtype)
        if self.hermitian_symmetry:
            if self.n_window % 2 == 0:
                weights[1:-1] = 2.0
            else:
                weights[1:] = 2.0
        self._fb_weights = weights
        self.reset()

    def reset(self) -> None:
        self._state = np.zeros(self.n_bins, dtype=self.complex_dtype)
        self._last_innovation = 0.0

    @property
    def last_innovation(self) -> float:
        return self._last_innovation

    def _expand_if_needed(self, spec: np.ndarray) -> np.ndarray:
        if not self.hermitian_symmetry:
            return spec
        # Reconstruct full N-bin spectrum via conjugate symmetry only if Hann is requested
        if self.n_window % 2 == 0:
            mirror = np.conj(spec[-2:0:-1])
        else:
            mirror = np.conj(spec[-1:0:-1])
        return np.concatenate((spec, mirror))

    def step(self, x_n: float) -> np.ndarray:
        val = self.dtype.type(x_n)
        pred = self.twiddles * self._state
        y_pred = float(np.dot(pred.real, self._fb_weights))
        err = val - y_pred
        self._state = pred + self.gain * err
        self._last_innovation = float(err)
        spec = self._fft_scale * self._state
        if self.apply_hann:
            full = apply_hann_window_dft(self._expand_if_needed(spec))
            return full[: self.n_bins] if self.hermitian_symmetry else full
        return spec

    def process(self, signal: np.ndarray, return_innovations: bool = False):
        x = np.asarray(signal, dtype=self.dtype)
        m = len(x)
        tw, gain, state, fft_scale = self.twiddles, self.gain, self._state, self._fft_scale
        fb_w = self._fb_weights
        out = np.empty((m, self.n_bins), dtype=self.complex_dtype)
        innovations = np.empty(m, dtype=np.float64) if return_innovations else None
        err = 0.0

        for i in range(m):
            pred = tw * state
            if self.hermitian_symmetry:
                y_pred = float(np.dot(pred.real, fb_w))
            else:
                y_pred = float(pred.real.sum())
            err = x[i] - y_pred
            state = pred + gain * err
            if innovations is not None:
                innovations[i] = float(err)
            spec = fft_scale * state
            if self.apply_hann:
                full = apply_hann_window_dft(self._expand_if_needed(spec))
                out[i] = full[: self.n_bins] if self.hermitian_symmetry else full
            else:
                out[i] = spec

        self._state = state
        if m > 0:
            self._last_innovation = float(err)
        if return_innovations:
            return out, innovations
        return out


class ModulatorOSDFT:
    """Modulator-Based Observer SDFT (oSDFT) — Plesznik, Kollar & Park (IEEE Access 2022).

    Architecture (Fig. 5):
      - NO comb filter and NO N-tap delay line.
      - Each branch replaces the resonator with a demodulator W_N^{-k*n},
        DC integrator z^{-1}, and modulator W_N^{k*(n+1)} driven by the
        global observer error e[n] = x[n] - y[n].
      - Achieves lower fixed-point offset and variance than resonator-based oSDFT
        because a complete twiddle cycle is averaged instead of a single fixed pole.
      - Also supports ``hermitian_symmetry=True`` (N/2 + 1 bins).
    """

    def __init__(
        self,
        n_window: int,
        gain_scale: float = 1.0,
        hermitian_symmetry: bool = False,
        dtype: type[np.floating] = np.float64,
    ) -> None:
        if n_window < 2:
            raise ValueError("n_window must be >= 2")
        if not (0.0 < gain_scale <= 1.0):
            raise ValueError("gain_scale must satisfy 0 < gain_scale <= 1.0")
        self.n_window = int(n_window)
        self.gain_scale = float(gain_scale)
        self.hermitian_symmetry = bool(hermitian_symmetry)
        self.dtype = np.dtype(dtype)
        self.complex_dtype = np.complex64 if self.dtype == np.float32 else np.complex128
        self.gain = self.dtype.type(self.gain_scale / self.n_window)
        self.n_bins = (self.n_window // 2 + 1) if self.hermitian_symmetry else self.n_window

        n_idx = np.arange(self.n_window, dtype=np.float64)[:, None]
        k_idx = np.arange(self.n_bins, dtype=np.float64)[None, :]
        # Conjugated pair: demod_lut = conj(W_N^{k*n}), mod_lut = W_N^{k*(n+1)}
        self._demod_lut = np.exp(-1j * 2.0 * np.pi * k_idx * n_idx / self.n_window).astype(
            self.complex_dtype
        )
        self._mod_lut = np.exp(1j * 2.0 * np.pi * k_idx * (n_idx + 1.0) / self.n_window).astype(
            self.complex_dtype
        )
        weights = np.ones(self.n_bins, dtype=self.dtype)
        if self.hermitian_symmetry:
            if self.n_window % 2 == 0:
                weights[1:-1] = 2.0
            else:
                weights[1:] = 2.0
        self._fb_weights = weights
        self.reset()

    def reset(self) -> None:
        self._integrator = np.zeros(self.n_bins, dtype=self.complex_dtype)
        self._step = 0
        self._last_innovation = 0.0

    def process(self, signal: np.ndarray, return_innovations: bool = False):
        x = np.asarray(signal, dtype=self.dtype)
        m = len(x)
        n = self.n_window
        u = self._integrator
        step = self._step
        gain = self.gain
        fb_w = self._fb_weights
        demod_lut, mod_lut = self._demod_lut, self._mod_lut
        n_float = float(n)

        out = np.empty((m, self.n_bins), dtype=self.complex_dtype)
        innovations = np.empty(m, dtype=np.float64) if return_innovations else None
        err = 0.0

        for i in range(m):
            p = step % n
            # Predicted output at index n uses modulator phase of current step
            pred = mod_lut[p - 1] * u if i > 0 or step > 0 else np.zeros(self.n_bins, dtype=self.complex_dtype)
            # Wait: for exact step alignment, mod_lut[(step - 1) % n] == exp(j*2*pi*k*step/N)
            if self.hermitian_symmetry:
                y_pred = float(np.dot(pred.real, fb_w))
            else:
                y_pred = float(pred.real.sum())
            err = x[i] - y_pred
            u = u + (gain * err) * demod_lut[p]
            if innovations is not None:
                innovations[i] = float(err)
            out[i] = n_float * (mod_lut[p] * u)
            step += 1

        self._integrator = u
        self._step = step
        if m > 0:
            self._last_innovation = float(err)
        if return_innovations:
            return out, innovations
        return out


# Backward-compatible alias
ObserverBasedSDFT = ResonatorOSDFT


@dataclass
class SparseOSDFTResult:
    """Output of SparseOSDFT over a signal."""

    freqs_hz: np.ndarray
    complex_trajectories: np.ndarray  # shape: (n_samples, n_freqs)
    amplitudes: np.ndarray            # single-sided peak amplitudes, shape: (n_samples, n_freqs)
    reconstructed: np.ndarray         # y_pred[n]
    innovations: np.ndarray           # e[n] = x[n] - y_pred[n]


class SparseOSDFT:
    """Selective-frequency observer resonator bank for non-grid ECG tracking.

    Note: Standard oSDFT (Plesznik 2022) computes all N bins (or N/2+1 under
    Hermitian symmetry) to guarantee exact window equivalence. This auxiliary
    selective-frequency bank tracks K targeted clinical frequencies (e.g.,
    0.5 Hz baseline, 5-15 Hz QRS, 50/60 Hz mains) in O(K) operations for
    continuous band-envelope visualization.
    """

    def __init__(
        self,
        fs: float,
        freqs_hz: Sequence[float],
        tracking_rate: float = 0.05,
        include_dc: bool = True,
        pole_radius: float = 1.0,
    ) -> None:
        if fs <= 0:
            raise ValueError("fs must be > 0")
        if not (0.0 < tracking_rate < 1.0):
            raise ValueError("tracking_rate must satisfy 0 < tracking_rate < 1")
        if not (0.9 <= pole_radius <= 1.0):
            raise ValueError("pole_radius must satisfy 0.9 <= pole_radius <= 1.0")

        nyquist = fs / 2.0
        clean_freqs = sorted({float(f) for f in freqs_hz if 0.0 < float(f) < nyquist})
        self.fs = float(fs)
        self.include_dc = bool(include_dc)
        self.pos_freqs = np.asarray(clean_freqs, dtype=np.float64)
        self.freqs_hz = (
            np.concatenate(([0.0], self.pos_freqs)) if self.include_dc else self.pos_freqs.copy()
        )
        self.pole_radius = float(pole_radius)
        self.tracking_rate = float(tracking_rate)

        n_dof = (1 if self.include_dc else 0) + 2 * len(self.pos_freqs)
        if n_dof == 0:
            raise ValueError("At least one valid frequency (< Nyquist) or DC must be specified.")
        self.gain = self.tracking_rate / float(n_dof) * 2.0
        self.twiddles = self.pole_radius * np.exp(1j * 2.0 * np.pi * self.pos_freqs / self.fs)
        self.reset()

    def reset(self) -> None:
        self._dc_state = 0.0
        self._pos_state = np.zeros(len(self.pos_freqs), dtype=np.complex128)

    def process(self, signal: np.ndarray) -> SparseOSDFTResult:
        x = np.asarray(signal, dtype=np.float64)
        m = len(x)
        n_freqs = len(self.freqs_hz)
        trajectories = np.empty((m, n_freqs), dtype=np.complex128)
        reconstructed = np.empty(m, dtype=np.float64)
        innovations = np.empty(m, dtype=np.float64)

        tw, gain, r, inc_dc = self.twiddles, self.gain, self.pole_radius, self.include_dc
        dc, pos = self._dc_state, self._pos_state

        for i in range(m):
            pred_pos = tw * pos
            pred_dc = r * dc if inc_dc else 0.0
            y_pred = pred_dc + 2.0 * float(pred_pos.real.sum())
            err = x[i] - y_pred
            if inc_dc:
                dc = pred_dc + gain * err
            pos = pred_pos + gain * err
            if inc_dc:
                trajectories[i, 0] = dc
                trajectories[i, 1:] = pos
            else:
                trajectories[i] = pos
            reconstructed[i] = y_pred
            innovations[i] = err

        self._dc_state, self._pos_state = dc, pos

        amplitudes = np.abs(trajectories)
        if inc_dc:
            amplitudes[:, 1:] *= 2.0
        else:
            amplitudes *= 2.0

        return SparseOSDFTResult(
            freqs_hz=self.freqs_hz.copy(),
            complex_trajectories=trajectories,
            amplitudes=amplitudes,
            reconstructed=reconstructed,
            innovations=innovations,
        )


SparseObserverSDFT = SparseOSDFT
