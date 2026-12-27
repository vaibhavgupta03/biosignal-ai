# BioSignal AI — Spectral & Cardiac Intelligence (SDFT → oSDFT + ECG Analysis)

Created by **Vaibhav Gupta** (`vaibhav_g2@ee.iitr.ac.in` · `vaibhaviitr09@gmail.com`) — M.Tech. Advanced Instrumentation & Artificial Intelligence, IIT Roorkee.

> **RESEARCH SCREENING ONLY** — BioSignal AI is an experimental engineering and research tool. It is **NOT** a medical device and must **NOT** be used for clinical diagnosis, triage, or treatment decisions.

## Architecture (SDFT → oSDFT Evolution)

```mermaid
flowchart TD
    A["ECG CSV Upload"] --> B["Preprocessing (DC, Baseline Wander, 50/60 Hz Notch, 0.5–40 Hz Bandpass)"]
    B --> C["Noise & Artifact Analysis (SNR, BW, PLI, EMG, Clipping, Flatline)"]
    B --> D["Layer 1: Recursive Prediction–Correction DSP (SDFT → oSDFT Hermitian N/2+1)"]
    D --> E["Feature Extraction (Spectral + Time + Morphological + HRV)"]
    C --> E
    B --> F["Layer 2: R-Peak Detection (Pan-Tompkins + Refinement)"]
    F --> G["Heart Rate & RR / HRV Analysis"]
    G --> E
    E --> H["Signal Quality Assessment (SQI 0–100 Gate)"]
    H --> I["Layer 3: Quality-Gated Research Pattern Screening"]
    I --> J["FastAPI REST Backend + SQLite + PDF/MD/CSV/JSON Reports"]
```

## Quick Start

```powershell
cd "C:\Users\Vaibhav's Acer\.gemini\antigravity\scratch\biosignal-ai"

# Run automated backend tests
.\.venv\Scripts\pytest.exe -v

# Start FastAPI backend server
.\.venv\Scripts\uvicorn.exe backend.main:app --reload --port 8000
```

Interactive OpenAPI docs will be available at `http://localhost:8000/docs`.

## Key API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health and disclaimer |
| `GET` | `/api/config` | Default Layer 1 DSP & upload limits |
| `POST` | `/api/analyze` | Upload single or multi-lead ECG CSV (`file`, optional `fs`, `column`, filter params) |
| `POST` | `/api/analyze/wfdb` | Upload PhysioNet WFDB pair (`hea_file`, `dat_file`, optional `lead`) |
| `POST` | `/api/recordings/{id}/reprocess` | Live filter tuner & multi-lead switch on cached raw signal |
| `GET` | `/api/recordings/compare?id_a=...&id_b=...` | Side-by-side metric comparison and deltas |
| `GET` | `/api/recordings` | List saved analysis summaries from SQLite |
| `GET` | `/api/recordings/{id}` | Retrieve full analysis payload (including LPC+HRV features) |
| `DELETE` | `/api/recordings/{id}` | Delete a stored analysis and its cached raw signal |
| `GET` | `/api/recordings/{id}/report?fmt=pdf\|md\|csv\|json` | Download formatted report |
| `GET` | `/api/samples` | List 6 built-in synthetic ECG research scenarios |
| `POST` | `/api/samples/{sample_id}/analyze` | Generate & analyze a sample ECG |
| `POST` | `/api/sdft/benchmark` | Run FFT vs SDFT vs oSDFT accuracy/stability/latency benchmark |
| `POST` | `/api/sdft/compare` | Compare final-window spectra across estimators on a custom signal |

## Public Deployment (Vercel + Render)
1. **Backend (Render):** Push repo to GitHub → New Blueprint using `render.yaml` (`backend/Dockerfile`).
2. **Frontend (Vercel):** Import `frontend/` on Vercel, replace `YOUR-BACKEND-URL.onrender.com` in `frontend/vercel.json` with your live Render URL (or set `VITE_API_BASE`), and deploy.
