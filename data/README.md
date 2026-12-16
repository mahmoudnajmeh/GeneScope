# Dataset layout

The original genomic dashboard uses NCBI ClinVar, unchanged from the supplied 69,959-record snapshot.

- `raw/variant_summary.txt.gz`: original dashboard download, reused if supplied locally.
- `processed/genetic_variants.csv`: selected GRCh38 records, deduplicated by variation ID and gene.
- `metadata/dataset_metadata.json`: source URL, raw SHA-256, assembly, selection and record count.
- `ml/enrichment/`: real processed ML candidate and annotation datasets from ClinVar, gnomAD, UCSC, UniProt, Ensembl and MaveDB.
- `ml/reference/`: measured benchmark report, held-out scores, functional assay concordance and optional serialized CPU model.

Default ingestion reuses the verified bundled snapshot. An explicit `FORCE_REFRESH=1` or a different configured gene panel uses the acquisition pipeline instead. Raw archives and download caches are ignored by Git because they can be large. The ML tables are small, source-linked subsets, not complete upstream databases. See [the ML artifact layout](ml/README.md), [methodology](../docs/machine-learning.md) and [ClinVar downloads](https://www.ncbi.nlm.nih.gov/clinvar/docs/downloads/).

These are variant records, not patient counts, prevalence or individual disease risks. No synthetic observations are used.
