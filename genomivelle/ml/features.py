"""Extract a strictly scoped set of missense substitution features from ClinVar."""

import re

import pandas as pd

AMINO_ACIDS = frozenset(
    "Ala Arg Asn Asp Cys Gln Glu Gly His Ile Leu Lys Met Phe Pro Ser Thr Trp Tyr Val".split()
)
GROUPS = {
    "nonpolar": frozenset("Ala Gly Ile Leu Met Pro Val".split()),
    "aromatic": frozenset("Phe Trp Tyr".split()),
    "polar": frozenset("Asn Cys Gln Ser Thr".split()),
    "acidic": frozenset("Asp Glu".split()),
    "basic": frozenset("Arg His Lys".split()),
}
PATTERN = re.compile(
    r":c\.[1-9]\d*([ACGT])>([ACGT]) \(p\.([A-Z][a-z]{2})([1-9]\d*)([A-Z][a-z]{2})\)$"
)
FEATURES = [
    "reference_base",
    "alternate_base",
    "base_change",
    "transition",
    "reference_residue",
    "alternate_residue",
    "reference_group",
    "alternate_group",
    "group_change",
]
LABELS = {"Benign / likely": 0, "Pathogenic / likely": 1}
REVIEW = {
    "criteria provided, single submitter",
    "criteria provided, multiple submitters, no conflicts",
    "reviewed by expert panel",
    "practice guideline",
}
HOLDOUT_GENES = ("BRCA2", "TP53")


def residue_group(residue: str) -> str:
    """Assign a residue to a coarse chemical group."""
    return next(group for group, residues in GROUPS.items() if residue in residues)


def extract(name: str) -> dict[str, str] | None:
    """Accept unambiguous coding SNVs with an explicit missense protein change."""
    match = PATTERN.search(str(name))
    if not match:
        return None
    ref, alt, source, _, destination = match.groups()
    if (
        ref == alt
        or source == destination
        or source not in AMINO_ACIDS
        or destination not in AMINO_ACIDS
    ):
        return None
    old_group = residue_group(source)
    new_group = residue_group(destination)
    return {
        "reference_base": ref,
        "alternate_base": alt,
        "base_change": f"{ref}>{alt}",
        "transition": str(frozenset((ref, alt)) in {frozenset("AG"), frozenset("CT")}),
        "reference_residue": source,
        "alternate_residue": destination,
        "reference_group": old_group,
        "alternate_group": new_group,
        "group_change": str(old_group != new_group),
    }


def cohort(frame: pd.DataFrame) -> pd.DataFrame:
    """Select reviewed binary labels and reject ambiguous or duplicated variant IDs."""
    selected = frame.loc[
        frame["category"].isin(LABELS)
        & frame["review"].isin(REVIEW)
        & frame["variant_type"].eq("single nucleotide variant")
    ].copy()
    ambiguous = frame.loc[
        frame["variation_id"].duplicated(keep=False),
        "variation_id",
    ]
    selected = selected.loc[~selected["variation_id"].isin(ambiguous)]
    rows = []
    for row in selected.itertuples(index=False):
        features = extract(row.name)
        if features is not None:
            rows.append(
                {
                    "variation_id": str(row.variation_id),
                    "gene": str(row.gene),
                    "label": LABELS[row.category],
                    **features,
                }
            )
    return pd.DataFrame(rows, columns=["variation_id", "gene", "label", *FEATURES])
