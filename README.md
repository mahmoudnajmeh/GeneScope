# GeneScope

Open-source exploratory analytics for human genetic variation and clinical evidence. The React interface uses D3 and Plotly; FastAPI exposes read-only analytics from PostgreSQL. Python/Pandas processes official NCBI ClinVar data. This is a research and education tool, not a clinical decision system.

## Start on Windows

Preserve your existing `.env` and `data/` when upgrading. If this is a fresh installation, copy `.env.example` to `.env` and set a local database password. Start Docker Desktop and run:

```powershell
docker compose up --build -d
docker compose ps -a
docker compose logs ingest
```

Open http://localhost:8501. The ingestion service exits with code zero after import. Docker uses Linux Python and Node, so no Windows Python executable or npm installation is required. Do not disable Smart App Control.

## Data and methods

Source: https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz. See [dataset layout](data/README.md). The pipeline selects GRCh38 and configured exact gene symbols, preserves clinical significance labels, groups classifications for visualization, deduplicates variation ID/gene pairs, and records the raw archive digest. Missing evaluation dates are excluded from the year chart. The dataset is not a representative population sample. Conflicting and uncertain assertions are not diagnoses. The original source is not bundled here; ingestion uses a supplied local archive or downloads it automatically. Set `FORCE_REFRESH=1` in `.env` only when intentionally fetching a new snapshot, then restore it to zero.

## Development

Generate lockfiles in a trusted Docker environment if host Python is blocked:

```powershell
docker compose run --rm --no-deps --user 0:0 -v "${PWD}:/workspace" -w /workspace api uv lock
docker run --rm -v "${PWD}/frontend:/workspace" -w /workspace node:22-alpine npm install --package-lock-only
```

The initial archive does not contain generated lockfiles because dependency registries were unavailable during authoring. Commit the generated locks after verification. Docker and CI automatically use locked installation when the files exist.

Backend tests: `uv run python -m pytest -q`. Frontend tests: `npm test` from `frontend/`. CI checks both components. The project is MIT licensed; third-party datasets retain their source terms.

## Architecture

Browser → Nginx/React → FastAPI → PostgreSQL. A separate ingestion service reads ClinVar and writes raw, processed and metadata files to the host-mounted data directory. The API does not expose database credentials or write operations.
