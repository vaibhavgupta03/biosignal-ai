import React, { useState } from "react";
import { ArrowDownRight, ArrowRight, FlaskConical, ShieldCheck, Sparkles, UploadCloud, Waves } from "lucide-react";
import { LiveECGCanvas, type MonitorMode } from "./LiveECGCanvas";

const MONITOR_MODES: { id: MonitorMode; label: string; bpm: string; note: string; color: string }[] = [
  { id: "normal", label: "Normal Sinus", bpm: "72", note: "Regular P-QRS-T · SQI 90", color: "text-signal-teal" },
  { id: "tachy", label: "Tachycardia", bpm: "128", note: "Rate > 100 bpm · Elevated", color: "text-signal-amber" },
  { id: "afib", label: "AFib-like", bpm: "86", note: "Irregular RR · Absent P", color: "text-signal-cyan" },
  { id: "pvc", label: "PVC Ectopic", bpm: "76", note: "Premature wide QRS", color: "text-signal-rose" },
];

interface HeroSectionProps {
  theme: "dark" | "light";
}

export const HeroSection: React.FC<HeroSectionProps> = ({ theme }) => {
  const [mode, setMode] = useState<MonitorMode>("normal");
  const active = MONITOR_MODES.find((m) => m.id === mode) ?? MONITOR_MODES[0];

  return (
    <section
      id="top"
      className="relative overflow-hidden border-b border-slate-800/70 bg-ecg-grid"
    >
      <div className="pointer-events-none absolute -top-40 left-1/2 h-[540px] w-[960px] -translate-x-1/2 rounded-full bg-signal-teal/10 blur-[120px]" />
      <div className="pointer-events-none absolute right-[-120px] top-32 h-[380px] w-[380px] rounded-full bg-signal-cyan/10 blur-[110px]" />

      <div className="relative mx-auto max-w-7xl px-4 pb-14 pt-10 sm:px-6 sm:pb-20 sm:pt-14 lg:pb-24 lg:pt-20">
        <div className="grid items-center gap-10 lg:grid-cols-12 lg:gap-12">
          <div className="min-w-0 lg:col-span-7 animate-fade-up">
            <div className="mb-5 inline-flex max-w-full items-center gap-2 rounded-full border border-signal-teal/30 bg-signal-teal/10 px-3 py-1.5 text-[10px] font-mono uppercase tracking-[0.12em] text-signal-teal sm:mb-6 sm:px-3.5 sm:text-[11px] sm:tracking-[0.14em]">
              <Sparkles className="h-3.5 w-3.5 shrink-0" />
              <span className="truncate">CSV Upload · Signal Processing · Pattern Screening</span>
            </div>

            <h1 className="text-3xl font-semibold leading-[1.1] tracking-tight text-ivory sm:text-5xl lg:text-[58px]">
              Precision ECG Analysis,{" "}
              <span className="font-serif italic font-normal text-signal-teal">
                Engineered
              </span>{" "}
              from Spectral Theory.
            </h1>

            <p className="mt-5 max-w-xl text-[15px] leading-relaxed text-steel sm:mt-6 sm:text-[17px]">
              A research-grade ECG analysis platform for uploading waveform recordings, denoising
              artifacts, tracking spectral content, measuring heart rate and RR variability,
              assessing signal quality, and screening abnormal patterns — with exportable reports.
            </p>

            <div className="mt-7 flex flex-col gap-3 sm:mt-8 sm:flex-row sm:flex-wrap sm:items-center sm:gap-4">
              <a
                href="#studio"
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-signal-teal px-6 py-3 text-sm font-semibold text-white shadow-glowTeal transition hover:-translate-y-0.5 hover:opacity-90 sm:w-auto dark:text-obsidian-950"
              >
                Open Interactive Studio
                <ArrowDownRight className="h-4 w-4" />
              </a>
              <a
                href="#spectral-lab"
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-slate-700/80 bg-obsidian-900/80 px-6 py-3 text-sm font-medium text-ivory transition hover:border-signal-teal/55 hover:bg-obsidian-800 sm:w-auto"
              >
                <FlaskConical className="h-4 w-4 text-signal-teal" />
                Spectral Analysis Lab
              </a>
            </div>

            {/* Clean 3-step workflow strip */}
            <div className="mt-9 grid grid-cols-1 gap-2.5 border-t border-slate-800/80 pt-6 sm:mt-10 sm:flex sm:flex-wrap sm:items-center sm:gap-3 sm:pt-7">
              {[
                { icon: UploadCloud, step: "01", label: "CSV Upload" },
                { icon: Waves, step: "02", label: "Signal Processing" },
                { icon: ShieldCheck, step: "03", label: "Pattern Screening" },
              ].map((item, idx) => (
                <React.Fragment key={item.label}>
                  <div className="flex items-center gap-2.5 rounded-xl border border-slate-800/80 bg-obsidian-900/65 px-3.5 py-2.5">
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-signal-teal/12 text-signal-teal">
                      <item.icon className="h-4 w-4" />
                    </div>
                    <div>
                      <p className="font-mono text-[9.5px] uppercase tracking-wider text-steel/80">
                        Step {item.step}
                      </p>
                      <p className="text-xs font-semibold text-ivory">{item.label}</p>
                    </div>
                  </div>
                  {idx < 2 && <ArrowRight className="hidden h-4 w-4 text-signal-teal/70 sm:block" />}
                </React.Fragment>
              ))}
            </div>
          </div>

          <div className="min-w-0 lg:col-span-5 animate-fade-up" style={{ animationDelay: "120ms" }}>
            <div className="glass-panel relative rounded-2xl p-4 sm:p-5">
              <div className="mb-3 flex items-center justify-between gap-2 border-b border-slate-800/80 pb-3 sm:mb-4">
                <div className="min-w-0">
                  <p className="font-mono text-[9.5px] uppercase tracking-[0.18em] text-steel sm:text-[10px]">
                    Lead II · Synthetic Preview
                  </p>
                  <p className="mt-0.5 truncate text-xs font-medium text-ivory sm:text-sm">
                    {active.note}
                  </p>
                </div>
                <div className="shrink-0 text-right">
                  <div className="flex items-baseline justify-end gap-1">
                    <span className={`font-mono text-2xl font-semibold tabular-nums sm:text-3xl ${active.color}`}>
                      {active.bpm}
                    </span>
                    <span className="font-mono text-[10px] text-steel sm:text-[11px]">bpm</span>
                  </div>
                  <p className="font-mono text-[9.5px] text-steel/80 sm:text-[10px]">360 Hz · 0.5–40 Hz</p>
                </div>
              </div>

              <div className="rounded-xl border border-slate-800/80 bg-obsidian-950/90 p-2">
                <LiveECGCanvas mode={mode} theme={theme} />
              </div>

              <div className="mt-3.5 grid grid-cols-2 gap-2 sm:mt-4 sm:grid-cols-4">
                {MONITOR_MODES.map((m) => (
                  <button
                    key={m.id}
                    type="button"
                    onClick={() => setMode(m.id)}
                    className={`rounded-lg border px-2 py-2 text-[11px] font-medium transition ${
                      mode === m.id
                        ? "border-signal-teal/55 bg-signal-teal/15 text-ivory shadow-sm"
                        : "border-slate-800 bg-obsidian-900/60 text-steel hover:border-slate-700 hover:text-ivory"
                    }`}
                  >
                    {m.label}
                  </button>
                ))}
              </div>

              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-[10.5px] font-mono text-steel/80 sm:text-[11px]">
                <span>Gain: 10 mm/mV · 25 mm/s</span>
                <span className="text-signal-teal">● Live Render</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};
