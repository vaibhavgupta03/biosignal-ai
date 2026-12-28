import React, { useEffect, useMemo, useState } from "react";
import { Activity, BarChart3, CheckCircle2, Cpu, FlaskConical, Loader2, Play, ShieldCheck, Waves } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import type { ComparisonLabReport, ValidationSummaryResponse } from "../types/biosignal";
import { InfoTip } from "./InfoTip";

type LabTab = "matrix" | "step" | "noise" | "cost";

export const SDFTBenchmarkLab: React.FC = () => {
  const [nWindow, setNWindow] = useState<number>(128);
  const [nSamples, setNSamples] = useState<number>(1800);
  const [damping, setDamping] = useState<number>(0.9995);
  const [tab, setTab] = useState<LabTab>("matrix");
  const [report, setReport] = useState<ComparisonLabReport | null>(null);
  const [validation, setValidation] = useState<ValidationSummaryResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const runLab = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.runComparisonLab({
        fs: 360,
        n_window: nWindow,
        n_samples: nSamples,
        damping,
      });
      setReport(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Comparison lab request failed.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runLab();
    api
      .getValidationSummary()
      .then((res) => setValidation(res))
      .catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const stepData = useMemo(() => {
    if (!report) return [];
    return report.step_indices.map((rel, i) => ({
      n: rel,
      classic: report.step_classic_err[i],
      damped: report.step_damped_err[i],
      osdft: report.step_osdft_err[i],
      hermitian: report.step_osdft_hs_err[i],
    }));
  }, [report]);

  const noiseData = useMemo(() => {
    if (!report) return [];
    return report.snr_levels_db.map((snr, i) => ({
      snr: `${snr} dB`,
      fft: report.noise_fft[i],
      classic: report.noise_classic[i],
      damped: report.noise_damped[i],
      osdftHs: report.noise_osdft_hs[i],
    }));
  }, [report]);

  const costData = useMemo(() => {
    if (!report) return [];
    return report.cost_n_values.map((n, i) => ({
      N: `N=${n}`,
      fft: report.cost_fft_ops[i],
      sdft: report.cost_sdft_ops[i],
      osdftFull: report.cost_osdft_full_ops[i],
      osdftHs: report.cost_osdft_hs_ops[i],
    }));
  }, [report]);

  const familyBadge = (fam: string) => {
    if (fam === "oSDFT-HS")
      return "border-signal-teal/45 bg-signal-teal/15 text-signal-teal";
    if (fam === "oSDFT")
      return "border-signal-cyan/40 bg-signal-cyan/10 text-signal-cyan";
    if (fam === "SDFT")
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
              FFT vs SDFT vs{" "}
              <span className="font-serif italic font-normal text-signal-teal">oSDFT</span>{" "}
              Comparison.
            </h2>
          </div>
          <p className="max-w-md text-sm leading-relaxed text-steel">
            Evaluates frequency error, magnitude &amp; phase accuracy, frequency-step dynamics, noise
            sensitivity, computational cost, and live latency.
          </p>
        </div>

        {/* 3-Pillar Architecture Differentiator Strip */}
        <div className="mt-8 grid gap-4 md:grid-cols-3">
          {[
            { icon: BarChart3, title: "DFT / FFT", subtitle: "Reference spectral analysis", desc: "Block-oriented Cooley-Tukey baseline recomputed across each sliding window." },
            { icon: Activity, title: "Sliding DFT (SDFT)", subtitle: "Incremental spectral updates", desc: "Comb filter + resonator (or real-resonator) updating individual bins sample by sample." },
            { icon: Cpu, title: "Observer-Based SDFT (oSDFT)", subtitle: "Global prediction–correction", desc: "Eliminates the N-tap comb delay line; Hermitian symmetry halves updates to N/2 + 1 bins.", highlight: true },
          ].map((card) => (
            <div
              key={card.title}
              className={`rounded-2xl border p-4 ${
                card.highlight
                  ? "border-signal-teal/45 bg-signal-teal/[0.07]"
                  : "border-slate-800/80 bg-obsidian-900/55"
              }`}
            >
              <div className="flex items-center gap-2.5">
                <div className={`flex h-9 w-9 items-center justify-center rounded-xl ${card.highlight ? "bg-signal-teal/20 text-signal-teal" : "bg-obsidian-850 text-steel"}`}>
                  <card.icon className="h-4.5 w-4.5" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-ivory">{card.title}</h3>
                  <p className="font-mono text-[10px] text-signal-teal">{card.subtitle}</p>
                </div>
              </div>
              <p className="mt-2.5 text-xs leading-relaxed text-steel">{card.desc}</p>
            </div>
          ))}
        </div>

        {/* Parameter Controls */}
        <div className="glass-subtle mt-6 grid items-end gap-5 rounded-2xl p-5 sm:grid-cols-2 lg:grid-cols-4">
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
              max={3600}
              step={200}
              value={nSamples}
              onChange={(e) => setNSamples(Number(e.target.value))}
              className="mt-2 w-full"
            />
          </label>

          <label className="text-xs text-steel">
            <div className="flex justify-between">
              <InfoTip
                text="Slightly shrinks feedback below 1.0 to keep damped SDFT stable over long runs (at a tiny bias cost)."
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
            onClick={runLab}
            disabled={loading}
            className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-signal-teal px-5 text-sm font-semibold text-white shadow-glowTeal transition hover:opacity-90 disabled:opacity-60 dark:text-obsidian-950"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            Run 6D Comparison
          </button>
        </div>

        {error && <p className="mt-4 text-xs text-signal-rose">{error}</p>}

        {/* Sub-Tabs */}
        {report && (
          <div className="mt-6 space-y-5">
            <div className="flex flex-wrap gap-2">
              {[
                { id: "matrix" as const, label: "Accuracy & Cost Matrix", icon: Cpu },
                { id: "step" as const, label: "Frequency Step Response", icon: Waves },
                { id: "noise" as const, label: "Noise Sensitivity (SNR)", icon: ShieldCheck },
                { id: "cost" as const, label: "Computational Scaling", icon: BarChart3 },
              ].map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setTab(t.id)}
                  className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-medium transition ${
                    tab === t.id
                      ? "bg-signal-teal text-white dark:text-obsidian-950"
                      : "border border-slate-800 bg-obsidian-900/70 text-steel hover:text-ivory"
                  }`}
                >
                  <t.icon className="h-3.5 w-3.5" />
                  {t.label}
                </button>
              ))}
            </div>

            {tab === "matrix" && (
              <div className="glass-panel overflow-hidden rounded-2xl">
                <div className="border-b border-slate-800/80 px-5 py-3.5">
                  <h3 className="text-sm font-semibold text-ivory">
                    6-Dimension Spectral Estimator Comparison
                  </h3>
                  <p className="text-xs text-steel">
                    Test tone: {report.test_freq_hz.toFixed(4)} Hz · fs = {report.fs} Hz · N = {report.n_window} · M = {report.n_samples}
                  </p>
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-slate-800 bg-obsidian-950/70 font-mono text-[10px] uppercase tracking-wider text-steel">
                      <tr>
                        <th className="px-4 py-3">Estimator</th>
                        <th className="px-2 py-3">Family</th>
                        <th className="px-2 py-3">Delay</th>
                        <th className="px-2 py-3 text-right">Mults/Adds</th>
                        <th className="px-2 py-3 text-right">
                          <InfoTip side="bottom" align="right" text="Peak frequency estimation error in Hz vs true off-bin test tone.">
                            <span>Freq Err</span>
                          </InfoTip>
                        </th>
                        <th className="px-2 py-3 text-right">
                          <InfoTip side="bottom" align="right" text="Relative spectral magnitude error (%) vs exact FFT.">
                            <span>Mag Err</span>
                          </InfoTip>
                        </th>
                        <th className="px-2 py-3 text-right">
                          <InfoTip side="bottom" align="right" text="Average wrapped phase error in degrees across active bins.">
                            <span>Phase Err</span>
                          </InfoTip>
                        </th>
                        <th className="px-2 py-3 text-right">
                          <InfoTip side="bottom" align="right" text="Single-precision (float32) RMS error at end of recording.">
                            <span>f32 Drift</span>
                          </InfoTip>
                        </th>
                        <th className="px-4 py-3 text-right">Latency</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60">
                      {report.summary_table.map((m) => (
                        <tr
                          key={m.name}
                          className={
                            m.family === "oSDFT-HS"
                              ? "bg-signal-teal/[0.07] text-ivory"
                              : "text-steel hover:bg-obsidian-850/60"
                          }
                        >
                          <td className="px-4 py-2.5 font-medium text-ivory">{m.name}</td>
                          <td className="px-2 py-2.5">
                            <span className={`inline-block rounded-md border px-1.5 py-0.5 font-mono text-[10px] ${familyBadge(m.family)}`}>
                              {m.family}
                            </span>
                          </td>
                          <td className="px-2 py-2.5 font-mono text-[10px] text-ivory/85">{m.delay_line_words}</td>
                          <td className="px-2 py-2.5 text-right font-mono text-[10px]">{m.real_mults_formula} / {m.real_adds_formula}</td>
                          <td className="px-2 py-2.5 text-right font-mono text-[11px]">{m.freq_err_hz.toFixed(4)} Hz</td>
                          <td className="px-2 py-2.5 text-right font-mono text-[11px]">{m.mag_err_pct.toFixed(3)}%</td>
                          <td className="px-2 py-2.5 text-right font-mono text-[11px]">{m.phase_err_deg.toFixed(3)}°</td>
                          <td className="px-2 py-2.5 text-right font-mono text-[11px]">
                            {m.f32_drift_end !== null ? m.f32_drift_end.toExponential(2) : "—"}
                          </td>
                          <td className="px-4 py-2.5 text-right font-mono text-[11px] text-signal-teal">
                            {m.latency_us.toFixed(2)} µs
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {tab === "step" && (
              <div className="glass-panel rounded-2xl p-5">
                <h3 className="text-sm font-semibold text-ivory">
                  Dynamic Response to Frequency Step ({report.step_from_hz} Hz → {report.step_to_hz} Hz at n = 0)
                </h3>
                <p className="mb-3 text-xs text-steel">
                  Transient RMS tracking error vs exact sliding FFT around a sudden signal frequency change.
                </p>
                <div className="h-[300px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={stepData} margin={{ top: 10, right: 24, left: 4, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 4" stroke="var(--chart-grid)" />
                      <XAxis dataKey="n" stroke="var(--chart-tick)" tick={{ fill: "var(--chart-tick)", fontSize: 10, fontFamily: "JetBrains Mono" }} tickFormatter={(v) => `${v}`} minTickGap={30} />
                      <YAxis stroke="var(--chart-tick)" tick={{ fill: "var(--chart-tick)", fontSize: 10, fontFamily: "JetBrains Mono" }} width={56} />
                      <ReferenceLine x={0} stroke="rgb(var(--c-rose))" strokeDasharray="4 4" label={{ value: "Freq Jump", fill: "rgb(var(--c-rose))", fontSize: 10 }} />
                      <Tooltip contentStyle={{ fontSize: 11, fontFamily: "JetBrains Mono" }} />
                      <Legend wrapperStyle={{ fontSize: 11 }} />
                      <Line type="monotone" dataKey="damped" name="Damped SDFT" stroke="rgb(var(--c-amber))" strokeWidth={2} dot={false} isAnimationActive={false} />
                      <Line type="monotone" dataKey="classic" name="Classic SDFT" stroke="rgb(var(--c-violet))" strokeWidth={1.6} dot={false} isAnimationActive={false} />
                      <Line type="monotone" dataKey="hermitian" name="oSDFT (Hermitian)" stroke="rgb(var(--c-teal))" strokeWidth={2} strokeDasharray="5 4" dot={false} isAnimationActive={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            {tab === "noise" && (
              <div className="glass-panel rounded-2xl p-5">
                <h3 className="text-sm font-semibold text-ivory">
                  Noise Sensitivity Sweep (0 dB → 30 dB SNR)
                </h3>
                <p className="mb-3 text-xs text-steel">
                  Spectrum RMSE against the noise-free FFT under increasing additive white Gaussian noise.
                </p>
                <div className="h-[300px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={noiseData} margin={{ top: 10, right: 24, left: 4, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 4" stroke="var(--chart-grid)" />
                      <XAxis dataKey="snr" stroke="var(--chart-tick)" tick={{ fill: "var(--chart-tick)", fontSize: 11, fontFamily: "JetBrains Mono" }} />
                      <YAxis stroke="var(--chart-tick)" tick={{ fill: "var(--chart-tick)", fontSize: 10, fontFamily: "JetBrains Mono" }} width={52} />
                      <Tooltip contentStyle={{ fontSize: 11, fontFamily: "JetBrains Mono" }} />
                      <Legend wrapperStyle={{ fontSize: 11 }} />
                      <Bar dataKey="fft" name="Block FFT" fill="#94A3B8" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="classic" name="Classic SDFT" fill="rgb(var(--c-cyan))" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="damped" name="Damped SDFT" fill="rgb(var(--c-amber))" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="osdftHs" name="oSDFT (Hermitian)" fill="rgb(var(--c-teal))" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            {tab === "cost" && (
              <div className="glass-panel rounded-2xl p-5">
                <h3 className="text-sm font-semibold text-ivory">
                  Analytical Real Operations per Sample (N = 16 → 512)
                </h3>
                <p className="mb-3 text-xs text-steel">
                  Total real multiplications + additions per incoming sample: Hermitian oSDFT (5N+2) halves Full oSDFT (10N−1) and stays linear vs FFT (5N log₂N).
                </p>
                <div className="h-[300px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={costData} margin={{ top: 10, right: 24, left: 4, bottom: 0 }}>
                      <CartesianGrid strokeDasharray="3 4" stroke="var(--chart-grid)" />
                      <XAxis dataKey="N" stroke="var(--chart-tick)" tick={{ fill: "var(--chart-tick)", fontSize: 11, fontFamily: "JetBrains Mono" }} />
                      <YAxis stroke="var(--chart-tick)" tick={{ fill: "var(--chart-tick)", fontSize: 10, fontFamily: "JetBrains Mono" }} width={58} />
                      <Tooltip contentStyle={{ fontSize: 11, fontFamily: "JetBrains Mono" }} />
                      <Legend wrapperStyle={{ fontSize: 11 }} />
                      <Line type="monotone" dataKey="fft" name="Block FFT (5N log₂N)" stroke="#94A3B8" strokeWidth={2.1} dot={{ r: 3 }} />
                      <Line type="monotone" dataKey="osdftFull" name="oSDFT Full (10N−1)" stroke="rgb(var(--c-cyan))" strokeWidth={2} dot={{ r: 3 }} />
                      <Line type="monotone" dataKey="sdft" name="Classic SDFT (8N)" stroke="rgb(var(--c-amber))" strokeWidth={2} dot={{ r: 3 }} />
                      <Line type="monotone" dataKey="osdftHs" name="oSDFT Hermitian (5N+2)" stroke="rgb(var(--c-teal))" strokeWidth={2.4} dot={{ r: 4 }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Automated Real MIT-BIH Validation Scorecard */}
        {validation && validation.records.length > 0 && (
          <div className="mt-8 glass-panel overflow-hidden rounded-2xl">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800/80 px-5 py-3.5">
              <div>
                <div className="flex items-center gap-2 text-xs font-semibold text-signal-emerald">
                  <CheckCircle2 className="h-4 w-4" />
                  Benchmarking &amp; Validation — Real Clinical Dataset
                </div>
                <p className="mt-0.5 text-xs text-steel">
                  {validation.dataset} · AAMI EC57 tolerance ±{validation.tolerance_ms} ms
                </p>
              </div>
              <div className="flex flex-wrap gap-3 font-mono text-xs">
                <span className="rounded-lg border border-signal-emerald/35 bg-signal-emerald/10 px-2.5 py-1 text-signal-emerald">
                  Sens: {validation.aggregate.sensitivity_pct}%
                </span>
                <span className="rounded-lg border border-signal-teal/35 bg-signal-teal/10 px-2.5 py-1 text-signal-teal">
                  Prec: {validation.aggregate.precision_pct}%
                </span>
                <span className="rounded-lg border border-signal-cyan/35 bg-signal-cyan/10 px-2.5 py-1 text-signal-cyan">
                  F1: {validation.aggregate.f1_pct}%
                </span>
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-800 bg-obsidian-950/70 font-mono text-[10px] uppercase tracking-wider text-steel">
                  <tr>
                    <th className="px-4 py-2.5">Record</th>
                    <th className="px-2 py-2.5">Beats (Ref)</th>
                    <th className="px-2 py-2.5 text-right">TP / FP / FN</th>
                    <th className="px-2 py-2.5 text-right">Sens.</th>
                    <th className="px-2 py-2.5 text-right">Prec.</th>
                    <th className="px-2 py-2.5 text-right">F1</th>
                    <th className="px-2 py-2.5 text-right">Timing Err</th>
                    <th className="px-4 py-2.5 text-right">SQI</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 font-mono text-[11px]">
                  {validation.records.map((r) => (
                    <tr key={r.id} className="hover:bg-obsidian-850/60">
                      <td className="px-4 py-2.5 font-sans font-medium text-ivory">{r.title}</td>
                      <td className="px-2 py-2.5 text-steel">{r.reference_beat_count}</td>
                      <td className="px-2 py-2.5 text-right text-ivory">{r.tp} / {r.fp} / {r.fn}</td>
                      <td className="px-2 py-2.5 text-right text-signal-emerald">{r.sensitivity_pct}%</td>
                      <td className="px-2 py-2.5 text-right text-signal-teal">{r.precision_pct}%</td>
                      <td className="px-2 py-2.5 text-right font-semibold text-signal-cyan">{r.f1_pct}%</td>
                      <td className="px-2 py-2.5 text-right text-steel">{r.mean_timing_err_ms ?? "—"} ms</td>
                      <td className="px-4 py-2.5 text-right text-ivory">{r.sqi_score}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </section>
  );
};
