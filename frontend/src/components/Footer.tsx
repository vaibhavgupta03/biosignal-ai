import React from "react";
import { Activity, Github, Instagram, Linkedin, Mail, ShieldAlert, Twitter } from "lucide-react";

export const Footer: React.FC = () => {
  return (
    <footer className="bg-obsidian-950 py-10 sm:py-12 transition-colors">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="flex flex-col justify-between gap-8 md:flex-row md:items-start">
          <div>
            <div className="flex items-center gap-3.5">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-signal-teal/35 bg-signal-teal/10 text-signal-teal">
                <Activity className="h-4.5 w-4.5" />
              </div>
              <div className="flex flex-col justify-center">
                <span className="text-[15px] font-semibold leading-none tracking-tight text-ivory">
                  BioSignal <span className="text-signal-teal">AI</span>
                </span>
                <p className="mt-1.5 font-mono text-[9.5px] uppercase leading-none tracking-[0.22em] text-steel/80">
                  ECG Analysis Platform
                </p>
              </div>
            </div>
            <p className="mt-3 max-w-sm text-xs leading-relaxed text-steel">
              An interactive ECG signal-processing and research screening platform supporting CSV
              upload, denoising, heart-rate and RR variability analytics, signal-quality checks, and
              exportable reports.
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-2.5 text-steel">
              <a
                href="mailto:vaibhav_g2@ee.iitr.ac.in"
                className="rounded-lg border border-slate-800 bg-obsidian-900/70 p-2 transition hover:border-signal-teal/55 hover:text-signal-teal"
                title="vaibhav_g2@ee.iitr.ac.in"
              >
                <Mail className="h-3.5 w-3.5" />
              </a>
              <a
                href="https://www.linkedin.com/in/vaibhavgupta03"
                target="_blank"
                rel="noreferrer"
                className="rounded-lg border border-slate-800 bg-obsidian-900/70 p-2 transition hover:border-signal-teal/55 hover:text-signal-teal"
                title="LinkedIn · vaibhavgupta03"
              >
                <Linkedin className="h-3.5 w-3.5" />
              </a>
              <a
                href="https://github.com/vaibhavgupta03"
                target="_blank"
                rel="noreferrer"
                className="rounded-lg border border-slate-800 bg-obsidian-900/70 p-2 transition hover:border-signal-teal/55 hover:text-signal-teal"
                title="GitHub · vaibhavgupta03"
              >
                <Github className="h-3.5 w-3.5" />
              </a>
              <a
                href="https://www.instagram.com/vaibhav.iitr"
                target="_blank"
                rel="noreferrer"
                className="rounded-lg border border-slate-800 bg-obsidian-900/70 p-2 transition hover:border-signal-teal/55 hover:text-signal-teal"
                title="Instagram · vaibhav.iitr"
              >
                <Instagram className="h-3.5 w-3.5" />
              </a>
              <a
                href="https://x.com/vaibhaviitr"
                target="_blank"
                rel="noreferrer"
                className="rounded-lg border border-slate-800 bg-obsidian-900/70 p-2 transition hover:border-signal-teal/55 hover:text-signal-teal"
                title="X / Twitter · vaibhaviitr"
              >
                <Twitter className="h-3.5 w-3.5" />
              </a>
            </div>
          </div>

          <div className="max-w-lg rounded-xl border border-signal-amber/25 bg-signal-amber/5 p-4 text-xs leading-relaxed text-steel">
            <div className="mb-1.5 flex items-center gap-2 font-semibold text-signal-amber">
              <ShieldAlert className="h-4 w-4" />
              Research Screening Disclaimer
            </div>
            BioSignal AI is an experimental engineering and research tool. It is{" "}
            <strong className="text-ivory">not</strong> a certified medical device and must{" "}
            <strong className="text-ivory">not</strong> be used for clinical diagnosis, triage, or
            treatment decisions.
          </div>
        </div>

        <div className="mt-8 flex flex-col items-center justify-between gap-3 border-t border-slate-800/70 pt-6 text-[11px] font-mono text-steel/75 sm:flex-row">
          <span>© 2026 BioSignal AI · Crafted by Vaibhav Gupta, IIT Roorkee</span>
          <span>vaibhav_g2@ee.iitr.ac.in · vaibhaviitr09@gmail.com</span>
        </div>
      </div>
    </footer>
  );
};
