import React from "react";
import { Github, GraduationCap, Instagram, Linkedin, Mail, Twitter } from "lucide-react";

const SOCIALS = [
  { label: "LinkedIn", handle: "@vaibhavgupta03", href: "https://www.linkedin.com/in/vaibhavgupta03", icon: Linkedin },
  { label: "GitHub", handle: "@vaibhavgupta03", href: "https://github.com/vaibhavgupta03", icon: Github },
  { label: "Instagram", handle: "@vaibhav.iitr", href: "https://www.instagram.com/vaibhav.iitr", icon: Instagram },
  { label: "X / Twitter", handle: "@vaibhaviitr", href: "https://x.com/vaibhaviitr", icon: Twitter },
];

export const ResearcherSection: React.FC = () => {
  return (
    <section id="contact" className="border-b border-slate-800/70 bg-obsidian-900/40 py-14 sm:py-20 transition-colors">
      <div className="mx-auto max-w-5xl px-4 sm:px-6">
        <div className="glass-panel rounded-3xl p-6 sm:p-10">
          <div className="flex flex-col items-start justify-between gap-8 lg:flex-row lg:items-center">
            <div className="flex w-full flex-col items-start gap-5 sm:flex-row sm:items-center">
              {/* Softly rounded-square monochrome portrait matching UI geometry */}
              <div className="relative shrink-0">
                <img
                  src="/vaibhav.jpg"
                  alt="Vaibhav Gupta, IIT Roorkee"
                  className="h-24 w-24 rounded-2xl border border-signal-teal/40 object-cover object-top shadow-instrument ring-2 ring-signal-teal/15 sm:h-28 sm:w-28"
                />
                <span
                  aria-hidden="true"
                  className="absolute -bottom-1 -right-1 h-3.5 w-3.5 rounded-full border-2 border-obsidian-900 bg-signal-teal"
                />
              </div>

              <div className="min-w-0">
                <div className="inline-flex items-center gap-2 font-mono text-[10.5px] uppercase tracking-[0.2em] text-signal-teal sm:text-[11px]">
                  <GraduationCap className="h-3.5 w-3.5" />
                  Author &amp; Contact
                </div>
                <h2 className="mt-1.5 text-2xl font-semibold tracking-tight text-ivory sm:text-4xl">
                  Vaibhav Gupta{" "}
                  <span className="font-serif italic font-normal text-signal-teal">
                    · IIT Roorkee
                  </span>
                </h2>
                <p className="mt-1.5 text-xs leading-relaxed text-steel sm:text-sm">
                  M.Tech. Advanced Instrumentation &amp; Artificial Intelligence · Department of
                  Electrical Engineering
                </p>

                <div className="mt-4 flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:gap-2.5">
                  <a
                    href="mailto:vaibhav_g2@ee.iitr.ac.in"
                    className="inline-flex items-center gap-2 break-all rounded-lg border border-signal-teal/35 bg-signal-teal/10 px-3 py-2 font-mono text-[11px] text-signal-teal transition hover:bg-signal-teal/20 sm:break-normal sm:text-xs"
                  >
                    <Mail className="h-3.5 w-3.5 shrink-0" />
                    vaibhav_g2@ee.iitr.ac.in
                  </a>
                  <a
                    href="mailto:vaibhaviitr09@gmail.com"
                    className="inline-flex items-center gap-2 break-all rounded-lg border border-slate-700 bg-obsidian-950/70 px-3 py-2 font-mono text-[11px] text-ivory transition hover:border-signal-teal/55 sm:break-normal sm:text-xs"
                  >
                    <Mail className="h-3.5 w-3.5 shrink-0 text-steel" />
                    vaibhaviitr09@gmail.com
                  </a>
                </div>
              </div>
            </div>

            <div className="grid w-full grid-cols-2 gap-2.5 lg:w-auto lg:min-w-[290px] lg:shrink-0">
              {SOCIALS.map((s) => (
                <a
                  key={s.label}
                  href={s.href}
                  target="_blank"
                  rel="noreferrer"
                  className="flex items-center gap-2.5 rounded-xl border border-slate-800 bg-obsidian-950/65 px-3 py-2.5 text-xs transition hover:border-signal-teal/55 hover:bg-obsidian-800 sm:px-3.5 sm:py-3"
                >
                  <s.icon className="h-4 w-4 text-signal-teal shrink-0" />
                  <div className="min-w-0">
                    <p className="text-[11px] font-medium text-ivory">{s.label}</p>
                    <p className="truncate font-mono text-[10px] text-steel">{s.handle}</p>
                  </div>
                </a>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};
