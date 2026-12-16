# Genomivelle

**Human Genomic Analytics**

**An open-source scientific analytics platform for exploring human genetic variation and clinical evidence.**

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-5.7-3178C6?logo=typescript&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
![uv](https://img.shields.io/badge/uv-Package%20Management-DE5FE9)
![CI](https://github.com/mahmoudnajmeh/Genomivelle/actions/workflows/ci.yml/badge.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

---

## Overview

Genomivelle is an interactive genomic analytics platform designed to make publicly available genetic variation data more accessible, interpretable, and explorable through modern data engineering and visualization techniques.

The platform integrates authentic clinical variation data from the National Center for Biotechnology Information (NCBI) ClinVar database with a reproducible data processing pipeline, relational storage, a read-only analytical REST API, and an interactive React dashboard.

Genomivelle brings together bioinformatics, data analytics, scientific visualization, and full-stack software engineering within a unified research-oriented environment.

The project is intended for educational purposes, exploratory research, and descriptive genomic data analysis.

## Key Features

- Interactive genomic analytics dashboard with dynamic filtering.
- Animated statistical indicators driven by actual API responses.
- Animated DNA double-helix visualization.
- Interactive chromosome atlas covering all 24 nuclear chromosome types.
- Clinical significance classification and distribution analysis.
- Gene-level variation coverage analysis.
- Clinical evaluation timeline based on available evaluation dates.
- Searchable and paginated genetic variant explorer.
- Filtered CSV export for external analytical workflows.
- Automated ClinVar data acquisition and normalization.
- Scientific provenance tracking with SHA-256 dataset fingerprints.
- Reproducible dependency management using uv and npm lockfiles.
- Containerized infrastructure with automated testing and continuous integration.

## Scientific Dataset

Genomivelle uses authentic, publicly available genetic variation records from **NCBI ClinVar**, a public archive of submitted interpretations of human genetic variants and their relationships to health conditions.

| Property | Description |
|---|---|
| Data provider | NCBI ClinVar |
| Data source | ClinVar Variant Summary |
| Reference genome | GRCh38 |
| Organism | Homo sapiens |
| Analytical scope | Selected human genes |
| Source format | GZIP-compressed, tab-separated text |
| Processed format | CSV |
| Record identity | Variation ID and gene symbol |
| Data integrity | SHA-256 |
| Data acquisition | Automated ingestion pipeline |

### Repository Dataset Snapshot

The processed dataset accompanying this repository contains the following records:

| Metric | Value |
|---|---:|
| Variant–gene records | 69,959 |
| Selected genes | 10 |
| Reference assembly | GRCh38 |
| Processing date | December 15, 2026 |

These values describe the dataset snapshot included in the repository. They may change when a newer ClinVar release is downloaded or the selected gene panel is modified.

### Selected Gene Panel

| Gene | Associated research area |
|---|---|
| APOE | Lipid metabolism and neurodegenerative disorders |
| BRCA1 | DNA repair and hereditary cancer susceptibility |
| BRCA2 | DNA repair and hereditary cancer susceptibility |
| CFTR | Chloride transport and cystic fibrosis |
| HTT | Huntington disease |
| LDLR | Cholesterol metabolism and familial hypercholesterolemia |
| MLH1 | DNA mismatch repair and Lynch syndrome |
| MSH2 | DNA mismatch repair and Lynch syndrome |
| PAH | Phenylalanine metabolism and phenylketonuria |
| TP53 | Tumor suppression and genomic stability |

The gene panel represents a deliberately curated analytical subset rather than the complete human genome.

### Clinical Significance

Genomivelle groups original ClinVar clinical significance labels into five analytical categories:

| Category | Description |
|---|---|
| Pathogenic / likely | Pathogenic or likely pathogenic interpretations |
| Benign / likely | Benign or likely benign interpretations |
| Uncertain | Variants of uncertain significance |
| Conflicting | Conflicting submitted classifications |
| Other / not provided | Remaining or unspecified interpretations |

Original clinical significance labels are retained in the processed dataset.

These categories support descriptive visualization and do not constitute independent clinical classifications or medical recommendations.

## System Architecture

Genomivelle follows a modular, containerized architecture that separates presentation, analytical services, data processing, and persistent storage.

```mermaid
flowchart TD
    SOURCE[NCBI ClinVar]
    RAW[Raw Genomic Dataset]
    ETL[Python / Pandas Ingestion Pipeline]
    CSV[Processed CSV Dataset]
    META[Scientific Provenance Metadata]
    DB[(PostgreSQL)]
    API[FastAPI Analytical REST API]
    NGINX[Nginx Reverse Proxy]
    UI[React / TypeScript Dashboard]
    USER[Web Browser]

    SOURCE --> RAW
    RAW --> ETL
    ETL --> CSV
    ETL --> META
    ETL --> DB
    DB <--> API
    API <--> NGINX
    NGINX <--> UI
    UI <--> USER
```

### Architectural Components

| Component | Responsibility |
|---|---|
| Frontend | Interactive dashboard, visualizations, filters, and variant exploration |
| Backend | Read-only analytical API, aggregation, pagination, and CSV export |
| Database | Persistent storage of normalized genetic variation records |
| Data pipeline | Dataset acquisition, filtering, normalization, and ingestion |
| Reverse proxy | Static frontend delivery and API request forwarding |
| Infrastructure | Container orchestration and service health management |
| Continuous integration | Automated backend and frontend verification |

## Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| React 18 | Component-based user interface |
| TypeScript 5.7 | Static type checking |
| Vite 6 | Development tooling and production builds |
| D3.js 7 | Custom scientific visualizations |
| Plotly.js | Interactive analytical charts |
| CSS | Responsive styling and animations |
| Vitest | Frontend unit testing |

### Backend and Data Engineering

| Technology | Purpose |
|---|---|
| Python 3.12 | Application development and data processing |
| FastAPI | Analytical REST API |
| Uvicorn | ASGI application server |
| Pandas | Data transformation and normalization |
| PostgreSQL 16 | Relational data storage |
| Psycopg 3 | PostgreSQL connectivity |
| uv | Python dependency and environment management |
| Pytest | Backend unit testing |
| HTTPX | Python HTTP testing dependency |

### Infrastructure and Development

| Technology | Purpose |
|---|---|
| Docker | Application containerization |
| Docker Compose | Multi-service orchestration |
| Nginx | Frontend hosting and reverse proxy |
| Node.js 22 | Frontend build environment |
| GitHub Actions | Continuous integration |
| Jupyter Notebook | Supplementary exploratory data analysis |
| Git | Version control |

## Data Engineering Pipeline

The ingestion pipeline transforms the original ClinVar dataset into a structured analytical dataset through a series of reproducible processing stages.

```mermaid
flowchart LR
    A[Acquire ClinVar Data]
    B[Calculate SHA-256]
    C[Filter GRCh38]
    D[Select Gene Panel]
    E[Normalize Records]
    F[Classify and Deduplicate]
    G[Import into PostgreSQL]
    H[Generate CSV and Metadata]

    A --> B --> C --> D --> E --> F --> G --> H
```

### Processing Methodology

1. Download the official compressed ClinVar dataset or reuse an existing local archive.
2. Calculate the SHA-256 fingerprint of the original source file.
3. Read the compressed dataset in memory-efficient chunks.
4. Select records associated with the GRCh38 reference assembly.
5. Filter records using exact gene symbols from the configured gene panel.
6. Normalize column names, genomic positions, and evaluation dates.
7. Group clinical significance labels into analytical categories.
8. Remove duplicate variation ID and gene combinations.
9. Import the normalized dataset into PostgreSQL within a database transaction.
10. Generate the processed CSV dataset and scientific provenance metadata.

No synthetic or randomly generated observations are used in the application dataset.

Synthetic fixtures are used exclusively for automated unit testing.

## Project Structure

```text
Genomivelle/
├── .github/
│   └── workflows/
│       └── ci.yml
├── data/
│   ├── raw/
│   ├── processed/
│   │   └── genetic_variants.csv
│   ├── metadata/
│   │   └── dataset_metadata.json
│   └── README.md
├── frontend/
│   ├── src/
│   │   ├── genomic-field.svg
│   │   ├── main.tsx
│   │   ├── model.ts
│   │   ├── model.test.ts
│   │   ├── plotly.d.ts
│   │   ├── style.css
│   │   ├── visuals.tsx
│   │   └── vite-env.d.ts
│   ├── .dockerignore
│   ├── Dockerfile
│   ├── index.html
│   ├── nginx.conf
│   ├── package.json
│   ├── package-lock.json
│   └── tsconfig.json
├── genomivelle/
│   ├── __init__.py
│   ├── api.py
│   ├── core.py
│   ├── db.py
│   └── ingest.py
├── notebooks/
│   └── explore.ipynb
├── tests/
│   ├── test_api.py
│   └── test_core.py
├── .dockerignore
├── .env.example
├── .gitignore
├── .python-version
├── compose.yaml
├── Dockerfile
├── LICENSE
├── pyproject.toml
├── README.md
└── uv.lock
```

The structure above describes the active Genomivelle architecture. Legacy files from the original Streamlit implementation are not part of the current application runtime.

## Getting Started

### Prerequisites

- Git
- Docker Desktop or Docker Engine
- Docker Compose v2
- An active internet connection for the initial image build and ClinVar dataset acquisition

Python, Node.js, and PostgreSQL do not need to be installed separately on the host when running Genomivelle through Docker.

### 1. Clone the Repository

```bash
git clone https://github.com/mahmoudnajmeh/Genomivelle.git

cd Genomivelle
```

### 2. Configure Environment Variables

Create a local environment configuration using the provided template.

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

**Linux and macOS**

```bash
cp .env.example .env
```

Open the `.env` file and configure the database password.

```dotenv
POSTGRES_DB=genomivelle
POSTGRES_USER=genomivelle
POSTGRES_PASSWORD=your_secure_local_password
POSTGRES_HOST=db
POSTGRES_PORT=5432
POSTGRES_VOLUME_NAME=genomivelle_postgres_data
POSTGRES_VOLUME_EXTERNAL=false
APP_PORT=8501
CLINVAR_URL=https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz
CLINVAR_GENES=BRCA1,BRCA2,TP53,CFTR,APOE,HTT,MLH1,MSH2,LDLR,PAH
```

The `.env` file contains local configuration and database credentials and must never be committed to version control.

#### Existing installations: preserve imported data

Keep your existing `.env` database name, user, and password. Changing `POSTGRES_DB` or `POSTGRES_USER` does not rename an initialized PostgreSQL database or role. New installations use `genomivelle`; existing databases do not need to be renamed.

Before starting from a renamed checkout, use `docker volume ls` and `docker volume inspect <volume>` to identify the existing PostgreSQL volume. Stop the previous application stack with `docker compose stop` from its original checkout (or `docker compose -p <previous-project> stop`); never run two database containers against the same volume. Back up the existing database with `pg_dump` before any database migration.

For the original default installation, retain these compatibility values in your local `.env`:

```dotenv
POSTGRES_DB=genescope
POSTGRES_USER=genescope
POSTGRES_VOLUME_NAME=genescope_postgres_data
POSTGRES_VOLUME_EXTERNAL=true
```

These are intentional storage compatibility identifiers, not application branding. Use your actual existing identifiers if they differ. Marking the existing volume external makes Compose fail if it is missing and protects it from `docker compose down -v`. Do not delete, prune, or rename the existing volume. The separate legacy `genescope_clinvar_data` volume, if present, must also be retained.

The Compose project, images, containers, and network now use `genomivelle`. Generic service names (`db`, `ingest`, `api`, `frontend`) stay the same so internal routing continues to work.

To restart against an existing imported snapshot without running ingestion or rewriting scientific metadata:

```bash
docker compose up -d db
docker compose build api frontend
docker compose up -d --no-deps api frontend
```

Keep the host `data/` directory intact, including raw archives, processed records, and provenance metadata. Run the normal ingestion startup below only for a new installation or an intentional dataset refresh.

### 3. Build and Start the Application

Ensure Docker is running.

**Windows PowerShell**

```powershell
docker compose up `
    --build `
    -d
```

**Linux and macOS**

```bash
docker compose up \
    --build \
    -d
```

During the initial startup, Docker Compose builds the application images, initializes PostgreSQL, executes the ClinVar ingestion pipeline, starts the FastAPI service, and launches the frontend.

### 4. Verify Service Status

```bash
docker compose ps -a

docker compose logs ingest
```

The expected service states are:

| Service | Expected status |
|---|---|
| db | Running and healthy |
| ingest | Exited with code 0 |
| api | Running and healthy |
| frontend | Running |

The ingestion service is designed to terminate successfully after completing data processing and database import.

### 5. Access Genomivelle

Open the following address in a web browser:

**http://localhost:8501**

The default application port can be changed through `APP_PORT` in the `.env` file.

FastAPI and PostgreSQL communicate internally through the Docker network and are not directly published to the host.

## Dataset Management

### Raw Data

```text
data/raw/variant_summary.txt.gz
```

Contains the original compressed ClinVar dataset.

The raw archive is excluded from Git version control because of its potentially large size. It is downloaded automatically during ingestion if no local copy exists.

### Processed Data

```text
data/processed/genetic_variants.csv
```

Contains the normalized and deduplicated genetic variation records used for analytical processing.

The processed dataset is available for independent exploration using Python, Pandas, Jupyter Notebook, or other compatible analytical tools.

### Scientific Metadata

```text
data/metadata/dataset_metadata.json
```

Contains the provenance information associated with the processed dataset:

- Original source URL.
- SHA-256 fingerprint of the raw archive.
- Reference genome assembly.
- Selected gene symbols.
- Number of processed records.
- Processing timestamp in UTC.

The processing timestamp indicates when the dataset was processed. It should not be interpreted as the publication date of the underlying ClinVar release.

For additional dataset documentation, see [data/README.md](data/README.md).

### Refresh the ClinVar Dataset

By default, the ingestion pipeline reuses the existing raw archive.

To explicitly download and process the latest dataset available from the configured ClinVar source, run:

**Windows PowerShell**

```powershell
docker compose run `
    --rm `
    -e FORCE_REFRESH=1 `
    ingest
```

**Linux and macOS**

```bash
docker compose run \
    --rm \
    -e FORCE_REFRESH=1 \
    ingest
```

A successful ingestion updates the PostgreSQL records, processed CSV file, and dataset metadata.

Refresh the dashboard to retrieve the updated analytical results.

Genomivelle does not continuously synchronize with ClinVar. Dataset freshness depends on the most recent successful acquisition.

## REST API

Genomivelle provides a read-only REST API for accessing the curated genomic dataset.

All public application endpoints are accessible through the Nginx reverse proxy.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Verify availability of imported genomic data |
| GET | `/api/overview` | Retrieve aggregated analytical results |
| GET | `/api/variants` | Retrieve paginated genetic variation records |
| GET | `/api/export` | Export matching records as CSV |

### Supported Query Parameters

| Parameter | Description |
|---|---|
| `gene` | Filter by exact gene symbol |
| `category` | Filter by analytical clinical classification |
| `search` | Search variant names, conditions, or exact variation IDs |
| `offset` | Number of records to skip for pagination |
| `limit` | Number of records to return, between 1 and 100 |

The `offset` and `limit` parameters apply to the variant listing endpoint.

### Example Requests

Retrieve the dataset overview:

```text
http://localhost:8501/api/overview
```

Retrieve statistics for BRCA1:

```text
http://localhost:8501/api/overview?gene=BRCA1
```

Retrieve the first 25 BRCA2 records:

```text
http://localhost:8501/api/variants?gene=BRCA2&offset=0&limit=25
```

Export CFTR records:

```text
http://localhost:8501/api/export?gene=CFTR
```

Database queries use parameterized values for user-supplied filters and search input.

## Development

### Backend Dependency Management

Genomivelle uses uv for Python environment and dependency management.

The backend dependencies are defined in:

```text
pyproject.toml
uv.lock
.python-version
```

Install the locked Python dependencies:

```bash
uv sync --locked
```

Run the backend test suite:

```bash
uv run --locked python -m pytest -q
```

Validate Python source compilation:

```bash
uv run --locked python -m compileall -q genomivelle
```

### Backend Testing with Docker

If local Python execution is restricted by Windows application control policies, use a temporary Docker container instead of modifying operating system security settings.

```powershell
docker run `
    --rm `
    -v "${PWD}:/workspace:ro" `
    -w /workspace `
    -e UV_PROJECT_ENVIRONMENT=/tmp/genomivelle-venv `
    --entrypoint uv `
    ghcr.io/astral-sh/uv:python3.12-bookworm `
    run --locked python -m pytest -q -p no:cacheprovider
```

This runs the backend tests using a Linux Python environment without requiring the local Windows virtual environment.

### Update the Python Lockfile

If backend dependencies are intentionally modified, regenerate the lockfile:

```bash
uv lock
```

For Windows environments where local Python execution is restricted:

```powershell
docker run `
    --rm `
    -v "${PWD}:/workspace" `
    -w /workspace `
    --entrypoint uv `
    ghcr.io/astral-sh/uv:python3.12-bookworm `
    lock --python 3.12
```

Commit the updated `pyproject.toml` and `uv.lock` together after verification.

### Frontend Development

Navigate to the frontend directory:

```bash
cd frontend

npm ci
```

Run the frontend test suite:

```bash
npm test
```

Run TypeScript validation and generate the production build:

```bash
npm run build
```

Check frontend dependencies for reported security vulnerabilities:

```bash
npm audit
```

### Rebuild the Frontend Independently

From the repository root:

```powershell
docker compose up `
    -d `
    --build `
    --no-deps `
    frontend
```

This rebuilds the frontend without rebuilding the backend or rerunning the ingestion pipeline.

## Testing and Quality Assurance

Genomivelle includes automated verification for its data processing and application logic.

| Test area | Framework | Coverage |
|---|---|---|
| Clinical classification | Pytest | Classification mapping |
| Data normalization | Pytest | Assembly filtering, gene selection, and deduplication |
| API query construction | Pytest | Parameterized filters and search values |
| Frontend query handling | Vitest | Preservation of search characters |
| TypeScript validation | TypeScript | Static type correctness |
| Production compilation | Vite | Frontend build validation |
| Python compilation | compileall | Python source syntax |

The existing automated tests provide focused unit-level verification. They do not constitute comprehensive clinical validation, full end-to-end testing, or exhaustive security assessment.

## Continuous Integration

GitHub Actions automatically executes the continuous integration workflow on pushes and pull requests.

The workflow consists of two independent jobs.

**Backend**

- Configure Python 3.12.
- Install uv.
- Synchronize Python dependencies.
- Execute Pytest.
- Validate Python source compilation.

**Frontend**

- Configure Node.js 22.
- Install frontend dependencies.
- Execute Vitest.
- Validate TypeScript.
- Generate the production build.

Workflow configuration:

[.github/workflows/ci.yml](.github/workflows/ci.yml)

Both dependency lockfiles are included in version control to support reproducible dependency installation.

## Docker Service Management

View running services:

```bash
docker compose ps
```

Inspect application logs:

```bash
docker compose logs api

docker compose logs frontend

docker compose logs ingest
```

Restart the frontend:

```bash
docker compose restart frontend
```

Stop the application:

```bash
docker compose down
```

PostgreSQL data is preserved in a named Docker volume when the application is stopped using the standard `docker compose down` command.

Raw data, processed datasets, and metadata are stored in the repository's host-mounted `data/` directory.

## Scientific Interpretation and Limitations

Genomivelle is a descriptive analytical platform and must be interpreted within the limitations of its source dataset and processing methodology.

- ClinVar records represent submitted interpretations rather than independently verified clinical conclusions.
- Clinical interpretations may change as new scientific evidence becomes available.
- Conflicting classifications reflect differences between submitted interpretations.
- Variants of uncertain significance must not be interpreted as pathogenic solely because their significance remains unresolved.
- Record counts do not represent patient counts, disease prevalence, incidence, mutation rates, or individual genetic risk.
- The selected gene panel is not representative of the complete human genome.
- The chromosome atlas visualizes record counts rather than physical chromosome lengths or genomic coordinates.
- Evaluation-year visualizations include records with valid evaluation dates only.
- Dataset processing timestamps do not establish the publication dates of individual clinical evaluations.
- The platform does not perform genetic sequencing, variant calling, clinical diagnosis, or personalized medical risk prediction.

Genomivelle is intended exclusively for educational use, descriptive analytics, and exploratory research.

**It must not be used as a substitute for professional medical advice, clinical genetic testing, or qualified genetic counseling.**

## Security and Privacy

The application is designed around publicly available genomic variation data.

Genomivelle does not require user accounts or the submission of personal genetic information.

The current implementation includes:

- Environment-based database configuration.
- Localhost-only frontend port binding.
- Internal database and backend networking.
- Parameterized analytical queries.
- Read-only public API endpoints.
- Version-controlled dependency lockfiles.
- Automated source and dependency verification commands.

The current Docker configuration is intended primarily for local research and development. Public deployment would require additional security controls, infrastructure hardening, monitoring, and an appropriate deployment review.

## Contributing

Contributions are welcome from developers, data analysts, students, researchers, and members of the open-source community.

Potential areas of contribution include:

- Scientific data visualization.
- Genomic data processing.
- Bioinformatics methodology.
- Accessibility and responsive design.
- Automated testing.
- Performance optimization.
- Documentation and scientific reproducibility.

Contributors should preserve the scientific integrity of the dataset, maintain clear and readable source code, and verify changes before submitting pull requests.

Please follow the existing project architecture and use Conventional Commits for commit messages.

## License

Genomivelle is distributed under the **MIT License**.

See the [LICENSE](LICENSE) file for the complete software license.

The MIT License applies to the Genomivelle software. Third-party dependencies and source datasets remain subject to their respective terms, licenses, and attribution requirements.

## References and Acknowledgements

Genomivelle uses publicly available genomic information provided by NCBI ClinVar and the scientific community contributing clinical variation interpretations.

- [NCBI ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/)
- [ClinVar Data Downloads](https://www.ncbi.nlm.nih.gov/clinvar/docs/downloads/)
- [ClinVar Variant Summary Dataset](https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz)
- [Genome Reference Consortium](https://www.ncbi.nlm.nih.gov/grc)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Pandas Documentation](https://pandas.pydata.org/docs/)
- [D3.js Documentation](https://d3js.org/)
- [Plotly.js Documentation](https://plotly.com/javascript/)
- [uv Documentation](https://docs.astral.sh/uv/)

---

**Genomivelle**

Human Genomic Analytics

Built with Python, TypeScript, and open-source scientific technologies.
