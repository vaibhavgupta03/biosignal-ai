import React, { useEffect, useRef } from "react";

export type MonitorMode = "normal" | "tachy" | "afib" | "pvc";

interface LiveECGCanvasProps {
  mode: MonitorMode;
  theme?: "dark" | "light";
}

function ecgBeat(phase: number, isPvc: boolean, includeP: boolean): number {
  const t = phase - 0.35;
  if (isPvc) {
    return (
      -0.32 * Math.exp(-0.5 * ((t + 0.045) / 0.024) ** 2) +
      1.18 * Math.exp(-0.5 * ((t - 0.006) / 0.030) ** 2) -
      0.58 * Math.exp(-0.5 * ((t - 0.062) / 0.028) ** 2) -
      0.34 * Math.exp(-0.5 * ((t - 0.22) / 0.055) ** 2)
    );
  }
  const p = includeP ? 0.14 * Math.exp(-0.5 * ((t + 0.15) / 0.022) ** 2) : 0;
  const q = -0.15 * Math.exp(-0.5 * ((t + 0.030) / 0.009) ** 2);
  const r = 1.05 * Math.exp(-0.5 * (t / 0.011) ** 2);
  const s = -0.30 * Math.exp(-0.5 * ((t - 0.028) / 0.010) ** 2);
  const tw = 0.28 * Math.exp(-0.5 * ((t - 0.21) / 0.042) ** 2);
  return p + q + r + s + tw;
}

export const LiveECGCanvas: React.FC<LiveECGCanvasProps> = ({ mode, theme = "dark" }) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const themeRef = useRef<"dark" | "light">(theme);

  useEffect(() => {
    themeRef.current = theme;
  }, [theme]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let raf = 0;
    let simTime = 0;
    let lastTs = performance.now();
    const samples: number[] = [];
    const maxSamples = 420;
    for (let i = 0; i < maxSamples; i++) samples.push(0);

    let nextBeatAt = 0.35;
    let beatCount = 0;
    let activeBeats: { t: number; pvc: boolean }[] = [];

    const draw = (now: number) => {
      const dt = Math.min(0.05, (now - lastTs) / 1000);
      lastTs = now;
      const steps = Math.max(1, Math.round(dt * 95));
      const isLight = themeRef.current === "light";

      for (let s = 0; s < steps; s++) {
        simTime += 0.0105;
        if (simTime >= nextBeatAt) {
          const isPvc = mode === "pvc" && beatCount % 4 === 2;
          activeBeats.push({ t: simTime, pvc: isPvc });
          beatCount += 1;
          if (mode === "normal") nextBeatAt += 0.83 + 0.02 * Math.sin(simTime * 1.4);
          else if (mode === "tachy") nextBeatAt += 0.46;
          else if (mode === "afib") {
            const pseudo = Math.abs(Math.sin(beatCount * 12.9898) * 43758.5453) % 1;
            nextBeatAt += 0.42 + pseudo * 0.56;
          } else {
            if (isPvc) nextBeatAt += 1.15;
            else if (beatCount % 4 === 2) nextBeatAt += 0.49;
            else nextBeatAt += 0.80;
          }
          activeBeats = activeBeats.filter((b) => simTime - b.t < 1.2);
        }

        let val = 0;
        for (const b of activeBeats) {
          const rel = simTime - b.t + 0.35;
          if (rel > 0 && rel < 0.9) {
            val += ecgBeat(rel, b.pvc, mode !== "afib");
          }
        }
        if (mode === "afib") {
          val += 0.045 * Math.sin(simTime * 36) + 0.03 * Math.sin(simTime * 46);
        }
        val += 0.014 * Math.sin(simTime * 11.7) + 0.01 * Math.cos(simTime * 29.3);
        samples.push(val);
        if (samples.length > maxSamples) samples.shift();
      }

      const dpr = window.devicePixelRatio || 1;
      const width = canvas.clientWidth;
      const height = canvas.clientHeight;
      if (canvas.width !== width * dpr || canvas.height !== height * dpr) {
        canvas.width = width * dpr;
        canvas.height = height * dpr;
      }
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, width, height);

      // Calibration grid
      ctx.strokeStyle = isLight ? "rgba(13, 148, 136, 0.11)" : "rgba(45, 212, 191, 0.07)";
      ctx.lineWidth = 1;
      const step = 28;
      for (let x = 0; x < width; x += step) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, height);
        ctx.stroke();
      }
      for (let y = 0; y < height; y += step) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(width, y);
        ctx.stroke();
      }

      // Baseline reference
      const midY = height * 0.62;
      const amp = height * 0.42;
      ctx.strokeStyle = isLight ? "rgba(15, 23, 42, 0.16)" : "rgba(148, 163, 184, 0.14)";
      ctx.setLineDash([4, 6]);
      ctx.beginPath();
      ctx.moveTo(0, midY);
      ctx.lineTo(width, midY);
      ctx.stroke();
      ctx.setLineDash([]);

      const color = isLight
        ? mode === "normal"
          ? "#0D9488"
          : mode === "tachy"
          ? "#D97706"
          : mode === "afib"
          ? "#0284C7"
          : "#E11D48"
        : mode === "normal"
        ? "#2DD4BF"
        : mode === "tachy"
        ? "#F59E0B"
        : mode === "afib"
        ? "#38BDF8"
        : "#FB7185";

      const grad = ctx.createLinearGradient(0, 0, width, 0);
      grad.addColorStop(0, `${color}15`);
      grad.addColorStop(0.6, `${color}99`);
      grad.addColorStop(1, color);

      ctx.strokeStyle = grad;
      ctx.lineWidth = 2.25;
      ctx.lineJoin = "round";
      ctx.lineCap = "round";
      ctx.shadowColor = color;
      ctx.shadowBlur = isLight ? 4 : 12;

      ctx.beginPath();
      for (let i = 0; i < samples.length; i++) {
        const x = (i / (samples.length - 1)) * (width - 14);
        const y = midY - samples[i] * amp;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();

      const lastX = width - 14;
      const lastY = midY - samples[samples.length - 1] * amp;
      ctx.fillStyle = isLight ? color : "#FFFFFF";
      ctx.shadowBlur = isLight ? 6 : 18;
      ctx.beginPath();
      ctx.arc(lastX, lastY, 3.6, 0, Math.PI * 2);
      ctx.fill();

      ctx.shadowBlur = 0;
      const fillGrad = ctx.createLinearGradient(0, midY - amp, 0, height);
      fillGrad.addColorStop(0, isLight ? `${color}1A` : `${color}1C`);
      fillGrad.addColorStop(1, "rgba(0, 0, 0, 0)");
      ctx.lineTo(lastX, height);
      ctx.lineTo(0, height);
      ctx.closePath();
      ctx.fillStyle = fillGrad;
      ctx.fill();

      raf = requestAnimationFrame(draw);
    };

    raf = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(raf);
  }, [mode]);

  return <canvas ref={canvasRef} className="h-[180px] sm:h-[220px] w-full rounded-xl" />;
};
