import React, { useEffect, useMemo, useState } from "react";
import { ArrowLeftRight, Loader2 } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import type { AnalysisSummary, ComparisonResponse } from "../types/biosignal";

interface ComparePanelProps {
  history: AnalysisSummary[];
  activeId: string;
}

const BAND_LABELS: Record<string, string> = {
  baseline_wander: "Baseline",
  low_freq_p_t_wave: "P/T Wave",
  qrs_core: "QRS Core",
  high_freq_ecg: "High ECG",
  emg_high_freq: "EMG",
};

export const ComparePanel: React.FC<ComparePanelProps> = ({ history, activeId }) => {
  const [idA, setIdA] = useState<string>(activeId);
  const [idB, setIdB] = useState<string>(() => {
    const other = history.find((h) => h.id !== activeId);
    return other ? other.id : activeId;
  });
  const [data, setData] = useState<ComparisonResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!history.some((h) => h.id === idA)) setIdA(activeId);
    if (history.length >= 2 && idA === idB) {
      const other = history.find((h) => h.id !== idA);
      if (other) setIdB(other.id);
    }
  }, [history, activeId, idA, idB]);

  useEffect(() => {
    if (!idA || !idB) return;
    let cancelled = false;
    setLoading(true);
    setError(null);
    api
      .compareRecordings(idA, idB)
      .then((res) => {
        if (!cancelled) setData(res);
      })
      .catch((err) => {
        if (!cancelled) setError(err instanceof Error ? err.message : "Comparison failed.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [idA, idB]);

  const bandChartData = useMemo(() => {
    if (!data) return [];
    return Object.keys(BAND_LABELS).map((k) => ({
      band: BAND_LABELS[k],
      recA: Number(((data.recording_a.band_power_ratios[k] ?? 0) * 100).toFixed(2)),
      recB: Number(((data.recording_b.band_power_ratios[k] ?? 0) * 100).toFixed(2)),
    }));
  }, [data]);

  const formatDelta = (v: number | null, unit: string) => {
    if (v === null) return "—";
    const sign = v > 0 ? "+" : "";
    return `${sign}${v.toFixed(1)} ${unit}`;
  };

  if (history.length < 2) {
    return (
      <div className="rounded-2xl border border-dashed border-slate-700 bg-obsidian-950/55 p-10 text-center">
        <ArrowLeftRight className="mx-auto h-7 w-7 text-signal-teal/70" />
        <h4 className="mt-3 text-sm font-semibold text-ivory">Need At Least 2 Recordings</h4>
        <p className="mt-1 text-xs text-steel">
          Analyze a second sample scenario or upload another CSV from the left panel to compare
          metrics and spectral energy side by side.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <div className="grid gap-3 rounded-xl border border-slate-800/80 bg-obsidian-900/55 p-4 sm:grid-cols-2">
        <label className="text-xs text-steel">
          <span className="font-mono text-[10px] uppercase tracking-wider text-signal-teal">
            Recording A (Baseline)
          </span>
          <select
            value={idA}
            onChange={(e) => setIdA(e.target.value)}
            className="mt-1.5 w-full rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-ivory focus:border-signal-teal focus:outline-none"
          >
            {history.map((h) => (
              <option key={h.id} value={h.id}>
                {h.filename} ({h.lead_name}) — {h.mean_hr_bpm ?? "—"} bpm · SQI {h.sqi_score}
              </option>
            ))}
          </select>
        </label>

        <label className="text-xs text-steel">
          <span className="font-mono text-[10px] uppercase tracking-wider text-signal-cyan">
            Recording B (Compare)
          </span>
          <select
            value={idB}
            onChange={(e) => setIdB(e.target.value)}
            className="mt-1.5 w-full rounded-lg border border-slate-700 bg-obsidian-950 px-3 py-2 text-xs text-ivory focus:border-signal-cyan focus:outline-none"
          >
            {history.map((h) => (
              <option key={h.id} value={h.id}>
                {h.filename} ({h.lead_name}) — {h.mean_hr_bpm ?? "—"} bpm · SQI {h.sqi_score}
              </option>
            ))}
          </select>
        </label>
      </div>

      {loading && (
        <div className="flex items-center justify-center gap-2 py-8 text-xs text-steel">
          <Loader2 className="h-4 w-4 animate-spin text-signal-teal" />
          Computing deltas…
        </div>
      )}
      {error && <p className="text-xs text-signal-rose">{error}</p>}

      {data && !loading && (
        <div className="grid gap-5 lg:grid-cols-12">
          <div className="overflow-x-auto rounded-xl border border-slate-800/80 bg-obsidian-950/70 lg:col-span-7">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 font-mono text-[10px] uppercase tracking-wider text-steel">
                <tr>
                  <th className="px-4 py-3">Metric</th>
                  <th className="px-3 py-3 text-right text-signal-teal">Rec A</th>
                  <th className="px-3 py-3 text-right text-signal-cyan">Rec B</th>
                  <th className="px-4 py-3 text-right">Delta (B − A)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono text-[11px]">
                {[
                  { label: "Mean HR", a: `${data.recording_a.mean_hr_bpm ?? "—"} bpm`, b: `${data.recording_b.mean_hr_bpm ?? "—"} bpm`, d: formatDelta(data.deltas.mean_hr_bpm, "bpm") },
                  { label: "SDNN", a: `${data.recording_a.sdnn_ms ?? "—"} ms`, b: `${data.recording_b.sdnn_ms ?? "—"} ms`, d: formatDelta(data.deltas.sdnn_ms, "ms") },
                  { label: "RMSSD", a: `${data.recording_a.rmssd_ms ?? "—"} ms`, b: `${data.recording_b.rmssd_ms ?? "—"} ms`, d: formatDelta(data.deltas.rmssd_ms, "ms") },
                  { label: "SQI Score", a: `${data.recording_a.sqi_score}`, b: `${data.recording_b.sqi_score}`, d: formatDelta(data.deltas.sqi_score, "pts") },
                  { label: "Est. SNR", a: `${data.recording_a.snr_db} dB`, b: `${data.recording_b.snr_db} dB`, d: formatDelta(data.deltas.snr_db, "dB") },
                  { label: "Dom. Freq", a: `${data.recording_a.dominant_freq_hz.toFixed(2)} Hz`, b: `${data.recording_b.dominant_freq_hz.toFixed(2)} Hz`, d: formatDelta(data.deltas.dominant_freq_hz, "Hz") },
                  { label: "LPC Arousal*", a: `${data.recording_a.stress_index ?? "—"}`, b: `${data.recording_b.stress_index ?? "—"}`, d: formatDelta(data.deltas.stress_index, "") },
                ].map((row) => (
                  <tr key={row.label} className="hover:bg-obsidian-900/50">
                    <td className="px-4 py-2.5 font-sans font-medium text-ivory">{row.label}</td>
                    <td className="px-3 py-2.5 text-right text-ivory">{row.a}</td>
                    <td className="px-3 py-2.5 text-right text-ivory">{row.b}</td>
                    <td className="px-4 py-2.5 text-right text-signal-amber">{row.d}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="rounded-xl border border-slate-800/80 bg-obsidian-950/70 p-4 lg:col-span-5">
            <h4 className="text-sm font-semibold text-ivory">Band Power Comparison (%)</h4>
            <p className="mb-3 text-xs text-steel">Raw spectral distribution A vs B</p>
            <div className="h-[240px] w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={bandChartData} margin={{ top: 6, right: 12, left: 0, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 4" stroke="var(--chart-grid)" />
                  <XAxis
                    dataKey="band"
                    stroke="var(--chart-tick)"
                    tick={{ fill: "var(--chart-tick)", fontSize: 10 }}
                  />
                  <YAxis
                    stroke="var(--chart-tick)"
                    tick={{ fill: "var(--chart-tick)", fontSize: 10, fontFamily: "JetBrains Mono" }}
                    tickFormatter={(v) => `${v}%`}
                    width={42}
                  />
                  <Tooltip contentStyle={{ fontSize: 11, fontFamily: "JetBrains Mono" }} />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                  <Bar dataKey="recA" name="Rec A" fill="rgb(var(--c-teal))" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="recB" name="Rec B" fill="rgb(var(--c-cyan))" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
