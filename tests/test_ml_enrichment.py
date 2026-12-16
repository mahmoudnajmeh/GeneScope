"""Verify actual feature joins, scientific exclusions and dataset integrity."""

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from genomivelle.ml.enrichment import (
    ADDITIONAL_HOLDOUT,
    MODEL_FEATURES,
    ensembl_features,
    gnomad_features,
    load_enriched,
    protein_features,
)
from genomivelle.ml.features import HOLDOUT_GENES, cohort
from genomivelle.ml.functional_evidence import translate

DATA = Path(__file__).resolve().parents[1] / "data"


def test_bundled_enrichment_preserves_original_holdout():
    original = pd.read_csv(DATA / "processed/genetic_variants.csv", dtype=str, keep_default_na=False)
    enriched, manifest = load_enriched(DATA, original)
    old = cohort(original)
    expected = old.loc[old.gene.isin(HOLDOUT_GENES), ["variation_id", "label"]]
    actual = enriched.loc[enriched.gene.isin(HOLDOUT_GENES), ["variation_id", "label"]]
    pd.testing.assert_frame_equal(expected.reset_index(drop=True), actual.reset_index(drop=True))
    assert set(ADDITIONAL_HOLDOUT).isdisjoint(HOLDOUT_GENES)
    assert len(enriched) > len(old)
    assert not enriched.variation_id.duplicated().any()
    assert manifest["coverage"]["mavedb.csv"] > 0
    assert "direction_corrected_score" not in MODEL_FEATURES
    assert "gene" not in MODEL_FEATURES
    assert "label" not in MODEL_FEATURES
    assert "review" not in MODEL_FEATURES


def test_population_frequency_requires_valid_observed_pass_allele():
    record = {"FILTER": "PASS", "AF": "0.001", "AF_grpmax": "0.002", "AC": "4", "AN": "4000"}
    assert gnomad_features(record)["gnomad_log10_af"] == pytest.approx(-3)
    assert gnomad_features({**record, "FILTER": "AC0"}) is None
    assert gnomad_features({**record, "AF": "0"}) is None
    assert gnomad_features({**record, "AF": "2"}) is None


def test_protein_join_requires_matching_transcript_and_residue():
    entry = {
        "primaryAccession": "TEST",
        "sequence": {"value": "MA"},
        "uniProtKBCrossReferences": [{
            "database": "RefSeq",
            "properties": [{"key": "NucleotideSequenceId", "value": "NM_123.1"}],
        }],
        "features": [{
            "type": "Domain",
            "location": {"start": {"value": 2, "modifier": "EXACT"}, "end": {"value": 2, "modifier": "EXACT"}},
        }],
    }
    assert protein_features("NM_123.1(G):c.4G>A (p.Ala2Thr)", entry)["uniprot_in_domain"] == 1
    assert protein_features("NM_123.2(G):c.4G>A (p.Ala2Thr)", entry) is None
    assert protein_features("NM_123.1(G):c.4G>A (p.Val2Thr)", entry) is None


def test_reverse_strand_coding_coordinate():
    entry = {
        "assembly_name": "GRCh38",
        "seq_region_name": "17",
        "strand": -1,
        "canonical_transcript": "ENST1.1",
        "Transcript": [{
            "id": "ENST1",
            "Translation": {"start": 101, "end": 203},
            "Exon": [{"start": 100, "end": 103}, {"start": 201, "end": 205}],
        }],
    }
    row = {
        "name": "NM_123.1(G):c.4G>A (p.Ala2Thr)",
        "chromosome": "17",
        "vcf_position": "103",
        "ref": "C",
        "alt": "T",
    }
    result = ensembl_features(row, entry)
    assert result["ensembl_cds_relative_position"] == pytest.approx(4 / 6)
    assert ensembl_features({**row, "ref": "G"}, entry) is None


def test_mave_assay_target_translation():
    assert translate("ATGGCTTAA") == "MA"
    with pytest.raises(ValueError):
        translate("ATGG")
