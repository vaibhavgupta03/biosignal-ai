"""Realistic synthetic ECG generator for development, benchmarking, and API samples."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import numpy as np
import pandas as pd


@dataclass(frozen=True)
class SampleScenario:
    id: str
    title: str
    description: str
    fs: float
    duration_s: float
    expected_pattern: str


SAMPLE_SCENARIOS: dict[str, SampleScenario] = {
    "normal_sinus": SampleScenario(
        id="normal_sinus",
        title="Normal Sinus Rhythm (~72 bpm)",
        description="Clean single-lead ECG with subtle respiratory sinus arrhythmia and minor 50 Hz mains.",
        fs=360.0,
        duration_s=15.0,
        expected_pattern="NORMAL_SINUS_LIKE",
    ),
    "bradycardia": SampleScenario(
        id="bradycardia",
        title="Sinus Bradycardia (~46 bpm)",
        description="Regular slow resting rhythm below 60 bpm with mild baseline drift.",
        fs=360.0,
        duration_s=15.0,
        expected_pattern="BRADYCARDIA_PATTERN",
    ),
    "tachycardia": SampleScenario(
        id="tachycardia",
        title="Sinus Tachycardia (~128 bpm)",
        description="Fast regular rhythm above 100 bpm with slight EMG noise.",
        fs=360.0,
        duration_s=15.0,
        expected_pattern="TACHYCARDIA_PATTERN",
    ),
    "irregular_afib_like": SampleScenario(
        id="irregular_afib_like",
        title="Irregular Rhythm / AFib-like (~94 bpm)",
        description="Highly irregular RR intervals with absent P-waves and fibrillatory baseline ripple.",
        fs=360.0,
        duration_s=20.0,
        expected_pattern="IRREGULAR_RHYTHM_CANDIDATE",
    ),
    "ectopic_pvc_like": SampleScenario(
        id="ectopic_pvc_like",
        title="Occasional Ectopic / PVC-like Beats (~76 bpm)",
        description="Sinus baseline interrupted by premature wide, inverted-morphology beats.",
        fs=360.0,
        duration_s=18.0,
        expected_pattern="ECTOPIC_CANDIDATE",
    ),
    "noisy_artifact": SampleScenario(
        id="noisy_artifact",
        title="Noisy / Artifact-Corrupted ECG",
        description="Strong baseline wander, 50 Hz power-line interference, EMG bursts, and motion spikes.",
        fs=360.0,
        duration_s=15.0,
        expected_pattern="UNRELIABLE_SIGNAL",
    ),
}


def _beat_waveform(t_rel: np.ndarray, is_pvc: bool = False, include_p: bool = True) -> np.ndarray:
    """Sum-of-Gaussians P-Q-R-S-T morphological beat model (in mV)."""
    if is_pvc:
        # Wide, bizarre premature ventricular contraction-like morphology
        return (
            -0.35 * np.exp(-0.5 * ((t_rel + 0.045) / 0.025) ** 2)
            + 1.35 * np.exp(-0.5 * ((t_rel - 0.005) / 0.032) ** 2)
            - 0.65 * np.exp(-0.5 * ((t_rel - 0.065) / 0.030) ** 2)
            - 0.40 * np.exp(-0.5 * ((t_rel - 0.24) / 0.060) ** 2)
        )
    p = 0.14 * np.exp(-0.5 * ((t_rel + 0.16) / 0.022) ** 2) if include_p else 0.0
    q = -0.16 * np.exp(-0.5 * ((t_rel + 0.032) / 0.009) ** 2)
    r = 1.15 * np.exp(-0.5 * ((t_rel - 0.000) / 0.011) ** 2)
    s = -0.32 * np.exp(-0.5 * ((t_rel - 0.030) / 0.010) ** 2)
    t_wave = 0.30 * np.exp(-0.5 * ((t_rel - 0.24) / 0.045) ** 2)
    return p + q + r + s + t_wave


def generate_synthetic_ecg(
    scenario_id: str = "normal_sinus",
    seed: int = 42,
    fs: float | None = None,
    duration_s: float | None = None,
) -> tuple[np.ndarray, np.ndarray, float, SampleScenario]:
    """Generate a synthetic ECG recording matching a named research scenario."""
    if scenario_id not in SAMPLE_SCENARIOS:
        raise ValueError(f"Unknown scenario '{scenario_id}'. Valid: {list(SAMPLE_SCENARIOS)}")
    sc = SAMPLE_SCENARIOS[scenario_id]
    rng = np.random.default_rng(seed)
    sample_rate = float(fs or sc.fs)
    dur = float(duration_s or sc.duration_s)
    n = int(round(sample_rate * dur))
    t = np.arange(n, dtype=np.float64) / sample_rate
    ecg = np.zeros(n, dtype=np.float64)

    # Build beat schedule (R-peak times)
    beat_times: list[float] = []
    beat_is_pvc: list[bool] = []
    cur_t = 0.45

    if scenario_id == "normal_sinus":
        base_rr = 60.0 / 72.0
        while cur_t < dur - 0.35:
            beat_times.append(cur_t)
            beat_is_pvc.append(False)
            cur_t += base_rr + 0.025 * np.sin(2 * np.pi * 0.25 * cur_t) + rng.normal(0, 0.012)
    elif scenario_id == "bradycardia":
        base_rr = 60.0 / 46.0
        while cur_t < dur - 0.35:
            beat_times.append(cur_t)
            beat_is_pvc.append(False)
            cur_t += base_rr + 0.03 * np.sin(2 * np.pi * 0.2 * cur_t) + rng.normal(0, 0.015)
    elif scenario_id == "tachycardia":
        base_rr = 60.0 / 128.0
        while cur_t < dur - 0.25:
            beat_times.append(cur_t)
            beat_is_pvc.append(False)
            cur_t += base_rr + rng.normal(0, 0.008)
    elif scenario_id == "irregular_afib_like":
        while cur_t < dur - 0.30:
            beat_times.append(cur_t)
            beat_is_pvc.append(False)
            rr = rng.uniform(0.38, 1.05)
            cur_t += rr
    elif scenario_id == "ectopic_pvc_like":
        base_rr = 60.0 / 76.0
        idx = 0
        while cur_t < dur - 0.35:
            is_pvc = (idx > 0 and idx % 5 == 3)
            beat_times.append(cur_t)
            beat_is_pvc.append(is_pvc)
            if is_pvc:
                # Compensatory pause after PVC
                cur_t += base_rr * 1.48
            elif (idx + 1) % 5 == 3:
                # Premature coupling interval before PVC
                cur_t += base_rr * 0.56
            else:
                cur_t += base_rr + rng.normal(0, 0.012)
            idx += 1
    elif scenario_id == "noisy_artifact":
        base_rr = 60.0 / 78.0
        while cur_t < dur - 0.35:
            beat_times.append(cur_t)
            beat_is_pvc.append(False)
            cur_t += base_rr + rng.normal(0, 0.02)

    include_p = scenario_id != "irregular_afib_like"
    for bt, pvc in zip(beat_times, beat_is_pvc):
        mask = (t >= bt - 0.35) & (t <= bt + 0.45)
        ecg[mask] += _beat_waveform(t[mask] - bt, is_pvc=pvc, include_p=include_p)

    # Scenario-specific realistic artifacts
    if scenario_id == "normal_sinus":
        ecg += 0.08 * np.sin(2 * np.pi * 0.22 * t)
        ecg += 0.06 * np.sin(2 * np.pi * 50.0 * t)
        ecg += 0.02 * rng.normal(size=n)
    elif scenario_id == "bradycardia":
        ecg += 0.14 * np.sin(2 * np.pi * 0.18 * t)
        ecg += 0.03 * np.sin(2 * np.pi * 60.0 * t)
        ecg += 0.025 * rng.normal(size=n)
    elif scenario_id == "tachycardia":
        ecg += 0.10 * np.sin(2 * np.pi * 0.30 * t)
        ecg += 0.05 * np.sin(2 * np.pi * 50.0 * t)
        ecg += 0.04 * rng.normal(size=n)
    elif scenario_id == "irregular_afib_like":
        # Fibrillatory f-waves (4-8 Hz low amplitude ripple)
        ecg += 0.045 * np.sin(2 * np.pi * 5.8 * t) + 0.03 * np.sin(2 * np.pi * 7.1 * t)
        ecg += 0.08 * np.sin(2 * np.pi * 0.20 * t)
        ecg += 0.025 * rng.normal(size=n)
    elif scenario_id == "ectopic_pvc_like":
        ecg += 0.09 * np.sin(2 * np.pi * 0.24 * t)
        ecg += 0.04 * np.sin(2 * np.pi * 50.0 * t)
        ecg += 0.02 * rng.normal(size=n)
    elif scenario_id == "noisy_artifact":
        ecg += 0.95 * np.sin(2 * np.pi * 0.22 * t) + 0.55 * np.cos(2 * np.pi * 0.09 * t)
        ecg += 0.55 * np.sin(2 * np.pi * 50.0 * t)
        # Heavy broadband EMG & motion burst noise
        ecg += 0.65 * rng.normal(size=n)
        burst_mask = ((t >= 3.0) & (t <= 6.5)) | ((t >= 10.0) & (t <= 12.5))
        ecg[burst_mask] += 1.4 * rng.normal(size=int(np.sum(burst_mask)))
        ecg = np.clip(ecg, -1.6, 1.6)  # simulate ADC clipping

    return t, ecg, sample_rate, sc


def save_sample_csvs(output_dir: Path) -> list[Path]:
    """Generate and save all built-in sample CSV recordings to disk."""
    output_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []
    for scenario_id in SAMPLE_SCENARIOS:
        t, ecg, _fs, _sc = generate_synthetic_ecg(scenario_id)
        out_path = output_dir / f"{scenario_id}.csv"
        pd.DataFrame({"time_s": np.round(t, 6), "ecg_mv": np.round(ecg, 6)}).to_csv(
            out_path, index=False
        )
        saved.append(out_path)
    return saved
