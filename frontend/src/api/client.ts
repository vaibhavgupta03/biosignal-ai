import type {
  AnalysisSummary,
  BenchmarkReport,
  BenchmarkRequest,
  ComparisonLabReport,
  ComparisonResponse,
  ECGAnalysis,
  HealthResponse,
  ReprocessOptions,
  SampleInfo,
  UploadOptions,
  ValidationSummaryResponse,
} from "../types/biosignal";

const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) || "";

async function handleJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = String(body.detail);
    } catch {
      // ignore non-json errors
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  async health(): Promise<HealthResponse> {
    const res = await fetch(`${API_BASE}/api/health`);
    return handleJson<HealthResponse>(res);
  },

  async listSamples(): Promise<SampleInfo[]> {
    const res = await fetch(`${API_BASE}/api/samples`);
    return handleJson<SampleInfo[]>(res);
  },

  async analyzeSample(sampleId: string): Promise<ECGAnalysis> {
    const res = await fetch(`${API_BASE}/api/samples/${encodeURIComponent(sampleId)}/analyze`, {
      method: "POST",
    });
    return handleJson<ECGAnalysis>(res);
  },

  async analyzeUpload(file: File, options: UploadOptions = {}): Promise<ECGAnalysis> {
    const form = new FormData();
    form.append("file", file);
    if (options.fs !== undefined && Number.isFinite(options.fs) && options.fs > 0) {
      form.append("fs", String(options.fs));
    }
    if (options.column) form.append("column", options.column);
    if (options.low_hz !== undefined) form.append("low_hz", String(options.low_hz));
    if (options.high_hz !== undefined) form.append("high_hz", String(options.high_hz));
    if (options.powerline_freq !== undefined) {
      form.append("powerline_freq", String(options.powerline_freq));
    }
    if (options.auto_detect_powerline !== undefined) {
      form.append("auto_detect_powerline", String(options.auto_detect_powerline));
    }
    const res = await fetch(`${API_BASE}/api/analyze`, { method: "POST", body: form });
    return handleJson<ECGAnalysis>(res);
  },

  async listRecordings(limit = 25): Promise<AnalysisSummary[]> {
    const res = await fetch(`${API_BASE}/api/recordings?limit=${limit}`);
    return handleJson<AnalysisSummary[]>(res);
  },

  async getRecording(id: string): Promise<ECGAnalysis> {
    const res = await fetch(`${API_BASE}/api/recordings/${encodeURIComponent(id)}`);
    return handleJson<ECGAnalysis>(res);
  },

  async deleteRecording(id: string): Promise<{ deleted: boolean; id: string }> {
    const res = await fetch(`${API_BASE}/api/recordings/${encodeURIComponent(id)}`, {
      method: "DELETE",
    });
    return handleJson(res);
  },

  async analyzeWFDB(
    heaFile: File,
    datFile: File,
    options: UploadOptions = {}
  ): Promise<ECGAnalysis> {
    const form = new FormData();
    form.append("hea_file", heaFile);
    form.append("dat_file", datFile);
    if (options.column) form.append("lead", options.column);
    if (options.low_hz !== undefined) form.append("low_hz", String(options.low_hz));
    if (options.high_hz !== undefined) form.append("high_hz", String(options.high_hz));
    if (options.auto_detect_powerline !== undefined) {
      form.append("auto_detect_powerline", String(options.auto_detect_powerline));
    }
    const res = await fetch(`${API_BASE}/api/analyze/wfdb`, { method: "POST", body: form });
    return handleJson<ECGAnalysis>(res);
  },

  async reprocessRecording(id: string, opts: ReprocessOptions): Promise<ECGAnalysis> {
    const res = await fetch(`${API_BASE}/api/recordings/${encodeURIComponent(id)}/reprocess`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(opts),
    });
    return handleJson<ECGAnalysis>(res);
  },

  async compareRecordings(idA: string, idB: string): Promise<ComparisonResponse> {
    const params = new URLSearchParams({ id_a: idA, id_b: idB });
    const res = await fetch(`${API_BASE}/api/recordings/compare?${params.toString()}`);
    return handleJson<ComparisonResponse>(res);
  },

  async runBenchmark(req: BenchmarkRequest): Promise<BenchmarkReport> {
    const res = await fetch(`${API_BASE}/api/sdft/benchmark`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(req),
    });
    return handleJson<BenchmarkReport>(res);
  },

  async runComparisonLab(req: BenchmarkRequest): Promise<ComparisonLabReport> {
    const res = await fetch(`${API_BASE}/api/sdft/comparison-lab`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(req),
    });
    return handleJson<ComparisonLabReport>(res);
  },

  async getValidationSummary(): Promise<ValidationSummaryResponse> {
    const res = await fetch(`${API_BASE}/api/validation/summary`);
    return handleJson<ValidationSummaryResponse>(res);
  },

  reportUrl(id: string, fmt: "pdf" | "md" | "csv" | "features_csv" | "json"): string {
    return `${API_BASE}/api/recordings/${encodeURIComponent(id)}/report?fmt=${fmt}`;
  },
};
