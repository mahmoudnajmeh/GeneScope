"""Verified feature tables for the enriched, gene-disjoint research benchmark."""

import hashlib
import json
import math
import re
from pathlib import Path

import pandas as pd

from genomivelle.ml.features import FEATURES, LABELS, PATTERN, REVIEW, cohort

ADDITIONAL_GENES = frozenset(
    "ATM CHEK2 PTEN CDH1 APC MSH6 PMS2 SCN5A KCNQ1 KCNH2 MYBPC3 GLA GAA "
    "G6PD HBB TTR NF1 NF2 FBN1 PALB2 MYH7".split()
)
ADDITIONAL_HOLDOUT = ("MYH7", "PALB2")
NUMERIC_FEATURES = [
    "gnomad_log10_af",
    "gnomad_log10_grpmax_af",
    "phylop100way",
    "phastcons100way",
    "protein_relative_position",
    "uniprot_in_domain",
    "uniprot_in_binding_or_active_site",
    "uniprot_in_membrane",
    "ensembl_cds_relative_position",
    "ensembl_exon_edge_distance",
]
MODEL_FEATURES = FEATURES + NUMERIC_FEATURES
TABLES = {
    "gnomad.csv": ("gnomad_log10_af", "gnomad_log10_grpmax_af"),
    "conservation.csv": ("phylop100way", "phastcons100way"),
    "uniprot.csv": (
        "protein_relative_position",
        "uniprot_in_domain",
        "uniprot_in_binding_or_active_site",
        "uniprot_in_membrane",
    ),
    "ensembl.csv": ("ensembl_cds_relative_position", "ensembl_exon_edge_distance"),
}
AMINO = dict(zip(
    "Ala Arg Asn Asp Cys Gln Glu Gly His Ile Leu Lys Met Phe Pro Ser Thr Trp Tyr Val".split(),
    "ARNDCQEGHILKMFPSTWYV",
))
COMPLEMENT = str.maketrans("ACGT", "TGCA")
TRANSCRIPT = re.compile(r"^(NM_\d+\.\d+)\([^)]*\):c\.([1-9]\d*)[ACGT]>[ACGT]")


def digest(path: Path) -> str:
    """Return a content-addressed SHA-256 checksum."""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_verified(root: Path, manifest: dict, name: str) -> pd.DataFrame:
    """Read an immutable feature table only after checking its recorded digest."""
    path = root / name
    if digest(path) != manifest["files"][name]:
        raise ValueError(f"Enrichment checksum mismatch: {name}")
    return pd.read_csv(path, dtype={"variation_id": str, "gene": str})


