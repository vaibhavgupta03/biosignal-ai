# BioSignal AI — Lab Validation & Benchmarking Report

**Author:** Vaibhav Gupta (`vaibhav_g2@ee.iitr.ac.in`), M.Tech. Advanced Instrumentation & AI, IIT Roorkee  
**Live Platform:** https://biosignal-ai.vercel.app  
**Repository:** https://github.com/vaibhavgupta03/biosignal-ai  

> **Scope Notice:** Academic research & teaching platform only — **not** a medical device or clinical diagnostic tool.

## 1. Real MIT-BIH Arrhythmia Database Validation (12 Records · 24 Min ECG)
- **Aggregate (AAMI EC57 ±150 ms):** **1920** cardiologist-annotated beats across 12 records → **TP=1874, FP=0, FN=46**, **Sensitivity = 97.6%**, **Precision = 100.0%**, **F1 = 98.79%**.

| Record | Rhythm / Characteristics | Ref Beats | TP / FP / FN | Sens. | Prec. | F1 | Avg Err | SQI | Missed Symbols |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `#100` | Normal sinus / occasional PAC | 148 | 148/0/0 | 100.0% | 100.0% | **100.0%** | 0.36 ms | 92.0 | — |
| `#101` | Normal sinus / baseline shift | 140 | 140/0/0 | 100.0% | 100.0% | **100.0%** | 1.33 ms | 90.8 | — |
| `#103` | Normal sinus / high amplitude | 140 | 140/0/0 | 100.0% | 100.0% | **100.0%** | 0.83 ms | 84.4 | — |
| `#105` | Sinus + heavy artifact/noise | 166 | 166/0/0 | 100.0% | 100.0% | **100.0%** | 1.71 ms | 99.8 | — |
| `#109` | Left bundle branch block (LBBB) | 176 | 175/0/1 | 99.43% | 100.0% | **99.72%** | 3.57 ms | 92.7 | L:1 |
| `#111` | LBBB + baseline wander | 138 | 137/0/1 | 99.28% | 100.0% | **99.64%** | 2.82 ms | 88.4 | L:1 |
| `#118` | Right bundle branch block (RBBB) | 147 | 146/0/1 | 99.32% | 100.0% | **99.66%** | 4.39 ms | 94.6 | R:1 |
| `#119` | Sinus + frequent PVCs (trigeminy) | 130 | 130/0/0 | 100.0% | 100.0% | **100.0%** | 1.75 ms | 94.4 | — |
| `#200` | Multiform PVCs / bigeminy | 169 | 169/0/0 | 100.0% | 100.0% | **100.0%** | 4.24 ms | 91.6 | — |
| `#201` | Atrial fibrillation / irregular | 178 | 177/0/1 | 99.44% | 100.0% | **99.72%** | 1.84 ms | 99.5 | N:1 |
| `#208` | Ventricular ectopy / fusion / PVCs | 207 | 165/0/42 | 79.71% | 100.0% | **88.71%** | 2.51 ms | 89.6 | V:42 |
| `#212` | RBBB + sinus arrhythmia | 181 | 181/0/0 | 100.0% | 100.0% | **100.0%** | 0.98 ms | 92.4 | — |

### Honest Failure Analysis — Record `#208`
Record `#208` contains multiform ventricular ectopic (`V`) and fusion (`F`) beats with wide, lower-slope QRS complexes. Missed beats by annotation symbol: **`{'V': 42}`** (first missed beat at `2.37 s`).
![MIT-BIH 12 Records](figures/mitbih_12_records.png)
![MIT-BIH 208 Error Case](figures/mitbih_208_error_case.png)

## 2. Real Noise Stress Test (`nstdb`: `bw`, `em`, `ma` on Record `#100`)
| Noise Type | +18 dB (F1 / SQI) | +12 dB (F1 / SQI) | +6 dB (F1 / SQI) | 0 dB (F1 / SQI) | -6 dB (F1 / SQI) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Baseline Wander (`bw`) | 100.0% / 92.0 | 100.0% / 92.0 | 100.0% / 91.9 | 100.0% / 91.7 | 100.0% / 90.8 |
| Muscle Artifact (`em`) | 100.0% / 91.6 | 100.0% / 91.3 | 100.0% / 90.4 | 100.0% / 87.6 | 96.1% / 86.6 |
| Electrode Motion (`ma`) | 100.0% / 91.8 | 100.0% / 91.3 | 100.0% / 87.8 | 99.33% / 83.7 | 95.42% / 75.8 |

