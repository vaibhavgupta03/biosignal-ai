import React from "react";
import { Award, ExternalLink, Github, GraduationCap, Instagram, Linkedin, Mail, Twitter } from "lucide-react";

const IITR_ISP_URL =
  "https://iitr.ac.in/Departments/Electrical%20Engineering%20Department/Research/Instrumentation%20And%20Signal%20Processing.html";

const SOCIALS = [
  { label: "LinkedIn", handle: "@vaibhavgupta03", href: "https://www.linkedin.com/in/vaibhavgupta03", icon: Linkedin },
  { label: "GitHub", handle: "@vaibhavgupta03", href: "https://github.com/vaibhavgupta03", icon: Github },
  { label: "Instagram", handle: "@vaibhav.iitr", href: "https://www.instagram.com/vaibhav.iitr", icon: Instagram },
  { label: "X / Twitter", handle: "@vaibhaviitr", href: "https://x.com/vaibhaviitr", icon: Twitter },
];

const SUPERVISORS = [
  {
    name: "Prof. P. Sumathi",
    role: "Professor · Electrical Engineering",
    email: "p.sumathi@ee.iitr.ac.in",
    photo: "/p-sumathi.jpg",
    fields: ["Instrumentation & Signal Processing", "Sliding DFT & Spectral Analysis", "Sensors & Measurement Systems"],
  },
  {
    name: "Prof. R. S. Anand",
    role: "Professor · Electrical Engineering",
    email: "r.anand@ee.iitr.ac.in",
    photo: "/r-s-anand.jpg",
    fields: ["Biomedical Signal & Image Processing", "Ultrasonic Imaging (NDE & Medical)", "Computer-Based Instrumentation"],
  },
];

