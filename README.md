# GeneScope

An open-source, educational genomic evidence dashboard using public NCBI ClinVar data. Explore variant classifications, gene distributions, chromosome coordinates and review status with reproducible data provenance.

## Start on Windows 11

Install and start Docker Desktop (Linux containers). Open PowerShell in the extracted GeneScope directory:

```powershell
Copy-Item .env.example .env
notepad .env
```

Replace `POSTGRES_PASSWORD` with a local password, save, then run:

```powershell
docker compose up --build -d
```

The ingestion service automatically downloads the official compressed ClinVar summary, filters GRCh38 records to the ten configured genes, and loads PostgreSQL. The application starts only after ingestion succeeds. No manual dataset download or API key is required. Internet access and sufficient disk space for the full compressed source are necessary on first run. Open http://localhost:8501 after ingestion completes.

```powershell
docker compose logs -f ingest
docker compose ps
```

To stop without losing the snapshot:

```powershell
docker compose down
```

To explicitly refresh the snapshot while the database is running:

```powershell
docker compose run --rm -e FORCE_REFRESH=1 ingest
```

The dashboard cache expires within five minutes; restart the app for immediate refresh. Avoid `docker compose down -v` unless you intend to delete the database and cached download. Keep `.env` private; only `.env.example` belongs in Git.

## Architecture

NCBI HTTPS download → chunked Pandas normalization → transactional PostgreSQL import → Streamlit / Plotly dashboard. The source URL, retrieval time, selected genes and SHA-256 digest are stored alongside the snapshot. A failed refresh does not replace the previous database snapshot. The application is bound to localhost by default.

## Scientific scope

The default genes are BRCA1, BRCA2, TP53, CFTR, APOE, HTT, MLH1, MSH2, LDLR and PAH. This deliberately limited scope is suitable for learning and does not represent the entire human genome. Change `CLINVAR_GENES` in `.env` and recreate the services to change scope. The importer downloads the full official summary but stores only selected records. Multi-gene labels do not match exact single-gene filters. Counts describe submitted records, not disease prevalence or individual risk. Original significance labels remain available. The project is not a clinical diagnostic tool.

Data source: [NCBI ClinVar downloads](https://www.ncbi.nlm.nih.gov/clinvar/docs/downloads/). See [NCBI guidance](https://www.ncbi.nlm.nih.gov/clinvar/docs/maintenance_use/). Source data are not included in this archive; first-run ingestion retrieves the real dataset. Snapshot contents may change as ClinVar updates. The code license does not override third-party data terms.

## Learn the project

1. Read `genescope/core.py` to understand assembly selection, classification grouping and distinct counts.
2. Read `genescope/ingest.py` to follow the ETL pipeline and transaction.
3. Open the dashboard and compare review status with classifications for different genes.
4. Export a filtered CSV and examine it using `notebooks/explore.ipynb`.

## Tests

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
```

The unit tests use synthetic fixtures exclusively, not fabricated application data. GitHub Actions runs the unit tests and syntax checks. Docker integration and live-data behavior must be verified on a machine with Docker and network access.

## License

MIT for project code. See LICENSE.
