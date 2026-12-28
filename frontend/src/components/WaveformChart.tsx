import React, { useEffect, useMemo, useState } from "react";
import { CheckCircle2, Loader2, SlidersHorizontal } from "lucide-react";
import {
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { ECGAnalysis, ReprocessOptions } from "../types/biosignal";
import { InfoTip } from "./InfoTip";

interface WaveformChartProps {
  analysis: ECGAnalysis;
  focusTimeSec?: number | null;
  onClearFocus?: () => void;
  onReprocess?: (opts: ReprocessOptions) => Promise<void>;
  reprocessing?: boolean;
}

export const WaveformChart: React.FC<WaveformChartProps> = ({
  analysis,
  focusTimeSec,
  onClearFocus,
  onReprocess,
  reprocessing = false,
}) => {
  const { waveforms, rpeaks, metadata, preprocessing } = analysis;
  const maxDur = metadata.duration_s || 10;
  const defaultSpan = Math.min(8, maxDur);
  const [span, setSpan] = useState<number>(defaultSpan);
  const [offset, setOffset] = useState<number>(0);
  const [showRaw, setShowRaw] = useState<boolean>(true);
  const [showBaseline, setShowBaseline] = useState<boolean>(false);
  const [showQrsBand, setShowQrsBand] = useState<boolean>(false);
  const [showPeaks, setShowPeaks] = useState<boolean>(true);
  const [showSecondary, setShowSecondary] = useState<boolean>(false);
  const [showReference, setShowReference] = useState<boolean>(true);

  // Live filter tuner state synced to current analysis
  const [tunerLow, setTunerLow] = useState<number>(preprocessing.bandpass_low_hz);
  const [tunerHigh, setTunerHigh] = useState<number>(preprocessing.bandpass_high_hz);
  const [tunerAutoNotch, setTunerAutoNotch] = useState<boolean>(true);
  const [tunerLead, setTunerLead] = useState<string>(metadata.lead_name);

  useEffect(() => {
    setTunerLow(preprocessing.bandpass_low_hz);
    setTunerHigh(preprocessing.bandpass_high_hz);
    setTunerLead(metadata.lead_name);
  }, [analysis.id, preprocessing.bandpass_low_hz, preprocessing.bandpass_high_hz, metadata.lead_name]);

  // Jump & zoom when user clicks a beat from the Beat Annotation Table
  useEffect(() => {
    if (focusTimeSec === null || focusTimeSec === undefined) return;
    const zoomSpan = Math.min(3.0, maxDur);
    setSpan(zoomSpan);
    const targetOffset = Math.max(0, Math.min(focusTimeSec - zoomSpan / 2, maxDur - zoomSpan));
    setOffset(targetOffset);
  }, [focusTimeSec, maxDur]);

  const clampedOffset = Math.max(0, Math.min(offset, Math.max(0, maxDur - span)));
  const endSec = clampedOffset + span;
  const hasRef = Boolean(rpeaks.reference_times_s && rpeaks.reference_times_s.length > 0);
  const hasSec = Boolean(rpeaks.secondary_times_s && rpeaks.secondary_times_s.length > 0);

  const data = useMemo(() => {
    const pts: {
      t: number;
      raw: number;
      cleaned: number;
      baseline: number;
      qrsBand: number;
      rpeak: number | null;
      secPeak: number | null;
      refPeak: number | null;
    }[] = [];

    const stepTol = Math.max(0.02, span / 180);

    const visibleFor = (times: number[] = [], amps: number[] = []) => {
      const out: { t: number; v: number; used: boolean }[] = [];
      for (let i = 0; i < times.length; i++) {
        if (times[i] >= clampedOffset && times[i] <= endSec) {
          out.push({ t: times[i], v: amps[i], used: false });
        }
      }
      return out;
    };

    const matchPeak = (list: { t: number; v: number; used: boolean }[], t: number) => {
      for (const pk of list) {
        if (!pk.used && Math.abs(t - pk.t) <= stepTol) {
          pk.used = true;
          return pk.v;
        }
      }
      return null;
    };

    const priList = visibleFor(rpeaks.times_s, rpeaks.amplitudes);
    const secList = visibleFor(rpeaks.secondary_times_s, rpeaks.secondary_amplitudes);
    const refList = visibleFor(rpeaks.reference_times_s ?? [], rpeaks.reference_amplitudes ?? []);

    for (let i = 0; i < waveforms.time_s.length; i++) {
      const t = waveforms.time_s[i];
      if (t < clampedOffset || t > endSec) continue;
      pts.push({
        t: Number(t.toFixed(3)),
        raw: waveforms.raw[i],
        cleaned: waveforms.cleaned[i],
        baseline: waveforms.baseline[i],
        qrsBand: waveforms.qrs_band[i],
        rpeak: matchPeak(priList, t),
        secPeak: matchPeak(secList, t),
        refPeak: matchPeak(refList, t),
      });
    }
    return pts;
  }, [waveforms, rpeaks, clampedOffset, endSec, span]);

  const leads = metadata.available_columns ?? [metadata.lead_name];
  const canTune = Boolean(onReprocess && metadata.can_reprocess !== false);
  const val = rpeaks.validation;

  const applyTuner = async () => {
    if (!onReprocess) return;
    await onReprocess({
      low_hz: tunerLow,
      high_hz: tunerHigh,
      auto_detect_powerline: tunerAutoNotch,
      lead_name: tunerLead,
    });
  };

  return (
    <div className="space-y-4">
      {/* Ground-truth R-peak validation banner on MIT-BIH records */}
      {val && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-signal-emerald/35 bg-signal-emerald/10 px-4 py-2.5 text-xs">
          <div className="flex items-center gap-2 font-medium text-signal-emerald">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>
              Validated vs Cardiologist Annotations (AAMI ±{val.tolerance_ms} ms)
            </span>
          </div>
          <div className="flex flex-wrap gap-x-4 gap-y-1 font-mono text-[11px] text-ivory">
            <span>TP: <strong>{val.tp}</strong></span>
            <span>FP: <strong>{val.fp}</strong></span>
            <span>FN: <strong>{val.fn}</strong></span>
            <span className="text-signal-emerald">Sens: <strong>{val.sensitivity_pct}%</strong></span>
            <span className="text-signal-teal">Prec: <strong>{val.precision_pct}%</strong></span>
            <span className="text-signal-cyan">F1: <strong>{val.f1_pct}%</strong></span>
            {val.mean_timing_err_ms !== null && (
              <span>Avg Err: <strong>{val.mean_timing_err_ms} ms</strong></span>
            )}
          </div>
        </div>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h4 className="text-sm font-semibold text-ivory">
              ECG Waveform &amp; R-Peak Inspection
            </h4>
            {focusTimeSec !== null && focusTimeSec !== undefined && (
              <button
                type="button"
                onClick={onClearFocus}
                className="rounded-md border border-signal-rose/40 bg-signal-rose/10 px-2 py-0.5 font-mono text-[10px] text-signal-rose transition hover:bg-signal-rose/20"
              >
                Focused @ {focusTimeSec.toFixed(2)}s ×
              </button>
            )}
          </div>
          <p className="text-xs text-steel">
            Showing <span className="font-mono text-ivory">{clampedOffset.toFixed(1)}s</span> –{" "}
            <span className="font-mono text-ivory">{endSec.toFixed(1)}s</span> of{" "}
            <span className="font-mono">{maxDur.toFixed(1)}s</span> · Lead{" "}
            <span className="font-mono text-signal-teal">{metadata.lead_name}</span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
          {[
            { label: "Raw", active: showRaw, toggle: () => setShowRaw((v) => !v), dot: "bg-slate-400" },
            { label: "Baseline", active: showBaseline, toggle: () => setShowBaseline((v) => !v), dot: "bg-signal-amber" },
            { label: "QRS 5–15Hz", active: showQrsBand, toggle: () => setShowQrsBand((v) => !v), dot: "bg-signal-violet" },
            { label: "R-Peaks", active: showPeaks, toggle: () => setShowPeaks((v) => !v), dot: "bg-signal-rose" },
            ...(hasSec
              ? [{ label: "2nd Det.", active: showSecondary, toggle: () => setShowSecondary((v) => !v), dot: "bg-signal-cyan" }]
              : []),
            ...(hasRef
              ? [{ label: "Ref. Beats", active: showReference, toggle: () => setShowReference((v) => !v), dot: "bg-signal-emerald" }]
              : []),
          ].map((btn) => (
            <button
              key={btn.label}
              type="button"
              onClick={btn.toggle}
              className={`inline-flex items-center gap-1.5 rounded-lg border px-2 py-1 transition ${
                btn.active
                  ? "border-slate-600 bg-obsidian-800 text-ivory"
                  : "border-slate-800 bg-obsidian-950/60 text-steel/60 hover:text-steel"
              }`}
            >
              <span className={`h-2 w-2 rounded-full ${btn.dot}`} />
              {btn.label}
            </button>
          ))}
        </div>
      </div>

      {/* Live Filter Tuner + Multi-Lead Switcher */}
      {canTune && (
        <div className="grid gap-3 rounded-xl border border-slate-800/80 bg-obsidian-900/55 p-3 sm:grid-cols-2 lg:grid-cols-12 lg:items-end">
          <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-signal-teal lg:col-span-2 lg:pb-2">
            <SlidersHorizontal className="h-3.5 w-3.5" />
            Live Tuner
          </div>

          {leads.length > 1 && (
            <label className="text-[10.5px] text-steel lg:col-span-2">
              <InfoTip text="Switch between available ECG channels in this multi-lead recording." align="left">
                <span>Lead / Channel</span>
              </InfoTip>
              <select
                value={tunerLead}
                onChange={(e) => setTunerLead(e.target.value)}
                className="mt-1 w-full rounded-md border border-slate-700 bg-obsidian-950 px-2 py-1.5 font-mono text-[11px] text-ivory focus:border-signal-teal focus:outline-none"
              >
                {leads.map((l) => (
                  <option key={l} value={l}>
                    {l}
                  </option>
                ))}
              </select>
            </label>
          )}

          <label className={`text-[10.5px] text-steel ${leads.length > 1 ? "lg:col-span-2" : "lg:col-span-3"}`}>
            <div className="flex justify-between">
              <span>High-pass</span>
              <span className="font-mono text-ivory">{tunerLow.toFixed(1)} Hz</span>
            </div>
            <input
              type="range"
              min={0.1}
              max={3.0}
              step={0.1}
              value={tunerLow}
              onChange={(e) => setTunerLow(Number(e.target.value))}
              className="mt-1.5 w-full"
            />
          </label>

          <label className={`text-[10.5px] text-steel ${leads.length > 1 ? "lg:col-span-2" : "lg:col-span-3"}`}>
            <div className="flex justify-between">
              <span>Low-pass</span>
              <span className="font-mono text-ivory">{tunerHigh.toFixed(0)} Hz</span>
            </div>
            <input
              type="range"
              min={15}
              max={80}
              step={5}
              value={tunerHigh}
              onChange={(e) => setTunerHigh(Number(e.target.value))}
              className="mt-1.5 w-full"
            />
          </label>

          <label className="flex items-center gap-2 pb-1.5 text-[11px] text-steel lg:col-span-2">
            <input
              type="checkbox"
              checked={tunerAutoNotch}
              onChange={(e) => setTunerAutoNotch(e.target.checked)}
              className="rounded border-slate-600 accent-signal-teal"
            />
            <span>Auto notch</span>
          </label>

          <button
            type="button"
            disabled={reprocessing}
            onClick={applyTuner}
            className="inline-flex h-8 items-center justify-center gap-1.5 rounded-lg bg-signal-teal px-3 text-xs font-semibold text-white transition hover:opacity-90 disabled:opacity-60 lg:col-span-2 dark:text-obsidian-950"
          >
            {reprocessing && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
            Apply Filters
          </button>
        </div>
      )}

      <div className="h-[300px] sm:h-[330px] w-full rounded-xl border border-slate-800/80 bg-obsidian-950/75 p-2 sm:p-3">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={data} margin={{ top: 10, right: 16, left: 0, bottom: 4 }}>
            <CartesianGrid strokeDasharray="3 4" stroke="var(--chart-grid)" />
            <XAxis
              dataKey="t"
              stroke="var(--chart-tick)"
              tick={{ fill: "var(--chart-tick)", fontSize: 11, fontFamily: "JetBrains Mono" }}
              tickFormatter={(v) => `${Number(v).toFixed(1)}s`}
              minTickGap={34}
            />
            <YAxis
              stroke="var(--chart-tick)"
              tick={{ fill: "var(--chart-tick)", fontSize: 11, fontFamily: "JetBrains Mono" }}
              width={48}
            />
            {focusTimeSec !== null && focusTimeSec !== undefined && (
              <ReferenceLine
                x={Number(focusTimeSec.toFixed(3))}
                stroke="rgb(var(--c-rose))"
                strokeDasharray="3 3"
              />
            )}
            <Tooltip
              labelFormatter={(l) => `t = ${Number(l).toFixed(3)} s`}
              contentStyle={{ fontSize: 12, fontFamily: "JetBrains Mono" }}
            />
            {showRaw && (
              <Line
                type="monotone"
                dataKey="raw"
                name="Raw ECG"
                stroke="#64748B"
                strokeWidth={1.1}
                dot={false}
                isAnimationActive={false}
                strokeOpacity={0.55}
              />
            )}
            {showBaseline && (
              <Line
                type="monotone"
                dataKey="baseline"
                name="Baseline Est."
                stroke="#F59E0B"
                strokeWidth={1.4}
                strokeDasharray="4 4"
                dot={false}
                isAnimationActive={false}
              />
            )}
            {showQrsBand && (
              <Line
                type="monotone"
                dataKey="qrsBand"
                name="QRS Band (5–15 Hz)"
                stroke="rgb(var(--c-violet))"
                strokeWidth={1.3}
                dot={false}
                isAnimationActive={false}
                strokeOpacity={0.8}
              />
            )}
            <Line
              type="monotone"
              dataKey="cleaned"
              name="Filtered ECG"
              stroke="rgb(var(--c-teal))"
              strokeWidth={1.85}
              dot={false}
              isAnimationActive={false}
            />
            {showReference && hasRef && (
              <Scatter
                dataKey="refPeak"
                name="Reference Beat (MIT-BIH)"
                fill="rgb(var(--c-emerald))"
                isAnimationActive={false}
              />
            )}
            {showSecondary && hasSec && (
              <Scatter
                dataKey="secPeak"
                name="Secondary Detector"
                fill="rgb(var(--c-cyan))"
                isAnimationActive={false}
              />
            )}
            {showPeaks && (
              <Scatter
                dataKey="rpeak"
                name="Pan-Tompkins R-Peak"
                fill="rgb(var(--c-rose))"
                isAnimationActive={false}
              />
            )}
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      {/* Time scrubber & window zoom */}
      <div className="grid gap-4 rounded-xl border border-slate-800/70 bg-obsidian-900/50 p-3 sm:grid-cols-2">
        <label className="flex flex-col gap-1 text-xs text-steel">
          <div className="flex justify-between">
            <span>Window Start</span>
            <span className="font-mono text-ivory">{clampedOffset.toFixed(1)} s</span>
          </div>
          <input
            type="range"
            min={0}
            max={Math.max(0.1, maxDur - span)}
            step={0.2}
            value={clampedOffset}
            onChange={(e) => setOffset(Number(e.target.value))}
          />
        </label>

        <label className="flex flex-col gap-1 text-xs text-steel">
          <div className="flex justify-between">
            <span>Zoom Span</span>
            <span className="font-mono text-ivory">{span.toFixed(1)} s</span>
          </div>
          <input
            type="range"
            min={Math.min(2, maxDur)}
            max={maxDur}
            step={0.5}
            value={span}
            onChange={(e) => {
              const next = Number(e.target.value);
              setSpan(next);
              if (offset + next > maxDur) setOffset(Math.max(0, maxDur - next));
            }}
          />
        </label>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {analysis.preprocessing.applied_steps.map((s) => (
          <span
            key={s}
            className="rounded-md border border-slate-800 bg-obsidian-900/70 px-2 py-1 font-mono text-[10px] text-steel"
          >
            ✓ {s}
          </span>
        ))}
      </div>
    </div>
  );
};
