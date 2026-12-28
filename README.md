# BioSignal AI — ECG Analysis & Spectral Benchmarking Platform

Created by **Vaibhav Gupta** (`vaibhav_g2@ee.iitr.ac.in` · `vaibhaviitr09@gmail.com`) — M.Tech. Advanced Instrumentation & Artificial Intelligence, Dept. of Electrical Engineering, **IIT Roorkee**.

**Live Demo:** https://biosignal-ai.vercel.app · **License:** [MIT](LICENSE) · **Citation:** [CITATION.cff](CITATION.cff)

> **RESEARCH & TEACHING USE ONLY** — BioSignal AI is an open-source academic engineering platform. It is **NOT** a medical device and must **NOT** be used for clinical diagnosis, triage, or treatment decisions.

---

## Key Capabilities
- **ECG Signal Processing & Quality Gating:** Dual-median baseline wander removal, automatic 50/60 Hz powerline notch (+ 2nd harmonic), zero-phase `0.5–40 Hz` bandpass, noise/artifact metrics (SNR, BW, PLI, EMG, clipping, flatline), and composite `0–100` SQI gate.
- **R-Peak Detection, HRV & Feature Extraction:** Pan-Tompkins QRS detection with local refinement and secondary detector overlay, time-domain / Poincaré / frequency-domain HRV (gated to ≥30 s), median beat template, and 22 ML-ready features exported as CSV/JSON/MD/PDF.
- **Recursive Spectral Benchmarking Lab (`FFT vs SDFT vs oSDFT`):** 6-dimension evaluation comparing Block FFT, Classic/Damped/Real-Resonator/Modulated SDFT, and Resonator/Modulator **oSDFT** (with Hermitian symmetry `N/2 + 1` bins and zero comb delay line) across frequency/magnitude/phase error, step response, noise sensitivity, `float32` drift, real ops scaling, and latency.
- **Built-in Real PhysioNet Demos:** One-click analysis of bundled **MIT-BIH Arrhythmia Database** excerpts (`#100`, `#208`, `#201`) with cardiologist reference beat overlays and live AAMI EC57 (`±150 ms`) metrics.

---

## Validation Highlights (Reproducible)
Full report with figures and honest failure analysis: **[docs/VALIDATION_REPORT.md](docs/VALIDATION_REPORT.md)** · **[docs/BioSignal_AI_Validation_Report.pdf](docs/BioSignal_AI_Validation_Report.pdf)**

| Benchmark | Result | Notes |
| :--- | :--- | :--- |
| **12 real MIT-BIH records** (`24 min`, `1,920` annotated beats, `±150 ms`) | **Sens 97.60% · Prec 100.00% · F1 98.79%** (`TP=1874, FP=0, FN=46`) | 11/12 records scored `99.64%–100%` F1; `#208` missed `42` wide ventricular (`V`) beats (`88.71%` F1, 0 FP) |
| **Real MIT-BIH `nstdb`** (`bw`, `em`, `ma` on `#100`, `+18` to `-6 dB`) | `bw`: **100%** F1 down to `-6 dB` · `em`: **96.1%** · `ma`: **95.4%** | SQI scored post-filtering (`75.8–92.0`); pre-filter artifact penalties planned for SQI v2 |
| **6D Spectral Lab** (`N=128`, `M=2000`, `float32` drift) | `Modulator oSDFT (HS)`: **`1.34e-06`** drift vs `Damped SDFT`: **`3.08e-01`** | Zero comb delay line, `N/2 + 1` unique bins via Hermitian symmetry |

---

## Lab Quick-Start (Local Setup & Reproducibility)

```powershell
git clone https://github.com/vaibhavgupta03/biosignal-ai.git
cd biosignal-ai

# 1. Create virtual environment & install dev/validation dependencies
python -m venv .venv
.\.venv\Scripts\pip install -r requirements-dev.txt

# 2. Run automated test suite (26 tests)
.\.venv\Scripts\pytest.exe -q

# 3. Reproduce MIT-BIH (12 records) + NSTDB + 6D spectral validation report & PDF
.\.venv\Scripts\python.exe scripts\run_lab_validation.py

# 4. Run FastAPI backend locally (docs at http://localhost:8000/docs)
.\.venv\Scripts\uvicorn.exe backend.main:app --reload --port 8000
```

To run the React/Vite frontend locally:
```powershell
cd frontend
npm install
npm run dev
```

---

## Key API Endpoints

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health and disclaimer |
| `GET` | `/api/config` | Default Layer 1 DSP & upload limits |
| `POST` | `/api/analyze` | Upload single or multi-lead ECG CSV |
| `POST` | `/api/analyze/wfdb` | Upload PhysioNet WFDB pair (`hea_file`, `dat_file`, optional `lead`) |
| `POST` | `/api/recordings/{id}/reprocess` | Live filter tuner & multi-lead switch on cached raw signal |
| `GET` | `/api/recordings/compare?id_a=...&id_b=...` | Side-by-side metric comparison and deltas |
| `GET` | `/api/recordings/{id}/report?fmt=pdf\|md\|csv\|features_csv\|json` | Download formatted analysis or 22-feature CSV report |
| `GET` | `/api/samples` | List bundled MIT-BIH real & synthetic ECG scenarios |
| `POST` | `/api/samples/{sample_id}/analyze` | Analyze a bundled sample recording |
| `GET` | `/api/validation/summary` | Aggregate MIT-BIH validation metrics for bundled samples |
| `POST` | `/api/sdft/benchmark` | Run 8-estimator accuracy/stability/latency benchmark |
| `POST` | `/api/sdft/comparison-lab` | Run 6-dimension FFT vs SDFT vs oSDFT evaluation |

---

## Deployment
Hosted as a single free-tier **Vercel Services** project (`vercel.json` serves the Vite SPA frontend and FastAPI Python backend from `api/index.py` under one HTTPS origin: https://biosignal-ai.vercel.app).

## Datasets & References
- Moody GB, Mark RG. *The impact of the MIT-BIH Arrhythmia Database.* IEEE Eng Med Biol. 2001;20(3):45–50.
- Moody GB, Muldrow WE, Mark RG. *A noise stress test for arrhythmia detectors.* Computers in Cardiology. 1984;11:381–384.
- Plesznik P, Kollár Z, Park D. *FPGA Realization of the Observer-Based Sliding DFT.* IEEE Access. 2022;10:29432–29442.
- Lyons R, Howard C. *Improvements to the Sliding Discrete Fourier Transform Algorithm.* IEEE Signal Process. Mag. 2021.
- Tyagi T, Sumathi P. *Comprehensive Performance Evaluation of Computationally Efficient DFTs for Frequency Estimation.* IEEE TIM. 2020;69(5):2155–2163.
