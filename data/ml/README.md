# Machine learning datasets and artifacts

## Reproducible inputs

All included CSV tables contain selected real source records or features derived from those records. The original dashboard CSV and its clinical labels are preserved.

| File in enrichment/ | Records | Description |
|---|---:|---|
| candidates.csv | 9,916 | Selected ClinVar missense SNVs, including 5,734 additional eligible records |
| gnomad.csv | 2,851 | Exact PASS allele-frequency matches, gnomAD exomes 4.1.1 |
| conservation.csv | 9,916 | UCSC phyloP and phastCons 100-way scores |
| uniprot.csv | 9,685 | Reviewed protein features with matched transcript and reference residue |
| ensembl.csv | 9,860 | Canonical transcript coding coordinates and exon context |
| mavedb.csv | 989 | Matched experimental functional assay scores, for evaluation only |
| mavedb_sources.json | | Assay identifiers, source metadata, attribution and matching information |
| manifest.json | | Source URLs, retrieval timestamps, SHA-256 fingerprints and coverage |

A missing annotation is not negative evidence; in particular missing gnomAD frequency is not zero. Numerical imputation is fitted inside each training fold.

## Outputs

- `reference/report.json`: actual measured enriched benchmark, cohorts, metrics, source digests and versions.
- `reference/holdout.csv`: historical BRCA2/TP53 holdout scores.
- `reference/external_holdout.csv`: additional MYH7/PALB2 gene holdout scores.
- `reference/functional_evidence.json`: assay concordance, with exploratory development results separated from holdout results.
- `reference/model.joblib`: optional bundled locally trained pipeline, excluded from version control.
- `runs/<run-id>/`: local models and reports.
- `latest.json`: atomic pointer to the most recent successful local run.
- `mlflow.db` and `mlruns/`: local experiment metadata and artifacts.

The report and source tables are tracked; local runs and tracking files are ignored. Never deserialize an untrusted joblib file. The API does not deserialize models. The supplied model was fitted in the training environment from the included datasets.

The API validates both dashboard fingerprints and enrichment file digests. If data changes, rebuild enrichment and retrain. All results are research benchmarks, not clinically validated decisions or individual disease probabilities.

See [methodology and source attribution](../../docs/machine-learning.md).
