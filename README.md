# Genomivelle

**Human Genomic Analytics**

An open-source research platform for exploring human genetic variation and benchmarking machine learning models using real genomic and clinical evidence.

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?logo=react&logoColor=61DAFB)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
![CI](https://github.com/mahmoudnajmeh/Genomivelle/actions/workflows/ci.yml/badge.svg)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## Overview

Genomivelle combines bioinformatics, data engineering, interactive visualization, supervised machine learning and reproducible experiment tracking within one local research environment.

The platform provides two complementary workspaces:

- **Genomic dashboard:** explore 69,959 ClinVar variant–gene records across 10 selected human genes, with an interactive chromosome atlas, clinical classification distributions, gene coverage, evaluation timelines, search and CSV export.
- **Machine learning:** compare eight CPU-only model configurations using 9,916 eligible missense variants from 31 genes, enriched with population, evolutionary, protein and transcript annotations.

No GPU, API keys, paid inference services or personal genetic data are required. The supplied snapshot enables offline model training.

## Machine Learning Results

The enriched benchmark evaluates whether models can distinguish existing benign/likely benign and pathogenic/likely pathogenic ClinVar labels in genes excluded from training.

| Metric | Baseline: XGBoost | Enriched: CatBoost |
|---|---:|---:|
| ROC-AUC | 71.0% | **95.8%** |
| Balanced accuracy | 64.7% | **87.6%** |
| Average precision | 48.7% | **88.9%** |
| F1 score | 50.6% | **82.4%** |

Both columns use the same historical holdout of 1,251 BRCA2 and TP53 variants and labels. CatBoost was selected by mean leave-one-development-gene-out ROC-AUC (93.0%), without fitting preprocessing or model parameters on holdout genes.

A separate MYH7/PALB2 gene holdout of 482 variants produced **98.3% ROC-AUC** and **90.1% balanced accuracy**.

These are measured benchmark results, not diagnostic accuracy. Source annotations can overlap with evidence previously used to establish ClinVar labels. The results therefore do not constitute independent clinical validation.

Read the [full machine learning methodology](docs/machine-learning.md), [reference run](data/ml/reference/report.json) and [holdout predictions](data/ml/reference/holdout.csv).

## Scientific Data

The original dashboard uses the bundled GRCh38 ClinVar snapshot. The expanded ML cohort retains the original eligible labels and adds 5,734 qualifying variants from additional genes.

| Source | Role | Matched ML records |
|---|---|---:|
| [NCBI ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/) | Reviewed missense classification labels | 9,916 |
| [gnomAD](https://gnomad.broadinstitute.org/) | Population allele frequencies, exomes v4.1.1 | 2,851 |
| [UCSC Genome Browser](https://genome.ucsc.edu/) | PhyloP and phastCons evolutionary conservation | 9,916 |
| [UniProt](https://www.uniprot.org/) | Reviewed protein features and residue context | 9,685 |
| [Ensembl](https://www.ensembl.org/) | Canonical transcript and exon context | 9,860 |
| [MaveDB](https://www.mavedb.org/) | Functional assay concordance, evaluation only | 989 |

The repository includes processed, source-linked subsets and SHA-256 fingerprints, not copies of entire upstream databases. Missing annotations are not treated as negative evidence; in particular, an unmatched gnomAD allele is not assigned a zero frequency.

See [dataset layout](data/README.md), [ML datasets and artifacts](data/ml/README.md) and the [enrichment provenance manifest](data/ml/enrichment/manifest.json).

## System Architecture

```mermaid
flowchart TD
    CV["NCBI ClinVar"] --> ETL["Python / Pandas ingestion"]
    ETL --> CSV["Curated CSV + provenance"]
    ETL --> DB[("PostgreSQL")]
    CV --> ENR["ML enrichment pipeline"]
    EXT["gnomAD · UCSC · UniProt · Ensembl · MaveDB"] --> ENR
    CSV --> ENR
    ENR --> DATA["Verified ML datasets"]
    CSV --> TRAIN["Offline CPU trainer"]
    DATA --> TRAIN
    TRAIN --> ART["Model + evaluation reports"]
    TRAIN --> TRACK["Local MLflow"]
    CSV --> API["FastAPI"]
    DATA --> API
    ART --> API
    DB <--> API
    API <--> NGINX["Nginx"]
    NGINX <--> UI["React / TypeScript"]
```

| Layer | Technologies |
|---|---|
| Frontend and visualization | React, TypeScript, Vite, D3.js, Plotly |
| Backend and data engineering | FastAPI, Python, Pandas, Psycopg |
| Persistence | PostgreSQL, CSV and JSON artifacts |
| Machine learning | scikit-learn, XGBoost CPU, LightGBM, CatBoost |
| Experiment tracking | MLflow, SQLite, joblib |
| Infrastructure and quality | Docker Compose, Nginx, uv, npm, Pytest, Vitest, GitHub Actions |

## Machine Learning Pipeline

```mermaid
flowchart TD
    A["Authentic ClinVar records + verified annotations"] --> B["Eligibility filtering and exact allele deduplication"]
    B --> C["9,916 eligible missense variants"]
    C --> D["6,688 development · 19 genes"]
    C --> H["1,251 historical holdout · BRCA2 / TP53"]
    C --> E["482 additional holdout · MYH7 / PALB2"]
    C --> X["1,495 excluded · insufficient class support"]
    D --> V["Leave-one-gene-out cross-validation"]
    V --> P["Fold-local preprocessing and model fitting"]
    P --> S["Select by mean gene-level ROC-AUC"]
    S --> F["Refit selected CatBoost pipeline"]
    F --> T["Held-out evaluation"]
    H --> T
    E --> T
    T --> R["Metrics, confusion matrix, per-gene scores"]
    M["MaveDB functional assays"] --> Q["Separate concordance analysis"]
    R --> Q
    P --> Q
    R --> L["Report and MLflow artifacts"]
    Q --> L
```

The benchmark compares prior baseline, logistic regression, XGBoost (base features), two enriched XGBoost configurations, LightGBM, CatBoost and random forest. Gene identity, clinical text, variant IDs and functional assay scores are excluded from model features. Uncertain and conflicting records do not become training labels.

## Getting Started

**Prerequisites:** Git, Docker with Compose v2, and internet access for the initial image build. Python, Node.js and PostgreSQL do not need to be installed separately on the host.

Clone the repository:

```bash
git clone https://github.com/mahmoudnajmeh/Genomivelle.git
cd Genomivelle
```

For a new installation, copy the configuration template:

```powershell
Copy-Item .env.example .env
```

On Linux or macOS, use `cp .env.example .env`. Set a local database password in `.env` before starting. Never commit `.env`.

```bash
docker compose up -d --build
docker compose ps -a
```

The database and API should be healthy, the frontend running, and the one-time ingestion service exited successfully with code 0. Default ingestion loads the verified bundled dashboard snapshot.

| Workspace | Local address |
|---|---|
| Genomic dashboard | [localhost:8501](http://localhost:8501/) |
| Machine learning | [localhost:8501/research](http://localhost:8501/research) |
| MLflow (optional) | [localhost:5000](http://localhost:5000/) |

**Existing installations:** preserve the existing `.env`, database credentials, PostgreSQL volume and host `data/` directory. Do not remove persistent volumes to update the application. See [rebranding and data preservation](REBRANDING.md) for legacy storage identifiers.

## Reproduce the Machine Learning Benchmark

Run from the root of the project after starting Docker:

```bash
docker compose run --build --rm trainer
docker compose up -d --build mlflow
```

Training uses two CPU threads by default (`ML_THREADS` in `.env`, supported range 1–4). The trainer has no network access at runtime, and MLflow telemetry is disabled. The reference report is available immediately; retraining creates a new local experiment and model artifact.

Results are stored in `data/ml/runs/`, and MLflow tracks them locally. Dataset updates are optional and separate from training. See the [reproducibility guide](docs/machine-learning.md#reproduce-locally) for refreshing source data, rebuilding enrichment and retraining. Refreshes can change the cohort and metrics; the API refuses to serve stale or mismatched benchmark reports.

## Repository Structure

```text
Genomivelle/
├── .github/workflows/ci.yml
├── data/
│   ├── raw/
│   ├── processed/
│   ├── metadata/
│   └── ml/
│       ├── enrichment/
│       └── reference/
├── docs/machine-learning.md
├── frontend/
├── genomivelle/
│   ├── api.py
│   ├── core.py
│   ├── db.py
│   ├── ingest.py
│   ├── ml_api.py
│   └── ml/
│       ├── build_enrichment.py
│       ├── enrichment.py
│       ├── features.py
│       ├── functional_evidence.py
│       └── train.py
├── notebooks/explore.ipynb
├── tests/
├── .env.example
├── compose.yaml
├── Dockerfile
├── Dockerfile.ml
├── pyproject.toml
└── uv.lock
```

## REST API

All endpoints are read-only and available through the frontend's reverse proxy.

| Endpoint (GET) | Purpose |
|---|---|
| `/api/health` | Check imported data availability |
| `/api/overview` | Aggregated statistics |
| `/api/variants` | Filtered, paginated variant records |
| `/api/export` | Filtered CSV export |
| `/api/ml/report` | Verified research benchmark |
| `/api/ml/holdout.csv` | Historical holdout scores and labels |
| `/api/ml/external-holdout.csv` | Additional gene holdout scores and labels |

Dashboard queries support `gene`, `category` and `search`; the variant listing also supports `offset` and `limit` (1–100).

Example: [BRCA1 overview](http://localhost:8501/api/overview?gene=BRCA1).

## Development and Testing

For local development, Python dependencies are managed by uv and frontend dependencies by npm. Both use committed lockfiles.

```bash
uv sync --locked --group ml
uv run --locked --group ml python -m pytest -q
uv run --locked --group ml python -m compileall -q genomivelle
```

On systems where local Python execution is restricted, use the Docker-based test command instead (PowerShell):

```powershell
docker run --rm `
    -v "${PWD}:/workspace:ro" `
    -w /workspace `
    -e UV_PROJECT_ENVIRONMENT=/tmp/genomivelle-venv `
    --entrypoint uv `
    ghcr.io/astral-sh/uv:python3.12-bookworm `
    run --locked --group ml python -m pytest -q -p no:cacheprovider
```

```bash
cd frontend
npm ci
npm test
npm run build
```

GitHub Actions runs backend tests, compilation, CPU benchmark training, Compose configuration validation, frontend tests and the production build.

## Research Integrity and Limitations

Genomivelle is designed for education, exploratory data analysis and reproducible computational research.

- ClinVar labels are submitted interpretations, not definitive clinical truth. The benchmark is not an independent clinical validation.
- Counts represent selected variant–gene records, not patients, disease prevalence, incidence or personal risk.
- Model scores are uncalibrated. They must not be used for diagnosis, treatment, genetic counseling, uncertain-variant reclassification or prediction of individual disease.
- The application does not discover variants or process sequencing reads.

The services bind to localhost by default; public deployment requires a separate security review.

## Contributing and License

Contributions to data quality, scientific methodology, reproducibility, visualization and software engineering are welcome. Use [Conventional Commits](https://www.conventionalcommits.org/), preserve scientific provenance, and run tests before submitting pull requests.

Genomivelle software is licensed under the [MIT License](LICENSE). Third-party software and genomic data retain their respective attribution, licensing and usage terms. See the [source attribution and scientific methodology](docs/machine-learning.md#source-attribution).
