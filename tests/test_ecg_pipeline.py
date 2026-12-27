"""End-to-end ECG pipeline tests across all synthetic research scenarios."""

import numpy as np
import pytest

from backend.core.io.csv_loader import load_ecg_csv
from backend.core.io.synthetic import SAMPLE_SCENARIOS, generate_synthetic_ecg
from backend.core.pipeline import run_ecg_analysis


@pytest.mark.parametrize("scenario_id", list(SAMPLE_SCENARIOS.keys()))
def test_pipeline_all_scenarios(scenario_id: str):
    _t, ecg, fs, sc = generate_synthetic_ecg(scenario_id)
    res = run_ecg_analysis(signal=ecg, fs=fs, filename=f"{scenario_id}.csv")
    assert res["metadata"]["fs"] == fs
    assert res["screening"]["primary_code"] == sc.expected_pattern, (
        f"Scenario {scenario_id}: expected {sc.expected_pattern}, "
        f"got {res['screening']['primary_code']} "
        f"(HR={res['hrv']['mean_hr_bpm']}, SQI={res['sqi']['overall_score']}, "
        f"CV_RR={res['hrv']['cv_rr']}, RMSSD={res['hrv']['rmssd_ms']}, "
        f"outlier_ratio={res['hrv']['outlier_rr_ratio']})"
    )


def test_normal_sinus_hr_accuracy():
    _t, ecg, fs, _sc = generate_synthetic_ecg("normal_sinus")
    res = run_ecg_analysis(signal=ecg, fs=fs)
    assert res["hrv"]["mean_hr_bpm"] == pytest.approx(72.0, abs=4.0)
    assert res["sqi"]["overall_score"] >= 70.0
    assert res["sqi"]["is_reliable"] is True
    assert res["preprocessing"]["powerline_removed_hz"] == 50.0


def test_csv_loader_headerless_and_headered():
    t, ecg, fs, _sc = generate_synthetic_ecg("normal_sinus", duration_s=5.0)
    # Headered with time column
    lines = ["time_s,ecg_mv"] + [f"{ti:.6f},{ei:.6f}" for ti, ei in zip(t, ecg)]
    loaded = load_ecg_csv("\n".join(lines).encode("utf-8"))
    assert loaded.inferred_fs is True
    assert loaded.fs == pytest.approx(fs, abs=1.0)
    assert loaded.lead_name == "ecg_mv"

    # Headerless single column
    raw_single = "\n".join(f"{ei:.6f}" for ei in ecg).encode("utf-8")
    loaded2 = load_ecg_csv(raw_single, fs_override=360.0)
    assert loaded2.fs == 360.0
    assert len(loaded2.signal) == len(ecg)


def test_csv_loader_handles_nans():
    _t, ecg, _fs, _sc = generate_synthetic_ecg("normal_sinus", duration_s=4.0)
    vals = ecg.copy()
    vals[10] = np.nan
    vals[25] = np.nan
    text = "ecg\n" + "\n".join("" if np.isnan(v) else f"{v:.6f}" for v in vals)
    loaded = load_ecg_csv(text.encode("utf-8"))
    assert loaded.nan_interpolated_count == 2
    assert np.all(np.isfinite(loaded.signal))
