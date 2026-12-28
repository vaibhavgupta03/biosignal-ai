export interface HealthResponse {
  status: string;
  app_name: string;
  version: string;
  disclaimer: string;
}

export interface SampleInfo {
  id: string;
  title: string;
  description: string;
  fs: number;
  duration_s: number;
  expected_pattern: string;
  is_real_dataset?: boolean;
  dataset_source?: string | null;
}

export interface AnalysisSummary {
  id: string;
  created_at: string;
  filename: string;
  lead_name: string;
  fs: number;
  duration_s: number;
  mean_hr_bpm: number | null;
  sqi_score: number;
  sqi_grade: string;
  primary_code: string;
  primary_label: string;
}

export interface ScreeningFinding {
  code: string;
  label: string;
  confidence: number;
  severity: "INFO" | "REVIEW" | "HIGH_ARTIFACT";
  rationale: string;
}

export interface ECGAnalysis {
  id: string;
  created_at: string;
  metadata: {
    filename: string;
    lead_name: string;
    fs: number;
    inferred_fs: boolean;
    sample_count: number;
    duration_s: number;
    nan_interpolated_count: number;
    preview_points: number;
    available_columns?: string[];
    sample_scenario?: string;
    expected_pattern?: string;
    source_format?: "csv" | "wfdb" | "sample" | "mitbih";
    can_reprocess?: boolean;
    dataset_source?: string | null;
  };
  preprocessing: {
    bandpass_low_hz: number;
    bandpass_high_hz: number;
    powerline_removed_hz: number | null;
    applied_steps: string[];
  };
  waveforms: {
    time_s: number[];
    raw: number[];
    baseline: number[];
    cleaned: number[];
    qrs_band: number[];
  };
  spectral: {
    freqs_hz: number[];
    fft_amplitude: number[];
    sdft_amplitude: number[];
    welch_freqs_hz: number[];
    welch_psd: number[];
    dominant_freq_hz: number;
    spectral_centroid_hz: number;
    spectral_entropy: number;
    band_power_ratios: Record<string, number>;
    powerline_50_ratio: number;
    powerline_60_ratio: number;
    sdft_freqs_tracked: number[];
    sdft_time_s: number[];
    sdft_band_envelope: Record<string, number[]>;
    sdft_innovation_rms: number;
  };
  noise: {
    snr_db: number;
    baseline_wander_ratio: number;
    powerline_ratio: number;
    powerline_freq_hz: number | null;
    emg_high_freq_ratio: number;
    flatline_ratio: number;
    clipping_ratio: number;
    motion_burst_ratio: number;
    raw_rms: number;
    noise_rms: number;
    noise_level: "LOW" | "MODERATE" | "HIGH" | "SEVERE";
    warnings: string[];
  };
  rpeaks: {
    detector_name: string;
    indices: number[];
    times_s: number[];
    amplitudes: number[];
    secondary_times_s?: number[];
    secondary_amplitudes?: number[];
    reference_times_s?: number[] | null;
    reference_amplitudes?: number[] | null;
    validation?: {
      tp: number;
      fp: number;
      fn: number;
      sensitivity_pct: number;
      precision_pct: number;
      f1_pct: number;
      mean_timing_err_ms: number | null;
      tolerance_ms: number;
      reference_beat_count: number;
      detected_beat_count: number;
    } | null;
    polarity_inverted: boolean;
    mean_beat_correlation: number;
    qrs_width_ms_est: number;
    median_beat_time_ms: number[];
    median_beat_voltage: number[];
  };
  hrv: {
    beat_count: number;
    mean_hr_bpm: number | null;
    median_hr_bpm: number | null;
    min_hr_bpm: number | null;
    max_hr_bpm: number | null;
    hr_std_bpm: number | null;
    rr_raw_ms: number[];
    rr_clean_ms: number[];
    rr_times_s: number[];
    hr_series_bpm: number[];
    outlier_rr_count: number;
    outlier_rr_ratio: number;
    mean_rr_ms: number | null;
    sdnn_ms: number | null;
    rmssd_ms: number | null;
    pnn50_pct: number | null;
    pnn20_pct: number | null;
    cv_rr: number | null;
    sd1_ms: number | null;
    sd2_ms: number | null;
    sd1_sd2_ratio: number | null;
    freq_domain_valid: boolean;
    vlf_power: number | null;
    lf_power: number | null;
    hf_power: number | null;
    lf_hf_ratio: number | null;
  };
  sqi: {
    overall_score: number;
    grade: "EXCELLENT" | "GOOD" | "FAIR" | "POOR" | "UNUSABLE";
    is_reliable: boolean;
    b_sqi: number;
    p_sqi: number;
    bas_sqi: number;
    k_sqi: number;
    s_sqi: number;
    morph_sqi: number;
    reasons: string[];
  };
  features: Record<string, number>;
  lpc_stress?: {
    lpc_order: number;
    lpc_coeffs: number[];
    prediction_error_ratio: number;
    stress_index: number | null;
    stress_level: "LOW" | "MODERATE" | "ELEVATED" | "INCONCLUSIVE";
    method: string;
    note: string;
  };
  screening: {
    primary_label: string;
    primary_code: string;
    primary_confidence: number;
    reliability_gated: boolean;
    model_version: string;
    disclaimer: string;
    findings: ScreeningFinding[];
  };
}

