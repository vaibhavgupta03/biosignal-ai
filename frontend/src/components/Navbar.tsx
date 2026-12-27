import React, { useState } from "react";
import { Activity, ArrowUpRight, Menu, Moon, ShieldAlert, Sun, X } from "lucide-react";

interface NavbarProps {
  theme: "dark" | "light";
  onToggleTheme: () => void;
}

const NAV_LINKS = [
  { href: "#architecture", label: "Architecture" },
  { href: "#studio", label: "ECG Studio" },
  { href: "#spectral-lab", label: "Spectral Lab" },
  { href: "#contact", label: "Author" },
];

export const Navbar: React.FC<NavbarProps> = ({ theme, onToggleTheme }) => {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <header className="sticky top-0 z-50 border-b border-slate-800/70 bg-obsidian-950/85 backdrop-blur-xl transition-colors">
      <div className="mx-auto flex h-[72px] max-w-7xl items-center justify-between gap-4 px-4 sm:px-6">
        <a href="#top" className="flex shrink-0 items-center gap-3.5 group">
          <div className="relative flex h-10 w-10 items-center justify-center rounded-xl border border-signal-teal/35 bg-signal-teal/10 text-signal-teal shadow-glowTeal transition group-hover:border-signal-teal/60">
            <Activity className="h-5 w-5" strokeWidth={2.2} />
            <span className="absolute -right-0.5 -top-0.5 h-2 w-2 rounded-full bg-signal-teal animate-pulse-slow" />
          </div>
          <div className="flex flex-col justify-center">
            <span className="text-[16px] font-semibold leading-none tracking-tight text-ivory">
              BioSignal <span className="text-signal-teal">AI</span>
            </span>
            <p className="mt-1.5 font-mono text-[9.5px] uppercase leading-none tracking-[0.22em] text-steel/85">
              ECG Analysis Platform
            </p>
          </div>
        </a>

        <nav className="hidden items-center gap-7 text-sm font-medium text-steel md:flex">
          {NAV_LINKS.map((link) => (
            <a key={link.href} href={link.href} className="transition hover:text-ivory">
              {link.label}
            </a>
          ))}
        </nav>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={onToggleTheme}
            aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
            title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
            className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-700/70 bg-obsidian-900/90 text-steel transition hover:border-signal-teal/55 hover:text-signal-teal"
          >
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>

          <a
            href="#studio"
            className="hidden sm:inline-flex items-center gap-1.5 rounded-lg bg-ivory px-3.5 py-2 text-xs font-semibold text-obsidian-950 transition hover:bg-signal-teal hover:text-white hover:shadow-glowTeal"
          >
            Launch Analyzer
            <ArrowUpRight className="h-3.5 w-3.5" />
          </a>

          <button
            type="button"
            onClick={() => setMenuOpen((v) => !v)}
            aria-label="Toggle navigation menu"
            className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-slate-700/70 bg-obsidian-900/90 text-ivory transition hover:border-signal-teal/55 md:hidden"
          >
            {menuOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {/* Responsive mobile dropdown menu */}
      {menuOpen && (
        <div className="border-t border-slate-800/70 bg-obsidian-950/95 px-4 py-3 md:hidden">
          <nav className="flex flex-col gap-1">
            {NAV_LINKS.map((link) => (
              <a
                key={link.href}
                href={link.href}
                onClick={() => setMenuOpen(false)}
                className="rounded-lg px-3 py-2.5 text-sm font-medium text-steel transition hover:bg-obsidian-850 hover:text-ivory"
              >
                {link.label}
              </a>
            ))}
            <a
              href="#studio"
              onClick={() => setMenuOpen(false)}
              className="mt-2 inline-flex items-center justify-center gap-1.5 rounded-lg bg-signal-teal px-3.5 py-2.5 text-xs font-semibold text-white dark:text-obsidian-950"
            >
              Launch Analyzer
              <ArrowUpRight className="h-3.5 w-3.5" />
            </a>
          </nav>
        </div>
      )}

      <div className="border-t border-slate-800/60 bg-obsidian-900/80">
        <div className="mx-auto flex max-w-7xl items-center justify-center gap-2 px-4 py-1.5 text-center text-[10.5px] sm:text-[11px] text-steel/90">
          <ShieldAlert className="h-3.5 w-3.5 text-signal-amber shrink-0" />
          <span>
            Research Screening Platform Only — Not a medical device or clinical diagnostic tool.
          </span>
        </div>
      </div>
    </header>
  );
};
