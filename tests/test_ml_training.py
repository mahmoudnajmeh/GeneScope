"""Verify evaluation and gene-disjoint training assertions."""

import pandas as pd
import pytest

pytest.importorskip("mlflow")
pytest.importorskip("xgboost")
pytest.importorskip("catboost")
pytest.importorskip("lightgbm")

from genomivelle.ml.features import FEATURES
from genomivelle.ml.train import candidates, evaluate, validate_split


def test_candidate_preprocessing():
    assert set(candidates(1)) == {
        "Prior baseline", "Logistic regression", "XGBoost (base features)",
        "XGBoost", "XGBoost (depth 5)", "LightGBM", "CatBoost", "Random Forest",
    }
    assert "gene" not in FEATURES
    assert "label" not in FEATURES
    assert "variation_id" not in FEATURES


def test_known_metrics():
    result = evaluate([0, 0, 1, 1], [0.1, 0.6, 0.4, 0.9])
    assert result["confusion_matrix"] == [[1, 1], [1, 1]]
    assert result["balanced_accuracy"] == 0.5
    assert result["roc_auc"] == 0.75


def test_duplicate_variant_rejected():
    rows = []
    for gene in ("BRCA1", "MLH1", "CFTR", "BRCA2", "TP53"):
        rows.extend(
            [
                {"gene": gene, "variation_id": "duplicate", "label": 0},
                {"gene": gene, "variation_id": gene, "label": 1},
            ]
        )
    frame = pd.DataFrame(rows)
    holdout = frame["gene"].isin(["BRCA2", "TP53"])
    with pytest.raises(ValueError, match="Variant overlap"):
        validate_split(frame.loc[~holdout], frame.loc[holdout])
