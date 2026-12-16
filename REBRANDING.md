# Genomivelle rebranding verification

Official identity: **Genomivelle — Human Genomic Analytics**. Technical identifier: `genomivelle`. Repository: https://github.com/mahmoudnajmeh/Genomivelle.

Verified on December 16, 2026.

## File inventory

| Modified or renamed files | Change |
|---|---|
| `genescope/__init__.py` → `genomivelle/__init__.py` | Package name and identity |
| `genescope/api.py` → `genomivelle/api.py` | Imports, API title, description, CSV download filename |
| `genescope/core.py` → `genomivelle/core.py` | Path only; scientific logic unchanged |
| `genescope/db.py` → `genomivelle/db.py` | Path only; connection logic unchanged |
| `genescope/ingest.py` → `genomivelle/ingest.py` | Imports and acquisition user agent |
| `frontend/src/main.tsx` | Brand name, tagline, footer |
| `frontend/index.html` | Page title and application metadata |
| `frontend/package.json`, `frontend/package-lock.json` | Frontend package identity |
| `pyproject.toml`, `uv.lock` | Python project identity, description, repository URL |
| `Dockerfile` | Package copy path and Uvicorn module |
| `compose.yaml` | Project identity, ingestion module, configurable persistent volume name and external ownership |
| `.env.example` | New-install database defaults and volume settings |
| `.env` (ignored local file) | Explicitly reuse the existing volume as external; retain database credentials |
| `.github/workflows/ci.yml` | Workflow name and Python compilation path |
| `tests/test_api.py`, `tests/test_core.py` | Imports from the renamed package |
| `README.md` | Identity, tagline, badges, repository URLs, commands, package paths, and existing-data startup instructions |
| `LICENSE` | Contributor project identity |
| `notebooks/explore.ipynb` | Notebook heading |
| `REBRANDING.md` | This inventory and verification record |

The existing graphical mark uses the shared initial G. The SVG illustration contains no previous project name; no favicon is present. Graphics, styles, colors, layouts, animations, and visualization code were preserved.

## Verification results

- Backend: all 4 Pytest tests passed using Python 3.12 and `uv run --locked` in Docker. Local Windows application policy blocks `uv`, so the documented Docker alternative was used.
- Frontend: the Vitest test passed; TypeScript validation and the Vite production build passed. `npm.cmd` was used because PowerShell blocks the npm script wrapper.
- All three production images (`genomivelle-api`, `genomivelle-ingest`, `genomivelle-frontend`) built successfully with locked dependencies. The frontend image installs dependencies with `npm ci`.
- `docker compose config --quiet` passed. PostgreSQL and API health checks passed; the frontend is running on localhost port 8501.
- Runtime HTTP checks through Nginx passed for branded HTML, health, overview, BRCA1 filtering, pagination, and CFTR CSV export (6,291 records). The export filename uses the new identifier. API OpenAPI title and description match the official identity.
- Python source compilation passed with a temporary writable bytecode cache.
- Repository scans included hidden and ignored project configuration, documentation, notebook content, and assets; excluded Git history, dependency environments, caches, and generated bundles. Remaining previous-name references are intentional migration documentation, existing database identifiers in local configuration, and the rename inventory above. Generated frontend bundles were also checked for the previous name.
- Scientific data, CSS, visualizations, and the SVG illustration have no Git changes. The renamed core and database modules have the same Git content hashes as their original files.
- No browser-based visual or interaction test was performed. Runtime checks cover HTTP behavior and served production assets.
- Vite reports a nonfatal chunk-size warning for the existing Plotly bundle.

## Data preservation

The existing PostgreSQL volume and role/database identifiers were deliberately retained. The volume is external to the new Compose project, preventing accidental replacement if missing and protecting it from Compose volume deletion. The other existing legacy data volume was untouched.

The API reports **69,959 records across 10 genes** from the preserved snapshot, whose database timestamp remains `2026-12-15T16:21:46.799585+00:00`. Ingestion was built but not executed, preserving imported records and provenance metadata.

SHA-256 verification:

| File | SHA-256 |
|---|---|
| `data/raw/variant_summary.txt.gz` | `317873b4521a42fe77aa8114ee0af0f7c508d013f4c4352b32162730bf858065` |
| `data/processed/genetic_variants.csv` | `4aabb4329e55847eb3f4c1a5a393c874b23b2a64ab4687476fb7c65421bf6306` |
| `data/metadata/dataset_metadata.json` | `030e19555ce9793e9482524839bfa1b8ec4dd9b62611659f893fde2218e6726e` |

The raw archive matches the fingerprint recorded in the existing database and metadata. Processed data and metadata hashes match their values before rebranding.

No commits, pushes, remote URL changes, or GitHub repository rename were performed. The configured Git remote intentionally still points to its original URL for manual handling.
