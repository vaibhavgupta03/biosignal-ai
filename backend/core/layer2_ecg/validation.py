"""R-peak detection validation metrics (AAMI EC57 tolerance-window matching)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import numpy as np


@dataclass
class RPeakValidation:
    tp: int
    fp: int
    fn: int
    sensitivity_pct: float
    precision_pct: float
    f1_pct: float
    mean_timing_err_ms: float | None
    tolerance_ms: float
    reference_beat_count: int
    detected_beat_count: int

    def to_dict(self) -> dict:
        return asdict(self)


def validate_rpeaks(
    detected_indices: np.ndarray | list[int],
    reference_indices: np.ndarray | list[int],
    fs: float,
    tolerance_ms: float = 150.0,
) -> RPeakValidation:
    """Match detected R-peaks against ground-truth reference annotations."""
    det = sorted(int(x) for x in detected_indices)
    ref = sorted(int(x) for x in reference_indices)
    tol_samples = int(round((tolerance_ms / 1000.0) * fs))

    tp = 0
    errors_samples: list[int] = []
    used_det: set[int] = set()

    j = 0
    for r in ref:
        best_j = -1
        best_dist = tol_samples + 1
        while j < len(det) and det[j] < r - tol_samples:
            j += 1
        k = j
        while k < len(det) and det[k] <= r + tol_samples:
            if k not in used_det:
                dist = abs(det[k] - r)
                if dist < best_dist:
                    best_dist = dist
                    best_j = k
            k += 1
        if best_j >= 0:
            used_det.add(best_j)
            tp += 1
            errors_samples.append(best_dist)

    fp = len(det) - tp
    fn = len(ref) - tp
    sens = (tp / (tp + fn) * 100.0) if (tp + fn) > 0 else 0.0
    prec = (tp / (tp + fp) * 100.0) if (tp + fp) > 0 else 0.0
    f1 = (2.0 * sens * prec / (sens + prec)) if (sens + prec) > 0 else 0.0
    mean_err_ms = (
        round(float(np.mean(errors_samples)) / fs * 1000.0, 2)
        if errors_samples
        else None
    )

    return RPeakValidation(
        tp=tp,
        fp=fp,
        fn=fn,
        sensitivity_pct=round(sens, 2),
        precision_pct=round(prec, 2),
        f1_pct=round(f1, 2),
        mean_timing_err_ms=mean_err_ms,
        tolerance_ms=tolerance_ms,
        reference_beat_count=len(ref),
        detected_beat_count=len(det),
    )
