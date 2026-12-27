import React, { useEffect, useMemo, useState } from "react";
import { FlaskConical, Loader2, Play } from "lucide-react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import type { BenchmarkReport } from "../types/biosignal";
import { InfoTip } from "./InfoTip";

export const SDFTBenchmarkLab: React.FC = () => {
  const [nWindow, setNWindow] = useState<number>(128);
  const [nSamples, setNSamples] = useState<number>(2500);
  const [damping, setDamping] = useState<number>(0.9995);
  const [report, setReport] = useState<BenchmarkReport | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const runBench = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.runBenchmark({
        fs: 360,
        n_window: nWindow,
        n_samples: nSamples,
        damping,
      });
      setReport(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Benchmark request failed.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runBench();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const traceData = useMemo(() => {
    if (!report) return [];
    return report.error_trace_indices.map((idx, i) => ({
      n: idx,
      classic: Number(report.classic_error_trace[i].toExponential(3)),
      observer: Number(report.observer_error_trace[i].toExponential(3)),
      hermitian: Number((report.hermitian_error_trace?.[i] ?? 0).toExponential(3)),
    }));
  }, [report]);

  const stageBadge = (stage: string) => {
    if (stage === "oSDFT-HS")
      return "border-signal-teal/45 bg-signal-teal/15 text-signal-teal";
    if (stage === "oSDFT")
      return "border-signal-cyan/40 bg-signal-cyan/10 text-signal-cyan";
    if (stage === "SDFT")
      return "border-signal-amber/35 bg-signal-amber/10 text-signal-amber";
    return "border-slate-700 bg-obsidian-900 text-steel";
  };

  return (
    <section id="spectral-lab" className="border-b border-slate-800/70 bg-obsidian-950 py-14 sm:py-20 transition-colors">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
          <div>
            <div className="inline-flex items-center gap-2 font-mono text-[11px] uppercase tracking-[0.2em] text-signal-teal">
              <FlaskConical className="h-3.5 w-3.5" />
              Spectral Analysis Lab
            </div>
            <h2 className="mt-2 text-3xl font-semibold tracking-tight text-ivory sm:text-4xl">
              Live{" "}
              <span className="font-serif italic font-normal text-signal-teal">Architecture</span>{" "}
              Benchmark.
            </h2>
          </div>
          <p className="max-w-md text-sm leading-relaxed text-steel">
            Adjust window length, sample horizon, and damping factor to compare accuracy, stability,
            and runtime across FFT, SDFT, and oSDFT estimators on the backend.
          </p>
        </div>

        {/* Parameter Controls */}
        <div className="glass-subtle mt-8 grid items-end gap-5 rounded-2xl p-5 sm:grid-cols-2 lg:grid-cols-4">
          <label className="text-xs text-steel">
            <div className="flex justify-between">
              <InfoTip
                text="Number of recent samples analyzed at a time. Larger windows give finer frequency detail."
                align="left"
              >
                <span>Window Size (N)</span>
              </InfoTip>
              <span className="font-mono text-ivory">{nWindow}</span>
            </div>
            <input
              type="range"
              min={32}
              max={256}
              step={32}
              value={nWindow}
              onChange={(e) => setNWindow(Number(e.target.value))}
              className="mt-2 w-full"
            />
          </label>

          <label className="text-xs text-steel">
            <div className="flex justify-between">
              <span>Samples (M)</span>
              <span className="font-mono text-ivory">{nSamples}</span>
            </div>
            <input
              type="range"
              min={800}
              max={5000}
              step={200}
              value={nSamples}
              onChange={(e) => setNSamples(Number(e.target.value))}
              className="mt-2 w-full"
            />
          </label>

          <label className="text-xs text-steel">
            <div className="flex justify-between">
              <InfoTip
                text="Slightly shrinks feedback below 1.0 to keep damped SDFT stable over long runs (at a tiny accuracy cost)."
                align="left"
              >
                <span>Damping (r)</span>
              </InfoTip>
              <span className="font-mono text-ivory">{damping.toFixed(4)}</span>
            </div>
            <input
              type="range"
              min={0.995}
              max={0.9999}
              step={0.0001}
              value={damping}
              onChange={(e) => setDamping(Number(e.target.value))}
              className="mt-2 w-full"
            />
          </label>

          <button
            type="button"
            onClick={runBench}
            disabled={loading}
            className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-signal-teal px-5 text-sm font-semibold text-white shadow-glowTeal transition hover:opacity-90 disabled:opacity-60 dark:text-obsidian-950"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            Run Live Benchmark
          </button>
        </div>

        {error && <p className="mt-4 text-xs text-signal-rose">{error}</p>}

        {report && (
          <div className="mt-6 grid gap-6 lg:grid-cols-12">
            {/* Comparison Table */}
            <div className="glass-panel overflow-hidden rounded-2xl lg:col-span-8">
              <div className="border-b border-slate-800/80 px-5 py-3.5">
                <h3 className="text-sm font-semibold text-ivory">
                  Estimator Accuracy, Stability &amp; Latency
                </h3>
                <p className="text-xs text-steel">
                  fs = {report.fs} Hz · N = {report.n_window} · M = {report.n_samples} samples
                </p>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-800 bg-obsidian-950/70 font-mono text-[10px] uppercase tracking-wider text-steel">
                    <tr>
                      <th className="px-4 py-3">Estimator</th>
                      <th className="px-2 py-3">Family</th>
                      <th className="px-2 py-3">
                        <InfoTip
                          side="bottom"
                          text="Frequency slots updated per new sample. Hermitian symmetry cuts this roughly in half for real ECG signals."
                        >
                          <span>Bins</span>
                        </InfoTip>
                      </th>
                      <th className="px-2 py-3 text-right">
                        <InfoTip
                          side="bottom"
                          align="right"
                          text="Average difference vs the exact FFT reference in high-precision math — closer to 0 means more accurate."
                        >
                          <span>RMSE (f64)</span>
                        </InfoTip>
                      </th>
                      <th className="px-2 py-3 text-right">
                        <InfoTip
                          side="bottom"
                          align="right"
                          text="Error at the end of a lower-precision (32-bit) run — shows how well rounding errors are kept under control."
                        >
                          <span>f32 Drift</span>
                        </InfoTip>
                      </th>
                      <th className="px-4 py-3 text-right">
                        <InfoTip
                          side="bottom"
                          align="right"
                          text="Average time taken to process one incoming ECG sample, in microseconds (µs). Lower is faster."
                        >
                          <span>Latency</span>
                        </InfoTip>
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/60">
                    {report.metrics.map((m) => {
                      const highlight = m.stage === "oSDFT-HS";
                      return (
                        <tr
                          key={m.name}
                          className={
                            highlight
                              ? "bg-signal-teal/[0.07] text-ivory"
                              : "text-steel hover:bg-obsidian-850/60"
                          }
                        >
                          <td className="px-4 py-2.5 font-medium text-ivory">
                            <div>{m.name}</div>
                            <div className="font-mono text-[10px] text-steel/75">
                              {m.pole_location}
                            </div>
                          </td>
                          <td className="px-2 py-2.5">
                            <span
                              className={`inline-block rounded-md border px-1.5 py-0.5 font-mono text-[10px] ${stageBadge(
                                m.stage
                              )}`}
                            >
                              {m.stage}
                            </span>
                          </td>
                          <td className="px-2 py-2.5 font-mono text-[10px] text-ivory/90">
                            {m.bins_updated}
                          </td>
                          <td className="px-2 py-2.5 text-right font-mono text-[11px]">
                            {m.rmse_vs_fft.toExponential(2)}
                          </td>
                          <td className="px-2 py-2.5 text-right font-mono text-[11px]">
                            {m.drift_float32_end_err !== null
                              ? m.drift_float32_end_err.toExponential(2)
                              : "—"}
                          </td>
                          <td className="px-4 py-2.5 text-right font-mono text-[11px] text-signal-teal">
                            {m.latency_us_per_sample.toFixed(2)} µs
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Stability Error Trace */}
            <div className="glass-panel rounded-2xl p-5 lg:col-span-4">
              <h3 className="text-sm font-semibold text-ivory">Error Trace vs FFT</h3>
              <p className="mb-3 text-xs text-steel">
                Float64 RMS deviation across sample horizon.
              </p>
              <div className="h-[290px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={traceData} margin={{ top: 8, right: 18, left: 4, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 4" stroke="var(--chart-grid)" />
                    <XAxis
                      dataKey="n"
                      stroke="var(--chart-tick)"
                      tick={{ fill: "var(--chart-tick)", fontSize: 10, fontFamily: "JetBrains Mono" }}
                      minTickGap={34}
                    />
                    <YAxis
                      stroke="var(--chart-tick)"
                      tick={{ fill: "var(--chart-tick)", fontSize: 10, fontFamily: "JetBrains Mono" }}
                      tickFormatter={(v) => Number(v).toExponential(0)}
                      width={52}
                    />
                    <Tooltip
                      labelFormatter={(l) => `Sample n = ${l}`}
                      formatter={(v: number) => Number(v).toExponential(3)}
                      contentStyle={{ fontSize: 11, fontFamily: "JetBrains Mono" }}
                    />
                    <Legend wrapperStyle={{ fontSize: 10.5 }} />
                    <Line
                      type="monotone"
                      dataKey="classic"
                      name="Classic SDFT"
                      stroke="rgb(var(--c-amber))"
                      strokeWidth={1.6}
                      dot={false}
                      isAnimationActive={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="observer"
                      name="oSDFT (Full)"
                      stroke="rgb(var(--c-cyan))"
                      strokeWidth={1.6}
                      dot={false}
                      isAnimationActive={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="hermitian"
                      name="oSDFT (Hermitian)"
                      stroke="rgb(var(--c-teal))"
                      strokeWidth={2}
                      dot={false}
                      isAnimationActive={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
              <p className="mt-2 font-mono text-[10px] leading-relaxed text-steel/80">
                All three recursive estimators track the reference FFT near machine precision (~10⁻¹³
                in float64).
              </p>
            </div>
          </div>
        )}
      </div>
    </section>
  );
};
