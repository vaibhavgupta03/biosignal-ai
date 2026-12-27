"""Application configuration and default DSP/ECG parameters."""

from __future__ import annotations

import os
from pathlib import Path
from pydantic import BaseModel, Field


BASE_DIR = Path(__file__).resolve().parent.parent
SAMPLES_DIR = BASE_DIR / "data" / "samples"

# On serverless runtimes (e.g. Vercel), the project filesystem is read-only except /tmp.
_is_serverless = bool(os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"))
DATA_DIR = Path("/tmp/biosignal_data") if _is_serverless else (BASE_DIR / "data")
REPORTS_DIR = DATA_DIR / "reports"
RAW_SIGNALS_DIR = DATA_DIR / "raw_signals"
DB_PATH = DATA_DIR / "biosignal_ai.sqlite3"

for _dir in (DATA_DIR, REPORTS_DIR, RAW_SIGNALS_DIR):
    _dir.mkdir(parents=True, exist_ok=True)
if not _is_serverless:
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)


class DSPConfig(BaseModel):
    """Default parameters for Layer 1 signal-processing engine."""

    default_fs: float = Field(default=360.0, gt=0, description="Default sampling rate (Hz), MIT-BIH standard.")
    powerline_freq: float = Field(default=50.0, description="Mains power-line frequency (50.0 or 60.0 Hz).")
    auto_detect_powerline: bool = Field(default=True, description="Automatically detect 50 Hz vs 60 Hz interference.")
    notch_q: float = Field(default=30.0, gt=0, description="Quality factor for IIR notch filter.")
    bandpass_low_hz: float = Field(default=0.5, gt=0, description="High-pass cutoff to remove baseline wander.")
    bandpass_high_hz: float = Field(default=40.0, gt=0, description="Low-pass cutoff for diagnostic-band ECG.")
    sdft_window_sec: float = Field(default=2.0, gt=0.25, description="Default SDFT window duration in seconds.")
    sdft_damping: float = Field(default=0.9995, gt=0.9, lt=1.0, description="Pole radius for damped SDFT.")
    observer_gain_scale: float = Field(default=1.0, gt=0.0, le=1.0, description="oSDFT innovation gain scale.")
    sdft_tracked_freqs: list[float] = Field(
        default_factory=lambda: [0.25, 0.5, 1.0, 1.5, 2.0, 5.0, 8.0, 10.0, 12.0, 15.0, 20.0, 30.0, 40.0, 50.0, 60.0],
        description="Default ECG-relevant frequency bins tracked by selective oSDFT (Hz).",
    )


class AppSettings(BaseModel):
    """Top-level BioSignal AI backend configuration."""

    app_name: str = "BioSignal AI Backend"
    version: str = "0.1.0"
    api_prefix: str = "/api"
    max_upload_bytes: int = 25 * 1024 * 1024  # 25 MB CSV limit
    max_preview_points: int = 2000  # Downsampled waveform points returned to UI by default
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:5173",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:5173",
        ]
    )
    disclaimer: str = (
        "RESEARCH SCREENING ONLY — BioSignal AI is an experimental engineering "
        "and research tool. It is NOT a medical device and must NOT be used for "
        "clinical diagnosis, triage, or treatment decisions."
    )
    dsp: DSPConfig = Field(default_factory=DSPConfig)


settings = AppSettings()
