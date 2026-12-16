"""Audit experimental functional evidence separately from supervised fitting."""

import json
import math
from itertools import product
from pathlib import Path

import pandas as pd

from genomivelle.ml.enrichment import AMINO, TRANSCRIPT, protein_features
from genomivelle.ml.features import PATTERN

CODONS = dict(zip(
    ("".join(codon) for codon in product("TCAG", repeat=3)),
    "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG",
))
RISK_DIRECTION = {"MSH2": 1, "PTEN": -1, "BRCA2": -1, "TP53": 1}


def translate(sequence: str) -> str:
    """Translate a complete standard-code assay target; strip a terminal stop."""
    if len(sequence) % 3:
        raise ValueError("Non-triplet coding assay target")
    return "".join(CODONS[sequence[i:i+3]] for i in range(0, len(sequence), 3)).removesuffix("*")


def write_mave(
    frame: pd.DataFrame,
    entries: dict,
    cache: Path,
    output: Path,
    score_sets: dict[str, str],
) -> None:
    """Match functional scores only to verified sequence or exact transcript changes."""
    matched, sources = [], []
    for gene, urn in score_sets.items():
        metadata = json.loads((cache / f"{gene}_mave_meta.json").read_text(encoding="utf-8"))
        scores = pd.read_csv(cache / f"{gene}_mave_scores.csv")
        if metadata["urn"] != urn or len(metadata["targetGenes"]) != 1:
            raise ValueError(f"Unexpected MaveDB target: {urn}")
        target = metadata["targetGenes"][0]
        if target["name"] != gene:
            raise ValueError(f"MaveDB gene mismatch: {urn}")
        target_sequence = target.get("targetSequence", {}).get("sequence")
        target_accession = target.get("targetAccession", {}).get("accession")
        matching_entries = [
            entry for entry in entries.get(gene, [])
            if target_sequence and translate(target_sequence) == entry["sequence"]["value"]
        ]
        if not target_accession and len(matching_entries) != 1:
            raise ValueError(f"No exact protein sequence match: {urn}")
        key = "hgvs_nt" if gene in ("TP53", "BRCA2") else "hgvs_pro"
        scores = scores.dropna(subset=[key, "score"])
        scores = scores.loc[~scores[key].duplicated(keep=False)].set_index(key)
        count = 0
        for row in frame.loc[frame.gene.eq(gene)].itertuples(index=False):
            variant = PATTERN.search(row.name)
            transcript = TRANSCRIPT.search(row.name)
            if not variant or not transcript:
                continue
            coding = f"c.{transcript.group(2)}{variant.group(1)}>{variant.group(2)}"
            protein = f"p.{variant.group(3)}{variant.group(4)}{variant.group(5)}"
            if target_accession:
                if transcript.group(1) != target_accession:
                    continue
                lookup = f"{target_accession}:{coding}"
            else:
                if not protein_features(row.name, matching_entries[0]):
                    continue
                if key == "hgvs_nt":
                    index = int(transcript.group(2)) - 1
                    if index >= len(target_sequence) or target_sequence[index] != variant.group(1):
                        continue
                lookup = coding if key == "hgvs_nt" else protein
            if lookup not in scores.index:
                continue
            assay = scores.loc[lookup]
            value = float(assay["score"])
            if not math.isfinite(value):
                continue
            matched.append({
                "variation_id": row.variation_id,
                "gene": gene,
                "score_set": urn,
                "assay_variant": assay["accession"],
                "matching_coordinate": lookup,
                "raw_score": value,
                "direction_corrected_score": RISK_DIRECTION[gene] * value,
            })
            count += 1
        sources.append({
            "gene": gene,
            "urn": urn,
            "title": metadata["title"],
            "license": metadata["license"]["shortName"],
            "license_url": metadata["license"]["link"],
            "publication": metadata.get("primaryPublicationIdentifiers", []),
            "available_assay_variants": metadata["numVariants"],
            "matched": count,
            "score_direction": RISK_DIRECTION[gene],
            "matching": key,
        })
    pd.DataFrame(matched).to_csv(output / "mavedb.csv", index=False)
    (output / "mavedb_sources.json").write_text(json.dumps(sources, indent=2) + "\n", encoding="utf-8")


def concordance(predictions: pd.DataFrame, evidence: pd.DataFrame) -> list:
    """Compare model rankings with matched assay scores without using them as labels."""
    merged = predictions.merge(evidence, on=["variation_id", "gene"], how="inner")
    result = []
    for (gene, urn), rows in merged.groupby(["gene", "score_set"]):
        unique = rows.drop_duplicates("assay_variant")
        if len(unique) < 3:
            continue
        correlation = unique["model_score"].corr(unique["direction_corrected_score"], method="spearman")
        if math.isfinite(correlation):
            result.append({
                "gene": gene,
                "score_set": urn,
                "matched_assay_variants": len(unique),
                "spearman_correlation": float(correlation),
            })
    return result