export const ResearcherSection: React.FC = () => {
  return (
    <section id="contact" className="border-b border-slate-800/70 bg-obsidian-900/40 py-14 sm:py-20 transition-colors">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12 lg:items-stretch">
          {/* Left: Author & Contact (minimal) */}
          <div className="glass-panel flex flex-col justify-between rounded-3xl p-6 sm:p-8 lg:col-span-5">
            <div className="flex flex-col items-start gap-5 sm:flex-row sm:items-center">
              <div className="relative shrink-0">
                <img
                  src="/vaibhav.jpg"
                  alt="Vaibhav Gupta, IIT Roorkee"
                  className="h-24 w-24 rounded-2xl border border-signal-teal/40 object-cover object-top shadow-instrument ring-2 ring-signal-teal/15"
                />
                <span
                  aria-hidden="true"
                  className="absolute -bottom-1 -right-1 h-3.5 w-3.5 rounded-full border-2 border-obsidian-900 bg-signal-teal"
                />
              </div>

              <div className="min-w-0">
                <div className="inline-flex items-center gap-2 font-mono text-[10.5px] uppercase tracking-[0.2em] text-signal-teal">
                  <GraduationCap className="h-3.5 w-3.5" />
                  Author &amp; Contact
                </div>
                <h2 className="mt-1.5 text-2xl font-semibold tracking-tight text-ivory sm:text-3xl">
                  Vaibhav Gupta
                </h2>
                <p className="mt-0.5 font-serif text-sm italic text-signal-teal">
                  IIT Roorkee · Dept. of Electrical Engineering
                </p>
                <p className="mt-1 text-xs leading-relaxed text-steel">
                  M.Tech. Advanced Instrumentation &amp; Artificial Intelligence
                </p>
              </div>
            </div>

            <div className="mt-5 flex flex-col gap-2 sm:flex-row sm:flex-wrap">
              <a
                href="mailto:vaibhav_g2@ee.iitr.ac.in"
                className="inline-flex items-center gap-2 break-all rounded-lg border border-signal-teal/35 bg-signal-teal/10 px-3 py-2 font-mono text-[11px] text-signal-teal transition hover:bg-signal-teal/20 sm:break-normal"
              >
                <Mail className="h-3.5 w-3.5 shrink-0" />
                vaibhav_g2@ee.iitr.ac.in
              </a>
              <a
                href="mailto:vaibhaviitr09@gmail.com"
                className="inline-flex items-center gap-2 break-all rounded-lg border border-slate-700 bg-obsidian-950/70 px-3 py-2 font-mono text-[11px] text-ivory transition hover:border-signal-teal/55 sm:break-normal"
              >
                <Mail className="h-3.5 w-3.5 shrink-0 text-steel" />
                vaibhaviitr09@gmail.com
              </a>
            </div>

            <div className="mt-5 grid grid-cols-2 gap-2.5">
              {SOCIALS.map((s) => (
                <a
                  key={s.label}
                  href={s.href}
                  target="_blank"
                  rel="noreferrer"
                  className="flex items-center gap-2.5 rounded-xl border border-slate-800 bg-obsidian-950/65 px-3 py-2.5 text-xs transition hover:border-signal-teal/55 hover:bg-obsidian-800"
                >
                  <s.icon className="h-4 w-4 shrink-0 text-signal-teal" />
                  <div className="min-w-0">
                    <p className="text-[11px] font-medium text-ivory">{s.label}</p>
                    <p className="truncate font-mono text-[10px] text-steel">{s.handle}</p>
                  </div>
                </a>
              ))}
            </div>
          </div>

          {/* Right: Research Supervisors */}
          <div className="glass-panel flex flex-col justify-between rounded-3xl p-6 sm:p-8 lg:col-span-7">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/70 pb-4">
              <div className="inline-flex items-center gap-2 font-mono text-[10.5px] uppercase tracking-[0.2em] text-signal-teal">
                <Award className="h-3.5 w-3.5" />
                Under the Guidance Of
              </div>
              <a
                href={IITR_ISP_URL}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 font-mono text-[10.5px] leading-snug text-steel transition hover:text-signal-teal"
              >
                <span>
                  Advanced Instrumentation &amp; Artificial Intelligence{" "}
                  <span className="opacity-80">(previously Instrumentation &amp; Signal Processing)</span>{" "}
                  · IIT Roorkee
                </span>
                <ExternalLink className="h-3 w-3 shrink-0" />
              </a>
            </div>

            <div className="mt-5 grid flex-1 grid-cols-1 gap-4 sm:grid-cols-2">
              {SUPERVISORS.map((prof) => (
                <div
                  key={prof.email}
                  className="flex h-full flex-col justify-between rounded-2xl border border-slate-800/90 bg-obsidian-950/55 p-4 transition hover:border-signal-teal/45 sm:p-5"
                >
                  <div>
                    <div className="flex items-center gap-3.5">
                      <img
                        src={prof.photo}
                        alt={`${prof.name}, IIT Roorkee`}
                        className="h-16 w-16 shrink-0 rounded-2xl border border-signal-teal/35 bg-white object-cover object-top shadow-instrument ring-2 ring-signal-teal/15 sm:h-[72px] sm:w-[72px]"
                      />
                      <div className="min-w-0">
                        <h3 className="text-base font-semibold tracking-tight text-ivory sm:text-[17px]">
                          {prof.name}
                        </h3>
                        <p className="mt-0.5 text-[11.5px] leading-snug text-signal-teal">
                          {prof.role}
                        </p>
                        <p className="font-mono text-[10px] text-steel">IIT Roorkee</p>
                      </div>
                    </div>

                    <div className="mt-4">
                      <p className="font-mono text-[9.5px] uppercase tracking-[0.16em] text-steel">
                        Research Fields
                      </p>
                      <ul className="mt-1.5 space-y-1 text-[11.5px] leading-snug text-ivory/90">
                        {prof.fields.map((field) => (
                          <li key={field} className="flex items-start gap-2">
                            <span aria-hidden="true" className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-signal-teal/80" />
                            <span>{field}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>

                  <a
                    href={`mailto:${prof.email}`}
                    className="mt-4 inline-flex w-fit items-center gap-2 break-all rounded-lg border border-signal-teal/30 bg-signal-teal/10 px-3 py-1.5 font-mono text-[11px] text-signal-teal transition hover:bg-signal-teal/20"
                  >
                    <Mail className="h-3.5 w-3.5 shrink-0" />
                    {prof.email}
                  </a>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
};
