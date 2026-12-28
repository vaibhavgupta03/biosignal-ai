"""Export ECG analysis reports in JSON, Markdown, CSV (RR/beat table), and PDF formats."""

from __future__ import annotations

import csv
import io
import json
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def render_markdown_report(analysis: dict[str, Any]) -> str:
    """Create a structured Markdown research report."""
    meta = analysis["metadata"]
    hrv = analysis["hrv"]
    sqi = analysis["sqi"]
    noise = analysis["noise"]
    scr = analysis["screening"]
    spec = analysis["spectral"]

    lines = [
        f"# BioSignal AI — ECG Analysis Report",
        "",
        f"> **{scr['disclaimer']}**",
        "",
        "## Recording Metadata",
        f"- **Analysis ID:** `{analysis['id']}`",
        f"- **Filename:** `{meta['filename']}`",
        f"- **Lead / Column:** `{meta['lead_name']}`",
        f"- **Sampling Rate:** `{meta['fs']} Hz`",
        f"- **Duration:** `{meta['duration_s']:.2f} s` ({meta['sample_count']} samples)",
        f"- **Created:** `{analysis['created_at']}`",
        "",
        "## Summary Metrics",
        "| Metric | Value |",
        "| :--- | :--- |",
        f"| Mean Heart Rate | {hrv['mean_hr_bpm']} bpm |",
        f"| Median Heart Rate | {hrv['median_hr_bpm']} bpm |",
        f"| HR Range (Min – Max) | {hrv['min_hr_bpm']} – {hrv['max_hr_bpm']} bpm |",
        f"| Detected Beats | {hrv['beat_count']} |",
        f"| Mean RR / SDNN / RMSSD | {hrv['mean_rr_ms']} ms / {hrv['sdnn_ms']} ms / {hrv['rmssd_ms']} ms |",
        f"| pNN50 | {hrv['pnn50_pct']}% |",
        f"| Signal Quality (SQI) | **{sqi['overall_score']}/100 ({sqi['grade']})** |",
        f"| Estimated SNR | {noise['snr_db']} dB ({noise['noise_level']} noise) |",
        f"| Dominant ECG Frequency | {spec['dominant_freq_hz']:.2f} Hz |",
        f"| oSDFT Innovation RMS | {spec['sdft_innovation_rms']:.6f} |",
        "",
        "## Research Screening Outcome",
        f"- **Primary Screening:** {scr['primary_label']} (confidence `{scr['primary_confidence']:.2f}`)",
        f"- **Quality-Gated:** `{scr['reliability_gated']}`",
    ]
    for f in scr["findings"]:
        lines.append(f"- **[{f['severity']}] {f['label']}** ({f['confidence']:.2f}): {f['rationale']}")

    if noise["warnings"]:
        lines.extend(["", "## Artifact Warnings"])
        for w in noise["warnings"]:
            lines.append(f"- {w}")

    lines.extend(["", "## Preprocessing Pipeline"])
    for step in analysis["preprocessing"]["applied_steps"]:
        lines.append(f"- {step}")

    return "\n".join(lines) + "\n"


