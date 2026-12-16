import { useEffect, useState } from "react";
import { AnimatedNumber, Helix } from "./visuals";
import "./research.css";

type Evaluation = {
  records: number;
  positive: number;
  negative: number;
  roc_auc: number;
  average_precision: number;
  balanced_accuracy: number;
  f1: number;
  confusion_matrix: number[][];
};

type GeneEvaluation = Evaluation & {
  gene: string;
};

type Comparison = {
  name: string;
  mean_roc_auc: number;
  mean_balanced_accuracy: number;
  folds: GeneEvaluation[];
};

export type ResearchReport = {
  run_id: string;
  origin: "local" | "bundled";
  benchmark_version?: number;
  source_records_added?: number;
  enrichment_manifest_sha256?: string;
  enrichment_coverage?: Record<string, number>;
  external_holdout_genes?: string[];
  external_holdout_records?: number;
  external_holdout?: Evaluation;
  external_holdout_by_gene?: GeneEvaluation[];
  trained_at: string;
  source: string;
  source_snapshot_sha256: string;
  training_csv_sha256: string;
  snapshot_records: number;
  eligible_records: number;
  development_records: number;
  holdout_records: number;
  excluded_development_records: number;
  excluded_development_genes: string[];
  development_genes: string[];
  holdout_genes: string[];
  minimum_development_class_support: number;
  features: string[];
  model: string;
  validation: Comparison[];
  holdout: Evaluation;
  holdout_by_gene: GeneEvaluation[];
  versions: Record<string, string>;
};

const number = new Intl.NumberFormat("en-US");

export function metric(value: number): string {
  return (value * 100).toFixed(1) + "%";
}

const trainingCommand = "docker compose run --build --rm trainer";

function Metric({
  label,
  value,
  note,
}: {
  label: string;
  value: string;
  note: string;
}) {
  return (
    <article className="research-metric">
      <span>{label}</span>
      <strong>{value}</strong>
      <small>{note}</small>
    </article>
  );
}

function ComparisonChart({ report }: { report: ResearchReport }) {
  return (
    <section className="research-panel">
      <h2>Model selection</h2>
      <p className="research-muted">
        Mean ROC-AUC across development-gene folds. Each fold entirely excludes
        its validation gene during fitting.
      </p>
      <div className="research-compare">
        {report.validation.map((item) => (
          <div className="research-bar-row" key={item.name}>
            <div className="research-bar-label">
              <strong>{item.name}</strong>
              {item.name === report.model && (
                <span className="research-selected">Selected</span>
              )}
              <b>{metric(item.mean_roc_auc)}</b>
            </div>
            <div
              className="research-bar-track"
              role="meter"
              aria-label={`${item.name} mean validation ROC-AUC`}
              aria-valuenow={item.mean_roc_auc}
              aria-valuemin={0}
              aria-valuemax={1}
            >
              <span
                className={item.name === report.model ? "selected" : ""}
                style={{ width: metric(item.mean_roc_auc) }}
              />
            </div>
          </div>
        ))}
      </div>
      <div className="research-axis">
        <span>0</span>
        <span>0.5 · Chance</span>
        <span>1.0</span>
      </div>
    </section>
  );
}

function ConfusionMatrix({ report }: { report: ResearchReport }) {
  const [[tn, fp], [fn, tp]] = report.holdout.confusion_matrix;
  return (
    <section className="research-panel">
      <h2>Held-out confusion matrix</h2>
      <p className="research-muted">
        Research scores thresholded at 0.5; rows are ClinVar labels.
      </p>
      <div
        className="research-matrix"
        role="table"
        aria-label="Confusion matrix"
      >
        <div role="row">
          <span role="columnheader">Actual / model</span>
          <span role="columnheader">Benign</span>
          <span role="columnheader">Pathogenic</span>
        </div>
        <div role="row">
          <strong role="rowheader">Benign</strong>
          <span role="cell" className="matrix-correct">
            {number.format(tn)}
          </span>
          <span role="cell" className="matrix-error">
            {number.format(fp)}
          </span>
        </div>
        <div role="row">
          <strong role="rowheader">Pathogenic</strong>
          <span role="cell" className="matrix-error">
            {number.format(fn)}
          </span>
          <span role="cell" className="matrix-correct">
            {number.format(tp)}
          </span>
        </div>
      </div>
      <p className="research-muted">
        Errors are retained and shown, not removed from the evaluation.
      </p>
    </section>
  );
}

