"""Interpretable abnormal-pattern screening model (RESEARCH ONLY — non-diagnostic).

Architecture note:
  This module provides a clean, swappable research screening interface:
    - Primary baseline: transparent rule-based + feature-scoring screening
      grounded in resting HR, RR variability (CV_RR, RMSSD, pNN50, outlier ratio),
      estimated QRS width, beat morphology correlation, and SQI reliability gating.
    - Future drop-in extension: plug in a trained scikit-learn / PyTorch model
      trained on MIT-BIH Arrhythmia / PTB-XL using the exact feature vector from
      ``backend.core.layer2_ecg.features.extract_feature_dict``.
"""

from __future__ import annotations

from dataclasses import dataclass

from ...config import settings
from ..layer2_ecg.hrv import HRVAnalysis
from ..layer2_ecg.rpeaks import RPeakResult
from ..layer2_ecg.sqi import SQIReport


@dataclass
class ScreeningFinding:
    code: str
    label: str
    confidence: float
    severity: str       # INFO | REVIEW | HIGH_ARTIFACT
    rationale: str


@dataclass
class ScreeningReport:
    primary_label: str
    primary_code: str
    primary_confidence: float
    reliability_gated: bool
    findings: list[ScreeningFinding]
    model_version: str
    disclaimer: str


def screen_ecg_patterns(
    hrv: HRVAnalysis,
    rpeaks: RPeakResult,
    sqi: SQIReport,
) -> ScreeningReport:
    """Run quality-gated abnormal-pattern screening on extracted ECG features."""
    findings: list[ScreeningFinding] = []

    # Step 1: Reliability gate — NEVER classify noisy/unusable recordings as arrhythmias
    if not sqi.is_reliable or hrv.mean_hr_bpm is None or hrv.beat_count < 3:
        findings.append(
            ScreeningFinding(
                code="UNRELIABLE_SIGNAL",
                label="Inconclusive — High Artifact / Poor Signal Quality",
                confidence=round(min(0.99, max(0.55, (100.0 - sqi.overall_score) / 100.0)), 3),
                severity="HIGH_ARTIFACT",
                rationale=(
                    f"SQI score is {sqi.overall_score:.1f}/100 ({sqi.grade}) with "
                    f"{hrv.beat_count} detected beat(s). Rhythm screening is suppressed "
                    "to avoid false positives."
                ),
            )
        )
        return ScreeningReport(
            primary_label=findings[0].label,
            primary_code=findings[0].code,
            primary_confidence=findings[0].confidence,
            reliability_gated=True,
            findings=findings,
            model_version="rules-v1.0-research",
            disclaimer=settings.disclaimer,
        )

    hr = float(hrv.mean_hr_bpm)
    cv_rr = float(hrv.cv_rr or 0.0)
    rmssd = float(hrv.rmssd_ms or 0.0)
    pnn50 = float(hrv.pnn50_pct or 0.0)
    outlier_ratio = float(hrv.outlier_rr_ratio)
    qrs_ms = float(rpeaks.qrs_width_ms_est)
    morph = float(rpeaks.mean_beat_correlation)

    # Irregular rhythm / AFib-like variability screen (research heuristic)
    # Note: In clinical literature, marked beat-to-beat irregularity uses RR dispersion
    #       (CV_RR > 0.15, RMSSD > 120 ms, pNN50 > 40%) alongside missing P-waves.
    if cv_rr >= 0.16 and rmssd >= 100.0 and pnn50 >= 35.0:
        conf = min(0.92, 0.55 + 0.8 * (cv_rr - 0.12) + 0.002 * (rmssd - 100.0))
        findings.append(
            ScreeningFinding(
                code="IRREGULAR_RHYTHM_CANDIDATE",
                label="Irregularly Irregular Rhythm Pattern (Research Candidate)",
                confidence=round(conf, 3),
                severity="REVIEW",
                rationale=(
                    f"Elevated beat-to-beat RR dispersion (CV_RR={cv_rr:.3f}, "
                    f"RMSSD={rmssd:.1f} ms, pNN50={pnn50:.1f}%). Warrants manual waveform "
                    "review for P-wave absence or atrial arrhythmia."
                ),
            )
        )

    # Ectopic / premature beat candidate screen
    if outlier_ratio >= 0.08 or (morph < 0.78 and cv_rr >= 0.08):
        conf = min(0.88, 0.50 + 1.8 * outlier_ratio + max(0.0, 0.80 - morph))
        findings.append(
            ScreeningFinding(
                code="ECTOPIC_CANDIDATE",
                label="Possible Ectopic / Premature Beats (PVC/PAC Candidate)",
                confidence=round(conf, 3),
                severity="REVIEW",
                rationale=(
                    f"Detected {hrv.outlier_rr_count} outlier RR interval(s) "
                    f"({outlier_ratio * 100:.1f}% of beats) and median beat correlation "
                    f"{morph:.2f}."
                ),
            )
        )

    # Rate-based screening
    if hr < 60.0:
        conf = min(0.95, 0.65 + (60.0 - hr) / 40.0)
        findings.append(
            ScreeningFinding(
                code="BRADYCARDIA_PATTERN",
                label="Bradycardia-Range Heart Rate (<60 bpm)",
                confidence=round(conf, 3),
                severity="REVIEW" if hr < 50.0 else "INFO",
                rationale=f"Estimated mean resting heart rate is {hr:.1f} bpm.",
            )
        )
    elif hr > 100.0:
        conf = min(0.95, 0.65 + (hr - 100.0) / 60.0)
        findings.append(
            ScreeningFinding(
                code="TACHYCARDIA_PATTERN",
                label="Tachycardia-Range Heart Rate (>100 bpm)",
                confidence=round(conf, 3),
                severity="REVIEW" if hr > 120.0 else "INFO",
                rationale=f"Estimated mean heart rate is {hr:.1f} bpm.",
            )
        )

    # Wide QRS morphology hint
    if qrs_ms >= 120.0:
        findings.append(
            ScreeningFinding(
                code="WIDE_QRS_HINT",
                label="Widened QRS Complex Estimate (>=120 ms)",
                confidence=round(min(0.85, 0.50 + (qrs_ms - 120.0) / 80.0), 3),
                severity="REVIEW",
                rationale=(
                    f"Automated template QRS duration estimate is {qrs_ms:.1f} ms. "
                    "Verify electrode placement and fiducial boundaries."
                ),
            )
        )

    # Default regular normal-range sinus-like pattern
    if not findings:
        conf = min(0.95, 0.65 + 0.25 * (sqi.overall_score / 100.0) - 0.5 * cv_rr)
        findings.append(
            ScreeningFinding(
                code="NORMAL_SINUS_LIKE",
                label="Regular Normal-Range Rhythm Pattern (60–100 bpm)",
                confidence=round(max(0.55, conf), 3),
                severity="INFO",
                rationale=(
                    f"Regular rhythm (CV_RR={cv_rr:.3f}), mean HR {hr:.1f} bpm, "
                    f"beat morphology correlation {morph:.2f}, SQI {sqi.overall_score:.1f}/100."
                ),
            )
        )

    # Rank findings by review priority then confidence
    prio = {"REVIEW": 2, "HIGH_ARTIFACT": 3, "INFO": 1}
    findings.sort(key=lambda f: (prio.get(f.severity, 0), f.confidence), reverse=True)
    top = findings[0]

    return ScreeningReport(
        primary_label=top.label,
        primary_code=top.code,
        primary_confidence=top.confidence,
        reliability_gated=False,
        findings=findings,
        model_version="rules-v1.0-research",
        disclaimer=settings.disclaimer,
    )