export interface EstimatorMetrics {
  name: string;
  stage: string;
  complexity_per_sample: string;
  bins_updated: string;
  pole_location: string;
  rmse_vs_fft: number;
  max_error_vs_fft: number;
  drift_float32_end_err: number | null;
  total_time_ms: number;
  latency_us_per_sample: number;
  throughput_samples_per_sec: number;
  notes: string;
}

export interface BenchmarkReport {
  n_samples: number;
  n_window: number;
  fs: number;
  sparse_k: number;
  metrics: EstimatorMetrics[];
  error_trace_indices: number[];
  classic_error_trace: number[];
  real_res_error_trace: number[];
  damped_error_trace: number[];
  observer_error_trace: number[];
  hermitian_error_trace: number[];
  mod_osdft_error_trace: number[];
}

export interface BenchmarkRequest {
  fs: number;
  n_window: number;
  n_samples: number;
  damping: number;
  sparse_freqs?: number[];
}

export interface UploadOptions {
  fs?: number;
  column?: string;
  low_hz?: number;
  high_hz?: number;
  powerline_freq?: number;
  auto_detect_powerline?: boolean;
}

export interface ReprocessOptions {
  low_hz: number;
  high_hz: number;
  powerline_freq?: number | null;
  auto_detect_powerline?: boolean;
  lead_name?: string;
}

export interface ComparisonEntry {
  id: string;
  filename: string;
  lead_name: string;
  fs: number;
  duration_s: number;
  mean_hr_bpm: number | null;
  mean_rr_ms: number | null;
  sdnn_ms: number | null;
  rmssd_ms: number | null;
  pnn50_pct: number | null;
  cv_rr: number | null;
  sqi_score: number;
  sqi_grade: string;
  snr_db: number;
  dominant_freq_hz: number;
  primary_label: string;
  primary_code: string;
  stress_index: number | null;
  stress_level: string | null;
  band_power_ratios: Record<string, number>;
}

export interface ComparisonResponse {
  recording_a: ComparisonEntry;
  recording_b: ComparisonEntry;
  deltas: {
    mean_hr_bpm: number | null;
    sdnn_ms: number | null;
    rmssd_ms: number | null;
    sqi_score: number | null;
    snr_db: number | null;
    dominant_freq_hz: number | null;
    stress_index: number | null;
  };
}

export interface ComparisonLabRow {
  name: string;
  family: string;
  bins_per_sample: number;
  real_mults_formula: string;
  real_adds_formula: string;
  delay_line_words: string;
  comb_filter_required: boolean;
  freq_err_hz: number;
  mag_rmse: number;
  mag_err_pct: number;
  phase_err_deg: number;
  latency_us: number;
  throughput_ksps: number;
  f32_drift_end: number | null;
  notes: string;
}

export interface ComparisonLabReport {
  fs: number;
  n_window: number;
  n_samples: number;
  damping: number;
  test_freq_hz: number;
  step_from_hz: number;
  step_to_hz: number;
  summary_table: ComparisonLabRow[];
  step_indices: number[];
  step_classic_err: number[];
  step_damped_err: number[];
  step_osdft_err: number[];
  step_osdft_hs_err: number[];
  snr_levels_db: number[];
  noise_fft: number[];
  noise_classic: number[];
  noise_damped: number[];
  noise_osdft_hs: number[];
  cost_n_values: number[];
  cost_fft_ops: number[];
  cost_sdft_ops: number[];
  cost_osdft_full_ops: number[];
  cost_osdft_hs_ops: number[];
}

export interface ValidationRecordSummary {
  id: string;
  title: string;
  lead: string;
  duration_s: number;
  hr_bpm: number | null;
  sqi_score: number;
  sqi_grade: string;
  screening: string;
  tp: number;
  fp: number;
  fn: number;
  sensitivity_pct: number;
  precision_pct: number;
  f1_pct: number;
  mean_timing_err_ms: number | null;
  tolerance_ms: number;
  reference_beat_count: number;
  detected_beat_count: number;
}

export interface ValidationSummaryResponse {
  dataset: string;
  tolerance_ms: number;
  records: ValidationRecordSummary[];
  aggregate: {
    total_records: number;
    tp: number;
    fp: number;
    fn: number;
    sensitivity_pct: number;
    precision_pct: number;
    f1_pct: number;
  };
}
