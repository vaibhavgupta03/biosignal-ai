"""FastAPI REST integration tests covering upload, samples, SDFT, and report exports."""

from fastapi.testclient import TestClient

from backend.core.io.synthetic import generate_synthetic_ecg
from backend.main import app


client = TestClient(app)


def test_health_and_config():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    c = client.get("/api/config")
    assert c.status_code == 200
    assert "dsp_defaults" in c.json()


def test_samples_analyze_and_report_exports():
    s = client.get("/api/samples")
    assert s.status_code == 200
    assert len(s.json()) >= 6

    res = client.post("/api/samples/normal_sinus/analyze")
    assert res.status_code == 200
    analysis = res.json()
    aid = analysis["id"]

    # Retrieve from SQLite history
    got = client.get(f"/api/recordings/{aid}")
    assert got.status_code == 200
    assert got.json()["id"] == aid

    # Export all 4 report formats
    for fmt, expected_ct in (
        ("json", "application/json"),
        ("md", "text/markdown"),
        ("csv", "text/csv"),
        ("pdf", "application/pdf"),
    ):
        rep = client.get(f"/api/recordings/{aid}/report?fmt={fmt}")
        assert rep.status_code == 200
        assert expected_ct in rep.headers["content-type"]
        assert len(rep.content) > 100

    # Delete cleanly
    deleted = client.delete(f"/api/recordings/{aid}")
    assert deleted.status_code == 200
    assert client.get(f"/api/recordings/{aid}").status_code == 404


def test_upload_csv_and_sdft_endpoints():
    t, ecg, _fs, _sc = generate_synthetic_ecg("tachycardia", duration_s=8.0)
    csv_text = "time_s,ecg_mv\n" + "\n".join(f"{ti:.5f},{ei:.5f}" for ti, ei in zip(t, ecg))
    res = client.post(
        "/api/analyze",
        files={"file": ("tachy.csv", csv_text.encode("utf-8"), "text/csv")},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["screening"]["primary_code"] == "TACHYCARDIA_PATTERN"
    client.delete(f"/api/recordings/{data['id']}")

    bench = client.post("/api/sdft/benchmark", json={"n_window": 64, "n_samples": 600})
    assert bench.status_code == 200
    assert len(bench.json()["metrics"]) == 8

    comp = client.post(
        "/api/sdft/compare",
        json={"signal": ecg[:400].tolist(), "fs": 360.0, "n_window": 64},
    )
    assert comp.status_code == 200
    assert comp.json()["rmse_observer_vs_fft"] < 1e-6
    assert comp.json()["rmse_modulator_osdft_vs_rfft"] < 1e-6
