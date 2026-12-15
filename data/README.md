# Dataset layout

The sole upstream dataset is the official NCBI ClinVar `variant_summary.txt.gz` file. One source file is sufficient for this curated analysis. No artificial observations are included.

- `raw/variant_summary.txt.gz`: original compressed download, reused if supplied locally.
- `processed/genetic_variants.csv`: selected GRCh38 records for exact gene symbols, deduplicated by variation ID and gene.
- `metadata/dataset_metadata.json`: source URL, raw SHA-256, assembly, selection and record count.

These files are produced on ingestion and are visible on the host. A legacy `data/variant_summary.txt.gz` is copied into `raw/` automatically. The raw archive is ignored by Git because it can exceed GitHub limits. Check processed file size before committing. Counts are not patient counts, prevalence, or individual risk. See https://www.ncbi.nlm.nih.gov/clinvar/docs/downloads/.
