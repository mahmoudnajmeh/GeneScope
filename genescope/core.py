"""Normalize ClinVar summary records and compute descriptive statistics."""

import pandas as pd

COLUMNS = {
    "VariationID": "variation_id",
    "GeneSymbol": "gene",
    "Chromosome": "chromosome",
    "Start": "position",
    "ClinicalSignificance": "significance",
    "ReviewStatus": "review",
    "PhenotypeList": "conditions",
    "LastEvaluated": "evaluated",
    "Type": "variant_type",
    "Name": "name",
}
ORDER = [str(n) for n in range(1, 23)] + ["X", "Y", "MT"]


def classify(value: str) -> str:
    """Group germline classifications without treating uncertainty as disease."""
    value = str(value).lower().strip()
    if "conflict" in value:
        return "Conflicting"
    if value in {"pathogenic", "likely pathogenic", "pathogenic/likely pathogenic"}:
        return "Pathogenic / likely"
    if value in {"benign", "likely benign", "benign/likely benign"}:
        return "Benign / likely"
    if value == "uncertain significance":
        return "Uncertain"
    return "Other / not provided"


def normalize(frame: pd.DataFrame, genes: set[str]) -> pd.DataFrame:
    """Select GRCh38 records for exact gene symbols and retain source labels."""
    selected = (
        frame.loc[
            (frame["Assembly"] == "GRCh38") & frame["GeneSymbol"].isin(genes),
            list(COLUMNS),
        ]
        .rename(columns=COLUMNS)
        .copy()
    )
    selected = selected.drop_duplicates(subset=["variation_id", "gene"])
    selected["position"] = pd.to_numeric(selected["position"], errors="coerce")
    selected["category"] = selected["significance"].map(classify)
    selected["evaluated"] = pd.to_datetime(
        selected["evaluated"], errors="coerce", format="mixed"
    )
    return selected


def metrics(frame: pd.DataFrame) -> dict:
    """Count distinct variants, genes and conflicting classifications."""
    return {
        "variants": frame.variation_id.nunique(),
        "genes": frame.gene.nunique(),
        "conflicting": frame.loc[
            frame.category == "Conflicting", "variation_id"
        ].nunique(),
        "uncertain": frame.loc[frame.category == "Uncertain", "variation_id"].nunique(),
    }
