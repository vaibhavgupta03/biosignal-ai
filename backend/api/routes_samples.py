"""Built-in real MIT-BIH Arrhythmia Database excerpts + synthetic ECG sample scenarios."""

import json
from pathlib import Path
from fastapi import APIRouter, HTTPException
import numpy as np
import pandas as pd

from ..config import SAMPLES_DIR
from ..core.io.synthetic import SAMPLE_SCENARIOS, generate_synthetic_ecg
from ..core.pipeline import run_ecg_analysis
from ..db.raw_store import save_raw_signals
from ..db.store import store
from ..schemas.ecg import SampleInfo

router = APIRouter(tags=["Sample ECGs & Validation"])

MITBIH_DIR = SAMPLES_DIR / "mitbih"


def _load_mitbih_manifest() -> list[dict]:
    manifest_path = MITBIH_DIR / "manifest.json"
    if not manifest_path.exists():
        return []
    try:
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception:
        return []


def _load_mitbih_record(sample_id: str) -> tuple[np.ndarray, float, list[int], dict] | None:
    entries = _load_mitbih_manifest()
    meta = next((e for e in entries if e["id"] == sample_id), None)
    if meta is None:
        return None
    csv_path = MITBIH_DIR / f"{sample_id}.csv"
    ann_path = MITBIH_DIR / f"{sample_id}_ann.json"
    if not csv_path.exists():
        return None
    df = pd.read_csv(csv_path)
    signal = df["ecg_mv"].to_numpy(dtype=np.float64)
    fs = float(meta["fs"])
    ref_peaks: list[int] = []
    if ann_path.exists():
        ann = json.loads(ann_path.read_text(encoding="utf-8"))
        ref_peaks = [int(p) for p in ann.get("r_peaks", [])]
    return signal, fs, ref_peaks, meta


@router.get("/samples", response_model=list[SampleInfo])
def list_samples() -> list[SampleInfo]:
    items: list[SampleInfo] = []
    # Put real MIT-BIH clinical excerpts FIRST for scientific credibility
    for meta in _load_mitbih_manifest():
        items.append(
            SampleInfo(
                id=meta["id"],
                title=meta["title"],
                description=(
                    f"Real clinical recording (Record {meta['record']}, Lead {meta['lead']}, "
                    f"{meta['n_beats']} cardiologist-annotated beats) from PhysioNet MIT-BIH."
                ),
                fs=float(meta["fs"]),
                duration_s=float(meta["duration_s"]),
                expected_pattern="REAL_CLINICAL_ECG",
                is_real_dataset=True,
                dataset_source=meta.get("source", "MIT-BIH Arrhythmia Database (PhysioNet)"),
            )
        )
    for sc in SAMPLE_SCENARIOS.values():
        items.append(
            SampleInfo(
                id=sc.id,
                title=sc.title,
                description=sc.description,
                fs=sc.fs,
                duration_s=sc.duration_s,
                expected_pattern=sc.expected_pattern,
                is_real_dataset=False,
                dataset_source="Synthetic P-Q-R-S-T Generator",
            )
        )
    return items


@router.post("/samples/{sample_id}/analyze")
def analyze_sample(sample_id: str) -> dict:
    # Real MIT-BIH excerpt with cardiologist reference annotations
    real = _load_mitbih_record(sample_id)
    if real is not None:
        ecg, fs, ref_peaks, meta = real
        analysis = run_ecg_analysis(
            signal=ecg,
            fs=fs,
            filename=f"{meta['id']}.csv",
            lead_name=meta.get("lead", "MLII"),
            reference_rpeaks=ref_peaks,
            dataset_source=meta.get("source", "MIT-BIH Arrhythmia Database (PhysioNet)"),
        )
        analysis["metadata"]["sample_scenario"] = meta["id"]
        analysis["metadata"]["expected_pattern"] = "REAL_CLINICAL_ECG"
        analysis["metadata"]["available_columns"] = [meta.get("lead", "MLII")]
        analysis["metadata"]["source_format"] = "mitbih"
        analysis["metadata"]["can_reprocess"] = True
        save_raw_signals(analysis["id"], {meta.get("lead", "MLII"): ecg}, fs)
        store.save(analysis)
        return analysis

    # Synthetic benchmark scenario
    if sample_id not in SAMPLE_SCENARIOS:
        raise HTTPException(status_code=404, detail=f"Unknown sample_id '{sample_id}'.")
    _t, ecg, fs, sc = generate_synthetic_ecg(scenario_id=sample_id)
    analysis = run_ecg_analysis(
        signal=ecg,
        fs=fs,
        filename=f"{sc.id}.csv",
        lead_name="ecg_mv",
        dataset_source="Synthetic P-Q-R-S-T Generator",
    )
    analysis["metadata"]["sample_scenario"] = sc.id
    analysis["metadata"]["expected_pattern"] = sc.expected_pattern
    analysis["metadata"]["available_columns"] = ["ecg_mv"]
    analysis["metadata"]["source_format"] = "sample"
    analysis["metadata"]["can_reprocess"] = True
    save_raw_signals(analysis["id"], {"ecg_mv": ecg}, fs)
    store.save(analysis)
    return analysis


@router.get("/validation/summary")
def validation_summary() -> dict:
    """Automated R-peak detection validation across all bundled real MIT-BIH records."""
    results: list[dict] = []
    tot_tp = tot_fp = tot_fn = 0
    for meta in _load_mitbih_manifest():
        rec = _load_mitbih_record(meta["id"])
        if rec is None:
            continue
        ecg, fs, ref_peaks, _m = rec
        analysis = run_ecg_analysis(
            signal=ecg,
            fs=fs,
            filename=f"{meta['id']}.csv",
            lead_name=meta.get("lead", "MLII"),
            reference_rpeaks=ref_peaks,
            dataset_source=meta.get("source"),
            max_preview_points=200,
        )
        val = analysis["rpeaks"].get("validation")
        if not val:
            continue
        tot_tp += val["tp"]
        tot_fp += val["fp"]
        tot_fn += val["fn"]
        results.append(
            {
                "id": meta["id"],
                "title": meta["title"],
                "lead": meta.get("lead", "MLII"),
                "duration_s": meta["duration_s"],
                "hr_bpm": analysis["hrv"]["mean_hr_bpm"],
                "sqi_score": analysis["sqi"]["overall_score"],
                "sqi_grade": analysis["sqi"]["grade"],
                "screening": analysis["screening"]["primary_label"],
                **val,
            }
        )

    agg_sens = (tot_tp / (tot_tp + tot_fn) * 100.0) if (tot_tp + tot_fn) > 0 else 0.0
    agg_prec = (tot_tp / (tot_tp + tot_fp) * 100.0) if (tot_tp + tot_fp) > 0 else 0.0
    agg_f1 = (2 * agg_sens * agg_prec / (agg_sens + agg_prec)) if (agg_sens + agg_prec) > 0 else 0.0
    return {
        "dataset": "MIT-BIH Arrhythmia Database (PhysioNet, Moody & Mark 2001)",
        "tolerance_ms": 150.0,
        "records": results,
        "aggregate": {
            "total_records": len(results),
            "tp": tot_tp,
            "fp": tot_fp,
            "fn": tot_fn,
            "sensitivity_pct": round(agg_sens, 2),
            "precision_pct": round(agg_prec, 2),
            "f1_pct": round(agg_f1, 2),
        },
    }
