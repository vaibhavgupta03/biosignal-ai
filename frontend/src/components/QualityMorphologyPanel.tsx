import React, { useMemo } from "react";
import { AlertTriangle, CheckCircle2 } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ECGAnalysis } from "../types/biosignal";
import { InfoTip } from "./InfoTip";

interface QualityMorphologyPanelProps {
  analysis: ECGAnalysis;
}

export const QualityMorphologyPanel: React.FC<QualityMorphologyPanelProps> = ({ analysis }) => {
  const { sqi, noise, rpeaks } = analysis;

  const beatData = useMemo(
    () =>
      rpeaks.median_beat_time_ms.map((t, idx) => ({
        t: Number(t.toFixed(1)),
        v: rpeaks.median_beat_voltage[idx],
      })),
    [rpeaks]
  );

  const sqiBars = [
    {
      label: "bSQI (Dual-Detector)",
      tip: "Checks if two different heartbeat detectors agree on the exact same R-peaks (1.0 = perfect match).",
      val: sqi.b_sqi * 100,
      raw: sqi.b_sqi.toFixed(3),
    },
    {
      label: "Morphology Correlation",
      tip: "Measures how closely every heartbeat matches the typical beat shape (near 1.0 = steady, clean beats).",
      val: Math.max(0, sqi.morph_sqi * 100),
      raw: sqi.morph_sqi.toFixed(3),
    },
    {
      label: "pSQI (QRS Spectral Ratio)",
      tip: "Share of energy inside the normal QRS frequency range (5–15 Hz). Low values often mean extra noise.",
      val: Math.min(100, sqi.p_sqi * 100),
      raw: sqi.p_sqi.toFixed(3),
    },
    {
      label: "basSQI (Baseline Stability)",
      tip: "Shows how flat and steady the ECG baseline stays without slow breathing or motion drift.",
      val: sqi.bas_sqi * 100,
      raw: sqi.bas_sqi.toFixed(3),
    },
    {
      label: "kSQI (Peak Sharpness)",
      tip: "Kurtosis score: crisp, spiky heartbeats give higher values than flat or fuzzy random noise.",
      val: Math.min(100, Math.max(0, ((sqi.k_sqi - 3) / 10) * 100)),
      raw: sqi.k_sqi.toFixed(2),
    },
  ];

  const noiseItems = [
    { label: "Estimated SNR", tip: "Signal-to-Noise Ratio in dB — higher means clearer heartbeats.", value: `${noise.snr_db} dB` },
    { label: "Baseline Wander", tip: "Slow wavy drift below 0.5 Hz from breathing or loose electrodes.", value: `${(noise.baseline_wander_ratio * 100).toFixed(1)}%` },
    { label: "Power-Line Ratio", tip: "Electrical hum picked up from wall power sockets (50 or 60 Hz).", value: `${(noise.powerline_ratio * 100).toFixed(1)}%` },
    { label: "EMG High-Freq", tip: "Fast static caused by muscle flexing or movement.", value: `${(noise.emg_high_freq_ratio * 100).toFixed(1)}%` },
    { label: "Flatline / Lead-off", tip: "Percentage of the recording stuck flat (e.g., detached sensor).", value: `${(noise.flatline_ratio * 100).toFixed(1)}%` },
    { label: "Clipping", tip: "Samples pinned at the maximum or minimum sensor limit.", value: `${(noise.clipping_ratio * 100).toFixed(1)}%` },
  ];

  return (
    <div className="space-y-6">
      <div className="grid gap-5 lg:grid-cols-12">
        {/* Median Beat Template */}
        <div className="rounded-xl border border-slate-800/80 bg-obsidian-950/75 p-4 lg:col-span-6">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h4 className="text-sm font-semibold text-ivory">Median Aligned Beat Template</h4>
              <p className="text-xs text-steel">P-Q-R-S-T morphology (-250 ms to +400 ms)</p>
            </div>
            <span className="rounded-md border border-slate-700 bg-obsidian-900 px-2 py-1 font-mono text-[11px] text-signal-teal">
              <InfoTip
                text="Duration of the main heartbeat spike (QRS complex). Normal resting width is typically under 120 ms."
                align="right"
              >
                <span>QRS ≈ {rpeaks.qrs_width_ms_est} ms</span>
              </InfoTip>
            </span>
          </div>
          <div className="h-[240px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={beatData} margin={{ top: 8, right: 28, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 4" stroke="var(--chart-grid)" />
                <XAxis
                  dataKey="t"
                  stroke="var(--chart-tick)"
                  tick={{ fill: "var(--chart-tick)", fontSize: 10, fontFamily: "JetBrains Mono" }}
                  tickFormatter={(v) => `${Number(v).toFixed(0)}ms`}
                  minTickGap={36}
                />
                <YAxis
                  stroke="var(--chart-tick)"
                  tick={{ fill: "var(--chart-tick)", fontSize: 10, fontFamily: "JetBrains Mono" }}
                  width={48}
                />
                <ReferenceLine x={0} stroke="rgb(var(--c-rose))" strokeDasharray="3 3" />
                <Tooltip
                  labelFormatter={(l) => `${l} ms from R-peak`}
                  contentStyle={{ fontSize: 12, fontFamily: "JetBrains Mono" }}
                />
                <Line
                  type="monotone"
                  dataKey="v"
                  name="Median Beat"
                  stroke="rgb(var(--c-cyan))"
                  strokeWidth={2.2}
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* SQI Breakdown */}
        <div className="rounded-xl border border-slate-800/80 bg-obsidian-950/75 p-4 lg:col-span-6">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h4 className="text-sm font-semibold text-ivory">Signal Quality Sub-Metrics</h4>
              <p className="text-xs text-steel">Composite SQI: {sqi.overall_score}/100 ({sqi.grade})</p>
            </div>
            <span
              className={`rounded-full px-2.5 py-0.5 font-mono text-[10px] font-semibold ${
                sqi.is_reliable
                  ? "bg-signal-emerald/15 text-signal-emerald border border-signal-emerald/30"
                  : "bg-signal-rose/15 text-signal-rose border border-signal-rose/30"
              }`}
            >
              {sqi.is_reliable ? "RELIABLE" : "GATED"}
            </span>
          </div>

          <div className="space-y-3.5">
            {sqiBars.map((b) => (
              <div key={b.label}>
                <div className="mb-1 flex justify-between text-xs">
                  <span className="text-steel">
                    <InfoTip text={b.tip} align="left">
                      <span>{b.label}</span>
                    </InfoTip>
                  </span>
                  <span className="font-mono text-ivory">{b.raw}</span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-obsidian-800">
                  <div
                    className={`h-full rounded-full transition-all duration-500 ${
                      b.val >= 70
                        ? "bg-gradient-to-r from-signal-teal to-signal-emerald"
                        : b.val >= 45
                        ? "bg-signal-amber"
                        : "bg-signal-rose"
                    }`}
                    style={{ width: `${Math.max(2, Math.min(100, b.val))}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Noise metrics grid */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {noiseItems.map((n, idx) => (
          <div key={n.label} className="rounded-xl border border-slate-800/80 bg-obsidian-900/55 p-3">
            <p className="text-[11px] text-steel">
              <InfoTip
                text={n.tip}
                align={idx === 0 ? "left" : idx === noiseItems.length - 1 ? "right" : "center"}
              >
                <span>{n.label}</span>
              </InfoTip>
            </p>
            <p className="mt-1 font-mono text-sm font-semibold text-ivory">{n.value}</p>
          </div>
        ))}
      </div>

      {/* Warnings & quality notes */}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-slate-800/80 bg-obsidian-900/50 p-4">
          <h5 className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-steel">
            <AlertTriangle className="h-3.5 w-3.5 text-signal-amber" />
            Noise &amp; Artifact Diagnostics
          </h5>
          {noise.warnings.length === 0 ? (
            <p className="text-xs text-signal-emerald">No major artifacts detected.</p>
          ) : (
            <ul className="space-y-1.5 text-xs text-ivory/90">
              {noise.warnings.map((w) => (
                <li key={w} className="flex gap-2">
                  <span className="text-signal-amber">•</span>
                  <span>{w}</span>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="rounded-xl border border-slate-800/80 bg-obsidian-900/50 p-4">
          <h5 className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-steel">
            <CheckCircle2 className="h-3.5 w-3.5 text-signal-teal" />
            Quality Assessment Notes
          </h5>
          <ul className="space-y-1.5 text-xs text-ivory/90">
            {sqi.reasons.map((r) => (
              <li key={r} className="flex gap-2">
                <span className="text-signal-teal">•</span>
                <span>{r}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Experimental LPC + HRV Research Feature Card */}
      {analysis.lpc_stress && (
        <div className="rounded-xl border border-slate-800/80 bg-obsidian-950/70 p-4">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="flex items-center gap-2">
                <h5 className="text-xs font-semibold uppercase tracking-wider text-ivory">
                  <InfoTip
                    align="left"
                    text="Experimental research estimate combining Linear Prediction Coefficients (AR order 8) with HR and RMSSD. Not a clinical stress test."
                  >
                    <span>Experimental LPC + HRV Arousal Index</span>
                  </InfoTip>
                </h5>
                <span className="rounded-full border border-signal-amber/35 bg-signal-amber/10 px-2 py-0.5 font-mono text-[9.5px] text-signal-amber">
                  Research Prototype
                </span>
              </div>
              <p className="mt-1 text-[11px] text-steel">{analysis.lpc_stress.note}</p>
            </div>
            <div className="text-right">
              <p className="font-mono text-2xl font-semibold text-ivory">
                {analysis.lpc_stress.stress_index !== null ? analysis.lpc_stress.stress_index : "—"}
                <span className="ml-1 text-xs font-normal text-steel">/100</span>
              </p>
              <p className="font-mono text-[10px] text-signal-teal">
                {analysis.lpc_stress.stress_level} · AR({analysis.lpc_stress.lpc_order}) err{" "}
                {analysis.lpc_stress.prediction_error_ratio.toFixed(3)}
              </p>
            </div>
          </div>
          <div className="mt-3 h-[120px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={analysis.lpc_stress.lpc_coeffs.map((c, idx) => ({ k: `a${idx + 1}`, val: c }))}
                margin={{ top: 4, right: 8, left: 0, bottom: 0 }}
              >
                <CartesianGrid strokeDasharray="3 4" stroke="var(--chart-grid)" />
                <XAxis
                  dataKey="k"
                  stroke="var(--chart-tick)"
                  tick={{ fill: "var(--chart-tick)", fontSize: 10, fontFamily: "JetBrains Mono" }}
                />
                <YAxis
                  stroke="var(--chart-tick)"
                  tick={{ fill: "var(--chart-tick)", fontSize: 10, fontFamily: "JetBrains Mono" }}
                  width={42}
                />
                <ReferenceLine y={0} stroke="var(--chart-tick)" strokeOpacity={0.4} />
                <Tooltip contentStyle={{ fontSize: 11, fontFamily: "JetBrains Mono" }} />
                <Bar dataKey="val" name="LPC Coeff" fill="rgb(var(--c-violet))" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </div>
  );
};
