"""Train and document a CPU-only, gene-disjoint ClinVar research benchmark."""

import argparse
import hashlib
import json
import os
import platform
import sys
import uuid
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

os.environ["MLFLOW_DISABLE_TELEMETRY"] = "true"
os.environ["MLFLOW_DISABLE_DATABRICKS_SDK_FOR_RUN_ARTIFACTS"] = "true"

def _offline_audit(event: str, args: tuple) -> None:
    """Fail closed on outbound network operations during the standalone trainer."""
    if event in {"socket.connect", "socket.sendto"}:
        address = args[1] if event == "socket.connect" else args[-1]
        if isinstance(address, tuple) and address[0] not in {"127.0.0.1", "::1"}:
            raise PermissionError("External network access is disabled during model training")
    if event == "socket.getaddrinfo" and args[0] not in {None, "localhost", "127.0.0.1", "::1"}:
        raise PermissionError("External name resolution is disabled during model training")

if __name__ == "__main__":
    sys.addaudithook(_offline_audit)

import joblib
import mlflow
import numpy as np
import pandas as pd
from sklearn.base import clone
from catboost import CatBoostClassifier
from lightgbm import LGBMClassifier
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    roc_auc_score,
)
from sklearn.model_selection import LeaveOneGroupOut
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from threadpoolctl import threadpool_limits
from xgboost import XGBClassifier

from genomivelle.ml.features import FEATURES, HOLDOUT_GENES, cohort
from genomivelle.ml.enrichment import (
    ADDITIONAL_HOLDOUT,
    MODEL_FEATURES,
    NUMERIC_FEATURES,
    load_enriched,
    read_verified,
)
from genomivelle.ml.functional_evidence import concordance

SEED = 42
MIN_CLASS_SUPPORT = 10


def candidates(threads: int) -> dict[str, Pipeline]:
    """Build fresh CPU classifiers and fold-local feature pipelines."""
    def boosted(depth: int, estimators: int) -> XGBClassifier:
        return XGBClassifier(
            n_estimators=estimators,
            max_depth=depth,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            reg_lambda=2.0,
            objective="binary:logistic",
            eval_metric="logloss",
            tree_method="hist",
            device="cpu",
            random_state=SEED,
            n_jobs=threads,
        )

    estimators = {
        "Prior baseline": DummyClassifier(strategy="prior"),
        "Logistic regression": LogisticRegression(max_iter=1000, random_state=SEED),
        "XGBoost (base features)": boosted(3, 180),
        "XGBoost": boosted(3, 180),
        "XGBoost (depth 5)": boosted(5, 200),
        "LightGBM": LGBMClassifier(
            n_estimators=180,
            learning_rate=0.05,
            num_leaves=15,
            max_depth=5,
            min_child_samples=20,
            verbosity=-1,
            random_state=SEED,
            n_jobs=threads,
        ),
        "CatBoost": CatBoostClassifier(
            iterations=180,
            depth=4,
            learning_rate=0.06,
            random_seed=SEED,
            thread_count=threads,
            task_type="CPU",
            verbose=False,
            allow_writing_files=False,
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=140,
            max_depth=9,
            min_samples_leaf=4,
            random_state=SEED,
            n_jobs=threads,
        ),
    }
    models = {}
    for name, estimator in estimators.items():
        transforms = [
            ("categorical", OneHotEncoder(handle_unknown="ignore", sparse_output=False), FEATURES)
        ]
        if name != "XGBoost (base features)":
            transforms.append((
                "numeric",
                Pipeline([
                    ("impute", SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True)),
                    ("scale", StandardScaler()),
                ]),
                NUMERIC_FEATURES,
            ))
        models[name] = Pipeline([
            ("encode", ColumnTransformer(transforms, remainder="drop")),
            ("classifier", estimator),
        ])
    return models

