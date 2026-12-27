import React, { useMemo } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ECGAnalysis } from "../types/biosignal";
import { InfoTip } from "./InfoTip";

interface SpectrumChartProps {
  analysis: ECGAnalysis;
}

const BAND_LABELS: Record<string, string> = {
  baseline_wander: "Baseline (<0.5 Hz)",
  low_freq_p_t_wave: "P/T Wave (0.5–5 Hz)",
  qrs_core: "QRS Core (5–15 Hz)",
  high_freq_ecg: "High ECG (15–40 Hz)",
  emg_high_freq: "EMG (>40 Hz)",
};

export const SpectrumChart: React.FC<SpectrumChartProps> = ({ analysis }) => {
  const { spectral } = analysis;

  const specData = useMemo(() => {
    const out: { freq: number; fft: number; sdft: number }[] = [];
    for (let i = 0; i < spectral.freqs_hz.length; i++) {
      const f = spectral.freqs_hz[i];
      if (f > 65) break;
      out.push({
        freq: Number(f.toFixed(2)),
        fft: spectral.fft_amplitude[i],
        sdft: spectral.sdft_amplitude[i],
      });
    }
    return out;
  }, [spectral]);

  const bandData = useMemo(
    () =>
      Object.entries(spectral.band_power_ratios).map(([k, v]) => ({
        band: BAND_LABELS[k] || k,
        pct: Number((v * 100).toFixed(2)),
      })),
    [spectral.band_power_ratios]
  );

  // Selected selective-frequency oSDFT envelopes (pick 4 informative frequencies)
  const { envData, envKeys } = useMemo(() => {
    const keys = Object.keys(spectral.sdft_band_envelope);
    const preferred = ["0.5 Hz", "1 Hz", "10 Hz", "50 Hz", "60 Hz"];
    const chosen = preferred.filter((k) => keys.includes(k)).slice(0, 4);
    const finalKeys = chosen.length >= 2 ? chosen : keys.slice(0, 4);
    const rows = spectral.sdft_time_s.map((t, idx) => {
      const row: Record<string, number> = { t: Number(t.toFixed(2)) };
      for (const k of finalKeys) {
        row[k] = spectral.sdft_band_envelope[k][idx] ?? 0;
      }
      return row;
    });
    return { envData: rows, envKeys: finalKeys };
  }, [spectral]);

  const envColors = ["rgb(var(--c-amber))", "rgb(var(--c-teal))", "rgb(var(--c-cyan))", "rgb(var(--c-rose))"];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-3 sm:gap-4 sm:grid-cols-4">
        {[
          {
            label: "Dominant Freq",
            tip: "The single strongest frequency (cycles per second) inside the cleaned ECG signal.",
            value: `${spectral.dominant_freq_hz.toFixed(2)} Hz`,
          },
          {
            label: "Spectral Centroid",
            tip: "The 'center of balance' of the ECG frequencies — higher values mean sharper or noisier waves.",
            value: `${spectral.spectral_centroid_hz.toFixed(2)} Hz`,
          },
          {
            label: "Spectral Entropy",
            tip: "Measures how spread out the signal energy is (0 = single pure tone, 1 = flat random noise).",
            value: spectral.spectral_entropy.toFixed(3),
          },
          {
            label: "oSDFT Innovation RMS",
            tip: "How much the incoming ECG sample differs from what the observer-based SDFT predicted one step earlier.",
            value: spectral.sdft_innovation_rms.toExponential(2),
          },
        ].map((item, idx) => (
          <div
            key={item.label}
            className="rounded-xl border border-slate-800/80 bg-obsidian-900/60 p-3"
          >
            <p className="text-[11px] text-steel">
              <InfoTip
                text={item.tip}
                align={idx === 0 ? "left" : idx === 3 ? "right" : "center"}
              >
                <span>{item.label}</span>
              </InfoTip>
            </p>
            <p className="mt-1 font-mono text-base font-semibold text-ivory">{item.value}</p>
          </div>
        ))}
      </div>

      {/* FFT vs oSDFT spectrum */}
      <div className="rounded-xl border border-slate-800/80 bg-obsidian-950/75 p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h4 className="text-sm font-semibold text-ivory">
              FFT Reference vs Hermitian oSDFT Spectrum
            </h4>
            <p className="text-xs text-steel">
              Final sliding window (0–65 Hz) — Hermitian oSDFT updates only N/2 + 1 bins and matches FFT directly.
            </p>
          </div>
          <span className="rounded-full border border-signal-teal/30 bg-signal-teal/10 px-2.5 py-0.5 font-mono text-[10px] text-signal-teal">
            oSDFT-HS · No Comb Filter
          </span>
        </div>
        <div className="h-[250px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={specData} margin={{ top: 8, right: 28, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 4" stroke="var(--chart-grid)" />
              <XAxis
                dataKey="freq"
                stroke="var(--chart-tick)"
                tick={{ fill: "var(--chart-tick)", fontSize: 11, fontFamily: "JetBrains Mono" }}
                tickFormatter={(v) => `${Number(v).toFixed(0)} Hz`}
                minTickGap={36}
              />
              <YAxis
                stroke="var(--chart-tick)"
                tick={{ fill: "var(--chart-tick)", fontSize: 11, fontFamily: "JetBrains Mono" }}
                width={52}
              />
              <Tooltip
                labelFormatter={(l) => `${l} Hz`}
                contentStyle={{ fontSize: 12, fontFamily: "JetBrains Mono" }}
              />
              <Legend wrapperStyle={{ fontSize: 12 }} />
              <Line
                type="monotone"
                dataKey="fft"
                name="FFT Baseline"
                stroke="#94A3B8"
                strokeWidth={2}
                dot={false}
                isAnimationActive={false}
              />
              <Line
                type="monotone"
                dataKey="sdft"
                name="oSDFT (Hermitian)"
                stroke="#2DD4BF"
                strokeWidth={1.8}
                strokeDasharray="5 4"
                dot={false}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Band powers + Selective-frequency oSDFT time-frequency tracking */}
      <div className="grid gap-5 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800/80 bg-obsidian-950/75 p-4">
          <h4 className="mb-1 text-sm font-semibold text-ivory">Clinical Band Power (Raw ECG)</h4>
          <p className="mb-3 text-xs text-steel">Relative spectral energy distribution (%)</p>
          <div className="h-[220px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={bandData} layout="vertical" margin={{ left: 10, right: 16 }}>
                <CartesianGrid strokeDasharray="3 4" stroke="var(--chart-grid)" />
                <XAxis
                  type="number"
                  stroke="var(--chart-tick)"
                  tick={{ fill: "var(--chart-tick)", fontSize: 10, fontFamily: "JetBrains Mono" }}
                  tickFormatter={(v) => `${v}%`}
                />
                <YAxis
                  type="category"
                  dataKey="band"
                  stroke="var(--chart-tick)"
                  tick={{ fill: "var(--chart-tick)", fontSize: 10 }}
                  width={126}
                />
                <Tooltip
                  formatter={(v: number) => [`${v}%`, "Power Share"]}
                  contentStyle={{ fontSize: 12, fontFamily: "JetBrains Mono" }}
                />
                <Bar dataKey="pct" fill="rgb(var(--c-cyan))" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-800/80 bg-obsidian-950/75 p-4">
          <h4 className="mb-1 text-sm font-semibold text-ivory">
            Selective-Frequency oSDFT Envelopes
          </h4>
          <p className="mb-3 text-xs text-steel">
            Real-time O(K) tracking of selected ECG &amp; mains frequencies
          </p>
          <div className="h-[220px] w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={envData} margin={{ top: 4, right: 12, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 4" stroke="var(--chart-grid)" />
                <XAxis
                  dataKey="t"
                  stroke="var(--chart-tick)"
                  tick={{ fill: "var(--chart-tick)", fontSize: 10, fontFamily: "JetBrains Mono" }}
                  tickFormatter={(v) => `${v}s`}
                />
                <YAxis
                  stroke="var(--chart-tick)"
                  tick={{ fill: "var(--chart-tick)", fontSize: 10, fontFamily: "JetBrains Mono" }}
                  width={44}
                />
                <Tooltip contentStyle={{ fontSize: 11, fontFamily: "JetBrains Mono" }} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                {envKeys.map((k, idx) => (
                  <Line
                    key={k}
                    type="monotone"
                    dataKey={k}
                    stroke={envColors[idx % envColors.length]}
                    strokeWidth={1.6}
                    dot={false}
                    isAnimationActive={false}
                  />
                ))}
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
};
