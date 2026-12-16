"""Verify cohort selection and leakage-resistant feature extraction."""

import pandas as pd
import pytest

from genomivelle.ml.features import FEATURES, cohort, extract


def test_missense_features():
    result = extract("NM_000277.3(PAH):c.1222C>T (p.Arg408Trp)")
    assert result is not None
    assert list(result) == FEATURES
    assert result["base_change"] == "C>T"
    assert result["transition"] == "True"
    assert result["reference_residue"] == "Arg"
    assert result["alternate_residue"] == "Trp"
    assert result["group_change"] == "True"


@pytest.mark.parametrize(
    "name",
    [
        "NM_000277.3(PAH):c.1315+1G>A",
        "NM_000277.3(PAH):c.932T>C (p.Leu311Leu)",
        "NM_000277.3(PAH):c.977G>A (p.Trp326Ter)",
        "NM_000277.3(PAH):c.977G>G (p.Trp326Arg)",
        "NM_000277.3(PAH):c.977G>A (p.Foo326Arg)",
        "NM_000277.3(PAH):c.0G>A (p.Trp326Arg)",
        "NM_000277.3(PAH):c.977G>A (p.Trp0Arg)",
        "Pathogenic",
    ],
)
def test_ineligible_change(name):
    assert extract(name) is None


def test_cohort_has_no_metadata_features_or_duplicate_ids():
    row = {
        "gene": "PAH",
        "category": "Pathogenic / likely",
        "review": "reviewed by expert panel",
        "variant_type": "single nucleotide variant",
        "name": "NM_000277.3(PAH):c.1222C>T (p.Arg408Trp)",
        "conditions": "Test-only phenotype",
        "evaluated": "2026-01-01",
        "significance": "Pathogenic",
    }
    source = pd.DataFrame(
        [
            {**row, "variation_id": "1"},
            {**row, "variation_id": "2", "category": "Uncertain"},
            {**row, "variation_id": "3", "review": "no assertion criteria provided"},
            {**row, "variation_id": "4"},
            {**row, "variation_id": "4", "gene": "OTHER"},
        ]
    )
    result = cohort(source)
    assert result["variation_id"].tolist() == ["1"]
    assert result["label"].tolist() == [1]
    assert set(result.columns) == {"variation_id", "gene", "label", *FEATURES}