def render_rr_csv(analysis: dict[str, Any]) -> str:
    """Export beat-to-beat RR interval and instantaneous HR table as CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["beat_index", "time_s", "rr_ms", "instantaneous_hr_bpm"])
    hrv = analysis["hrv"]
    for idx, (t_s, rr_ms, hr_bpm) in enumerate(
        zip(hrv["rr_times_s"], hrv["rr_clean_ms"], hrv["hr_series_bpm"]), start=1
    ):
        writer.writerow([idx, t_s, rr_ms, hr_bpm])
    return buf.getvalue()


def render_json_report(analysis: dict[str, Any]) -> str:
    return json.dumps(analysis, indent=2)


def render_features_csv(analysis: dict[str, Any]) -> str:
    """Export the full scientific feature-extraction table as a structured CSV."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["category", "feature_name", "value"])
    meta = analysis["metadata"]
    writer.writerow(["metadata", "filename", meta["filename"]])
    writer.writerow(["metadata", "lead_name", meta["lead_name"]])
    writer.writerow(["metadata", "fs_hz", meta["fs"]])
    writer.writerow(["metadata", "duration_s", meta["duration_s"]])
    writer.writerow(["metadata", "dataset_source", meta.get("dataset_source") or "user_or_synthetic"])

    category_map = {
        "mean_hr_bpm": "hrv_time",
        "hr_std_bpm": "hrv_time",
        "mean_rr_ms": "hrv_time",
        "sdnn_ms": "hrv_time",
        "rmssd_ms": "hrv_time",
        "pnn50_pct": "hrv_time",
        "cv_rr": "hrv_time",
        "outlier_rr_ratio": "hrv_time",
        "qrs_width_ms_est": "morphology",
        "mean_beat_correlation": "morphology",
        "dominant_freq_hz": "spectral_osdft",
        "spectral_centroid_hz": "spectral_osdft",
        "spectral_entropy": "spectral_osdft",
        "qrs_band_ratio": "spectral_osdft",
        "sdft_innovation_rms": "spectral_osdft",
        "baseline_wander_ratio": "noise",
        "powerline_ratio": "noise",
        "emg_high_freq_ratio": "noise",
        "snr_db": "noise",
        "sqi_score": "quality",
        "b_sqi": "quality",
        "k_sqi": "quality",
    }
    for k, v in analysis.get("features", {}).items():
        writer.writerow([category_map.get(k, "feature"), k, v])

    lpc = analysis.get("lpc_stress") or {}
    if lpc:
        writer.writerow(["lpc_research", "prediction_error_ratio", lpc.get("prediction_error_ratio")])
        writer.writerow(["lpc_research", "arousal_index_prototype", lpc.get("stress_index")])
        for idx, c in enumerate(lpc.get("lpc_coeffs", []), start=1):
            writer.writerow(["lpc_research", f"lpc_a{idx}", c])

    val = (analysis.get("rpeaks") or {}).get("validation")
    if val:
        for k in ("tp", "fp", "fn", "sensitivity_pct", "precision_pct", "f1_pct", "mean_timing_err_ms"):
            writer.writerow(["rpeak_validation", k, val.get(k)])
    return buf.getvalue()


def _plot_figure_to_buf(fig: plt.Figure) -> io.BytesIO:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return buf


