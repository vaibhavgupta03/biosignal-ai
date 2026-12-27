import React from "react";
import { Activity, Cpu, FileBarChart2, Layers, ShieldCheck } from "lucide-react";

const LAYERS = [
  {
    step: "01",
    tag: "Layer 1 · Signal Processing",
    title: "Filtering & Spectral Analysis",
    description:
      "Removes DC offset, baseline wander, and 50/60 Hz power-line interference, then computes frequency spectra and clinical band energies using FFT, SDFT, and observer-based oSDFT.",
    chips: ["Baseline Removal", "Auto 50/60 Hz Notch", "Bandpass Filter", "Spectral Tracking"],
    icon: Cpu,
    accent: "text-signal-teal border-signal-teal/30 bg-signal-teal/10",
  },
  {
    step: "02",
    tag: "Layer 2 · ECG Analysis",
    title: "R-Peak, HRV & Quality Engine",
    description:
      "Time-domain Pan-Tompkins QRS detection, beat-to-beat RR interval cleaning, HRV time & Poincaré metrics, median beat morphology, and a composite Signal Quality Index (SQI).",
    chips: ["Pan-Tompkins", "HRV & Poincaré", "Beat Template", "SQI & SNR"],
    icon: Activity,
    accent: "text-signal-cyan border-signal-cyan/30 bg-signal-cyan/10",
  },
  {
    step: "03",
    tag: "Layer 3 · Pattern Screening",
    title: "Quality-Gated Screening Model",
    description:
      "Automatically suppresses rhythm classification when signal quality is poor (SQI < 50) to prevent false alarms on noisy data, while giving clear rationales for clean recordings.",
    chips: ["Reliability Gate", "Rate & Rhythm", "Ectopic Screening", "Explainable Output"],
    icon: ShieldCheck,
    accent: "text-signal-violet border-signal-violet/30 bg-signal-violet/10",
  },
  {
    step: "04",
    tag: "API & Reporting",
    title: "Dashboard & Exportable Reports",
    description:
      "Flexible CSV upload with automatic sampling-rate inference and NaN interpolation, local recording history, and one-click downloadable PDF, Markdown, CSV, and JSON reports.",
    chips: ["FastAPI REST", "Recording History", "PDF with Plots", "RR CSV Export"],
    icon: FileBarChart2,
    accent: "text-signal-emerald border-signal-emerald/30 bg-signal-emerald/10",
  },
];

export const ArchitectureStrip: React.FC = () => {
  return (
    <section id="architecture" className="border-b border-slate-800/70 bg-obsidian-950 py-14 sm:py-20 transition-colors">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
          <div>
            <div className="inline-flex items-center gap-2 font-mono text-[11px] uppercase tracking-[0.2em] text-signal-teal">
              <Layers className="h-3.5 w-3.5" />
              System Architecture
            </div>
            <h2 className="mt-2 text-3xl font-semibold tracking-tight text-ivory sm:text-4xl">
              From raw waveform to{" "}
              <span className="font-serif italic font-normal text-signal-teal">structured</span>{" "}
              analysis report.
            </h2>
          </div>
          <p className="max-w-md text-sm leading-relaxed text-steel">
            A modular three-layer pipeline separating signal processing, time-domain ECG analytics,
            and explainable pattern screening behind a fast REST API.
          </p>
        </div>

          <div className="mt-10 grid gap-4 sm:mt-12 sm:gap-5 md:grid-cols-2 lg:grid-cols-4">
          {LAYERS.map((layer) => (
            <div
              key={layer.step}
              className="glass-subtle group relative flex flex-col rounded-2xl p-6 transition duration-300 hover:-translate-y-1 hover:border-signal-teal/40"
            >
              <div className="flex items-center justify-between">
                <div className={`flex h-10 w-10 items-center justify-center rounded-xl border ${layer.accent}`}>
                  <layer.icon className="h-5 w-5" />
                </div>
                <span className="font-mono text-2xl font-semibold text-steel/35 transition group-hover:text-signal-teal/65">
                  {layer.step}
                </span>
              </div>
              <p className="mt-5 font-mono text-[10px] uppercase tracking-[0.14em] text-signal-teal/90">
                {layer.tag}
              </p>
              <h3 className="mt-1.5 text-base font-semibold text-ivory">{layer.title}</h3>
              <p className="mt-2.5 flex-1 text-xs leading-relaxed text-steel">
                {layer.description}
              </p>
              <div className="mt-5 flex flex-wrap gap-1.5">
                {layer.chips.map((c) => (
                  <span
                    key={c}
                    className="rounded-md border border-slate-800 bg-obsidian-950/70 px-2 py-1 font-mono text-[10px] text-steel/90"
                  >
                    {c}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
};
