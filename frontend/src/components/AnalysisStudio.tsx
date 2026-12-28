import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  ArrowLeftRight,
  BarChart3,
  BookOpen,
  Clock,
  Download,
  FileSpreadsheet,
  HeartPulse,
  Loader2,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Trash2,
  UploadCloud,
  Waves,
} from "lucide-react";
import { api } from "../api/client";
import type { AnalysisSummary, ECGAnalysis, ReprocessOptions, SampleInfo } from "../types/biosignal";
import { ComparePanel } from "./ComparePanel";
import { HRVPanel } from "./HRVPanel";
import { InfoTip } from "./InfoTip";
import { LearnECGModal } from "./LearnECGModal";
import { QualityMorphologyPanel } from "./QualityMorphologyPanel";
import { SpectrumChart } from "./SpectrumChart";
import { WaveformChart } from "./WaveformChart";

type StudioTab = "waveform" | "spectrum" | "hrv" | "quality" | "compare";
type UploadMode = "csv" | "wfdb";

export const AnalysisStudio: React.FC = () => {
  const [samples, setSamples] = useState<SampleInfo[]>([]);
  const [history, setHistory] = useState<AnalysisSummary[]>([]);
  const [analysis, setAnalysis] = useState<ECGAnalysis | null>(null);
  const [tab, setTab] = useState<StudioTab>("waveform");
  const [loading, setLoading] = useState<boolean>(false);
  const [reprocessing, setReprocessing] = useState<boolean>(false);
  const [loadingLabel, setLoadingLabel] = useState<string>("");
  const [error, setError] = useState<string | null>(null);
  const [dragActive, setDragActive] = useState<boolean>(false);
  const [learnOpen, setLearnOpen] = useState<boolean>(false);
  const [focusTimeSec, setFocusTimeSec] = useState<number | null>(null);

  // Upload options
  const [uploadMode, setUploadMode] = useState<UploadMode>("csv");
  const [fsOverride, setFsOverride] = useState<string>("");
  const [lowHz, setLowHz] = useState<number>(0.5);
  const [highHz, setHighHz] = useState<number>(40.0);
  const [autoNotch, setAutoNotch] = useState<boolean>(true);
  const [heaFile, setHeaFile] = useState<File | null>(null);
  const [datFile, setDatFile] = useState<File | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const refreshHistory = useCallback(async () => {
    try {
      const list = await api.listRecordings(25);
      setHistory(list);
    } catch {
      // handled at initial status check
    }
  }, []);

  const runSample = useCallback(
    async (sampleId: string, label?: string) => {
      setError(null);
      setFocusTimeSec(null);
      setLoading(true);
      setLoadingLabel(label ? `Analyzing ${label}…` : "Running ECG pipeline…");
      try {
        const res = await api.analyzeSample(sampleId);
        setAnalysis(res);
        await refreshHistory();
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to analyze sample ECG.");
      } finally {
        setLoading(false);
        setLoadingLabel("");
      }
    },
    [refreshHistory]
  );

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const [sampleList, recList] = await Promise.all([api.listSamples(), api.listRecordings(25)]);
        if (!active) return;
        setSamples(sampleList);
        setHistory(recList);
        if (recList.length > 0) {
          const latest = await api.getRecording(recList[0].id);
          if (active) setAnalysis(latest);
        } else if (sampleList.length > 0) {
          const res = await api.analyzeSample("normal_sinus");
          if (active) {
            setAnalysis(res);
            await refreshHistory();
          }
        }
      } catch {
        if (active) {
          setError(
            "Backend API unreachable. Start FastAPI on port 8000 (uvicorn backend.main:app --port 8000) to run live analyses."
          );
        }
      }
    })();
    return () => {
      active = false;
    };
  }, [refreshHistory]);

  const handleFile = async (file: File) => {
    setError(null);
    setFocusTimeSec(null);
    setLoading(true);
    setLoadingLabel(`Processing ${file.name}…`);
    try {
      const parsedFs = fsOverride.trim() ? Number(fsOverride) : undefined;
      const res = await api.analyzeUpload(file, {
        fs: parsedFs,
        low_hz: lowHz,
        high_hz: highHz,
        auto_detect_powerline: autoNotch,
      });
      setAnalysis(res);
      setTab("waveform");
      await refreshHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setLoading(false);
      setLoadingLabel("");
    }
  };

  const handleWFDBSubmit = async () => {
    if (!heaFile || !datFile) {
      setError("Please select both a .hea header file and a .dat signal file.");
      return;
    }
    setError(null);
    setFocusTimeSec(null);
    setLoading(true);
    setLoadingLabel(`Parsing PhysioNet record ${heaFile.name}…`);
    try {
      const res = await api.analyzeWFDB(heaFile, datFile, {
        low_hz: lowHz,
        high_hz: highHz,
        auto_detect_powerline: autoNotch,
      });
      setAnalysis(res);
      setTab("waveform");
      setHeaFile(null);
      setDatFile(null);
      await refreshHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : "WFDB upload failed.");
    } finally {
      setLoading(false);
      setLoadingLabel("");
    }
  };

  const handleReprocess = async (opts: ReprocessOptions) => {
    if (!analysis) return;
    setError(null);
    setReprocessing(true);
    try {
      const updated = await api.reprocessRecording(analysis.id, opts);
      setAnalysis(updated);
      await refreshHistory();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Live reprocessing failed.");
    } finally {
      setReprocessing(false);
    }
  };

  const handleLoadHistory = async (id: string) => {
    setError(null);
    setFocusTimeSec(null);
    setLoading(true);
    setLoadingLabel("Loading saved analysis…");
    try {
      const rec = await api.getRecording(id);
      setAnalysis(rec);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load recording.");
    } finally {
      setLoading(false);
      setLoadingLabel("");
    }
  };

  const handleDeleteHistory = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    try {
      await api.deleteRecording(id);
      setHistory((prev) => prev.filter((item) => item.id !== id));
      if (analysis?.id === id) setAnalysis(null);
    } catch {
      // ignore
    }
  };

  const handleJumpToBeat = (timeSec: number) => {
    setFocusTimeSec(timeSec);
    setTab("waveform");
  };

  const badgeClasses = (code?: string) => {
    if (!code) return "border-slate-700 bg-obsidian-900 text-steel";
    if (code === "NORMAL_SINUS_LIKE")
      return "border-signal-emerald/35 bg-signal-emerald/10 text-signal-emerald";
    if (code === "UNRELIABLE_SIGNAL")
      return "border-signal-rose/40 bg-signal-rose/10 text-signal-rose";
    return "border-signal-amber/40 bg-signal-amber/10 text-signal-amber";
  };

  return (
    <section id="studio" className="border-b border-slate-800/70 bg-obsidian-900/40 py-14 sm:py-20">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="mb-8 flex flex-col justify-between gap-4 md:mb-10 md:flex-row md:items-end">
          <div>
            <div className="inline-flex items-center gap-2 font-mono text-[11px] uppercase tracking-[0.2em] text-signal-teal">
              <HeartPulse className="h-3.5 w-3.5" />
              Interactive Analysis Studio
            </div>
            <h2 className="mt-2 text-3xl font-semibold tracking-tight text-ivory sm:text-4xl">
              Upload ECG or explore{" "}
              <span className="font-serif italic font-normal text-signal-teal">live</span>{" "}
              research samples.
            </h2>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setLearnOpen(true)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-signal-teal/40 bg-signal-teal/10 px-3 py-1.5 text-xs font-medium text-signal-teal transition hover:bg-signal-teal/20"
            >
              <BookOpen className="h-3.5 w-3.5" />
              Learn ECG
            </button>

            {analysis && (
              <>
                <span className="ml-1 hidden font-mono text-[11px] text-steel sm:inline">Export:</span>
                {(
                  [
                    { fmt: "pdf", label: "PDF" },
                    { fmt: "md", label: "MD" },
                    { fmt: "csv", label: "RR CSV" },
                    { fmt: "features_csv", label: "Features" },
                    { fmt: "json", label: "JSON" },
                  ] as const
                ).map((item) => (
                  <a
                    key={item.fmt}
                    href={api.reportUrl(analysis.id, item.fmt)}
                    download
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700/80 bg-obsidian-900 px-2.5 py-1.5 font-mono text-[10.5px] uppercase text-ivory transition hover:border-signal-teal/60 hover:text-signal-teal"
                  >
                    <Download className="h-3 w-3" />
                    {item.label}
                  </a>
                ))}
              </>
            )}
          </div>
        </div>

        {error && (
          <div className="mb-6 flex items-center gap-3 rounded-xl border border-signal-rose/35 bg-signal-rose/10 px-4 py-3 text-xs text-signal-rose">
            <ShieldAlert className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-12">
          {/* Left Control Rail */}
          <div className="space-y-5 lg:col-span-3">
            {/* Upload Box (CSV + PhysioNet WFDB) */}
            <div className="glass-subtle rounded-2xl p-4">
              <div className="flex items-center justify-between gap-2">
                <h3 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-ivory">
                  <FileSpreadsheet className="h-3.5 w-3.5 text-signal-teal" />
                  Upload ECG
                </h3>
                <div className="inline-flex rounded-lg border border-slate-800 bg-obsidian-950/70 p-0.5 font-mono text-[10px]">
                  <button
                    type="button"
                    onClick={() => setUploadMode("csv")}
                    className={`rounded-md px-2 py-0.5 transition ${
                      uploadMode === "csv"
                        ? "bg-signal-teal text-white dark:text-obsidian-950"
                        : "text-steel hover:text-ivory"
                    }`}
                  >
                    CSV
                  </button>
                  <button
                    type="button"
                    onClick={() => setUploadMode("wfdb")}
                    className={`rounded-md px-2 py-0.5 transition ${
                      uploadMode === "wfdb"
                        ? "bg-signal-teal text-white dark:text-obsidian-950"
                        : "text-steel hover:text-ivory"
                    }`}
                  >
                    WFDB
                  </button>
                </div>
              </div>

              {uploadMode === "csv" ? (
                <div
                  onDragOver={(e) => {
                    e.preventDefault();
                    setDragActive(true);
                  }}
                  onDragLeave={() => setDragActive(false)}
                  onDrop={(e) => {
                    e.preventDefault();
                    setDragActive(false);
                    const file = e.dataTransfer.files?.[0];
                    if (file) handleFile(file);
                  }}
                  onClick={() => fileInputRef.current?.click()}
                  className={`mt-3 cursor-pointer rounded-xl border border-dashed p-5 text-center transition ${
                    dragActive
                      ? "border-signal-teal bg-signal-teal/10"
                      : "border-slate-700 bg-obsidian-950/60 hover:border-signal-teal/55 hover:bg-obsidian-950"
                  }`}
                >
                  <UploadCloud className="mx-auto h-6 w-6 text-signal-teal" />
                  <p className="mt-2 text-xs font-medium text-ivory">Drop CSV or click to browse</p>
                  <p className="mt-1 text-[10px] text-steel">Single or multi-lead · Max 25 MB</p>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".csv,text/csv"
                    className="hidden"
                    onChange={(e) => {
                      const file = e.target.files?.[0];
                      if (file) handleFile(file);
                      e.target.value = "";
                    }}
                  />
                </div>
              ) : (
                <div className="mt-3 space-y-2.5 rounded-xl border border-slate-800 bg-obsidian-950/55 p-3">
                  <p className="text-[10.5px] text-steel">
                    <InfoTip
                      align="left"
                      text="PhysioNet research format used by MIT-BIH and PTB-XL. Upload both the .hea header and .dat signal file."
                    >
                      <span>MIT-BIH / PhysioNet Pair</span>
                    </InfoTip>
                  </p>
                  <label className="block text-[10px] text-steel">
                    Header file (`.hea`)
                    <input
                      type="file"
                      accept=".hea"
                      onChange={(e) => setHeaFile(e.target.files?.[0] ?? null)}
                      className="mt-1 block w-full text-[10px] text-ivory file:mr-2 file:rounded file:border-0 file:bg-obsidian-800 file:px-2 file:py-1 file:text-[10px] file:text-ivory"
                    />
                  </label>
                  <label className="block text-[10px] text-steel">
                    Signal file (`.dat`)
                    <input
                      type="file"
                      accept=".dat"
                      onChange={(e) => setDatFile(e.target.files?.[0] ?? null)}
                      className="mt-1 block w-full text-[10px] text-ivory file:mr-2 file:rounded file:border-0 file:bg-obsidian-800 file:px-2 file:py-1 file:text-[10px] file:text-ivory"
                    />
                  </label>
                  <button
                    type="button"
                    onClick={handleWFDBSubmit}
                    disabled={!heaFile || !datFile || loading}
                    className="w-full rounded-lg bg-signal-teal px-3 py-1.5 text-xs font-semibold text-white transition hover:opacity-90 disabled:opacity-50 dark:text-obsidian-950"
                  >
                    Analyze WFDB Record
                  </button>
                </div>
              )}

              {/* Filter defaults for new uploads */}
              <div className="mt-3 space-y-2.5 border-t border-slate-800/80 pt-3 text-xs">
                {uploadMode === "csv" && (
                  <label className="flex items-center justify-between gap-2 text-steel">
                    <InfoTip
                      text="How many ECG readings are recorded per second. Leave blank to auto-detect from the time column."
                      align="left"
                    >
                      <span>Sampling Rate (Hz)</span>
                    </InfoTip>
                    <input
                      type="number"
                      placeholder="Auto"
                      value={fsOverride}
                      onChange={(e) => setFsOverride(e.target.value)}
                      className="w-20 rounded-md border border-slate-700 bg-obsidian-950 px-2 py-1 font-mono text-[11px] text-ivory placeholder:text-slate-500 focus:border-signal-teal focus:outline-none"
                    />
                  </label>
                )}
                <div className="grid grid-cols-2 gap-2">
                  <label className="text-[10px] text-steel">
                    <InfoTip text="Blocks very slow drift caused by breathing or movement." align="left">
                      <span>High-pass (Hz)</span>
                    </InfoTip>
                    <input
                      type="number"
                      step="0.1"
                      value={lowHz}
                      onChange={(e) => setLowHz(Number(e.target.value))}
                      className="mt-1 w-full rounded-md border border-slate-700 bg-obsidian-950 px-2 py-1 font-mono text-[11px] text-ivory focus:border-signal-teal focus:outline-none"
                    />
                  </label>
                  <label className="text-[10px] text-steel">
                    <InfoTip text="Removes fast fuzzy static from muscle tension or sensors." align="right">
                      <span>Low-pass (Hz)</span>
                    </InfoTip>
                    <input
                      type="number"
                      step="1"
                      value={highHz}
                      onChange={(e) => setHighHz(Number(e.target.value))}
                      className="mt-1 w-full rounded-md border border-slate-700 bg-obsidian-950 px-2 py-1 font-mono text-[11px] text-ivory focus:border-signal-teal focus:outline-none"
                    />
                  </label>
                </div>
                <label className="flex items-center gap-2 text-[11px] text-steel">
                  <input
                    type="checkbox"
                    checked={autoNotch}
                    onChange={(e) => setAutoNotch(e.target.checked)}
                    className="rounded border-slate-600 accent-signal-teal"
                  />
                  <InfoTip
                    text="Automatically detects and removes wall-outlet electrical hum (50 Hz in India/Europe, 60 Hz in the US)."
                    align="left"
                  >
                    <span>Auto 50/60 Hz notch</span>
                  </InfoTip>
                </label>
              </div>
            </div>

            {/* Built-in Real MIT-BIH & Synthetic Sample Scenarios */}
            <div className="glass-subtle rounded-2xl p-4">
              <h3 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-ivory">
                <Sparkles className="h-3.5 w-3.5 text-signal-teal" />
                ECG Dataset Library
              </h3>

              {samples.some((s) => s.is_real_dataset) && (
                <div className="mt-3 space-y-2">
                  <p className="font-mono text-[9.5px] uppercase tracking-wider text-signal-emerald">
                    ● Real Clinical ECG (MIT-BIH)
                  </p>
                  {samples
                    .filter((s) => s.is_real_dataset)
                    .map((sc) => {
                      const isActive = analysis?.metadata.sample_scenario === sc.id;
                      return (
                        <button
                          key={sc.id}
                          type="button"
                          disabled={loading}
                          onClick={() => runSample(sc.id, sc.title)}
                          className={`w-full rounded-xl border p-2.5 text-left transition ${
                            isActive
                              ? "border-signal-emerald/60 bg-signal-emerald/12"
                              : "border-signal-emerald/25 bg-obsidian-950/60 hover:border-signal-emerald/55 hover:bg-obsidian-900"
                          }`}
                        >
                          <div className="flex items-start justify-between gap-1.5">
                            <p className="text-xs font-medium text-ivory">{sc.title}</p>
                            <span className="shrink-0 rounded bg-signal-emerald/15 px-1.5 py-0.5 font-mono text-[9px] text-signal-emerald">
                              REAL
                            </span>
                          </div>
                          <p className="mt-0.5 line-clamp-2 text-[10px] leading-relaxed text-steel">
                            {sc.description}
                          </p>
                        </button>
                      );
                    })}
                </div>
              )}

              <div className="mt-4 space-y-2">
                <p className="font-mono text-[9.5px] uppercase tracking-wider text-steel">
                  Synthetic Scenarios
                </p>
                {samples
                  .filter((s) => !s.is_real_dataset)
                  .map((sc) => {
                    const isActive = analysis?.metadata.sample_scenario === sc.id;
                    return (
                      <button
                        key={sc.id}
                        type="button"
                        disabled={loading}
                        onClick={() => runSample(sc.id, sc.title)}
                        className={`w-full rounded-xl border p-2.5 text-left transition ${
                          isActive
                            ? "border-signal-teal/60 bg-signal-teal/12"
                            : "border-slate-800/80 bg-obsidian-950/55 hover:border-slate-700 hover:bg-obsidian-900"
                        }`}
                      >
                        <p className="text-xs font-medium text-ivory">{sc.title}</p>
                        <p className="mt-0.5 line-clamp-2 text-[10px] leading-relaxed text-steel">
                          {sc.description}
                        </p>
                      </button>
                    );
                  })}
                {samples.length === 0 && (
                  <p className="text-[11px] text-steel/70">Waiting for backend samples…</p>
                )}
              </div>
            </div>

            {/* History List */}
            <div className="glass-subtle rounded-2xl p-4">
              <h3 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-ivory">
                <Clock className="h-3.5 w-3.5 text-signal-cyan" />
                Saved History
              </h3>
              <div className="mt-3 max-h-[240px] space-y-1.5 overflow-y-auto pr-1">
                {history.map((item) => (
                  <div
                    key={item.id}
                    onClick={() => handleLoadHistory(item.id)}
                    className={`group flex cursor-pointer items-center justify-between gap-2 rounded-lg border px-2.5 py-2 transition ${
                      analysis?.id === item.id
                        ? "border-signal-teal/50 bg-obsidian-800"
                        : "border-slate-800/70 bg-obsidian-950/45 hover:border-slate-700"
                    }`}
                  >
                    <div className="min-w-0">
                      <p className="truncate text-[11px] font-medium text-ivory">{item.filename}</p>
                      <p className="font-mono text-[10px] text-steel">
                        {item.mean_hr_bpm ? `${item.mean_hr_bpm} bpm` : "—"} · SQI {item.sqi_score}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={(e) => handleDeleteHistory(e, item.id)}
                      className="rounded p-1 text-slate-500 opacity-0 transition hover:bg-signal-rose/15 hover:text-signal-rose group-hover:opacity-100"
                      title="Delete recording"
                    >
                      <Trash2 className="h-3 w-3" />
                    </button>
                  </div>
                ))}
                {history.length === 0 && (
                  <p className="text-[11px] text-steel/70">No recordings stored yet.</p>
                )}
              </div>
            </div>
          </div>

          {/* Main Dashboard Workspace */}
          <div className="lg:col-span-9">
            <div className="glass-panel relative min-h-[640px] rounded-2xl p-4 sm:p-6">
              {loading && (
                <div className="absolute inset-0 z-20 flex flex-col items-center justify-center rounded-2xl bg-obsidian-950/75 backdrop-blur-sm">
                  <Loader2 className="h-8 w-8 animate-spin text-signal-teal" />
                  <p className="mt-3 font-mono text-xs text-ivory">{loadingLabel}</p>
                </div>
              )}

              {!analysis ? (
                <div className="flex h-[560px] flex-col items-center justify-center text-center">
                  <Activity className="h-10 w-10 text-signal-teal/60" />
                  <h3 className="mt-4 text-lg font-semibold text-ivory">No ECG Loaded Yet</h3>
                  <p className="mt-2 max-w-sm text-xs text-steel">
                    Upload a CSV or WFDB recording, or select one of the six sample scenarios from
                    the left panel to inspect waveforms, oSDFT spectra, HRV metrics, and screening
                    output.
                  </p>
                </div>
              ) : (
                <div className="space-y-6">
                  {/* Screening Headline Banner */}
                  <div className="flex flex-col justify-between gap-4 border-b border-slate-800/80 pb-5 md:flex-row md:items-center">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-[11px] text-steel">
                          {analysis.metadata.filename}
                        </span>
                        {analysis.metadata.source_format === "mitbih" && (
                          <span className="rounded border border-signal-emerald/40 bg-signal-emerald/15 px-1.5 py-0.5 font-mono text-[10px] text-signal-emerald">
                            MIT-BIH Real ECG
                          </span>
                        )}
                        <span className="text-slate-700">•</span>
                        <span className="font-mono text-[11px] text-steel">
                          {analysis.metadata.fs} Hz · {analysis.metadata.duration_s.toFixed(1)} s ·{" "}
                          {analysis.metadata.sample_count.toLocaleString()} samples
                        </span>
                        {analysis.preprocessing.powerline_removed_hz && (
                          <span className="rounded border border-slate-700 bg-obsidian-850 px-1.5 py-0.5 font-mono text-[10px] text-signal-cyan">
                            Notch {analysis.preprocessing.powerline_removed_hz} Hz
                          </span>
                        )}
                      </div>
                      <h3 className="mt-2 text-xl font-semibold text-ivory">
                        {analysis.screening.primary_label}
                      </h3>
                      <p className="mt-1 text-xs text-steel">
                        {analysis.screening.findings[0]?.rationale}
                      </p>
                    </div>

                    <div
                      className={`shrink-0 rounded-xl border px-4 py-2.5 text-center ${badgeClasses(
                        analysis.screening.primary_code
                      )}`}
                    >
                      <p className="font-mono text-[10px] uppercase tracking-widest opacity-80">
                        Research Screening
                      </p>
                      <p className="mt-0.5 font-mono text-lg font-semibold">
                        {(analysis.screening.primary_confidence * 100).toFixed(0)}% conf.
                      </p>
                    </div>
                  </div>

                  {/* KPI Strip */}
                  <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
                    {[
                      {
                        label: "Mean Heart Rate",
                        tip: "Average heartbeats per minute. A typical resting adult heart rate is 60–100 bpm.",
                        value: analysis.hrv.mean_hr_bpm ? `${analysis.hrv.mean_hr_bpm}` : "—",
                        unit: "bpm",
                        accent: "text-signal-teal",
                      },
                      {
                        label: "Signal Quality",
                        tip: "SQI score from 0 to 100 showing how clean and trustworthy the ECG is. Scores below 50 pause rhythm screening.",
                        value: `${analysis.sqi.overall_score}`,
                        unit: `/100 · ${analysis.sqi.grade}`,
                        accent: analysis.sqi.is_reliable ? "text-signal-emerald" : "text-signal-rose",
                      },
                      {
                        label: "Estimated SNR",
                        tip: "Signal-to-Noise Ratio in decibels (dB). Higher means clearer heartbeats compared to background noise.",
                        value: `${analysis.noise.snr_db}`,
                        unit: `dB · ${analysis.noise.noise_level}`,
                        accent: "text-signal-cyan",
                      },
                      {
                        label: "Beats / Mean RR",
                        tip: "Total detected heartbeats and the average time gap (in milliseconds) between consecutive beats.",
                        value: `${analysis.hrv.beat_count}`,
                        unit: analysis.hrv.mean_rr_ms ? `beats · ${analysis.hrv.mean_rr_ms} ms` : "beats",
                        accent: "text-ivory",
                      },
                      {
                        label: "oSDFT Innovation",
                        tip: "Average prediction error of the observer-based Sliding DFT at each new sample — lower means smoother tracking.",
                        value: analysis.spectral.sdft_innovation_rms.toExponential(1),
                        unit: "RMS residual",
                        accent: "text-signal-violet",
                      },
                    ].map((kpi, idx) => (
                      <div
                        key={kpi.label}
                        className="rounded-xl border border-slate-800/80 bg-obsidian-950/60 p-3.5"
                      >
                        <p className="text-[11px] text-steel">
                          <InfoTip
                            text={kpi.tip}
                            align={idx === 0 ? "left" : idx === 4 ? "right" : "center"}
                          >
                            <span>{kpi.label}</span>
                          </InfoTip>
                        </p>
                        <p className={`mt-1 font-mono text-xl sm:text-2xl font-semibold tabular-nums ${kpi.accent}`}>
                          {kpi.value}
                        </p>
                        <p className="mt-0.5 font-mono text-[10px] text-steel/80">{kpi.unit}</p>
                      </div>
                    ))}
                  </div>

                  {/* Interactive View Tabs */}
                  <div className="flex flex-wrap gap-2 border-b border-slate-800/80 pb-3">
                    {[
                      { id: "waveform" as const, label: "ECG Waveform", icon: Waves },
                      { id: "spectrum" as const, label: "oSDFT vs FFT", icon: BarChart3 },
                      { id: "hrv" as const, label: "RR & HRV", icon: HeartPulse },
                      { id: "quality" as const, label: "Quality & Beat", icon: ShieldCheck },
                      { id: "compare" as const, label: "Compare", icon: ArrowLeftRight },
                    ].map((t) => (
                      <button
                        key={t.id}
                        type="button"
                        onClick={() => setTab(t.id)}
                        className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-medium transition ${
                          tab === t.id
                            ? "bg-signal-teal text-white shadow-sm dark:text-obsidian-950"
                            : "bg-obsidian-900/70 text-steel hover:bg-obsidian-800 hover:text-ivory"
                        }`}
                      >
                        <t.icon className="h-3.5 w-3.5" />
                        {t.label}
                      </button>
                    ))}
                  </div>

                  {/* Active Scientific Panel */}
                  <div>
                    {tab === "waveform" && (
                      <WaveformChart
                        analysis={analysis}
                        focusTimeSec={focusTimeSec}
                        onClearFocus={() => setFocusTimeSec(null)}
                        onReprocess={handleReprocess}
                        reprocessing={reprocessing}
                      />
                    )}
                    {tab === "spectrum" && <SpectrumChart analysis={analysis} />}
                    {tab === "hrv" && (
                      <HRVPanel analysis={analysis} onJumpToBeat={handleJumpToBeat} />
                    )}
                    {tab === "quality" && <QualityMorphologyPanel analysis={analysis} />}
                    {tab === "compare" && (
                      <ComparePanel history={history} activeId={analysis.id} />
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>

      <LearnECGModal open={learnOpen} onClose={() => setLearnOpen(false)} />
    </section>
  );
};
