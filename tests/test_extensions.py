"""Tests for live reprocessing, multi-lead switching, comparison, WFDB loader, and LPC stress module."""

import tempfile
from pathlib import Path

import numpy as np
import wfdb
from fastapi.testclient import TestClient

from backend.core.io.synthetic import generate_synthetic_ecg
from backend.core.layer3_screening.lpc_stress import compute_yule_walker_lpc
from backend.main import app


client = TestClient(app)


def test_lpc_coefficients_and_residual():
    t = np.arange(1000, dtype=np.float64) / 360.0
    sig = np.sin(2 * np.pi * 10.0 * t)
    coeffs, err_ratio = compute_yule_walker_lpc(sig, order=8)
    assert len(coeffs) == 8
    assert np.all(np.isfinite(coeffs))
    # Pure sinusoid is highly predictable via AR(8)
    assert err_ratio < 0.05


def test_reprocess_and_compare_endpoints():
    r_a = client.post("/api/samples/normal_sinus/analyze")
    r_b = client.post("/api/samples/tachycardia/analyze")
    assert r_a.status_code == 200 and r_b.status_code == 200
    a, b = r_a.json(), r_b.json()
    assert a["lpc_stress"]["stress_index"] is not None
    assert a["metadata"]["can_reprocess"] is True

    # Live filter tuner reprocess
    rep = client.post(
        f"/api/recordings/{a['id']}/reprocess",
        json={"low_hz": 1.0, "high_hz": 30.0, "auto_detect_powerline": True},
    )
    assert rep.status_code == 200
    updated = rep.json()
    assert updated["id"] == a["id"]
    assert updated["preprocessing"]["bandpass_low_hz"] == 1.0
    assert updated["preprocessing"]["bandpass_high_hz"] == 30.0

    # Side-by-side comparison
    cmp_res = client.get(f"/api/recordings/compare?id_a={a['id']}&id_b={b['id']}")
    assert cmp_res.status_code == 200
    payload = cmp_res.json()
    assert payload["deltas"]["mean_hr_bpm"] > 40.0

    client.delete(f"/api/recordings/{a['id']}")
    client.delete(f"/api/recordings/{b['id']}")


def test_multilead_csv_and_lead_switching():
    t, ecg1, fs, _ = generate_synthetic_ecg("normal_sinus", duration_s=6.0)
    _, ecg2, _, _ = generate_synthetic_ecg("tachycardia", duration_s=6.0)
    lines = ["time_s,MLII,V1"] + [f"{ti:.5f},{a:.5f},{b:.5f}" for ti, a, b in zip(t, ecg1, ecg2)]
    res = client.post(
        "/api/analyze",
        files={"file": ("dual_lead.csv", "\n".join(lines).encode("utf-8"), "text/csv")},
    )
    assert res.status_code == 200
    data = res.json()
    assert set(data["metadata"]["available_columns"]) == {"MLII", "V1"}
    assert data["metadata"]["lead_name"] == "MLII"
    hr_mlii = data["hrv"]["mean_hr_bpm"]

    sw = client.post(
        f"/api/recordings/{data['id']}/reprocess",
        json={"low_hz": 0.5, "high_hz": 40.0, "lead_name": "V1"},
    )
    assert sw.status_code == 200
    assert sw.json()["metadata"]["lead_name"] == "V1"
    assert sw.json()["hrv"]["mean_hr_bpm"] > hr_mlii + 35.0
    client.delete(f"/api/recordings/{data['id']}")


def test_wfdb_upload_endpoint():
    _, ecg1, fs, _ = generate_synthetic_ecg("normal_sinus", duration_s=6.0)
    _, ecg2, _, _ = generate_synthetic_ecg("bradycardia", duration_s=6.0)
    p_sig = np.column_stack([ecg1, ecg2])
    with tempfile.TemporaryDirectory() as tmp:
        wfdb.wrsamp(
            "demo_rec",
            fs=int(fs),
            units=["mV", "mV"],
            sig_name=["MLII", "V5"],
            p_signal=p_sig,
            write_dir=tmp,
        )
        hea_bytes = (Path(tmp) / "demo_rec.hea").read_bytes()
        dat_bytes = (Path(tmp) / "demo_rec.dat").read_bytes()

    res = client.post(
        "/api/analyze/wfdb",
        files={
            "hea_file": ("demo_rec.hea", hea_bytes, "application/octet-stream"),
            "dat_file": ("demo_rec.dat", dat_bytes, "application/octet-stream"),
        },
        data={"lead": "V5"},
    )
    assert res.status_code == 200
    out = res.json()
    assert out["metadata"]["source_format"] == "wfdb"
    assert out["metadata"]["lead_name"] == "V5"
    assert set(out["metadata"]["available_columns"]) == {"MLII", "V5"}
    assert out["screening"]["primary_code"] == "BRADYCARDIA_PATTERN"
    client.delete(f"/api/recordings/{out['id']}")


def test_validation_summary_comparison_lab_and_features_csv():
    val = client.get("/api/validation/summary")
    assert val.status_code == 200
    v_data = val.json()
    assert v_data["aggregate"]["total_records"] >= 3
    assert v_data["aggregate"]["f1_pct"] >= 90.0

    lab = client.post("/api/sdft/comparison-lab", json={"n_window": 64, "n_samples": 600})
    assert lab.status_code == 200
    l_data = lab.json()
    assert len(l_data["summary_table"]) == 8
    assert len(l_data["snr_levels_db"]) == 4
    assert len(l_data["step_indices"]) > 10

    s = client.post("/api/samples/mitbih_100/analyze")
    assert s.status_code == 200
    aid = s.json()["id"]
    assert s.json()["rpeaks"]["validation"]["f1_pct"] >= 95.0
    feat_csv = client.get(f"/api/recordings/{aid}/report?fmt=features_csv")
    assert feat_csv.status_code == 200
    assert "category,feature_name,value" in feat_csv.text
    client.delete(f"/api/recordings/{aid}")