def load_enriched(data_dir: Path, original: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Build the training matrix without changing original snapshot labels."""
    root = data_dir / "ml" / "enrichment"
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    source = data_dir / "processed" / "genetic_variants.csv"
    if manifest["baseline_csv_sha256"] != digest(source):
        raise ValueError("The dashboard snapshot changed. Rebuild enrichment before training.")
    records = read_verified(root, manifest, "candidates.csv").fillna("")
    if records.variation_id.duplicated().any():
        raise ValueError("Duplicate ClinVar variation ID in enrichment")
    genomic = ["chromosome", "vcf_position", "ref", "alt"]
    if records.duplicated(genomic).any():
        raise ValueError("Duplicate genomic allele in enrichment")
    if len(records) != manifest["eligible_records"]:
        raise ValueError("Enrichment record count mismatch")
    if not records["ref"].isin(list("ACGT")).all() or not records["alt"].isin(list("ACGT")).all():
        raise ValueError("Expected unambiguous single-base alleles")
    if records["ref"].eq(records["alt"]).any():
        raise ValueError("Reference and alternate alleles must differ")
    base = cohort(original).set_index("variation_id")
    frame = cohort(records)
    selected = frame.set_index("variation_id").loc[base.index]
    if not selected[["gene", "label", *FEATURES]].equals(base[["gene", "label", *FEATURES]]):
        raise ValueError("Original benchmark labels or features changed")
    if not set(frame.gene) - set(base.gene) <= ADDITIONAL_GENES:
        raise ValueError("Unexpected additional gene")
    if len(frame) != len(records):
        raise ValueError("Enrichment contains ineligible variants")
    for filename, columns in TABLES.items():
        annotation = read_verified(root, manifest, filename)
        if annotation.variation_id.duplicated().any():
            raise ValueError(f"Duplicate annotation: {filename}")
        frame = frame.merge(
            annotation[["variation_id", *columns]],
            on="variation_id",
            how="left",
            validate="one_to_one",
        )
    for column in NUMERIC_FEATURES:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
        if frame[column].notna().sum() == 0:
            raise ValueError(f"No data for required feature: {column}")
    if not frame["phastcons100way"].dropna().between(0, 1).all():
        raise ValueError("Invalid phastCons range")
    return frame, manifest


def gnomad_features(record: dict) -> dict | None:
    """Use only reported PASS exome allele frequencies, never substitute zero for absence."""
    if record.get("FILTER") != "PASS":
        return None
    try:
        frequency = float(record["AF"])
        if not 0 < frequency <= 1 or int(record["AC"]) <= 0 or int(record["AN"]) <= 0:
            return None
        maximum = float(record["AF_grpmax"])
        if not 0 < maximum <= 1:
            maximum = math.nan
    except (ValueError, KeyError, TypeError):
        return None
    return {
        "allele_frequency": frequency,
        "group_max_frequency": maximum,
        "allele_count": int(record["AC"]),
        "allele_number": int(record["AN"]),
        "gnomad_log10_af": math.log10(frequency),
        "gnomad_log10_grpmax_af": math.log10(maximum),
    }


def interval_contains(feature: dict, position: int) -> bool:
    """Accept positional protein annotations only when their bounds are exact."""
    location = feature.get("location", {})
    start, end = location.get("start", {}), location.get("end", {})
    if any(bound.get("modifier") != "EXACT" for bound in (start, end)):
        return False
    return start.get("value", math.inf) <= position <= end.get("value", -math.inf)


def canonical_refseq(entry: dict) -> set[str]:
    """Identify RefSeq transcripts linked to the displayed UniProt sequence."""
    displayed = {
        isoform
        for comment in entry.get("comments", [])
        if comment.get("commentType") == "ALTERNATIVE PRODUCTS"
        for item in comment.get("isoforms", [])
        if item.get("isoformSequenceStatus") == "Displayed"
        for isoform in item.get("isoformIds", [])
    }
    displayed.add(entry["primaryAccession"] + "-1")
    return {
        prop["value"]
        for item in entry.get("uniProtKBCrossReferences", [])
        if item["database"] == "RefSeq"
        and (not item.get("isoformId") or item["isoformId"] in displayed)
        for prop in item.get("properties", [])
        if prop["key"] == "NucleotideSequenceId"
    }


def protein_features(name: str, entry: dict) -> dict | None:
    """Require a matching RefSeq transcript and reference residue before joining."""
    tx, match = TRANSCRIPT.search(name), PATTERN.search(name)
    if not tx or not match or tx.group(1) not in canonical_refseq(entry):
        return None
    position = int(match.group(4))
    sequence = entry["sequence"]["value"]
    if not 1 <= position <= len(sequence) or sequence[position - 1] != AMINO[match.group(3)]:
        return None
    annotations = [
        item["type"]
        for item in entry.get("features", [])
        if interval_contains(item, position)
    ]
    return {
        "uniprot_accession": entry["primaryAccession"],
        "refseq_transcript": tx.group(1),
        "protein_position": position,
        "protein_relative_position": position / len(sequence),
        "uniprot_in_domain": int("Domain" in annotations),
        "uniprot_in_binding_or_active_site": int(bool({"Binding site", "Active site"} & set(annotations))),
        "uniprot_in_membrane": int("Transmembrane" in annotations),
    }


def ensembl_features(row: dict, entry: dict) -> dict | None:
    """Map only canonical coding exons consistent with the HGVS coding coordinate."""
    match = TRANSCRIPT.search(row["name"])
    base = PATTERN.search(row["name"])
    if not match or not base or entry.get("assembly_name") != "GRCh38":
        return None
    if str(entry.get("seq_region_name")) != row["chromosome"]:
        return None
    strand = entry["strand"]
    ref, alt = base.group(1), base.group(2)
    if strand == -1:
        ref, alt = ref.translate(COMPLEMENT), alt.translate(COMPLEMENT)
    if (row["ref"], row["alt"]) != (ref, alt):
        return None
    canonical = entry["canonical_transcript"].split(".")[0]
    transcript = next((t for t in entry["Transcript"] if t["id"] == canonical), None)
    if not transcript or "Translation" not in transcript:
        return None
    translation = transcript["Translation"]
    low, high = sorted((translation["start"], translation["end"]))
    exons = sorted(
        ((max(e["start"], low), min(e["end"], high), e["start"], e["end"]) for e in transcript["Exon"]),
        reverse=strand == -1,
    )
    exons = [e for e in exons if e[0] <= e[1]]
    length = sum(end - start + 1 for start, end, _, _ in exons)
    position = int(row["vcf_position"])
    preceding = 0
    for start, end, exon_start, exon_end in exons:
        if start <= position <= end:
            offset = preceding + (end - position + 1 if strand == -1 else position - start + 1)
            if offset != int(match.group(2)):
                return None
            return {
                "ensembl_transcript": entry["canonical_transcript"],
                "ensembl_cds_relative_position": offset / length,
                "ensembl_exon_edge_distance": min(position - exon_start, exon_end - position),
            }
        preceding += end - start + 1
    return None
