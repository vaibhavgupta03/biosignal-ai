"""ECG CSV/WFDB upload, live reprocessing, side-by-side compare, and history endpoints."""

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile

from ..config import settings
from ..core.io.csv_loader import load_ecg_csv
from ..core.io.wfdb_loader import load_wfdb_files
from ..core.pipeline import run_ecg_analysis
from ..db.raw_store import delete_raw_signals, load_raw_signals, save_raw_signals
from ..db.store import store
from ..schemas.ecg import AnalysisSummary, ReprocessRequest

router = APIRouter(tags=["ECG Analysis"])


@router.post("/analyze")
async def analyze_ecg_upload(
    file: UploadFile = File(...),
    fs: float | None = Form(default=None),
    column: str | None = Form(default=None),
    low_hz: float = Form(default=0.5),
    high_hz: float = Form(default=40.0),
    powerline_freq: float | None = Form(default=None),
    auto_detect_powerline: bool = Form(default=True),
) -> dict:
    """Upload a CSV ECG recording (single or multi-lead) and run the full pipeline."""
    raw_bytes = await file.read()
    if len(raw_bytes) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds max allowed size ({settings.max_upload_bytes // (1024*1024)} MB).",
        )
    try:
        loaded = load_ecg_csv(
            raw_bytes=raw_bytes,
            fs_override=fs,
            column_override=column,
            default_fs=settings.dsp.default_fs,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    analysis = run_ecg_analysis(
        signal=loaded.signal,
        fs=loaded.fs,
        filename=file.filename or "upload.csv",
        lead_name=loaded.lead_name,
        inferred_fs=loaded.inferred_fs,
        nan_interpolated_count=loaded.nan_interpolated_count,
        low_hz=low_hz,
        high_hz=high_hz,
        powerline_freq=powerline_freq,
        auto_detect_powerline=auto_detect_powerline,
    )
    analysis["metadata"]["available_columns"] = loaded.available_columns
    analysis["metadata"]["source_format"] = "csv"
    analysis["metadata"]["can_reprocess"] = True
    save_raw_signals(
        analysis["id"],
        loaded.leads or {loaded.lead_name: loaded.signal},
        loaded.fs,
    )
    store.save(analysis)
    return analysis


@router.post("/analyze/wfdb")
async def analyze_wfdb_upload(
    hea_file: UploadFile = File(...),
    dat_file: UploadFile = File(...),
    lead: str | None = Form(default=None),
    low_hz: float = Form(default=0.5),
    high_hz: float = Form(default=40.0),
    powerline_freq: float | None = Form(default=None),
    auto_detect_powerline: bool = Form(default=True),
) -> dict:
    """Upload a PhysioNet WFDB (.hea + .dat) ECG record and analyze it with lead selection."""
    hea_bytes = await hea_file.read()
    dat_bytes = await dat_file.read()
    if len(hea_bytes) + len(dat_bytes) > settings.max_upload_bytes * 2:
        raise HTTPException(status_code=413, detail="WFDB files exceed size limit.")
    try:
        loaded = load_wfdb_files(
            hea_bytes=hea_bytes,
            dat_bytes=dat_bytes,
            hea_filename=hea_file.filename or "record.hea",
            dat_filename=dat_file.filename or "record.dat",
            lead_override=lead,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    analysis = run_ecg_analysis(
        signal=loaded.leads[loaded.selected_lead],
        fs=loaded.fs,
        filename=f"{loaded.record_name}.dat",
        lead_name=loaded.selected_lead,
        inferred_fs=True,
        nan_interpolated_count=loaded.nan_interpolated_count,
        low_hz=low_hz,
        high_hz=high_hz,
        powerline_freq=powerline_freq,
        auto_detect_powerline=auto_detect_powerline,
    )
    analysis["metadata"]["available_columns"] = loaded.available_leads
    analysis["metadata"]["source_format"] = "wfdb"
    analysis["metadata"]["can_reprocess"] = True
    save_raw_signals(analysis["id"], loaded.leads, loaded.fs)
    store.save(analysis)
    return analysis


@router.get("/recordings/compare")
def compare_recordings(
    id_a: str = Query(..., description="First analysis recording ID"),
    id_b: str = Query(..., description="Second analysis recording ID"),
) -> dict:
    """Return side-by-side summary metrics and exact deltas for two recordings."""
    rec_a = store.get(id_a)
    rec_b = store.get(id_b)
    if rec_a is None or rec_b is None:
        raise HTTPException(status_code=404, detail="One or both recordings were not found.")

    def _diff(a, b):
        if a is None or b is None:
            return None
        return round(float(b) - float(a), 3)

    def _pack(r: dict) -> dict:
        return {
            "id": r["id"],
            "filename": r["metadata"]["filename"],
            "lead_name": r["metadata"]["lead_name"],
            "fs": r["metadata"]["fs"],
            "duration_s": r["metadata"]["duration_s"],
            "mean_hr_bpm": r["hrv"]["mean_hr_bpm"],
            "mean_rr_ms": r["hrv"]["mean_rr_ms"],
            "sdnn_ms": r["hrv"]["sdnn_ms"],
            "rmssd_ms": r["hrv"]["rmssd_ms"],
            "pnn50_pct": r["hrv"]["pnn50_pct"],
            "cv_rr": r["hrv"]["cv_rr"],
            "sqi_score": r["sqi"]["overall_score"],
            "sqi_grade": r["sqi"]["grade"],
            "snr_db": r["noise"]["snr_db"],
            "dominant_freq_hz": r["spectral"]["dominant_freq_hz"],
            "primary_label": r["screening"]["primary_label"],
            "primary_code": r["screening"]["primary_code"],
            "stress_index": (r.get("lpc_stress") or {}).get("stress_index"),
            "stress_level": (r.get("lpc_stress") or {}).get("stress_level"),
            "band_power_ratios": r["spectral"]["band_power_ratios"],
        }

    a, b = _pack(rec_a), _pack(rec_b)
    return {
        "recording_a": a,
        "recording_b": b,
        "deltas": {
            "mean_hr_bpm": _diff(a["mean_hr_bpm"], b["mean_hr_bpm"]),
            "sdnn_ms": _diff(a["sdnn_ms"], b["sdnn_ms"]),
            "rmssd_ms": _diff(a["rmssd_ms"], b["rmssd_ms"]),
            "sqi_score": _diff(a["sqi_score"], b["sqi_score"]),
            "snr_db": _diff(a["snr_db"], b["snr_db"]),
            "dominant_freq_hz": _diff(a["dominant_freq_hz"], b["dominant_freq_hz"]),
            "stress_index": _diff(a["stress_index"], b["stress_index"]),
        },
    }


@router.post("/recordings/{analysis_id}/reprocess")
def reprocess_recording(analysis_id: str, req: ReprocessRequest) -> dict:
    """Re-run preprocessing & full analysis on a stored full-resolution recording.

    Powers the interactive Live Filter Tuner and multi-lead switcher without
    requiring the user to re-upload their file.
    """
    existing = store.get(analysis_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Analysis recording not found.")

    raw_bundle = load_raw_signals(analysis_id)
    if raw_bundle is None:
        raise HTTPException(
            status_code=409,
            detail="Full-resolution raw signal is not cached for this older recording. Re-upload or analyze a sample to tune filters.",
        )

    leads, fs = raw_bundle
    if req.high_hz <= req.low_hz:
        raise HTTPException(status_code=400, detail="Low-pass cutoff must be greater than high-pass cutoff.")

    lead_name = (
        req.lead_name
        if req.lead_name and req.lead_name in leads
        else existing["metadata"]["lead_name"]
    )
    if lead_name not in leads:
        lead_name = next(iter(leads.keys()))

    updated = run_ecg_analysis(
        signal=leads[lead_name],
        fs=fs,
        filename=existing["metadata"]["filename"],
        lead_name=lead_name,
        inferred_fs=existing["metadata"].get("inferred_fs", False),
        nan_interpolated_count=existing["metadata"].get("nan_interpolated_count", 0),
        low_hz=req.low_hz,
        high_hz=req.high_hz,
        powerline_freq=req.powerline_freq,
        auto_detect_powerline=req.auto_detect_powerline,
    )
    # Keep the same recording ID & timestamp so history stays clean and synced
    updated["id"] = analysis_id
    updated["created_at"] = existing["created_at"]
    updated["metadata"]["available_columns"] = list(leads.keys())
    updated["metadata"]["source_format"] = existing["metadata"].get("source_format", "csv")
    updated["metadata"]["can_reprocess"] = True
    if "sample_scenario" in existing["metadata"]:
        updated["metadata"]["sample_scenario"] = existing["metadata"]["sample_scenario"]
    if "expected_pattern" in existing["metadata"]:
        updated["metadata"]["expected_pattern"] = existing["metadata"]["expected_pattern"]
    store.save(updated)
    return updated


@router.get("/recordings", response_model=list[AnalysisSummary])
def list_recordings(limit: int = 50) -> list[AnalysisSummary]:
    rows = store.list_summaries(limit=max(1, min(limit, 200)))
    return [AnalysisSummary(**r) for r in rows]


@router.get("/recordings/{analysis_id}")
def get_recording(analysis_id: str) -> dict:
    record = store.get(analysis_id)
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis recording not found.")
    return record


@router.delete("/recordings/{analysis_id}")
def delete_recording(analysis_id: str) -> dict:
    removed = store.delete(analysis_id)
    delete_raw_signals(analysis_id)
    if not removed:
        raise HTTPException(status_code=404, detail="Analysis recording not found.")
    return {"deleted": True, "id": analysis_id}
