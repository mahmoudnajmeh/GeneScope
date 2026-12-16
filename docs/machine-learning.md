# Machine learning research

## Research question

How well can nucleotide, amino-acid, population-frequency, conservation, protein and transcript features distinguish existing ClinVar benign/likely benign and pathogenic/likely pathogenic labels in genes excluded from model development?

This supervised research benchmark is not a clinical decision system, variant discovery tool or disease predictor. The original genomic dashboard and its 69,959-record snapshot remain unchanged.

## Data preparation and provenance

The original 4,182 eligible records retain their original labels and substitution features. Additional records were obtained from the official ClinVar variant summary collected on December 16, 2026. Twenty-one additional genes extend the ML panel to 31 genes. Eligibility requires unambiguous single-base GRCh38 alleles, a coding substitution with a non-identical standard amino-acid substitution, a binary ClinVar label, and review criteria or expert review. Duplicate variation IDs and exact genomic alleles are removed. Uncertain or conflicting labels are excluded.

The resulting 9,916 candidates are joined to annotations by checked identifiers and genomic alleles:

| Source | Feature or evaluation evidence | Matched records |
|---|---|---:|
| ClinVar | Reviewed binary classifications and substitutions | 9,916 |
| gnomAD exomes 4.1.1 | Log-transformed overall and group maximum allele frequencies for exact PASS alleles | 2,851 |
| UCSC GRCh38 | phyloP100way and phastCons100way conservation at the variant position | 9,916 |
| UniProt | Reviewed canonical protein context, relative position, domains, binding/active sites and membrane annotations, with transcript and reference residue checks | 9,685 |
| Ensembl GRCh38 | Canonical coding relative position and distance to exon edge, with allele/strand and coordinate checks | 9,860 |
| MaveDB | Experimental substitution scores with checked protein/transcript identity, evaluation only | 989 |

The source URLs, dates, upstream response checksums, selected table fingerprints and coverage are recorded in `data/ml/enrichment/manifest.json`. The table subsets are bundled; the full raw archives and response cache are not.

The base substitution and coarse amino-acid chemistry features are retained. The model excludes variation IDs, gene identity, raw genomic position, clinical label text, conditions, review status, functional assay scores and evaluation dates. Missing annotations are preserved as missing values and handled by training-fold-only imputation. Missing gnomAD records are never interpreted as an allele frequency of zero.

## Development and evaluation

The original historical holdout contains the same 1,251 BRCA2 and TP53 variants and labels as benchmark version 1. This enables direct comparison but the historical benchmark results were already known before version 2. A separate 482-variant MYH7 and PALB2 gene holdout extends the evaluation. Neither holdout is used for model fitting, preprocessing, threshold selection or model selection.

Development contains 6,688 variants from 19 genes with at least ten examples of each class. Eight other genes (1,495 eligible variants) do not meet that support threshold and are not used in fitting or model selection. Every leave-one-gene-out fold refits preprocessing, imputation and sample weights using only its training genes.

Eight candidates are compared by mean gene-level validation ROC-AUC: prior dummy baseline, logistic regression, XGBoost with the original substitution features, two enriched XGBoost configurations, LightGBM, CatBoost and random forest. The highest mean validation ROC-AUC determines the selected model, then it is fitted once on all development genes. A fixed score threshold of 0.5 is used for confusion matrices and threshold-based metrics. Scores are uncalibrated classifier outputs, not disease probabilities.

## Measured reference run

| Model | Development cross-validation ROC-AUC |
|---|---:|
| Prior baseline | 0.5000 |
| Logistic regression | 0.9192 |
| XGBoost (base features) | 0.7485 |
| XGBoost | 0.9258 |
| XGBoost (depth 5) | 0.9244 |
| LightGBM | 0.9232 |
| CatBoost (selected) | 0.9297 |
| Random Forest | 0.9240 |

| Metric | Historical baseline | Enriched historical holdout | Additional gene holdout |
|---|---:|---:|---:|
| Records | 1,251 | 1,251 | 482 |
| ROC-AUC | 0.7104 | 0.9579 | 0.9835 |
| Balanced accuracy | 0.6474 | 0.8762 | 0.9007 |
| Average precision | 0.4868 | 0.8894 | 0.9953 |
| F1 | 0.5063 | 0.8243 | 0.8991 |

