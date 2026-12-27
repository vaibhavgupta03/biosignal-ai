import React, { useMemo } from "react";
import { Crosshair } from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ECGAnalysis } from "../types/biosignal";
import { InfoTip } from "./InfoTip";

interface HRVPanelProps {
  analysis: ECGAnalysis;
  onJumpToBeat?: (timeSec: number) => void;
}

export const HRVPanel: React.FC<HRVPanelProps> = ({ analysis, onJumpToBeat }) => {
  const { hrv } = analysis;

  const tachData = useMemo(
    () =>
      hrv.rr_times_s.map((t, idx) => ({
        t,
        rr: hrv.rr_clean_ms[idx],
        hr: hrv.hr_series_bpm[idx],
      })),
    [hrv]
  );

  const poincareData = useMemo(() => {
    const pts: { rr_n: number; rr_next: number }[] = [];
    for (let i = 0; i < hrv.rr_clean_ms.length - 1; i++) {
      pts.push({ rr_n: hrv.rr_clean_ms[i], rr_next: hrv.rr_clean_ms[i + 1] });
    }
    return pts;
  }, [hrv.rr_clean_ms]);

  const metrics = [
    {
      label: "Mean / Median HR",
      tip: "Average and middle heart rate values in beats per minute.",
      value: hrv.mean_hr_bpm ? `${hrv.mean_hr_bpm} / ${hrv.median_hr_bpm} bpm` : "—",
    },
    {
      label: "HR Range",
      tip: "Slowest and fastest instantaneous heart rates recorded.",
      value: hrv.min_hr_bpm ? `${hrv.min_hr_bpm} – ${hrv.max_hr_bpm} bpm` : "—",
    },
    {
      label: "Mean RR",
      tip: "Average time gap between two consecutive R-peaks (heartbeats).",
      value: hrv.mean_rr_ms ? `${hrv.mean_rr_ms} ms` : "—",
    },
    {
      label: "SDNN",
      tip: "Standard deviation of RR gaps — shows overall heart rate variability.",
      value: hrv.sdnn_ms !== null ? `${hrv.sdnn_ms} ms` : "—",
    },
    {
      label: "RMSSD",
      tip: "Measures beat-to-beat changes — strongly reflects short-term rhythm flexibility.",
      value: hrv.rmssd_ms !== null ? `${hrv.rmssd_ms} ms` : "—",
    },
    {
      label: "pNN50 / pNN20",
      tip: "Percentage of consecutive beats that differ by more than 50 ms (or 20 ms).",
      value: hrv.pnn50_pct !== null ? `${hrv.pnn50_pct}% / ${hrv.pnn20_pct}%` : "—",
    },
    {
      label: "CV_RR",
      tip: "Normalized beat irregularity (SDNN divided by Mean RR). Higher values suggest a less regular rhythm.",
      value: hrv.cv_rr !== null ? hrv.cv_rr.toFixed(4) : "—",
    },
    {
      label: "Poincaré SD1 / SD2",
      tip: "Spread of the Poincaré scatter plot: SD1 reflects instant beat-to-beat scatter; SD2 reflects longer-term drift.",
      value: hrv.sd1_ms !== null ? `${hrv.sd1_ms} / ${hrv.sd2_ms} ms` : "—",
    },
    {
      label: "Outlier RR Intervals",
      tip: "Beat gaps that were unusually short or long (possible missed peaks or extra premature beats).",
      value: `${hrv.outlier_rr_count} (${(hrv.outlier_rr_ratio * 100).toFixed(1)}%)`,
    },
    {
      label: "LF / HF Ratio",
      tip: "Balance between low- and high-frequency rhythm waves. Requires at least 30 seconds of recording.",
      value: hrv.freq_domain_valid && hrv.lf_hf_ratio !== null ? String(hrv.lf_hf_ratio) : "Needs ≥30s",
    },
  ];

  return (
    <div className="space-y-6">
      <div className="grid gap-5 lg:grid-cols-12">
        {/* RR Tachogram */}
        <div className="rounded-xl border border-slate-800/80 bg-obsidian-950/75 p-4 lg:col-span-7">
          <h4 className="text-sm font-semibold text-ivory">Beat-to-Beat RR Tachogram</h4>
          <p className="mb-3 text-xs text-steel">Cleaned physiological RR intervals (ms)</p>
          <div className="h-[250px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={tachData} margin={{ top: 8, right: 28, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 4" stroke="var(--chart-grid)" />
                <XAxis
                  dataKey="t"
                  stroke="var(--chart-tick)"
                  tick={{ fill: "var(--chart-tick)", fontSize: 11, fontFamily: "JetBrains Mono" }}
                  tickFormatter={(v) => `${Number(v).toFixed(1)}s`}
                  minTickGap={36}
                />
                <YAxis
                  stroke="var(--chart-tick)"
                  tick={{ fill: "var(--chart-tick)", fontSize: 11, fontFamily: "JetBrains Mono" }}
                  domain={["auto", "auto"]}
                  width={52}
                />
                <Tooltip
                  labelFormatter={(l) => `t = ${l} s`}
                  formatter={(v: number, name: string) => [
                    name === "rr" ? `${v} ms` : `${v} bpm`,
                    name === "rr" ? "RR Interval" : "Instant HR",
                  ]}
                  contentStyle={{ fontSize: 12, fontFamily: "JetBrains Mono" }}
                />
                <Line
                  type="monotone"
                  dataKey="rr"
                  stroke="#A78BFA"
                  strokeWidth={2}
                  dot={{ r: 3.5, fill: "#A78BFA", stroke: "#050A12" }}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Poincare Scatter */}
        <div className="rounded-xl border border-slate-800/80 bg-obsidian-950/75 p-4 lg:col-span-5">
          <h4 className="text-sm font-semibold text-ivory">Poincaré Plot (RRₙ vs RRₙ₊₁)</h4>
          <p className="mb-3 text-xs text-steel">
            Tight diagonal cluster = regular rhythm · wide scatter = irregular
          </p>
          <div className="h-[250px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <ScatterChart margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
                <CartesianGrid strokeDasharray="3 4" stroke="var(--chart-grid)" />
                <XAxis
                  type="number"
                  dataKey="rr_n"
                  name="RR(n)"
                  unit=" ms"
                  stroke="var(--chart-tick)"
                  tick={{ fill: "var(--chart-tick)", fontSize: 10, fontFamily: "JetBrains Mono" }}
                  domain={["auto", "auto"]}
                />
                <YAxis
                  type="number"
                  dataKey="rr_next"
                  name="RR(n+1)"
                  unit=" ms"
                  stroke="var(--chart-tick)"
                  tick={{ fill: "var(--chart-tick)", fontSize: 10, fontFamily: "JetBrains Mono" }}
                  domain={["auto", "auto"]}
                  width={52}
                />
                <Tooltip
                  cursor={{ strokeDasharray: "3 3" }}
                  contentStyle={{ fontSize: 12, fontFamily: "JetBrains Mono" }}
                />
                <Scatter data={poincareData} fill="rgb(var(--c-teal))" fillOpacity={0.85} />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Metrics grid */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {metrics.map((m, idx) => (
          <div
            key={m.label}
            className="rounded-xl border border-slate-800/80 bg-obsidian-900/55 p-3"
          >
            <p className="text-[11px] text-steel">
              <InfoTip
                text={m.tip}
                align={idx % 5 === 0 ? "left" : idx % 5 === 4 ? "right" : "center"}
              >
                <span>{m.label}</span>
              </InfoTip>
            </p>
            <p className="mt-1 font-mono text-sm font-semibold text-ivory">{m.value}</p>
          </div>
        ))}
      </div>

      {/* Beat-by-Beat Annotation Table */}
      {hrv.rr_times_s.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-slate-800/80 bg-obsidian-950/70">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/80 px-4 py-3">
            <div>
              <h4 className="text-sm font-semibold text-ivory">Beat-by-Beat Annotation Table</h4>
              <p className="text-xs text-steel">
                Click any heartbeat row to zoom directly to that peak on the ECG Waveform tab.
              </p>
            </div>
            <span className="rounded-md border border-slate-700 bg-obsidian-900 px-2 py-0.5 font-mono text-[10px] text-steel">
              {hrv.rr_clean_ms.length} intervals
            </span>
          </div>
          <div className="max-h-[240px] overflow-auto">
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 border-b border-slate-800 bg-obsidian-900 font-mono text-[10px] uppercase tracking-wider text-steel">
                <tr>
                  <th className="px-4 py-2.5">Beat #</th>
                  <th className="px-3 py-2.5">Time (s)</th>
                  <th className="px-3 py-2.5 text-right">RR (ms)</th>
                  <th className="px-3 py-2.5 text-right">Instant HR</th>
                  <th className="px-3 py-2.5">Status</th>
                  <th className="px-4 py-2.5 text-right">Inspect</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono text-[11px]">
                {hrv.rr_times_s.map((t, idx) => {
                  const rr = hrv.rr_clean_ms[idx];
                  const hr = hrv.hr_series_bpm[idx];
                  const med = hrv.mean_rr_ms ?? rr;
                  const isUnusual = med > 0 && Math.abs(rr - med) / med > 0.25;
                  return (
                    <tr
                      key={`${t}-${idx}`}
                      onClick={() => onJumpToBeat?.(t)}
                      className="cursor-pointer transition hover:bg-signal-teal/[0.08]"
                    >
                      <td className="px-4 py-2 text-steel">#{idx + 1}</td>
                      <td className="px-3 py-2 text-ivory">{t.toFixed(3)} s</td>
                      <td className="px-3 py-2 text-right text-ivory">{rr.toFixed(1)}</td>
                      <td className="px-3 py-2 text-right text-signal-teal">{hr.toFixed(1)} bpm</td>
                      <td className="px-3 py-2">
                        <span
                          className={`rounded-full px-2 py-0.5 font-sans text-[10px] font-medium ${
                            isUnusual
                              ? "border border-signal-amber/35 bg-signal-amber/10 text-signal-amber"
                              : "border border-signal-emerald/30 bg-signal-emerald/10 text-signal-emerald"
                          }`}
                        >
                          {isUnusual ? "Irregular" : "Regular"}
                        </span>
                      </td>
                      <td className="px-4 py-2 text-right">
                        <span className="inline-flex items-center gap-1 font-sans text-[10.5px] text-signal-teal">
                          <Crosshair className="h-3 w-3" />
                          View
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
