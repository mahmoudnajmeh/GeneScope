"""Unit tests using explicitly synthetic fixtures, never application data."""

import pandas as pd

from genomivelle.core import classify, metrics, normalize


def test_classifications():
    """Preserve uncertainty and distinguish conflicting interpretations."""
    assert classify("Pathogenic/Likely pathogenic") == "Pathogenic / likely"
    assert classify("Conflicting classifications of pathogenicity") == "Conflicting"
    assert classify("Uncertain significance") == "Uncertain"
    assert classify("risk factor") == "Other / not provided"


def test_normalization():
    """Filter assemblies and genes and deduplicate matching records."""
    row = dict(
        VariationID="1",
        GeneSymbol="BRCA1",
        Chromosome="17",
        Start="123",
        ClinicalSignificance="Benign",
        ReviewStatus="criteria provided",
        PhenotypeList="fixture",
        LastEvaluated="2024-01-01",
        Type="single nucleotide variant",
        Name="fixture",
        Assembly="GRCh38",
    )
    frame = pd.DataFrame(
        [row, row, dict(row, Assembly="GRCh37"), dict(row, GeneSymbol="OTHER")]
    )
    result = normalize(frame, {"BRCA1"})
    assert len(result) == 1
    assert metrics(result) == {
        "variants": 1,
        "genes": 1,
        "conflicting": 0,
        "uncertain": 0,
    }
