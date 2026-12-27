"""Built-in synthetic ECG sample recordings for instant testing and demos."""

from fastapi import APIRouter, HTTPException

from ..core.io.synthetic import SAMPLE_SCENARIOS, generate_synthetic_ecg
from ..core.pipeline import run_ecg_analysis
from ..db.raw_store import save_raw_signals
from ..db.store import store
from ..schemas.ecg import SampleInfo

router = APIRouter(prefix="/samples", tags=["Sample ECGs"])


@router.get("", response_model=list[SampleInfo])
def list_samples() -> list[SampleInfo]:
    return [
        SampleInfo(
            id=sc.id,
            title=sc.title,
            description=sc.description,
            fs=sc.fs,
            duration_s=sc.duration_s,
            expected_pattern=sc.expected_pattern,
        )
        for sc in SAMPLE_SCENARIOS.values()
    ]


@router.post("/{sample_id}/analyze")
def analyze_sample(sample_id: str) -> dict:
    if sample_id not in SAMPLE_SCENARIOS:
        raise HTTPException(status_code=404, detail=f"Unknown sample_id '{sample_id}'.")
    _t, ecg, fs, sc = generate_synthetic_ecg(scenario_id=sample_id)
    analysis = run_ecg_analysis(
        signal=ecg,
        fs=fs,
        filename=f"{sc.id}.csv",
        lead_name="ecg_mv",
    )
    analysis["metadata"]["sample_scenario"] = sc.id
    analysis["metadata"]["expected_pattern"] = sc.expected_pattern
    analysis["metadata"]["available_columns"] = ["ecg_mv"]
    analysis["metadata"]["source_format"] = "sample"
    analysis["metadata"]["can_reprocess"] = True
    save_raw_signals(analysis["id"], {"ecg_mv": ecg}, fs)
    store.save(analysis)
    return analysis
