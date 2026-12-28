"""FastAPI application entrypoint for BioSignal AI backend."""

import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure matplotlib has a writable config/font cache on serverless platforms
if os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
    os.environ.setdefault("MPLCONFIGDIR", "/tmp/matplotlib")

from .api import routes_analysis, routes_health, routes_reports, routes_samples, routes_sdft
from .config import SAMPLES_DIR, settings
from .core.io.synthetic import save_sample_csvs


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure built-in sample CSV files exist on startup when filesystem is writable
    if not os.getenv("VERCEL") and not any(SAMPLES_DIR.glob("*.csv")):
        try:
            save_sample_csvs(SAMPLES_DIR)
        except OSError:
            pass
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    description=(
        "ECG Analysis backend built on a Hermitian-symmetric Observer-Based Sliding DFT (oSDFT) "
        "signal-processing engine. " + settings.disclaimer
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_health.router, prefix=settings.api_prefix)
app.include_router(routes_analysis.router, prefix=settings.api_prefix)
app.include_router(routes_sdft.router, prefix=settings.api_prefix)
app.include_router(routes_samples.router, prefix=settings.api_prefix)
app.include_router(routes_reports.router, prefix=settings.api_prefix)


@app.get("/")
def root() -> dict:
    return {
        "service": settings.app_name,
        "version": settings.version,
        "docs": "/docs",
        "health": f"{settings.api_prefix}/health",
        "disclaimer": settings.disclaimer,
    }
