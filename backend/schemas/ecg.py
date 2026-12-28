"""Request and summary response schemas for BioSignal AI REST API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    app_name: str
    version: str
    disclaimer: str


class AnalysisSummary(BaseModel):
    id: str
    created_at: str
    filename: str
    lead_name: str
    fs: float
    duration_s: float
    mean_hr_bpm: float | None = None
    sqi_score: float
    sqi_grade: str
    primary_code: str
    primary_label: str


class SampleInfo(BaseModel):
    id: str
    title: str
    description: str
    fs: float
    duration_s: float
    expected_pattern: str
    is_real_dataset: bool = False
    dataset_source: str | None = None


class BenchmarkRequest(BaseModel):
    fs: float = Field(default=360.0, gt=20.0, le=2000.0)
    n_window: int = Field(default=128, ge=16, le=512)
    n_samples: int = Field(default=2000, ge=256, le=10000)
    damping: float = Field(default=0.9995, gt=0.9, lt=1.0)
    sparse_freqs: list[float] = Field(default_factory=lambda: [0.5, 1.2, 8.0, 15.0, 50.0])


class SDFTCompareRequest(BaseModel):
    signal: list[float] = Field(..., min_length=32, max_length=20000)
    fs: float = Field(default=360.0, gt=0)
    n_window: int = Field(default=128, ge=16, le=512)
    gain_scale: float = Field(default=1.0, gt=0.0, le=1.0)
    apply_hann: bool = False
    damping: float = Field(default=0.9995, gt=0.9, lt=1.0)


class ReprocessRequest(BaseModel):
    low_hz: float = Field(default=0.5, gt=0.05, lt=20.0)
    high_hz: float = Field(default=40.0, gt=5.0, le=200.0)
    powerline_freq: float | None = Field(default=None)
    auto_detect_powerline: bool = Field(default=True)
    lead_name: str | None = Field(default=None)
