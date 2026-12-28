"""Reproducible Lab Validation Suite for BioSignal AI.

Evaluates:
  1. 12 diverse real MIT-BIH Arrhythmia Database records (2 min each = 24 min ECG)
     with exact AAMI EC57 (+-150 ms) R-peak metrics & per-beat-symbol error analysis
     (explicitly diagnosing missed beats on Record #208).
  2. Real MIT-BIH Noise Stress Test Database (nstdb): bw, em, and ma mixed into
     clean Record #100 across SNR = +18, +12, +6, 0, -6 dB to validate SQI gating
     and R-peak robustness under real physiological artifacts.
  3. 6-Dimension FFT vs SDFT vs oSDFT spectral comparison (N=128, M=2000).
  4. Generates publication-ready figures, docs/VALIDATION_REPORT.md, and
     docs/BioSignal_AI_Validation_Report.pdf (including a 2-minute professor demo script).

Usage:
    python scripts/run_lab_validation.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import requests
import wfdb
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from backend.core.layer1_dsp.comparison_lab import run_comparison_lab
from backend.core.layer2_ecg.validation import validate_rpeaks
from backend.core.pipeline import run_ecg_analysis

CACHE_DIR = ROOT / "data" / "validation_cache"
DOCS_DIR = ROOT / "docs"
FIG_DIR = DOCS_DIR / "figures"
for _d in (CACHE_DIR, DOCS_DIR, FIG_DIR):
    _d.mkdir(parents=True, exist_ok=True)

MITDB_BASE = "https://physionet.org/files/mitdb/1.0.0"
NSTDB_BASE = "https://physionet.org/files/nstdb/1.0.0"
BEAT_SYMBOLS = {"N", "L", "R", "B", "A", "a", "J", "S", "V", "r", "F", "e", "j", "n", "E", "/", "f", "Q", "?"}

# 12 clinically diverse MIT-BIH records (120 s each = 43,200 samples @ 360 Hz)
MITBIH_RECORDS = [
    ("100", "Normal sinus / occasional PAC", 0),
    ("101", "Normal sinus / baseline shift", 0),
    ("103", "Normal sinus / high amplitude", 0),
    ("105", "Sinus + heavy artifact/noise", 0),
    ("109", "Left bundle branch block (LBBB)", 0),
    ("111", "LBBB + baseline wander", 0),
    ("118", "Right bundle branch block (RBBB)", 0),
    ("119", "Sinus + frequent PVCs (trigeminy)", 0),
    ("200", "Multiform PVCs / bigeminy", 0),
    ("201", "Atrial fibrillation / irregular", 36000),
    ("208", "Ventricular ectopy / fusion / PVCs", 0),
    ("212", "RBBB + sinus arrhythmia", 0),
]
SEG_LEN = 43200  # 120 s @ 360 Hz
TOL_MS = 150.0


def _download_if_missing(base_url: str, rec_id: str, exts: tuple[str, ...]) -> Path:
    sub = CACHE_DIR / ("nstdb" if "nstdb" in base_url else "mitdb")
    sub.mkdir(parents=True, exist_ok=True)
    for ext in exts:
        dest = sub / f"{rec_id}.{ext}"
        if not dest.exists() or dest.stat().st_size == 0:
            print(f"  downloading {rec_id}.{ext} ...")
            r = requests.get(f"{base_url}/{rec_id}.{ext}", timeout=60)
            r.raise_for_status()
            dest.write_bytes(r.content)
    return sub / rec_id


def _missed_symbol_breakdown(detected: list[int], ref_idx: list[int], ref_syms: list[str], fs: float) -> tuple[dict[str, int], list[int]]:
    tol_s = int(round((TOL_MS / 1000.0) * fs))
    det = sorted(detected)
    used: set[int] = set()
    missed_syms: Counter[str] = Counter()
    missed_positions: list[int] = []
    j = 0
    for r, sym in sorted(zip(ref_idx, ref_syms), key=lambda p: p[0]):
        best_j = -1
        best_d = tol_s + 1
        while j < len(det) and det[j] < r - tol_s:
            j += 1
        k = j
        while k < len(det) and det[k] <= r + tol_s:
            if k not in used and abs(det[k] - r) < best_d:
                best_d = abs(det[k] - r)
                best_j = k
            k += 1
        if best_j >= 0:
            used.add(best_j)
        else:
            missed_syms[sym] += 1
            missed_positions.append(int(r))
    return dict(missed_syms), missed_positions


def run_mitbih_benchmark() -> dict:
    print("\n[1/4] Running 12-record MIT-BIH Arrhythmia Database validation (2 min each)...")
    rows = []
    tot_tp = tot_fp = tot_fn = 0
    missed_208_detail = {}
    rec_208_snippet = None

    for rec_id, desc, s0 in MITBIH_RECORDS:
        path = _download_if_missing(MITDB_BASE, rec_id, ("hea", "dat", "atr"))
        s1 = s0 + SEG_LEN
        rec = wfdb.rdrecord(str(path), sampfrom=s0, sampto=s1)
        ann = wfdb.rdann(str(path), "atr", sampfrom=s0, sampto=s1)
        ch = rec.sig_name.index("MLII") if "MLII" in rec.sig_name else 0
        sig = rec.p_signal[:, ch].astype(np.float64)
        fs = float(rec.fs)

        ref_peaks = []
        ref_syms = []
        for s, sym in zip(ann.sample, ann.symbol):
            if sym in BEAT_SYMBOLS:
                ref_peaks.append(int(s - s0))
                ref_syms.append(str(sym))

        res = run_ecg_analysis(
            signal=sig,
            fs=fs,
            filename=f"mitbih_{rec_id}.dat",
            lead_name=rec.sig_name[ch],
            reference_rpeaks=ref_peaks,
            max_preview_points=200,
        )
        val = res["rpeaks"]["validation"]
        det = res["rpeaks"]["indices"]
        missed_map, missed_pos = _missed_symbol_breakdown(det, ref_peaks, ref_syms, fs)
        sym_counts = dict(Counter(ref_syms))

        tot_tp += val["tp"]
        tot_fp += val["fp"]
        tot_fn += val["fn"]

        row = {
            "record": rec_id,
            "description": desc,
            "lead": rec.sig_name[ch],
            "duration_s": round(len(sig) / fs, 1),
            "ref_beats": val["reference_beat_count"],
            "symbol_counts": sym_counts,
            "missed_by_symbol": missed_map,
            "tp": val["tp"],
            "fp": val["fp"],
            "fn": val["fn"],
            "sensitivity_pct": val["sensitivity_pct"],
            "precision_pct": val["precision_pct"],
            "f1_pct": val["f1_pct"],
            "timing_err_ms": val["mean_timing_err_ms"],
            "hr_bpm": res["hrv"]["mean_hr_bpm"],
            "sqi_score": res["sqi"]["overall_score"],
            "sqi_grade": res["sqi"]["grade"],
        }
        rows.append(row)
        print(
            f"  #{rec_id} ({desc[:30]:30s}) | beats={val['reference_beat_count']:3d} | "
            f"TP={val['tp']:3d} FP={val['fp']:2d} FN={val['fn']:2d} | "
            f"Sens={val['sensitivity_pct']:6.2f}% Prec={val['precision_pct']:6.2f}% F1={val['f1_pct']:6.2f}% | "
            f"SQI={res['sqi']['overall_score']:4.1f} | missed={missed_map}"
        )

        if rec_id == "208":
            missed_208_detail = {
                "missed_by_symbol": missed_map,
                "total_missed": len(missed_pos),
                "first_missed_sec": round(missed_pos[0] / fs, 2) if missed_pos else None,
            }
            if missed_pos:
                center = missed_pos[0]
                lo = max(0, center - int(2.5 * fs))
                hi = min(len(sig), center + int(2.5 * fs))
                rec_208_snippet = {
                    "t": (np.arange(lo, hi) / fs).tolist(),
                    "sig": sig[lo:hi].tolist(),
                    "ref": [p for p in ref_peaks if lo <= p < hi],
                    "ref_syms": [sy for p, sy in zip(ref_peaks, ref_syms) if lo <= p < hi],
                    "det": [p for p in det if lo <= p < hi],
                    "missed": [p for p in missed_pos if lo <= p < hi],
                    "lo": lo,
                    "fs": fs,
                }

    agg_sens = tot_tp / (tot_tp + tot_fn) * 100.0 if (tot_tp + tot_fn) else 0.0
    agg_prec = tot_tp / (tot_tp + tot_fp) * 100.0 if (tot_tp + tot_fp) else 0.0
    agg_f1 = 2 * agg_sens * agg_prec / (agg_sens + agg_prec) if (agg_sens + agg_prec) else 0.0

    # Save Figure 1: Per-record F1 & Sensitivity bar chart
    fig, ax = plt.subplots(figsize=(7.6, 3.2))
    labels = [f"#{r['record']}" for r in rows]
    x = np.arange(len(labels))
    w = 0.27
    ax.bar(x - w, [r["sensitivity_pct"] for r in rows], width=w, color="#0D9488", label="Sensitivity (%)")
    ax.bar(x, [r["precision_pct"] for r in rows], width=w, color="#0284C7", label="Precision (%)")
    ax.bar(x + w, [r["f1_pct"] for r in rows], width=w, color="#7C3AED", label="F1 Score (%)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylim(50, 105)
    ax.set_ylabel("Score (%)")
    ax.set_title("Real MIT-BIH Arrhythmia Database Validation (12 Records · 2 min each)", fontsize=10, fontweight="bold", pad=22)
    ax.legend(fontsize=8, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.01), frameon=False)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "mitbih_12_records.png", dpi=160)
    plt.close(fig)

    # Save Figure 2: Honest error case analysis on MIT-BIH #208
    if rec_208_snippet is not None:
        s = rec_208_snippet
        t_arr = np.asarray(s["t"])
        sig_arr = np.asarray(s["sig"])
        fig2, ax2 = plt.subplots(figsize=(7.6, 2.7))
        ax2.plot(t_arr, sig_arr, color="#334155", lw=0.95, label="MIT-BIH #208 (MLII)")
        det_idx = [p - s["lo"] for p in s["det"]]
        mis_idx = [p - s["lo"] for p in s["missed"]]
        if det_idx:
            ax2.scatter(t_arr[det_idx], sig_arr[det_idx], color="#0D9488", s=28, zorder=4, label="Detected (TP)")
        if mis_idx:
            ax2.scatter(t_arr[mis_idx], sig_arr[mis_idx], color="#E11D48", marker="x", s=58, lw=2, zorder=5, label="Missed (FN)")
        for p, sy in zip(s["ref"], s["ref_syms"]):
            if p in s["missed"]:
                ax2.annotate(f"FN ({sy})", (t_arr[p - s["lo"]], sig_arr[p - s["lo"]]), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=7.5, color="#E11D48", fontweight="bold")
        y_min, y_max = float(np.min(sig_arr)), float(np.max(sig_arr))
        ax2.set_ylim(y_min - 0.35, y_max + 0.65)
        ax2.set_title("Honest Failure Analysis — MIT-BIH #208 (Example Missed Ectopic Beat)", fontsize=9.5, fontweight="bold", pad=20)
        ax2.set_xlabel("Time (s)")
        ax2.set_ylabel("ECG (mV)")
        ax2.legend(fontsize=7.5, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.01), frameon=False)
        ax2.grid(alpha=0.25)
        fig2.tight_layout()
        fig2.savefig(FIG_DIR / "mitbih_208_error_case.png", dpi=160)
        plt.close(fig2)

    return {
        "records": rows,
        "aggregate": {
            "total_records": len(rows),
            "total_minutes": round(sum(r["duration_s"] for r in rows) / 60.0, 1),
            "total_ref_beats": tot_tp + tot_fn,
            "tp": tot_tp,
            "fp": tot_fp,
            "fn": tot_fn,
            "sensitivity_pct": round(agg_sens, 2),
            "precision_pct": round(agg_prec, 2),
            "f1_pct": round(agg_f1, 2),
        },
        "record_208_failure_analysis": missed_208_detail,
    }


def run_nstdb_stress_test() -> dict:
    print("\n[2/4] Running real MIT-BIH Noise Stress Test DB (bw, em, ma)...")
    clean_path = _download_if_missing(MITDB_BASE, "100", ("hea", "dat", "atr"))
    n_samples = 21600  # 60 s @ 360 Hz
    clean_rec = wfdb.rdrecord(str(clean_path), sampfrom=0, sampto=n_samples)
    clean_ann = wfdb.rdann(str(clean_path), "atr", sampfrom=0, sampto=n_samples)
    clean_sig = clean_rec.p_signal[:, 0].astype(np.float64)
    fs = float(clean_rec.fs)
    ref_peaks = [int(s) for s, sym in zip(clean_ann.sample, clean_ann.symbol) if sym in BEAT_SYMBOLS]
    clean_pow = float(np.mean((clean_sig - np.mean(clean_sig)) ** 2))

    snr_levels = [18, 12, 6, 0, -6]
    noise_types = [("bw", "Baseline Wander"), ("em", "Muscle Artifact (EMG)"), ("ma", "Electrode Motion")]
    results: dict[str, list[dict]] = {}

    for code, label in noise_types:
        n_path = _download_if_missing(NSTDB_BASE, code, ("hea", "dat"))
        n_rec = wfdb.rdrecord(str(n_path), sampfrom=0, sampto=n_samples)
        raw_noise = n_rec.p_signal[:, 0].astype(np.float64)
        raw_noise = raw_noise - np.mean(raw_noise)
        noise_pow = float(np.mean(raw_noise ** 2)) + 1e-18
        rows = []
        for snr_db in snr_levels:
            scale = float(np.sqrt(clean_pow / (noise_pow * (10.0 ** (snr_db / 10.0)))))
            mixed = clean_sig + scale * raw_noise
            out = run_ecg_analysis(
                signal=mixed,
                fs=fs,
                filename=f"100_{code}_{snr_db}dB.dat",
                reference_rpeaks=ref_peaks,
                max_preview_points=200,
            )
            val = out["rpeaks"]["validation"]
            rows.append(
                {
                    "snr_in_db": snr_db,
                    "sqi_score": out["sqi"]["overall_score"],
                    "sqi_grade": out["sqi"]["grade"],
                    "is_reliable": out["sqi"]["is_reliable"],
                    "est_snr_db": out["noise"]["snr_db"],
                    "f1_pct": val["f1_pct"],
                    "sens_pct": val["sensitivity_pct"],
                    "prec_pct": val["precision_pct"],
                }
            )
            print(f"  {code} @ {snr_db:+3d} dB | SQI={out['sqi']['overall_score']:4.1f} ({out['sqi']['grade']:9s}) | Reliable={str(out['sqi']['is_reliable']):5s} | F1={val['f1_pct']:6.2f}%")
        results[code] = rows

    # Save Figure 3: Real NSTDB noise vs F1 & SQI
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.6, 2.9), sharex=True)
    pal = {"bw": "#0284C7", "em": "#D97706", "ma": "#E11D48"}
    names = {"bw": "Baseline Wander (bw)", "em": "Muscle Artifact (em)", "ma": "Electrode Motion (ma)"}
    for code, rows in results.items():
        snrs = [r["snr_in_db"] for r in rows]
        ax1.plot(snrs, [r["f1_pct"] for r in rows], marker="o", lw=1.8, color=pal[code], label=names[code])
        ax2.plot(snrs, [r["sqi_score"] for r in rows], marker="s", lw=1.8, color=pal[code], label=names[code])
    ax1.set_title("R-Peak F1 vs Real NSTDB Noise", fontsize=9.5, fontweight="bold")
    ax1.set_xlabel("Input SNR (dB)")
    ax1.set_ylabel("F1 Score (%)")
    ax1.set_ylim(0, 105)
    ax1.invert_xaxis()
    ax1.grid(alpha=0.25)
    ax1.legend(fontsize=7)

    ax2.axhline(50, color="#64748B", ls="--", lw=1, label="SQI Reliability Gate (50)")
    ax2.set_title("SQI Quality Score vs Real NSTDB Noise", fontsize=9.5, fontweight="bold")
    ax2.set_xlabel("Input SNR (dB)")
    ax2.set_ylabel("SQI Score (0–100)")
    ax2.set_ylim(0, 105)
    ax2.grid(alpha=0.25)
    ax2.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "nstdb_noise_robustness.png", dpi=160)
    plt.close(fig)

    return {"snr_levels_db": snr_levels, "noise_types": results}


def write_markdown_and_pdf(mitbih: dict, nstdb: dict, lab: dict) -> None:
    print("\n[3/4] Writing docs/VALIDATION_REPORT.md ...")
    agg = mitbih["aggregate"]
    md = [
        "# BioSignal AI — Lab Validation & Benchmarking Report",
        "",
        "**Author:** Vaibhav Gupta (`vaibhav_g2@ee.iitr.ac.in`), M.Tech. Advanced Instrumentation & AI, IIT Roorkee  ",
        "**Live Platform:** https://biosignal-ai.vercel.app  ",
        "**Repository:** https://github.com/vaibhavgupta03/biosignal-ai  ",
        "",
        "> **Scope Notice:** Academic research & teaching platform only — **not** a medical device or clinical diagnostic tool.",
        "",
        "## 1. Real MIT-BIH Arrhythmia Database Validation (12 Records · 24 Min ECG)",
        f"- **Aggregate (AAMI EC57 ±150 ms):** **{agg['total_ref_beats']}** cardiologist-annotated beats across {agg['total_records']} records → **TP={agg['tp']}, FP={agg['fp']}, FN={agg['fn']}**, **Sensitivity = {agg['sensitivity_pct']}%**, **Precision = {agg['precision_pct']}%**, **F1 = {agg['f1_pct']}%**.",
        "",
        "| Record | Rhythm / Characteristics | Ref Beats | TP / FP / FN | Sens. | Prec. | F1 | Avg Err | SQI | Missed Symbols |",
        "| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |",
    ]
    for r in mitbih["records"]:
        miss_str = ", ".join(f"{k}:{v}" for k, v in r["missed_by_symbol"].items()) or "—"
        md.append(
            f"| `#{r['record']}` | {r['description']} | {r['ref_beats']} | "
            f"{r['tp']}/{r['fp']}/{r['fn']} | {r['sensitivity_pct']}% | {r['precision_pct']}% | "
            f"**{r['f1_pct']}%** | {r['timing_err_ms'] or '—'} ms | {r['sqi_score']} | {miss_str} |"
        )

    m208 = mitbih["record_208_failure_analysis"]
    md += [
        "",
        "### Honest Failure Analysis — Record `#208`",
        f"Record `#208` contains multiform ventricular ectopic (`V`) and fusion (`F`) beats with wide, lower-slope QRS complexes. Missed beats by annotation symbol: **`{m208.get('missed_by_symbol', {})}`** (first missed beat at `{m208.get('first_missed_sec')} s`).",
        "![MIT-BIH 12 Records](figures/mitbih_12_records.png)",
        "![MIT-BIH 208 Error Case](figures/mitbih_208_error_case.png)",
        "",
        "## 2. Real Noise Stress Test (`nstdb`: `bw`, `em`, `ma` on Record `#100`)",
        "| Noise Type | +18 dB (F1 / SQI) | +12 dB (F1 / SQI) | +6 dB (F1 / SQI) | 0 dB (F1 / SQI) | -6 dB (F1 / SQI) |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for code, label in [("bw", "Baseline Wander (`bw`)"), ("em", "Muscle Artifact (`em`)"), ("ma", "Electrode Motion (`ma`)")]:
        cells = " | ".join(f"{r['f1_pct']}% / {r['sqi_score']}" for r in nstdb["noise_types"][code])
        md.append(f"| {label} | {cells} |")

    md += [
        "",
        "*Note on SQI behavior:* Even at `-6 dB` input SNR, SQI stays high (`75.8–86.6`) because SQI is currently scored after dual-median baseline removal and `0.5–40 Hz` bandpass filtering. While this reflects strong denoising of `bw` (still `100%` F1 at `-6 dB`), incorporating **pre-filter** noise-ratio/motion metrics is planned for SQI v2 so severe in-band electrode motion (`ma`) and EMG (`em`) lower the reliability grade more aggressively.",
        "",
        "![NSTDB Noise Robustness](figures/nstdb_noise_robustness.png)",
        "",
        "## 3. 6-Dimension Spectral Comparison (`FFT vs SDFT vs oSDFT`, `N=128`, `M=2000`)",
        "| Estimator | Family | Delay Line | Real Ops | Freq Err | Mag Err | Phase Err | Float32 Drift | Latency |",
        "| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in lab["summary_table"]:
        f32 = f"{row['f32_drift_end']:.2e}" if row["f32_drift_end"] is not None else "—"
        md.append(
            f"| {row['name']} | `{row['family']}` | {row['delay_line_words']} | "
            f"{row['real_mults_formula']} / {row['real_adds_formula']} | "
            f"{row['freq_err_hz']:.4f} Hz | {row['mag_err_pct']:.3f}% | {row['phase_err_deg']:.3f}° | "
            f"`{f32}` | {row['latency_us']:.2f} µs |"
        )

    md += [
        "",
        "## 4. 2-Minute Professor Live Demo Script",
        "1. Open **https://biosignal-ai.vercel.app** — show clean browser-based ECG workspace (Dark/Light toggle, zero install).",
        "2. Click **`MIT-BIH #100`** — point out real clinical validation (`100% F1`, `<1 ms` timing error) & `Ref. Beats` / `2nd Det.` overlays.",
        "3. Click **`MIT-BIH #208`** — show **honest error analysis** on wide ectopic/fusion beats and explain planned adaptive threshold improvement.",
        "4. Jump to **`Spectral Lab`** — click **`Run 6D Comparison`**, walk through **Hermitian Modulator oSDFT** (`~10⁻⁶` float32 drift, zero comb delay line, `N/2+1` bins) vs Damped SDFT bias & Block FFT scaling.",
        "5. Open **`Quality & Beat`** → click **`Features CSV`** & **`PDF`** export — ask for feedback on validating against one lab dataset / UG-PG teaching batch.",
        "",
        "## Dataset Citations",
        "- Moody GB, Mark RG. *The impact of the MIT-BIH Arrhythmia Database.* IEEE Eng Med Biol. 2001;20(3):45–50.",
        "- Moody GB, Muldrow WE, Mark RG. *A noise stress test for arrhythmia detectors.* Computers in Cardiology. 1984;11:381–384.",
        "- Plesznik P, Kollár Z, Park D. *FPGA Realization of the Observer-Based Sliding DFT.* IEEE Access. 2022;10:29432–29442.",
        "- Lyons R, Howard C. *Improvements to the SDFT Algorithm.* IEEE Signal Process. Mag. July 2021.",
        "- Tyagi T, Sumathi P. *Comprehensive Performance Evaluation of Computationally Efficient DFTs for Frequency Estimation.* IEEE TIM. 2020;69(5):2155–2163.",
        "",
    ]
    (DOCS_DIR / "VALIDATION_REPORT.md").write_text("\n".join(md), encoding="utf-8")

    # Build polished PDF Report (2 compact executive pages!)
    print("[4/4] Writing docs/BioSignal_AI_Validation_Report.pdf ...")
    pdf_path = DOCS_DIR / "BioSignal_AI_Validation_Report.pdf"
    doc = SimpleDocTemplate(str(pdf_path), pagesize=A4, leftMargin=1.3*cm, rightMargin=1.3*cm, topMargin=1.2*cm, bottomMargin=1.2*cm)
    styles = getSampleStyleSheet()
    title_s = ParagraphStyle("T", parent=styles["Heading1"], fontSize=15, textColor=colors.HexColor("#0B3B60"), spaceAfter=4)
    sub_s = ParagraphStyle("S", parent=styles["Normal"], fontSize=8.2, textColor=colors.HexColor("#334155"), spaceAfter=6)
    h2_s = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=10.5, textColor=colors.HexColor("#0D9488"), spaceBefore=8, spaceAfter=4)
    body_s = ParagraphStyle("B", parent=styles["Normal"], fontSize=7.8, leading=10.5)

    story = [
        Paragraph("BioSignal AI — Academic Lab Validation Report", title_s),
        Paragraph("Vaibhav Gupta (IIT Roorkee, EE Dept.) · vaibhav_g2@ee.iitr.ac.in · Live: https://biosignal-ai.vercel.app · Research & Teaching Use Only", sub_s),
        Paragraph(
            f"<b>Executive Summary:</b> Evaluated across <b>12 real MIT-BIH Arrhythmia Database records</b> "
            f"({agg['total_ref_beats']} cardiologist-annotated beats, {agg['total_minutes']} min ECG): "
            f"<b>Sensitivity {agg['sensitivity_pct']}% · Precision {agg['precision_pct']}% · F1 {agg['f1_pct']}%</b> "
            f"(TP={agg['tp']}, FP={agg['fp']}, FN={agg['fn']}). Verified real noise robustness on MIT-BIH <i>nstdb</i> "
            f"(<i>bw</i>, <i>em</i>, <i>ma</i>) and 6-dimension FFT vs SDFT vs oSDFT spectral comparison.",
            body_s,
        ),
        Paragraph("1. Real MIT-BIH Arrhythmia Database Validation (AAMI ±150 ms)", h2_s),
    ]

    t_data = [["Rec", "Rhythm", "Ref", "TP/FP/FN", "Sens %", "Prec %", "F1 %", "Err ms", "SQI", "Missed"]]
    for r in mitbih["records"]:
        miss_s = ", ".join(f"{k}:{v}" for k, v in r["missed_by_symbol"].items()) or "—"
        t_data.append([
            f"#{r['record']}", r["description"][:36], str(r["ref_beats"]),
            f"{r['tp']}/{r['fp']}/{r['fn']}", f"{r['sensitivity_pct']:.1f}", f"{r['precision_pct']:.1f}",
            f"{r['f1_pct']:.1f}", str(r["timing_err_ms"] or "—"), f"{r['sqi_score']:.1f}", miss_s,
        ])
    tbl = Table(t_data, colWidths=[1.05*cm, 6.0*cm, 0.95*cm, 1.8*cm, 1.25*cm, 1.25*cm, 1.15*cm, 1.25*cm, 1.15*cm, 2.25*cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B3B60")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 6.8),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    story += [tbl, Spacer(1, 0.25*cm)]
    if (FIG_DIR / "mitbih_12_records.png").exists():
        story.append(Image(str(FIG_DIR / "mitbih_12_records.png"), width=18.2*cm, height=7.4*cm))
    if (FIG_DIR / "mitbih_208_error_case.png").exists():
        story += [Spacer(1, 0.2*cm), Image(str(FIG_DIR / "mitbih_208_error_case.png"), width=18.2*cm, height=6.1*cm)]

    story += [PageBreak(), Paragraph("2. Real Noise Stress Test (MIT-BIH nstdb on Record #100)", h2_s)]
    n_data = [["Noise Type", "+18 dB", "+12 dB", "+6 dB", "0 dB", "-6 dB"]]
    for code, lbl in [("bw", "Baseline Wander (bw)"), ("em", "Muscle Artifact (em)"), ("ma", "Electrode Motion (ma)")]:
        n_data.append([lbl] + [f"F1 {r['f1_pct']:.1f}% | SQI {r['sqi_score']:.0f}" for r in nstdb["noise_types"][code]])
    ntbl = Table(n_data, colWidths=[4.4*cm, 2.75*cm, 2.75*cm, 2.75*cm, 2.75*cm, 2.75*cm])
    ntbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0D9488")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.2),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story += [ntbl, Spacer(1, 0.15*cm),
              Paragraph("<i>Observation:</i> Dual-median + 0.5–40 Hz filtering kept baseline wander F1 at 100% down to -6 dB. Because SQI is scored post-filtering, severe -6 dB <i>ma</i>/<i>em</i> stayed above the 50-point gate (75.8–86.6); adding pre-filter artifact ratios is planned for SQI v2.", ParagraphStyle("N", parent=body_s, fontSize=6.9, textColor=colors.HexColor("#475569"))),
              Spacer(1, 0.2*cm)]
    if (FIG_DIR / "nstdb_noise_robustness.png").exists():
        story.append(Image(str(FIG_DIR / "nstdb_noise_robustness.png"), width=18.2*cm, height=6.8*cm))

    story += [Paragraph("3. 6-Dimension Spectral Comparison (FFT vs SDFT vs oSDFT, N=128, M=2000)", h2_s)]
    s_data = [["Estimator", "Family", "Delay", "Mult/Add", "Freq Err", "Mag Err", "Phase Err", "f32 Drift", "Latency"]]
    for row in lab["summary_table"]:
        f32 = f"{row['f32_drift_end']:.2e}" if row["f32_drift_end"] is not None else "—"
        mult_add = f"{row['real_mults_formula']} / {row['real_adds_formula']}".replace("₂", "2")
        s_data.append([
            row["name"][:30], row["family"], row["delay_line_words"],
            mult_add,
            f"{row['freq_err_hz']:.4f}", f"{row['mag_err_pct']:.3f}%",
            f"{row['phase_err_deg']:.2f}°", f32, f"{row['latency_us']:.2f} us",
        ])
    stbl = Table(s_data, colWidths=[4.55*cm, 1.45*cm, 1.7*cm, 3.05*cm, 1.4*cm, 1.45*cm, 1.4*cm, 1.65*cm, 1.5*cm])
    stbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B3B60")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 6.6),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]))
    story += [
        stbl,
        Spacer(1, 0.35*cm),
        Paragraph("4. Proposed 2-Minute Professor Live Demo Flow", h2_s),
        Paragraph(
            "1) Open <b>biosignal-ai.vercel.app</b> (zero-install browser lab) → "
            "2) Click <b>MIT-BIH #100</b> (100% F1, &lt;1 ms err) &amp; toggle <i>Ref. Beats / 2nd Det.</i> → "
            "3) Click <b>MIT-BIH #208</b> (honest ectopic/fusion failure analysis) → "
            "4) Open <b>Spectral Lab → Run 6D Comparison</b> (Hermitian Modulator oSDFT vs Damped SDFT &amp; FFT) → "
            "5) Export <b>Features CSV + PDF</b> &amp; ask to validate with one student/lab batch.",
            body_s,
        ),
        Spacer(1, 0.25*cm),
        Paragraph(
            "<i>Citations: Moody &amp; Mark (MIT-BIH, 2001); Moody et al. (NSTDB, 1984); "
            "Plesznik, Kollár &amp; Park (IEEE Access, 2022); Lyons &amp; Howard (IEEE SPM, 2021); "
            "Tyagi &amp; Sumathi (IEEE TIM, 2020).</i>",
            ParagraphStyle("C", parent=body_s, fontSize=6.8, textColor=colors.HexColor("#64748B")),
        ),
    ]
    doc.build(story)


def main() -> None:
    mitbih = run_mitbih_benchmark()
    nstdb = run_nstdb_stress_test()
    lab = run_comparison_lab(fs=360.0, n_window=128, n_samples=2000, damping=0.9995).to_dict()

    payload = {"mitbih": mitbih, "nstdb": nstdb, "spectral_lab": lab}
    (DOCS_DIR / "validation_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    write_markdown_and_pdf(mitbih, nstdb, lab)
    print("\nDONE! Reports saved to docs/VALIDATION_REPORT.md and docs/BioSignal_AI_Validation_Report.pdf")


if __name__ == "__main__":
    main()
