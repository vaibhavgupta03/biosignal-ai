import React from "react";
import { BookOpen, X } from "lucide-react";

interface LearnECGModalProps {
  open: boolean;
  onClose: () => void;
}

const WAVES = [
  { name: "P Wave", color: "text-signal-cyan", desc: "Small gentle bump before the spike — shows the upper heart chambers (atria) squeezing." },
  { name: "QRS Complex", color: "text-signal-teal", desc: "The tall, sharp main spike — shows the lower chambers (ventricles) pumping blood out. Usually < 120 ms wide." },
  { name: "T Wave", color: "text-signal-violet", desc: "Rounded wave after the spike — shows the heart muscle relaxing and resetting for the next beat." },
  { name: "RR Interval", color: "text-signal-rose", desc: "Time gap between two consecutive R-peaks. Used to compute Heart Rate (60,000 / RR ms) and HRV." },
];

const GLOSSARY = [
  { term: "Heart Rate (HR)", desc: "Beats per minute. Typical resting range for adults is 60–100 bpm." },
  { term: "HRV (SDNN / RMSSD)", desc: "Natural tiny variation in time between heartbeats. Higher variation usually means more flexibility." },
  { term: "Baseline Wander", desc: "Slow up-and-down wave caused by breathing or moving during recording." },
  { term: "Power-Line Noise", desc: "50 Hz (India/Europe) or 60 Hz (US) electrical hum from nearby wall power." },
  { term: "SQI (Signal Quality)", desc: "A 0–100 trust score. Below 50 means too much noise to safely judge the rhythm." },
  { term: "SNR (dB)", desc: "Compares heartbeat strength to background noise — higher dB means a cleaner trace." },
  { term: "WFDB (.hea + .dat)", desc: "Standard medical research format used by PhysioNet datasets like MIT-BIH and PTB-XL." },
  { term: "LPC (AR Order 8)", desc: "Linear Prediction Coefficients — a mathematical summary of how predictable a beat shape is." },
];

export const LearnECGModal: React.FC<LearnECGModalProps> = ({ open, onClose }) => {
  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center bg-black/65 p-4 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="glass-panel relative max-h-[88vh] w-full max-w-3xl overflow-y-auto rounded-3xl p-6 sm:p-8"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-4 border-b border-slate-800/80 pb-4">
          <div>
            <div className="inline-flex items-center gap-2 font-mono text-[10.5px] uppercase tracking-[0.2em] text-signal-teal">
              <BookOpen className="h-3.5 w-3.5" />
              Beginner&apos;s Guide
            </div>
            <h3 className="mt-1 text-2xl font-semibold tracking-tight text-ivory">
              Understanding an ECG Beat
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close guide"
            className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-slate-700 bg-obsidian-900 text-steel transition hover:border-signal-teal/60 hover:text-ivory"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Annotated P-Q-R-S-T diagram */}
        <div className="mt-5 rounded-2xl border border-slate-800/80 bg-obsidian-950/75 p-4">
          <svg viewBox="0 0 640 190" className="h-auto w-full" aria-label="Annotated P-Q-R-S-T ECG heartbeat">
            {/* subtle baseline */}
            <line x1="20" y1="125" x2="620" y2="125" stroke="var(--chart-grid)" strokeDasharray="4 5" strokeWidth="1.5" />
            {/* ECG waveform */}
            <path
              d="M 20 125 L 110 125 Q 130 98 150 125 L 210 125 L 228 140 L 252 28 L 274 156 L 292 125 L 355 125 Q 395 72 438 125 L 520 125 Q 535 106 550 125 L 580 125 L 594 137 L 610 56 L 620 125"
              fill="none"
              stroke="rgb(var(--c-teal))"
              strokeWidth="3.2"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            {/* Labels */}
            <text x="130" y="92" textAnchor="middle" fill="rgb(var(--c-cyan))" fontSize="13" fontWeight="600" fontFamily="JetBrains Mono">P</text>
            <text x="225" y="160" textAnchor="middle" fill="var(--chart-tick)" fontSize="12" fontFamily="JetBrains Mono">Q</text>
            <text x="252" y="19" textAnchor="middle" fill="rgb(var(--c-rose))" fontSize="14" fontWeight="700" fontFamily="JetBrains Mono">R</text>
            <text x="276" y="176" textAnchor="middle" fill="var(--chart-tick)" fontSize="12" fontFamily="JetBrains Mono">S</text>
            <text x="395" y="68" textAnchor="middle" fill="rgb(var(--c-violet))" fontSize="13" fontWeight="600" fontFamily="JetBrains Mono">T</text>
            {/* RR arrow */}
            <line x1="258" y1="34" x2="604" y2="34" stroke="rgb(var(--c-rose))" strokeWidth="1.4" strokeDasharray="4 3" />
            <text x="431" y="27" textAnchor="middle" fill="rgb(var(--c-rose))" fontSize="11" fontFamily="JetBrains Mono">RR Interval (1 heartbeat gap)</text>
          </svg>
        </div>

        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          {WAVES.map((w) => (
            <div key={w.name} className="rounded-xl border border-slate-800/80 bg-obsidian-900/55 p-3.5">
              <p className={`font-mono text-xs font-semibold ${w.color}`}>{w.name}</p>
              <p className="mt-1 text-xs leading-relaxed text-steel">{w.desc}</p>
            </div>
          ))}
        </div>

        <h4 className="mt-6 text-xs font-semibold uppercase tracking-wider text-ivory">
          Key Terms Glossary
        </h4>
        <div className="mt-3 grid gap-2.5 sm:grid-cols-2">
          {GLOSSARY.map((g) => (
            <div key={g.term} className="rounded-lg border border-slate-800/70 bg-obsidian-950/55 p-3">
              <p className="text-xs font-semibold text-ivory">{g.term}</p>
              <p className="mt-0.5 text-[11px] leading-relaxed text-steel">{g.desc}</p>
            </div>
          ))}
        </div>

        <p className="mt-5 text-center text-[11px] text-steel/80">
          Educational overview only — not a substitute for clinical ECG interpretation.
        </p>
      </div>
    </div>
  );
};
