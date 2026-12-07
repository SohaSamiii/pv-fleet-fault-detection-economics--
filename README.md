# Linking Unsupervised Fleet-Wide Fault Detection to Operational Economics in Utility-Scale Photovoltaic Plants

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](requirements.txt)
[![Dataset: OpenEI PVDAQ 7333](https://img.shields.io/badge/Dataset-OpenEI%20PVDAQ%207333-green.svg)](https://data.openei.org/s3_viewer?bucket=oedi-data-lake&prefix=pvdaq%2F2023-solar-data-prize%2F7333_5_min_OEDI%2Fdata%2F&limit=50)
[![DOI](https://img.shields.io/badge/Zenodo-DOI%20Pending%20Release-lightgrey.svg)](ZENODO_RELEASE_GUIDE.md)

**Author:** Soha Sami (`@SohaSamiii`)  
**Affiliation:** Niroo Research Institute  
**Repository:** `https://github.com/SohaSamiii/pv-fleet-fault-detection-economics`

---

## Overview

Utility-scale photovoltaic (PV) plants routinely lack labeled historical fault logs, forcing operators to rely on unsupervised anomaly detection over high-frequency SCADA telemetry. However, raw anomaly flags suffer from current-transformer (CT) low-power measurement bias, cloud-induced fleet transients, and excessive false alarms whose manual dispatch costs can outweigh recovered generation revenue.

This repository provides the complete, end-to-end **9-stage reproducible pipeline** linking **unsupervised fleet-wide inverter fault detection** to **operational economics, episode-based false-alarm dispatch costing, break-even fault frequency thresholds, and WECC environmental social valuation** on a 112-inverter utility-scale PV fleet (OpenEI PVDAQ Site `7333`, 2018).

```text
Raw 5-min AC SCADA (104,514 × 798; 112 inverters)
  │
  ├─► [Step 1] Regex Parsing, Scheduled Outage Removal & Daytime Masking (112/112 kept)
  ├─► [Step 2] Tidy Long Format (5,249,664 rows), NEMA Unbalance, Peer Ratio & 2-Stage CT Power-Bias Debiasing
  ├─► [Step 3] Leakage-Free Single-Pass Welford Online Stats (45-day grace) & Cross-Sectional Fleet IQR
  ├─► [Step 4] Unsupervised Isolation Forest on Standardized Residuals (3,979,224 rows → 198,962 raw flags)
  ├─► [Step 5] Temporal Persistence Consolidation (100,567 raw → 16,919 persistent episodes; 95,951 rows)
  ├─► [Step 6] Episode-Level K-Means Fault Taxonomy (k = 5, Silhouette = 0.2976) & Operational Diagnostics
  ├─► [Step 7] Physically Consistent Raw-Signal Synthetic Fault Injection (664 events, 10/10 validation PASS)
  ├─► [Step 8] Inverter-Level Dev (78) / Holdout (34) Tuning & Unbiased Evaluation (Holdout F1 = 0.7244)
  └─► [Step 9] Operational Economics (205 MW CA Plant), Episode-Based FP Costing, Break-Even & WECC Emissions
```

---

## Dataset Acquisition

The raw SCADA telemetry file is publicly hosted by the U.S. Department of Energy **Open Energy Data Initiative (OEDI) — PVDAQ 2023 Solar Data Prize** and is not committed to this repository due to file size.

- **Required File:** `7333_5_min_ac_20180101_20181231.csv`
- **Download Portal:** [OpenEI OEDI S3 Viewer — PVDAQ Site 7333 (5-min AC Data)](https://data.openei.org/s3_viewer?bucket=oedi-data-lake&prefix=pvdaq%2F2023-solar-data-prize%2F7333_5_min_OEDI%2Fdata%2F&limit=50)
- **Site Characteristics:** 112 three-phase central inverters, 257.6 MW fleet rated capacity (~2,300 kW/inverter), 5-minute UTC timestamps (`utc_measured_on`), 104,514 rows × 798 columns.

Place the downloaded CSV at `data/raw/7333_5_min_ac_20180101_20181231.csv` (see [`data/README.md`](data/README.md)).

---

## Methodology & Complete Pipeline Results (Steps 1–9)

### Step 1 — Data Loading, Parsing & Preprocessing
- **Column Parsing:** Regular expression `sos-(?P<block>\d{2})-(?P<inv>\d{3})-inv1-(?P<feature>[a-z0-9\-]+?)(?:__\d+)?$` extracts all 7 AC features per inverter (`phza-a`, `phzb-a`, `phzc-a`, `phzab-v`, `phzbc-v`, `phzca-v`, `power-kw`), identifying **112 complete inverters**.
- **Scheduled Outage Exclusion:** Removes plant-wide scheduled outage records (`2018-05-15` to `2018-06-08`) → **6,913 rows removed**.
- **Fleet Daytime Mask:** Production hours defined strictly by fleet median power $> 1.0\text{ kW}$ (avoiding single-inverter outages masking daytime) → **48.0%** of records retained as daytime production hours.
- **Daytime Missing-Data QC:** Maximum daytime missing threshold set to 30% → **112 inverters retained, 0 dropped**.

### Step 2 — Tidy Transformation, Feature Engineering & CT Power-Bias Debiasing
- **Tidy Panel Construction:** Reshapes wide SCADA matrix into **5,249,664 inverter-timestamp rows**.
- **Stable Generation Masking:** Masks low-power sunrise/sunset rows ($P < 5\%$ of rated capacity $= 115\text{ kW}$; **717,869 rows, 13.7%**) to `NaN` for ratio metrics to prevent denominator amplification.
- **Physics-Informed Features:**
  - NEMA 3-phase Current & Voltage Unbalance:
    $$\text{Unbalance}(\%) = \frac{\max(|X_a - \bar{X}|, |X_b - \bar{X}|, |X_c - \bar{X}|)}{\bar{X}} \times 100$$
  - Instantaneous Capacity Utilization Factor: $\text{CUF}_{\text{inst}} = (P / P_{\text{rated}}) \times 100$
  - Cross-Sectional Peer Ratio: $\text{peer\_ratio}_{i,t} = P_{i,t} / \text{median}_{j}(P_{j,t})$, upper-winsorized at the 99.5th percentile (**1.46**, clipping 22,576 values).
- **Two-Stage CT Sensor Bias Correction (40 power bins):**
  1. *Detrending:* Subtracts the fleet-wide median unbalance curve conditioned on normalized power ($P / P_{\text{rated}}$), followed by 99.5th-percentile winsorization (22,358 current / 22,357 voltage values clipped).
  2. *Variance Stabilization:* Divides detrended residuals by a power-binned normal-equivalent MAD scale curve ($1.4826 \times \text{MAD}$, floored at the 5th percentile), followed by 99.5th-percentile winsorization (22,358 current / 22,357 voltage values clipped).

### Step 3 — Online Calibration via Single-Pass Welford Statistics & Fleet Dispersion
- **Calibration Grace Period:** First **45 days** per inverter flagged as `in_grace_period` (**578,592 rows, 11.0%**) and excluded from anomaly scoring.
- **Leakage-Free Running Statistics:** Single-pass Welford (1962) algorithm computes strictly causal running mean (`wmean`) and standard deviation (`wstd`) per inverter for `I_unbalance_pct`, `V_unbalance_pct`, and `peer_ratio`.
- **Standardized Residuals (`residual_z`):** `wstd` floored at the 5th percentile of post-grace values (**0.5812** for `I_unbalance_pct`, **0.5409** for `V_unbalance_pct`, **0.0630** for `peer_ratio`) to prevent zero-variance explosions.
- **Cross-Sectional Fleet IQR:** Timestamp-level dispersion $\text{fleet\_iqr}_t = Q_{75}(\text{peer\_ratio}_t) - Q_{25}(\text{peer\_ratio}_t)$ is deliberately withheld from the detector input and reserved for episode root-cause separation in Step 6.

### Step 4 — Unsupervised Anomaly Detection (Isolation Forest)
- Post-grace complete records on the 3 standardized residual channels (`I_z`, `V_z`, `peer_z`): 691,848 incomplete rows dropped (14.81%) → **3,979,224 rows × 3 features**.
- `IsolationForest(n_estimators=200, contamination=0.05, random_state=42)` flags **198,962 anomalous rows (5.00%)**.
- Flagged anomalies show elevated fleet dispersion: median `fleet_iqr` = **0.1594** vs **0.0298** fleet-wide baseline.

### Step 5 — Temporal Persistence Filtering (Episode Consolidation)
- Consolidates contiguous per-inverter anomaly flags (gap $\le 5\text{ min}$, i.e., timestamp difference $\le 10\text{ min}$) into episodes and enforces baseline persistence ($\ge 15\text{ min}$).
- Filters **100,567 raw episodes → 16,919 persistent episodes (16.8%)**, yielding **95,951 persistent anomalous rows**.

### Step 6 — Episode-Level Fault Taxonomy Clustering & Operational Diagnostics
- Aggregates persistent episodes across 6 features (`I_z_mean`, `V_z_mean`, `peer_z_mean`, `fleet_iqr_median`, `cooccurrence_median`, `episode_duration_minutes`). Dominant residual counts: `peer_ratio` (8,807), `V_unbalance_pct` (5,299), `I_unbalance_pct` (2,813).
- K-Means sweep over $k \in \{2,\dots,8\}$ selects **$k = 5$** (optimal Silhouette = **0.2976**):

| Cluster | Episodes | Avg Duration (min) | Mean `I_z` | Mean `V_z` | Mean `peer_z` | Median `fleet_iqr` | Median Co-occ. | Median Raw `I_unb` (%) | Operational Interpretation |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **0** | 415 | 185.57 | +1.572 | +2.423 | -0.049 | 0.029 | 23.77 | 1.391 | **Sustained Grid / Voltage-Quality & Unbalance Events** (95 inverters; clustered on discrete grid dates e.g. 2018-06-24 [33], 2018-07-08 [24]) |
| **1** | 3,817 | 19.90 | +0.364 | +0.102 | +3.193 | 0.530 | 54.18 | 1.117 | **Cloud-Edge Fleet Over-Performance Transients** |
| **2** | 2,651 | 21.06 | -0.342 | -0.357 | -3.382 | 0.562 | 58.28 | 1.332 | **Cloud-Passage Fleet Under-Performance Transients** |
| **3** | 4,986 | 24.85 | -0.932 | -1.450 | -1.021 | 0.153 | 17.11 | 1.291 | **Low-Irradiance / Early-Morning Ramp Artifacts** (all 112 inverters; median `power_frac` = 0.170; peaked 13–14 UTC; $|\text{d}P/\text{d}t|$ corr = 0.0842) |
| **4** | 5,050 | 29.19 | +1.931 | +1.965 | +0.424 | 0.099 | 29.33 | 1.775 | **Localized Short-to-Medium 3-Phase Electrical Unbalance** (raw `I_unb` 2.66× plant median 0.666%) |

### Step 7 — Physically Consistent Synthetic Fault Injection & Validation Suite
To benchmark precision and recall without relying on unverified natural labels, a deterministic (`seed=20260907`) raw-signal injection engine modifies raw 3-phase currents, line-to-line voltages, and AC power before recomputing all derived features (`power_frac_rated`, hierarchical empirical-Bayes shrinkage debiased unbalance fitted on 69.64% clean rows, `peer_ratio`, `fleet_iqr`, and Welford `residual_z`).
- **Strict Non-Overlap & Exclusion:** Per-inverter dilated exclusion zones (30-min buffer around natural persistent anomalies and Welford grace periods) plus 90-min macro / 60-min micro reservation buffers guarantee zero overlap.
- **Injected Ground Truth (664 events → 125,484 faulty rows = 2.3903% of 5,249,664 total rows):**

| Fault Archetype | Scope | Events | Physical Profile | Validation Status |
| :--- | :---: | :---: | :--- | :---: |
| `grid_quality` | Macro (50–90% fleet) | 60 | Smooth Hanning envelope power dip (2–8%) + line voltage perturbation (1–3%), 60–240 min | **PASS** |
| `trip` | Micro (1 inverter) | 151 | Pre-transient dip + near-zero core + 5-min reconnect delay + raised-cosine ramp, 15–240 min | **PASS** |
| `gradual_degradation` | Micro (1 inverter) | 151 | Linear / piecewise / nonlinear / noisy-drift derating to 50–70%, 180–480 min | **PASS** |
| `step_imbalance` | Micro (1 inverter) | 151 | Coupled single-phase current (±15–40%) + voltage pair (±1–3%) step + drift, 60–360 min | **PASS** |
| `oscillating_imbalance` | Micro (1 inverter) | 151 | 3–10 jittered on/off pulses with raised-cosine transitions, 240–480 min | **PASS** |

All **10/10 critical integrity and physical consistency checks PASS** (zero unauthorized NaNs, zero overlaps, exact capacity consistency, verified reproducibility, and passing negative corruption tests).

### Step 8 — Inverter-Level Dev/Holdout Hyperparameter Selection & Evaluation
- **Inverter-Level Split (`SPLIT_SEED=42`):** **78 Dev inverters** (3,656,016 rows) vs **34 Holdout inverters** (1,593,648 rows).
- **Dev Hyperparameter Sweep (100 configs):** `contamination` $\in \{0.02, 0.03, 0.05, 0.08, 0.10\}$, `outage_frac` $\in \{0.0, 0.01, 0.02, 0.05\}$, `min_duration` $\in \{10, 15, 20, 30, 45\}$ min. Quantile thresholds are derived strictly from Dev score distributions.
- **Optimal Frozen Parameters:** `contamination = 0.05`, `outage_frac = 0.01`, `min_duration = 30 min`.

#### Overall Row-Level Detection Performance
| Split | Precision | Recall | F1-Score | TP (rows) | FP (rows) | FN (rows) | TN (rows) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Dev (78 inverters)** | 0.9691 | 0.5660 | 0.7147 | 50,034 | 1,594 | 38,359 | 3,566,029 |
| **Holdout (34 inverters)** | **0.9514** | **0.5849** | **0.7244** | **21,694** | **1,109** | **15,397** | **1,555,448** |
| **Gap (Dev − Holdout)** | +0.0177 | -0.0189 | **-0.0097** | — | — | — | — |

#### Holdout Row-Level Recall by Fault Archetype
| Fault Archetype | Positive Rows (`TP + FN`) | TP (rows) | FN (rows) | Holdout Recall |
| :--- | :---: | :---: | :---: | :---: |
| `step_imbalance` | 2,054 | 2,029 | 25 | **98.78%** |
| `trip` | 1,003 | 926 | 77 | **92.32%** |
| `grid_quality` | 30,996 | 17,342 | 13,654 | **55.95%** |
| `gradual_degradation` | 2,061 | 1,113 | 948 | **54.00%** |
| `oscillating_imbalance` | 977 | 284 | 693 | **29.07%** |
| **Total Holdout** | **37,091** | **21,694** | **15,397** | **58.49%** |

#### Holdout Episode-Level Alarm Audit
Consolidating Holdout alerts using gap $\le 10\text{ min}$ yields **1,334 total alarm episodes**:
- **1,239 episodes** overlap with injected ground-truth fault windows.
- **95 non-overlapping episodes** (mean duration **48.68 min**) represent candidate false alarms (and potentially unlabeled natural anomalies). This audit proves that naively converting `1,109` FP rows into dispatches substantially overestimates true dispatch burden.

> **Methodological Audit Transparency Note:** As documented in `Step8_Audit`, in the original `04_step8_dev_holdout_evaluation.ipynb`, unsupervised `IsolationForest.fit()` used feature vectors across all non-excluded rows (zero label usage), while quantile thresholds and all hyperparameters were selected strictly on Dev. The modular CLI script `src/step8_evaluation.py` supports both `--fit-scope full` (exact notebook reproduction) and `--fit-scope dev` (strict Dev-only unsupervised fit) for full reviewer transparency.

### Step 9 — Operational Economics, Episode-Based Costing, Break-Even & Environmental Valuation
Evaluates economic viability on a benchmark **205 MW California utility-scale PV plant** ($\approx 89 \times 2.3\text{ MW}$ inverters; CAPEX benchmark $\$1.11/\text{W}_{\text{DC}} = \$227.55\text{M}$, plus $\$8.20\text{M}$ land and $\$9.84\text{M}$ interconnection = **$\$245.59\text{M}$** total initial investment; fixed O&M $= \$8/\text{kW/yr} = \$1.64\text{M/yr}$).
- **Base Economic Parameters:** PPA tariff $R_{\text{en}} = \$30/\text{MWh}$, intervention effectiveness $\beta = 50\%$, technician rate $€50/\text{h} \times 1.08\text{ USD/EUR} = \$54 + \$50\text{ logistics} = \mathbf{\$104/\text{dispatch}}$.

#### 9A. Direct Holdout Injected-Test Exposure (No Artificial Annualization; 34 Inverters)
| Fault Type | TP Rows | FN Rows | Approx. Derate (`PD`) | TP Risk (MWh) | FN Risk (MWh) | Recoverable TP ($) | Unrealized FN ($) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `grid_quality` | 17,342 | 13,654 | 10% | 332.39 | 261.70 | $4,985.83 | $3,925.53 |
| `gradual_degradation` | 1,113 | 948 | 8% | 17.07 | 14.54 | $255.99 | $218.04 |
| `step_imbalance` | 2,029 | 25 | 20% | 77.78 | 0.96 | $1,166.68 | $14.38 |
| `trip` | 926 | 77 | 100% | 177.48 | 14.76 | $2,662.25 | $221.38 |
| `oscillating_imbalance` | 284 | 693 | 15% | 8.17 | 19.92 | $122.48 | $298.86 |
| **Total Holdout** | **21,694** | **15,397** | — | **612.88** | **311.88** | **$9,193.22** | **$4,678.17** |

Direct Holdout non-overlapping episode cost: $95 \text{ episodes} \times \$104 = \mathbf{\$9,880}$.

#### 9B. Episode-Based vs. Naive Row-Based False-Alarm Cost Scaling (205 MW Plant)
| Costing Method | Scaling Factor | Annual Episodes (205 MW) | Annual FP Dispatch Cost | Cost Reduction vs. Row Method |
| :--- | :---: | :---: | :---: | :---: |
| Legacy Row-Based Approximation (`1,109 FP rows / 6`) | 5.8832× | 1,087.42 | $113,091.50 / yr | Baseline |
| **Episode-Based — Effective Duration Scaling** (`95 ep.`) | 5.8832× | 558.91 | **$58,126.38 / yr** | **-48.60%** |
| **Episode-Based — Calendar-Year Scaling** (`95 ep.`) | 2.6215× | 249.04 | **$25,900.26 / yr** | **-77.10%** |

#### 9C. Per-Event Value & Break-Even Fault Frequency (Energy Revenue Only)
| Fault Type | Rep. Duration (min) | Affected Capacity (MW) | Gross Loss / Event ($) | Expected Recoverable / Event ($) | Break-Even Events/Yr (30m / 60m / 120m FP) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `grid_quality` | 150.0 | 143.5 (70% fleet) | $1,076.25 | **$301.08** | 375.1 / 187.5 / 93.8 |
| `trip` | 127.5 | 2.3 | $146.63 | **$67.68** | 1,668.4 / 834.2 / 417.1 |
| `step_imbalance` | 210.0 | 2.3 | $48.30 | **$23.86** | 4,733.6 / 2,366.8 / 1,183.4 |
| `oscillating_imbalance` | 360.0 | 2.3 | $62.10 | **$9.03** | 12,511.5 / 6,255.7 / 3,127.9 |
| `gradual_degradation` | 330.0 | 2.3 | $30.36 | **$8.20** | 13,775.4 / 6,887.7 / 3,443.9 |

#### 9D. WECC Environmental & Social Valuation (Reference Annualized TP Benchmark)
Under the legacy annualized benchmark (`1,802.86 MWh` recovered at $\beta=50\%$), avoided WECC marginal generation saves:
- **$\text{CO}_2$:** 849.96 short tons @ $53.00/ton = **$45,047.84**
- **$\text{NO}_x$:** 0.721 short tons @ $463.39/ton = **$334.17**
- **$\text{SO}_2$:** 0.090 short tons @ $1,498.34/ton = **$135.07**
- **Total Annual Social Value:** **$45,517.08** (equivalent to **$25.25/MWh** of recovered solar generation).

> **Key Economic Takeaway:** Synthetic fault counts must not be directly annualized as empirical failure rates. Episode-level consolidation slashes estimated false-alarm dispatch costs by **48.6%–77.1%** relative to row-level accounting, while break-even analysis demonstrates that **automated remote triage, alarm suppression, and prevented secondary hardware/warranty damages**—beyond raw PPA energy revenue alone—are essential for positive net operational ROI.

---

## Repository Structure

```text
pv-fleet-fault-detection-economics/
├── README.md                                       # Complete documentation & verified results
├── CITATION.cff                                    # GitHub & Zenodo citation metadata
├── .zenodo.json                                    # Zenodo archive metadata
├── LICENSE                                         # MIT License
├── ZENODO_RELEASE_GUIDE.md                         # Step-by-step GitHub + Zenodo DOI instructions
├── config.yaml                                     # Centralized hyperparameters & economic assumptions (YAML)
├── config.json                                     # Centralized hyperparameters & economic assumptions (JSON)
├── requirements.txt                                # pip dependencies
├── environment.yml                                 # Conda environment specification
├── run_pipeline.py                                 # End-to-end CLI orchestrator (Steps 1-9)
├── data/
│   ├── README.md                                   # OpenEI PVDAQ 7333 download instructions
│   ├── raw/                                        # Place 7333_5_min_ac_20180101_20181231.csv here
│   └── checkpoints/                                # Intermediate parquet/pickle outputs
├── notebooks/
│   ├── 01_steps1_to_5_preprocessing_welford_isoforest.ipynb
│   ├── 02_step6_episode_clustering_diagnostics.ipynb
│   ├── 03_step7_synthetic_fault_injection_validation.ipynb
│   ├── 04_step8_dev_holdout_evaluation.ipynb
│   └── 05_step9_operational_economics.ipynb
├── src/
│   ├── __init__.py
│   ├── config_loader.py                            # Zero-dependency JSON/YAML config loader
│   ├── steps1_5_pipeline.py                        # Steps 1-5 modular implementation
│   ├── step6_clustering.py                         # Step 6 clustering & diagnostics
│   ├── step7_fault_injection.py                    # Step 7 validated injection engine & self-test
│   ├── step8_evaluation.py                         # Step 8 Dev/Holdout & episode-level audit
│   └── step9_economics.py                          # Step 9 operational & environmental economics
└── results/
    ├── step6_cluster_profiles.csv
    ├── step7_injection_validation_summary.json
    ├── step8_dev_holdout_metrics.csv
    ├── step8_holdout_recall_by_fault_type.csv
    ├── step8_episode_alarm_audit.csv
    ├── step9_holdout_economic_exposure.csv
    ├── step9_episode_cost_scaling.csv
    ├── step9_breakeven_analysis.csv
    ├── step9_scenario_summary.csv
    ├── step9_environmental_valuation.csv
    └── step9_economic_model_205MW.xlsx             # Full interactive 9-sheet Excel workbook
```

---

## Quickstart & Reproducibility

### 1. Environment Setup
```bash
git clone https://github.com/SohaSamiii/pv-fleet-fault-detection-economics.git
cd pv-fleet-fault-detection-economics
pip install -r requirements.txt
```

### 2. Verify Step 7 Self-Test & Step 9 Economic Model Immediately (No Raw Data Needed)
```bash
# Run Step 7 deterministic unit, integrity, negative & reproducibility self-test
python -m src.step7_fault_injection --selftest

# Reproduce all Step 9 operational economics & WECC environmental tables
python -m src.step9_economics
```

### 3. Run the Full 9-Stage Pipeline on OpenEI PVDAQ Site 7333
Download `7333_5_min_ac_20180101_20181231.csv` into `data/raw/` and execute:
```bash
python run_pipeline.py --config config.json
```
Or run the Jupyter notebooks sequentially in `notebooks/` (`01` through `05`).

---

## Citation

If you use this code, synthetic fault injection engine, or economic model in your work, please cite:

```bibtex
@software{sami_2026_pv_fault_economics,
  author       = {Sami, Soha},
  title        = {{Linking Unsupervised Fleet-Wide Fault Detection to Operational Economics in Utility-Scale Photovoltaic Plants}},
  month        = dec,
  year         = 2026,
  publisher    = {Zenodo},
  version      = {v1.0.0},
  doi          = {10.5281/zenodo.<ZENODO_DOI_PLACEHOLDER>},
  url          = {https://github.com/SohaSamiii/pv-fleet-fault-detection-economics}
}
```
