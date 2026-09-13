# Evaluating Sensor Representation Strategies for IoT-RAG in NFT Hydroponics

[![Status: Under Review](https://img.shields.io/badge/Status-Under%20Review-informational)](#citation)
[![Target: JIKI](https://img.shields.io/badge/Journal-JIKI%20UI-blue)](#authors)
[![Dataset](https://img.shields.io/badge/Dataset-720%20Evaluations-success)](data/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

This repository contains the evaluation dataset, analysis scripts, visualization tools, and manuscript source for our research submitted to the **Journal of Computer Science and Information (JIKI)**. The study evaluates how different IoT sensor telemetry representations impact hallucination rates and context utilization in Retrieval-Augmented Generation (RAG) pipelines for automated NFT hydroponics.

![RAG Architecture](manuscript/pics/rag_architecture.png)

---

## Key Findings

Standard RAG pipelines are designed for static textual documents. When ingesting fluctuating numeric sensor telemetry, language models frequently hallucinate or fail to anchor numerical facts.

We evaluated three representation strategies across 240 benchmark queries (720 evaluated responses):

| Strategy | Representation Format | Faithfulness (Median) | Failure Rate (%) | Context Utilization (Median) |
|---|---|:---:|:---:|:---:|
| **Strategy A** | Raw JSON | 0.119 | 26.67% | **0.700** |
| **Strategy B** | Rule-Based Table (Markdown) | 0.222 | 12.92% | 0.333 |
| **Strategy C** | Natural Language (Narrative) | **0.342** | **5.83%** | 0.000 |

![Metric Distribution](manuscript/pics/faith_cu_distribution.png)

### Core Insights
* **Narrative text minimizes hallucinations**: Strategy C achieves the highest Faithfulness (0.342) and reduces the factual failure rate to 5.83% (over 4x lower than Raw JSON).
* **Context utilization trade-off**: Raw JSON (Strategy A) retains higher Context Utilization (0.700) but degrades severely during warning and critical operational phases.
* **Resilience under anomalies**: Under sensor anomalies (e.g., pH shifts or electrical conductivity spikes), rule-based tables and narrative summaries maintain much tighter factual boundaries than raw numeric payloads.

---

## Evaluation Benchmark

* **Operational Scenarios**:
  * `Normal`: All environmental and nutrient parameters remain within target limits.
  * `Warning`: One or more parameters reach operating tolerance thresholds.
  * `Critical`: Multi-parameter anomalies requiring immediate intervention.
* **Query Taxonomy**:
  * `T1`: Single-sensor factual queries.
  * `T2`: Threshold verification and status comparison.
  * `T3`: Actionable mitigation and control guidance.
  * `T4`: Multi-sensor cross-parameter inference.

Raw evaluation records, judge rationales, and ground truth datasets are available in [`data/`](data/).

---

## Repository Structure

```text
jiki-paper/
├── data/               # Evaluation datasets, ground truth, and model answers
├── manuscript/         # LaTeX manuscript source, figures, and compiled PDF
├── scripts/            # Analysis and visualization scripts
├── jiki_artifacts/     # Journal templates and guidelines
├── requirements.txt    # Python dependencies
└── README.md
```

---

## Reproducibility

### Setup
```bash
git clone https://github.com/AlphaJr1/iot-rag-sensor-representation.git
cd iot-rag-sensor-representation
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Reproduce Metrics and Figures
```bash
# Recompute statistical tables
python3 scripts/analyze_results.py

# Regenerate figures
python3 scripts/generate_charts.py
python3 scripts/generate_rag_architecture.py
```

### Build Manuscript
```bash
# Build both LaTeX (main_latex.pdf) and Word (draft_docx.pdf) manuscripts
python3 scripts/build_all.py
```
*(Or compile LaTeX directly: `tectonic -o manuscript/output manuscript/main.tex`)*

---

## Citation

```bibtex
@article{alfajri2026evaluasi,
  title   = {Evaluasi Strategi Representasi Sensor pada RAG Hidroponik NFT},
  author  = {Alfajri, Adrian and Solihah, Binti and Rochman, Abdul and Nasien, Dewi},
  journal = {Jurnal Ilmu Komputer dan Informasi (JIKI)},
  year    = {2026},
  volume  = {19},
  number  = {1},
  pages   = {1--8}
}
```

---

## Authors

* **Adrian Alfajri** - `064002200009@std.trisakti.ac.id` (Universitas Trisakti)
* **Binti Solihah** - `binti.solihah@trisakti.ac.id` (Universitas Trisakti)
* **Abdul Rochman** - `abdul.rochman@trisakti.ac.id` (Universitas Trisakti)
* **Dewi Nasien** - `dewi.nasien@lecturer.pelitaindonesia.ac.id` (Institut Bisnis dan Teknologi Pelita Indonesia)

1. Department of Informatics, Faculty of Industrial Technology, Universitas Trisakti, Jakarta, Indonesia.
2. Department of Informatics, Institut Bisnis dan Teknologi Pelita Indonesia, Pekanbaru, Indonesia.
