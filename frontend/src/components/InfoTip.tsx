import React, { useState } from "react";
import { HelpCircle } from "lucide-react";

interface InfoTipProps {
  text: string;
  children?: React.ReactNode;
  align?: "left" | "center" | "right";
  side?: "top" | "bottom";
  className?: string;
}

/**
 * Lightweight, theme-aware hover/tap tooltip explaining biomedical and
 * signal-processing terms in plain, beginner-friendly language.
 */
export const InfoTip: React.FC<InfoTipProps> = ({
  text,
  children,
  align = "center",
  side = "top",
  className = "",
}) => {
  const [open, setOpen] = useState(false);

  const horizClass =
    align === "left"
      ? "left-0"
      : align === "right"
      ? "right-0"
      : "left-1/2 -translate-x-1/2";

  const vertClass = side === "bottom" ? "top-full mt-2" : "bottom-full mb-2";

  return (
    <span
      className={`relative inline-flex items-center gap-1 align-middle ${className}`}
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
      onFocus={() => setOpen(true)}
      onBlur={() => setOpen(false)}
    >
      {children}
      <button
        type="button"
        onClick={(e) => {
          e.stopPropagation();
          setOpen((v) => !v);
        }}
        aria-label={text}
        className="inline-flex h-3.5 w-3.5 shrink-0 items-center justify-center rounded-full text-steel/70 transition hover:text-signal-teal focus:text-signal-teal focus:outline-none"
      >
        <HelpCircle className="h-3 w-3" />
      </button>

      {open && (
        <span
          role="tooltip"
          className={`pointer-events-none absolute z-50 w-56 max-w-[75vw] rounded-xl border border-slate-700/80 bg-obsidian-900 px-3 py-2 text-left font-sans text-[11px] font-normal normal-case leading-relaxed tracking-normal text-ivory shadow-xl ${vertClass} ${horizClass}`}
        >
          {text}
        </span>
      )}
    </span>
  );
};