The historical confusion matrix is `[[826, 63], [64, 298]]` (rows: source label, columns: model decision). All errors are retained. The two holdouts have different class prevalences; their average precision cannot be directly compared without that context.

Experimental MaveDB scores are reserved for concordance, never incorporated into the training target or features. The report includes separate within-assay Spearman correlations on historical holdout predictions and exploratory development-fold predictions. These assays may also have contributed evidence to ClinVar labels, so they do not establish clinical independence.

## Reproduce locally

From the repository root, keep Docker Desktop running. Run the separate locked CPU trainer:

```powershell
docker compose run --build --rm trainer
```

Training uses two CPU threads by default; optional `ML_THREADS` in the local `.env` accepts 1–4. The trainer has no network access at runtime, MLflow telemetry is disabled, and data comes from the bundled enrichment tables. The ordinary dashboard does not load ML dependencies. The container build may download dependencies.

Start the application and optional local tracking:

```powershell
docker compose up -d --build
docker compose up -d --build mlflow
```

Visit [the research page](http://localhost:8501/research) and [MLflow](http://127.0.0.1:5000), or the configured ports. A new run writes the model, report and holdout predictions in `data/ml/runs/<run-id>/` and MLflow records local experiment metadata. On a clean installation, ingestion loads the verified bundled dashboard CSV without re-downloading the raw archive. The reference report is available immediately without retraining; it does not include another machine's local MLflow history.

To refresh annotation datasets explicitly, use the separate network-enabled acquisition service:

```powershell
docker compose run --build --rm enrichment
docker compose run --build --rm trainer
```

A fresh acquisition may download hundreds of megabytes and take several minutes or longer, depending on public source availability. The acquisition cache is under `data/raw/ml_cache`; use a new cache directory for a fresh independent retrieval. Because source databases change, later releases may produce different results. A change to the original dashboard snapshot requires rebuilding enrichment. Keep the existing `.env`, Git history, raw data and PostgreSQL volume when replacing project files.

Native training is also supported where the operating system permits execution of installed binaries:

```powershell
uv sync --locked --group ml
uv run --locked --group ml python -m genomivelle.ml.train
```

Use the associated local MLflow server for native runs because artifact paths are environment-specific.

## Scientific limitations

- These measurements assess separation of existing reviewed ClinVar labels in a selected panel, not accuracy against independent clinical truth or individual risks.
- ClinVar classifications may already use population frequency, conservation and experimental evidence. Overlap creates potential evidence circularity even though gene-level train/test splits and exact allele deduplication are enforced.
- The model does not provide sequence-context or full protein-structure modeling, calibrated probabilities, independent temporal validation or validated VUS reclassification.
- Gene and source selection, class imbalance, missing annotations and population representation restrict generalization. Future work should evaluate time-separated labels and independent functional or expert-curated evidence, calibration and confidence intervals.

## Source attribution

- [NCBI ClinVar downloads](https://www.ncbi.nlm.nih.gov/clinvar/docs/downloads/), [classification](https://www.ncbi.nlm.nih.gov/clinvar/docs/clinsig/) and [review status](https://www.ncbi.nlm.nih.gov/clinvar/docs/review_status/).
- [gnomAD](https://gnomad.broadinstitute.org/) and [terms of use](https://gnomad.broadinstitute.org/terms); the exomes 4.1.1 subset is retrieved from the UCSC track API.
- [UCSC Genome Browser API](https://genome.ucsc.edu/goldenPath/help/api.html) and [data use information](https://genome.ucsc.edu/conditions.html).
- [UniProt](https://www.uniprot.org/) and [license](https://www.uniprot.org/help/license).
- [Ensembl REST](https://rest.ensembl.org/) and [data use](https://www.ensembl.org/info/about/legal/index.html).
- [MaveDB](https://www.mavedb.org/), with exact score set metadata, original citations and license information in the included `mavedb_sources.json`.

The project's MIT license applies to project code. External source data retain their respective attribution and usage terms.