def fit(model: Pipeline, frame: pd.DataFrame, name: str) -> Pipeline:
    """Fit only training rows, balancing the two classes except for the baseline."""
    options = {}
    if name != "Prior baseline":
        options["classifier__sample_weight"] = compute_sample_weight(
            "balanced", frame["label"]
        )
    return model.fit(frame[MODEL_FEATURES], frame["label"], **options)


def scores(model: Pipeline, frame: pd.DataFrame) -> np.ndarray:
    """Return research scores for the pathogenic/likely pathogenic label."""
    return model.predict_proba(frame[MODEL_FEATURES])[:, 1]


def evaluate(y, score) -> dict:
    """Quantify discrimination and fixed-threshold performance."""
    y = np.asarray(y)
    score = np.asarray(score)
    predicted = (score >= 0.5).astype(int)
    return {
        "records": int(len(y)),
        "positive": int(y.sum()),
        "negative": int(len(y) - y.sum()),
        "roc_auc": float(roc_auc_score(y, score)),
        "average_precision": float(average_precision_score(y, score)),
        "balanced_accuracy": float(balanced_accuracy_score(y, predicted)),
        "f1": float(f1_score(y, predicted, zero_division=0)),
        "confusion_matrix": confusion_matrix(y, predicted, labels=[0, 1]).tolist(),
    }


def compare(model: Pipeline, name: str, development: pd.DataFrame) -> dict:
    """Leave one entire development gene out of each model-selection fold."""
    folds = []
    for train_index, val_index in LeaveOneGroupOut().split(
        development, development["label"], development["gene"]
    ):
        training = development.iloc[train_index]
        validation = development.iloc[val_index]
        fitted = fit(clone(model), training, name)
        folds.append(
            {
                "gene": validation["gene"].iloc[0],
                **evaluate(validation["label"], scores(fitted, validation)),
            }
        )
    return {
        "name": name,
        "mean_roc_auc": float(np.mean([fold["roc_auc"] for fold in folds])),
        "mean_balanced_accuracy": float(
            np.mean([fold["balanced_accuracy"] for fold in folds])
        ),
        "folds": folds,
    }


def validate_split(development: pd.DataFrame, test: pd.DataFrame, expected_genes=HOLDOUT_GENES) -> None:
    """Fail clearly rather than publish an invalid evaluation."""
    if set(test["gene"]) != set(expected_genes):
        raise ValueError(f"Dataset must contain held-out genes: {expected_genes}")
    if development["gene"].nunique() < 3:
        raise ValueError("At least three development genes are required")
    if set(development["gene"]) & set(test["gene"]):
        raise ValueError("Gene overlap detected")
    if set(development["variation_id"]) & set(test["variation_id"]):
        raise ValueError("Variant overlap detected")
    for frame in (development, test):
        if not frame.groupby("gene")["label"].nunique().eq(2).all():
            raise ValueError("Every evaluated gene must have both labels")