def render_pdf_report(analysis: dict[str, Any]) -> bytes:
    """Generate a polished multi-panel PDF report with waveform, SDFT spectrum, and RR plots."""
    pdf_buf = io.BytesIO()
    doc = SimpleDocTemplate(
        pdf_buf,
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("BioTitle", parent=styles["Heading1"], textColor=colors.HexColor("#0B3B60"))
    disc_style = ParagraphStyle(
        "Disc",
        parent=styles["Normal"],
        fontSize=8.5,
        textColor=colors.HexColor("#8A2D2D"),
        backColor=colors.HexColor("#FDF2F2"),
        borderPadding=6,
    )
    story: list[Any] = []

    meta = analysis["metadata"]
    hrv = analysis["hrv"]
    sqi = analysis["sqi"]
    noise = analysis["noise"]
    scr = analysis["screening"]
    spec = analysis["spectral"]
    wf = analysis["waveforms"]

    story.append(Paragraph("BioSignal AI — ECG Analysis Report", title_style))
    story.append(Spacer(1, 0.2 * cm))
    story.append(Paragraph(scr["disclaimer"], disc_style))
    story.append(Spacer(1, 0.35 * cm))

    # Metadata & KPI summary table
    kpi_rows = [
        ["Parameter", "Value", "Parameter", "Value"],
        ["Filename", meta["filename"], "Mean Heart Rate", f"{hrv['mean_hr_bpm']} bpm"],
        ["Sampling Rate", f"{meta['fs']} Hz", "SDNN / RMSSD", f"{hrv['sdnn_ms']} / {hrv['rmssd_ms']} ms"],
        ["Duration", f"{meta['duration_s']:.2f} s", "SQI Score", f"{sqi['overall_score']}/100 ({sqi['grade']})"],
        ["Detected Beats", str(hrv["beat_count"]), "Est. SNR / Noise", f"{noise['snr_db']} dB ({noise['noise_level']})"],
        ["Lead / Column", meta["lead_name"], "Dominant Freq", f"{spec['dominant_freq_hz']:.2f} Hz"],
        ["Screening", scr["primary_label"], "Confidence", f"{scr['primary_confidence']:.2f}"],
    ]
    tbl = Table(kpi_rows, colWidths=[3.4 * cm, 5.6 * cm, 3.4 * cm, 5.6 * cm])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B3B60")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("BACKGROUND", (0, 1), (0, -1), colors.HexColor("#F1F5F9")),
                ("BACKGROUND", (2, 1), (2, -1), colors.HexColor("#F1F5F9")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(tbl)
    story.append(Spacer(1, 0.35 * cm))

    # Plot 1: Raw vs Cleaned ECG with R-peaks (first 10 s or full duration)
    t_arr = np.asarray(wf["time_s"], dtype=np.float64)
    raw_arr = np.asarray(wf["raw"], dtype=np.float64)
    clean_arr = np.asarray(wf["cleaned"], dtype=np.float64)
    win_mask = t_arr <= min(10.0, float(t_arr[-1])) if len(t_arr) else np.array([], dtype=bool)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7.6, 3.8), sharex=True)
    ax1.plot(t_arr[win_mask], raw_arr[win_mask], color="#64748B", lw=0.8)
    ax1.set_title("Raw ECG Signal (first 10 s)", fontsize=9.5, loc="left")
    ax1.set_ylabel("Amplitude")
    ax1.grid(alpha=0.25)

    ax2.plot(t_arr[win_mask], clean_arr[win_mask], color="#0284C7", lw=0.9, label="Filtered ECG")
    rp_t = np.asarray(analysis["rpeaks"]["times_s"], dtype=np.float64)
    rp_v = np.asarray(analysis["rpeaks"]["amplitudes"], dtype=np.float64)
    rp_mask = rp_t <= (float(t_arr[win_mask][-1]) if np.any(win_mask) else 0.0)
    if np.any(rp_mask):
        ax2.scatter(rp_t[rp_mask], rp_v[rp_mask], color="#DC2626", s=18, zorder=4, label="R-peaks")
    ax2.set_title("Preprocessed ECG & Detected R-Peaks", fontsize=9.5, loc="left")
    ax2.set_xlabel("Time (s)")
    ax2.set_ylabel("Amplitude")
    ax2.legend(fontsize=7.5, loc="upper right")
    ax2.grid(alpha=0.25)
    fig.tight_layout()
    story.append(Image(_plot_figure_to_buf(fig), width=17.8 * cm, height=8.8 * cm))
    story.append(Spacer(1, 0.3 * cm))

    # Plot 2: OB-SDFT vs FFT Spectrum + RR tachogram side by side
    fig2, (ax_sp, ax_rr) = plt.subplots(1, 2, figsize=(7.6, 2.7))
    f_arr = np.asarray(spec["freqs_hz"], dtype=np.float64)
    f_mask = f_arr <= min(65.0, float(f_arr[-1])) if len(f_arr) else np.array([], dtype=bool)
    ax_sp.plot(f_arr[f_mask], np.asarray(spec["fft_amplitude"])[f_mask], color="#334155", lw=1.2, label="FFT")
    ax_sp.plot(
        f_arr[f_mask],
        np.asarray(spec["sdft_amplitude"])[f_mask],
        color="#0D9488",
        ls="--",
        lw=1.1,
        label="oSDFT (Hermitian)",
    )
    ax_sp.set_title("FFT vs oSDFT (N/2+1 Hermitian)", fontsize=9)
    ax_sp.set_xlabel("Frequency (Hz)")
    ax_sp.set_ylabel("Amplitude")
    ax_sp.legend(fontsize=7)
    ax_sp.grid(alpha=0.25)

    rr_t = hrv["rr_times_s"]
    rr_v = hrv["rr_clean_ms"]
    if len(rr_t) >= 2:
        ax_rr.plot(rr_t, rr_v, color="#7C3AED", marker="o", ms=3, lw=1.0)
    ax_rr.set_title("RR Interval Tachogram", fontsize=9)
    ax_rr.set_xlabel("Time (s)")
    ax_rr.set_ylabel("RR (ms)")
    ax_rr.grid(alpha=0.25)
    fig2.tight_layout()
    story.append(Image(_plot_figure_to_buf(fig2), width=17.8 * cm, height=6.4 * cm))
    story.append(Spacer(1, 0.3 * cm))

    # Screening findings list
    story.append(Paragraph("<b>Screening Findings & Explanations</b>", styles["Heading3"]))
    for f in scr["findings"]:
        story.append(
            Paragraph(
                f"• <b>[{f['severity']}] {f['label']}</b> (confidence {f['confidence']:.2f}) — {f['rationale']}",
                styles["Normal"],
            )
        )
    if noise["warnings"]:
        story.append(Spacer(1, 0.2 * cm))
        story.append(Paragraph("<b>Noise / Artifact Warnings</b>", styles["Heading3"]))
        for w in noise["warnings"]:
            story.append(Paragraph(f"• {w}", styles["Normal"]))

    doc.build(story)
    return pdf_buf.getvalue()