function Benchmark({ report }: { report: ResearchReport }) {
  return (
    <>
      <div className="research-metrics">
        <Metric
          label="Holdout ROC-AUC"
          value={metric(report.holdout.roc_auc)}
          note="Discrimination, not diagnostic accuracy"
        />
        <Metric
          label="Balanced accuracy"
          value={metric(report.holdout.balanced_accuracy)}
          note="At a fixed score threshold of 0.5"
        />
        <Metric
          label="Average precision"
          value={metric(report.holdout.average_precision)}
          note={`Positive prevalence: ${metric(report.holdout.positive / report.holdout.records)}`}
        />
        <Metric
          label="F1 score"
          value={metric(report.holdout.f1)}
          note="Pathogenic/likely label on holdout"
        />
      </div>

      <section className="research-cohort research-panel">
        <div>
          <span>Source snapshot</span>
          <strong>
            <AnimatedNumber value={report.snapshot_records} />
          </strong>
          <small>
            ClinVar dashboard records
            {report.source_records_added !== undefined &&
              ` · +${number.format(report.source_records_added)} eligible ML records`}
          </small>
        </div>
        <div>
          <span>Eligible missense variants</span>
          <strong>
            <AnimatedNumber value={report.eligible_records} />
          </strong>
          <small>Reviewed binary labels</small>
        </div>
        <div>
          <span>Development cohort</span>
          <strong>
            <AnimatedNumber value={report.development_records} />
          </strong>
          <small title={report.development_genes.join(", ")}>
            {report.development_genes.length > 6
              ? `${report.development_genes.length} development genes`
              : report.development_genes.join(" · ")}
          </small>
        </div>
        <div>
          <span>Historical gene holdout</span>
          <strong>
            <AnimatedNumber value={report.holdout_records} />
          </strong>
          <small>{report.holdout_genes.join(" · ")}</small>
        </div>
        <p className="research-muted">
          {number.format(report.excluded_development_records)} eligible records
          excluded from development because{" "}
          {report.excluded_development_genes.join(", ")} did not meet the
          minimum of {report.minimum_development_class_support} examples per
          class per gene.
          {report.external_holdout && (
            <> Additional held-out genes: {report.external_holdout_genes?.join(" · ")}
              {" "}({number.format(report.external_holdout.records)} records,
              ROC-AUC {metric(report.external_holdout.roc_auc)}).
            </>
          )}
        </p>
      </section>

      <div className="research-grid">
        <ComparisonChart report={report} />
        <ConfusionMatrix report={report} />
      </div>
      <section className="research-panel">
        <div className="research-panel-heading">
          <div>
            <h2>Generalization by gene</h2>
            <p className="research-muted">
              These genes were not used for preprocessing, fitting or model
              selection. The summary metrics above use the original BRCA2 and
              TP53 holdout for comparison; additional genes are reported separately.
            </p>
          </div>
          <a className="research-action" href="/api/ml/holdout.csv">
            Export holdout CSV ↓
          </a>
        </div>
        <div className="research-table-wrap">
          <table>
            <thead>
              <tr>
                <th scope="col">Gene</th>
                <th scope="col">Records</th>
                <th scope="col">Benign</th>
                <th scope="col">Pathogenic</th>
                <th scope="col">ROC-AUC</th>
                <th scope="col">Balanced accuracy</th>
                <th scope="col">Average precision</th>
              </tr>
            </thead>
            <tbody>
              {[...report.holdout_by_gene, ...(report.external_holdout_by_gene ?? [])].map((item) => (
                <tr key={item.gene}>
                  <th scope="row">{item.gene}</th>
                  <td>{number.format(item.records)}</td>
                  <td>{number.format(item.negative)}</td>
                  <td>{number.format(item.positive)}</td>
                  <td>{metric(item.roc_auc)}</td>
                  <td>{metric(item.balanced_accuracy)}</td>
                  <td>{metric(item.average_precision)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <div className="research-grid">
        <section className="research-panel">
          <h2>Evidence and feature design</h2>
          <ul className="research-list">
            <li>
              Explicit coding single-nucleotide substitutions with a missense
              amino-acid change.
            </li>
            <li>
              Features describe base and residue changes, coarse residue
              chemistry, population allele frequencies (gnomAD), evolutionary
              conservation (UCSC), reviewed protein annotations (UniProt) and
              transcript context (Ensembl).
            </li>
            <li>
              No gene identity, variant ID, clinical text, review status,
              condition or evaluation date enters the models.
            </li>
            <li>
              Uncertain and conflicting records do not become training labels.
            </li>
            {report.enrichment_coverage && (
              <li>
                Matched annotations: gnomAD {number.format(report.enrichment_coverage["gnomad.csv"] ?? 0)},
                conservation {number.format(report.enrichment_coverage["conservation.csv"] ?? 0)},
                UniProt {number.format(report.enrichment_coverage["uniprot.csv"] ?? 0)},
                Ensembl {number.format(report.enrichment_coverage["ensembl.csv"] ?? 0)}.
                MaveDB {number.format(report.enrichment_coverage["mavedb.csv"] ?? 0)} matched
                experimental scores are reserved for concordance analysis, not fitting.
                Missing gnomAD matches are not treated as zero frequency.
              </li>
            )}
          </ul>
        </section>
        <section className="research-panel">
          <h2>Reproducibility</h2>
          <dl className="research-details">
            <dt>Selected model</dt>
            <dd>{report.model}</dd>
            <dt>Training date</dt>
            <dd>{new Date(report.trained_at).toLocaleString()}</dd>
            <dt>Frameworks</dt>
            <dd>
              scikit-learn {report.versions["scikit-learn"]} · XGBoost{" "}
              {report.versions["xgboost-cpu"]}
              {report.versions.lightgbm && ` · LightGBM ${report.versions.lightgbm}`}
              {report.versions.catboost && ` · CatBoost ${report.versions.catboost}`}
            </dd>
            <dt>Tracking</dt>
            <dd>MLflow {report.versions.mlflow}</dd>
            <dt>Result origin</dt>
            <dd>
              {report.origin === "bundled"
                ? "Bundled reproducible benchmark; run the trainer to create local tracking."
                : "Local training run"}
            </dd>
            <dt>Run ID</dt>
            <dd>{report.run_id}</dd>
            <dt>Source</dt>
            <dd>
              <a href={report.source}>NCBI ClinVar snapshot</a>
            </dd>
            <dt>Dataset SHA-256</dt>
            <dd className="research-hash">{report.training_csv_sha256}</dd>
            {report.enrichment_manifest_sha256 && (
              <>
                <dt>Enrichment SHA-256</dt>
                <dd className="research-hash">{report.enrichment_manifest_sha256}</dd>
              </>
            )}
          </dl>
        </section>
      </div>
    </>
  );
}

export function Research() {
  const [report, setReport] = useState<ResearchReport>();
  const [status, setStatus] = useState<
    "loading" | "missing" | "stale" | "error" | "ready"
  >("loading");

  useEffect(() => {
    const controller = new AbortController();
    fetch("/api/ml/report", { signal: controller.signal })
      .then(async (response) => {
        if (response.status === 404) {
          setStatus("missing");
        } else if (response.status === 409) {
          setStatus("stale");
        } else if (!response.ok) {
          setStatus("error");
        } else {
          setReport(await response.json());
          setStatus("ready");
        }
      })
      .catch((error: Error) => {
        if (error.name !== "AbortError") {
          setStatus("error");
        }
      });
    return () => controller.abort();
  }, []);

  return (
    <div className="research-shell">
      <aside className="research-nav">
        <a className="brand" href="/">
          <span className="mark">
            G<span>+</span>
          </span>
          <strong>
            Genomivelle<small>Human Genomic Analytics</small>
          </strong>
        </a>
        <nav aria-label="Research navigation">
          <a href="/">Genomic dashboard</a>
          <a href="/research" aria-current="page">
            Machine learning
          </a>
        </nav>
      </aside>

      <main className="research-main">
        <section className="research-hero">
          <div>
            <span className="research-kicker">
              Computational genomics · Local CPU training
            </span>
            <h1>Missense variant benchmark</h1>
            <p>
              Compare models trained on real ClinVar labels and measure how they
              generalize to held-out genes.
            </p>
          </div>
          <div className="research-helix" aria-hidden="true">
            <Helix />
          </div>
        </section>

        <div className="research-notice">
          <strong>Research use only.</strong> Scores estimate separation of
          existing ClinVar labels, not a person's disease probability. This
          limited benchmark does not establish clinical validity, classify
          uncertain variants, or discover new variants. Annotations may overlap
          with evidence previously used to classify ClinVar variants; the
          results are not independent clinical validation.
        </div>

        {status === "loading" && <p role="status">Loading benchmark…</p>}
        {status !== "loading" && status !== "ready" && (
          <section className="research-panel" role="status">
            <h2>
              {status === "missing"
                ? "Train the first model"
                : status === "stale"
                  ? "The data snapshot has changed"
                  : "Research results unavailable"}
            </h2>
            <p>
              {status === "stale"
                ? "Retrain against the current dataset before displaying metrics."
                : "Run the local trainer to generate a verified benchmark."}
            </p>
            <code className="research-command">{trainingCommand}</code>
            <button
              className="research-action"
              onClick={() => window.location.reload()}
            >
              Refresh results
            </button>
          </section>
        )}
        {status === "ready" && report && <Benchmark report={report} />}
        <footer className="research-footer">
          <a href="/">Return to genomic dashboard</a>
          <span>NCBI ClinVar · Research only</span>
        </footer>
      </main>
    </div>
  );
}