def sha256(path: Path) -> str:
    """Calculate a digest of the actual training input."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def train(data_dir: Path, threads: int) -> dict:
    """Persist a model, holdout predictions and a traceable experiment report."""
    source = data_dir / "processed" / "genetic_variants.csv"
    metadata = json.loads(
        (data_dir / "metadata" / "dataset_metadata.json").read_text(encoding="utf-8")
    )
    source_digest = sha256(source)
    original = pd.read_csv(source, dtype=str, keep_default_na=False)
    if sha256(source) != source_digest:
        raise RuntimeError("Dataset changed while being read")
    if len(original) != metadata["records"] or metadata["assembly"] != "GRCh38":
        raise ValueError("Dataset does not match the recorded GRCh38 snapshot")
    eligible, enrichment = load_enriched(data_dir, original)
    enrichment_dir = data_dir / "ml" / "enrichment"
    enrichment_digest = sha256(enrichment_dir / "manifest.json")
    evidence = read_verified(enrichment_dir, enrichment, "mavedb.csv")
    test = eligible.loc[eligible["gene"].isin(HOLDOUT_GENES)].reset_index(drop=True)
    external = eligible.loc[eligible["gene"].isin(ADDITIONAL_HOLDOUT)].reset_index(drop=True)
    development = eligible.loc[
        ~eligible["gene"].isin((*HOLDOUT_GENES, *ADDITIONAL_HOLDOUT))
    ].reset_index(drop=True)
    support = development.groupby(["gene", "label"]).size().unstack(fill_value=0)
    supported = support.index[support.min(axis=1) >= MIN_CLASS_SUPPORT]
    excluded_genes = sorted(set(development["gene"]) - set(supported))
    excluded_records = int((~development["gene"].isin(supported)).sum())
    development = development.loc[development["gene"].isin(supported)].reset_index(drop=True)
    validate_split(development, test)
    validate_split(development, external, ADDITIONAL_HOLDOUT)

    output = data_dir / "ml"
    output.mkdir(parents=True, exist_ok=True)
    run_id = uuid.uuid4().hex
    run_dir = output / "runs" / run_id
    run_dir.mkdir(parents=True)
    tracking_uri = f"sqlite:///{(output / 'mlflow.db').resolve().as_posix()}"
    mlflow.set_tracking_uri(tracking_uri)
    experiment_name = "Genomivelle enriched missense benchmark"
    if mlflow.get_experiment_by_name(experiment_name) is None:
        mlflow.create_experiment(
            experiment_name,
            artifact_location=(output / "mlruns").resolve().as_uri(),
        )
    mlflow.set_experiment(experiment_name)

    with mlflow.start_run(run_name=run_id) as run, threadpool_limits(limits=threads):
        models = candidates(threads)
        comparisons = []
        for name, model in models.items():
            comparison = compare(model, name, development)
            comparisons.append(comparison)
            print(
                f"{name}: validation ROC-AUC {comparison['mean_roc_auc']:.4f}",
                flush=True,
            )
        selected = max(
            (item for item in comparisons if item["name"] != "Prior baseline"),
            key=lambda item: item["mean_roc_auc"],
        )["name"]
        fitted = fit(clone(models[selected]), development, selected)
        probability = scores(fitted, test)
        metrics = evaluate(test["label"], probability)
        predictions = test[["variation_id", "gene", "label"]].copy()
        predictions["model_score"] = probability
        predictions["predicted_label_at_0_5"] = (probability >= 0.5).astype(int)
        predictions.to_csv(run_dir / "holdout.csv", index=False)
        external_probability = scores(fitted, external)
        external_predictions = external[["variation_id", "gene", "label"]].copy()
        external_predictions["model_score"] = external_probability
        external_predictions["predicted_label_at_0_5"] = (external_probability >= 0.5).astype(int)
        external_predictions.to_csv(run_dir / "external_holdout.csv", index=False)
        mave_holdout = concordance(predictions, evidence)
        mave_dev = []
        for gene in sorted(set(evidence.gene) & set(development.gene)):
            validation = development.loc[development.gene.eq(gene)]
            training = development.loc[~development.gene.eq(gene)]
            fold_model = fit(clone(models[selected]), training, selected)
            fold_predictions = validation[["variation_id", "gene", "label"]].copy()
            fold_predictions["model_score"] = scores(fold_model, validation)
            mave_dev.extend(concordance(fold_predictions, evidence))
        functional = {"historical_holdout": mave_holdout, "exploratory_development_folds": mave_dev}
        (run_dir / "functional_evidence.json").write_text(
            json.dumps(functional, indent=2) + "\n", encoding="utf-8"
        )
        per_gene = []
        for gene, rows in predictions.groupby("gene"):
            per_gene.append(
                {
                    "gene": gene,
                    **evaluate(rows["label"], rows["model_score"]),
                }
            )
        report = {
            "schema_version": 1,
            "run_id": run_id,
            "mlflow_run_id": run.info.run_id,
            "trained_at": datetime.now(timezone.utc).isoformat(),
            "source": metadata["source"],
            "source_snapshot_sha256": metadata["sha256"],
            "training_csv_sha256": sha256(source),
            "assembly": metadata["assembly"],
            "snapshot_records": len(original),
            "eligible_records": len(eligible),
            "development_records": len(development),
            "holdout_records": len(test),
            "excluded_development_genes": excluded_genes,
            "excluded_development_records": excluded_records,
            "minimum_development_class_support": MIN_CLASS_SUPPORT,
            "development_genes": sorted(development["gene"].unique().tolist()),
            "holdout_genes": list(HOLDOUT_GENES),
            "features": FEATURES if selected == "XGBoost (base features)" else MODEL_FEATURES,
            "benchmark_version": 2,
            "enrichment_manifest_sha256": enrichment_digest,
            "enrichment_files": enrichment["files"],
            "enrichment_coverage": enrichment["coverage"],
            "new_clinvar_source": enrichment["clinvar_release"],
            "source_records_added": len(eligible) - len(cohort(original)),
            "external_holdout_genes": list(ADDITIONAL_HOLDOUT),
            "external_holdout_records": len(external),
            "external_holdout": evaluate(external["label"], external_probability),
            "external_holdout_by_gene": [
                {"gene": gene, **evaluate(rows["label"], rows["model_score"])}
                for gene, rows in external_predictions.groupby("gene")
            ],
            "mavedb_concordance": functional,
            "seed": SEED,
            "threads": threads,
            "model": selected,
            "validation": comparisons,
            "holdout": metrics,
            "holdout_by_gene": per_gene,
            "versions": {
                "python": platform.python_version(),
                **{
                    name: version(name)
                    for name in ("numpy", "pandas", "scikit-learn", "xgboost-cpu", "lightgbm", "catboost", "mlflow")
                },
            },
        }
        if sha256(enrichment_dir / "manifest.json") != enrichment_digest:
            raise RuntimeError("Enrichment changed during training; result not published")
        if report["training_csv_sha256"] != source_digest:
            raise RuntimeError("Dataset changed during training; result not published")
        joblib.dump(fitted, run_dir / "model.joblib")
        (run_dir / "report.json").write_text(
            json.dumps(report, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        mlflow.log_params(
            {
                "model": selected,
                "seed": SEED,
                "holdout_genes": ",".join(HOLDOUT_GENES),
                "external_holdout_genes": ",".join(ADDITIONAL_HOLDOUT),
                "enrichment_manifest_sha256": enrichment_digest,
                "training_csv_sha256": source_digest,
                "selection_metric": "mean leave-one-gene-out ROC AUC",
                "threshold": 0.5,
                "minimum_development_class_support": MIN_CLASS_SUPPORT,
            }
        )
        for item in comparisons:
            key = "".join(c if c.isalnum() else "_" for c in item["name"].lower()).strip("_")
            mlflow.log_metric(f"{key}_validation_auc", item["mean_roc_auc"])
        mlflow.log_metrics(
            {
                f"holdout_{key}": value
                for key, value in metrics.items()
                if isinstance(value, (int, float))
            }
        )
        mlflow.log_metrics({
            f"external_holdout_{key}": value
            for key, value in report["external_holdout"].items()
            if isinstance(value, (int, float))
        })
        mlflow.log_artifacts(str(run_dir))

    pointer = output / f".{run_id}.tmp"
    pointer.write_text(
        json.dumps({"run_id": run_id}) + "\n", encoding="utf-8"
    )
    pointer.replace(output / "latest.json")
    print(json.dumps(metrics, indent=2), flush=True)
    return report


def main() -> None:
    """Run the benchmark from the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--threads", type=int, default=2, choices=range(1, 5))
    args = parser.parse_args()
    train(args.data_dir, args.threads)


if __name__ == "__main__":
    main()