*Note on SQI behavior:* Even at `-6 dB` input SNR, SQI stays high (`75.8–86.6`) because SQI is currently scored after dual-median baseline removal and `0.5–40 Hz` bandpass filtering. While this reflects strong denoising of `bw` (still `100%` F1 at `-6 dB`), incorporating **pre-filter** noise-ratio/motion metrics is planned for SQI v2 so severe in-band electrode motion (`ma`) and EMG (`em`) lower the reliability grade more aggressively.

![NSTDB Noise Robustness](figures/nstdb_noise_robustness.png)

## 3. 6-Dimension Spectral Comparison (`FFT vs SDFT vs oSDFT`, `N=128`, `M=2000`)
| Estimator | Family | Delay Line | Real Ops | Freq Err | Mag Err | Phase Err | Float32 Drift | Latency |
| :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| Block FFT (Reference) | `FFT` | N (128) | ~2N log₂N / ~3N log₂N | 0.0427 Hz | 0.000% | 0.000° | `—` | 7.67 µs |
| Classic SDFT | `SDFT` | N (128) | 4N / 4N | 0.0427 Hz | 0.000% | 0.000° | `1.06e-04` | 3.31 µs |
| Real-Resonator SDFT | `SDFT` | N (128) | 4N / 6N | 0.0427 Hz | 0.000% | 0.000° | `2.66e-03` | 5.96 µs |
| Damped SDFT (r=0.9995) | `SDFT` | N (128) | 4N + 1 / 4N | 0.0447 Hz | 3.258% | 1.399° | `3.08e-01` | 3.28 µs |
| Modulated SDFT (mSDFT) | `SDFT` | N (128) | 8N / 6N | 0.0427 Hz | 0.000% | 0.000° | `5.08e-06` | 4.33 µs |
| Resonator oSDFT (Full) | `oSDFT` | 0 (no comb) | 4N / 6N - 1 | 0.0427 Hz | 0.000% | 0.000° | `6.91e-06` | 5.12 µs |
| Resonator oSDFT (Hermitian) | `oSDFT-HS` | 0 (no comb) | 2N + 2 / 3N | 0.0427 Hz | 0.000% | 0.000° | `5.73e-06` | 4.87 µs |
| Modulator oSDFT (Hermitian) | `oSDFT-HS` | 0 (no comb) | 4N + 4 / 4N | 0.0427 Hz | 0.000% | 0.000° | `1.34e-06` | 10.25 µs |

## 4. 2-Minute Professor Live Demo Script
1. Open **https://biosignal-ai.vercel.app** — show clean browser-based ECG workspace (Dark/Light toggle, zero install).
2. Click **`MIT-BIH #100`** — point out real clinical validation (`100% F1`, `<1 ms` timing error) & `Ref. Beats` / `2nd Det.` overlays.
3. Click **`MIT-BIH #208`** — show **honest error analysis** on wide ectopic/fusion beats and explain planned adaptive threshold improvement.
4. Jump to **`Spectral Lab`** — click **`Run 6D Comparison`**, walk through **Hermitian Modulator oSDFT** (`~10⁻⁶` float32 drift, zero comb delay line, `N/2+1` bins) vs Damped SDFT bias & Block FFT scaling.
5. Open **`Quality & Beat`** → click **`Features CSV`** & **`PDF`** export — ask for feedback on validating against one lab dataset / UG-PG teaching batch.

## Dataset Citations
- Moody GB, Mark RG. *The impact of the MIT-BIH Arrhythmia Database.* IEEE Eng Med Biol. 2001;20(3):45–50.
- Moody GB, Muldrow WE, Mark RG. *A noise stress test for arrhythmia detectors.* Computers in Cardiology. 1984;11:381–384.
- Plesznik P, Kollár Z, Park D. *FPGA Realization of the Observer-Based Sliding DFT.* IEEE Access. 2022;10:29432–29442.
- Lyons R, Howard C. *Improvements to the SDFT Algorithm.* IEEE Signal Process. Mag. July 2021.
- Tyagi T, Sumathi P. *Comprehensive Performance Evaluation of Computationally Efficient DFTs for Frequency Estimation.* IEEE TIM. 2020;69(5):2155–2163.
