"""Acquire public genomics data without credentials and materialize auditable subsets."""

import argparse
import concurrent.futures
import json
import shutil
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from genomivelle.core import classify
from genomivelle.ml.enrichment import (
    ADDITIONAL_GENES,
    AMINO,
    TABLES,
    digest,
    ensembl_features,
    gnomad_features,
    protein_features,
)
from genomivelle.ml.features import LABELS, PATTERN, REVIEW, extract

CLINVAR = "https://ftp.ncbi.nlm.nih.gov/pub/clinvar/tab_delimited/variant_summary.txt.gz"
UCSC = "https://api.genome.ucsc.edu/getData/track"
TRACKS = ("gnomadExomesVariantsV4_1", "phyloP100way", "phastCons100way")
MAVE_SETS = {
    "MSH2": "urn:mavedb:00000050-a-1",
    "PTEN": "urn:mavedb:00000013-a-1",
    "BRCA2": "urn:mavedb:00001224-a-1",
    "TP53": "urn:mavedb:00001277-a-1",
}
COLUMNS = [
    "variation_id", "gene", "name", "chromosome", "position",
    "vcf_position", "ref", "alt", "significance", "review", "variant_type", "category",
]


def now() -> str:
    """Timestamp an acquisition in UTC."""
    return datetime.now(timezone.utc).isoformat()


def fetch(path: Path, url: str, track: str | None = None) -> dict:
    """Cache an official response and record its digest; retry transient failures."""
    path.parent.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            if not path.is_file():
                temporary = path.with_suffix(path.suffix + ".part")
                request = urllib.request.Request(
                    url,
                    headers={"User-Agent": "Genomivelle/1.1 Research CLI"},
                )
                with urllib.request.urlopen(request, timeout=90) as response:
                    with temporary.open("wb") as stream:
                        shutil.copyfileobj(response, stream)
                temporary.replace(path)
            if track:
                data = json.loads(path.read_text(encoding="utf-8"))
                if (
                    data.get("genome") != "hg38"
                    or track not in data
                    or data.get("itemsReturned", 0) != len(data[track])
                    or data.get("itemsReturned", 0) >= 1000000
                ):
                    path.unlink(missing_ok=True)
                    raise ValueError(f"Truncated or invalid track: {track}")
            elif path.suffix == ".json":
                json.loads(path.read_text(encoding="utf-8"))
            return {
                "file": path.name,
                "url": url,
                "sha256": digest(path),
                "retrieved_at": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
            }
        except (OSError, ValueError, KeyError) as error:
            print(f"Retry {attempt + 1}: {path.name}: {error}", flush=True)
            time.sleep(2 ** attempt)
    raise RuntimeError(f"Could not retrieve {url}")


def select_clinvar(original_path: Path, raw: Path) -> pd.DataFrame:
    """Preserve the historical test labels and add a disjoint panel from the new release."""
    original = pd.read_csv(original_path, dtype=str, keep_default_na=False)
    genes = set(original.gene) | ADDITIONAL_GENES
    columns = [
        "Assembly", "GeneSymbol", "VariationID", "Name", "Type",
        "Chromosome", "Start", "PositionVCF", "ReferenceAlleleVCF",
        "AlternateAlleleVCF", "ClinicalSignificance", "ReviewStatus",
    ]
    parts = []
    for chunk in pd.read_csv(
        raw, sep="\t", dtype=str, keep_default_na=False, usecols=columns, chunksize=200000
    ):
        selected = chunk.loc[
            chunk.Assembly.eq("GRCh38")
            & chunk.GeneSymbol.isin(genes)
            & chunk.Type.eq("single nucleotide variant")
        ].copy()
        parts.append(selected.loc[selected.Name.map(lambda value: extract(value) is not None)])
    rows = pd.concat(parts, ignore_index=True).drop_duplicates()
    rows = rows.loc[~rows.VariationID.duplicated(keep=False)].copy()
    rows["category"] = rows.ClinicalSignificance.map(classify)
    rows = rows.rename(columns=dict(zip(columns[1:], [
        "gene", "variation_id", "name", "variant_type", "chromosome",
        "position", "vcf_position", "ref", "alt", "significance", "review",
    ])))
    rows = rows[COLUMNS]
    old = original.loc[
        original.category.isin(LABELS)
        & original.review.isin(REVIEW)
        & original.variant_type.eq("single nucleotide variant")
        & ~original.variation_id.isin(original.loc[original.variation_id.duplicated(keep=False), "variation_id"])
    ].copy()
    old = old.loc[old.name.map(lambda value: extract(value) is not None)]
    identity = ["variation_id", "gene", "name", "chromosome", "position"]
    old = old.merge(
        rows[identity + ["vcf_position", "ref", "alt"]],
        on=identity, how="left", validate="one_to_one",
    )
    additional = rows.loc[
        rows.gene.isin(ADDITIONAL_GENES - set(original.gene))
        & rows.category.isin(LABELS)
        & rows.review.isin(REVIEW)
    ]
    merged = pd.concat([old[COLUMNS], additional[COLUMNS]], ignore_index=True).fillna("")
    if (
        merged.variation_id.duplicated().any()
        or merged.duplicated(["chromosome", "vcf_position", "ref", "alt"]).any()
        or not merged.ref.isin(list("ACGT")).all()
        or not merged.alt.isin(list("ACGT")).all()
        or merged.ref.eq(merged.alt).any()
    ):
        raise ValueError("Original variants could not be matched unambiguously to current GRCh38 alleles")
    return merged


def track_tasks(frame: pd.DataFrame, cache: Path) -> list:
    """Request bounded genomic regions covering only selected positions."""
    tasks = []
    for chromosome, rows in frame.groupby("chromosome"):
        positions = sorted(set(rows.vcf_position.astype(int) - 1))
        start = last = positions[0]
        spans = []
        for position in positions[1:]:
            if position - last > 10000 or position - start >= 50000:
                spans.append((start, last + 1))
                start = position
            last = position
        spans.append((start, last + 1))
        for start, end in spans:
            for track in TRACKS:
                name = f"{track}_{chromosome}_{start}_{end}.json"
                url = (
                    f"{UCSC}?genome=hg38;track={track};chrom=chr{chromosome};"
                    f"start={start};end={end};maxItemsOutput=1000000"
                )
                tasks.append((cache / name, url, track))
    return tasks


def protein_tasks(genes: list[str], cache: Path) -> list:
    """Retrieve reviewed protein annotations, Ensembl transcript geometry and assay data."""
    query = "(" + " OR ".join("gene_exact:" + gene for gene in genes) + ") AND organism_id:9606 AND reviewed:true"
    url = "https://rest.uniprot.org/uniprotkb/search?" + urllib.parse.urlencode(
        {"query": query, "format": "json", "size": 500}
    )
    tasks = [(cache / "uniprot.json", url, None)]
    for gene in genes:
        tasks.append((
            cache / f"{gene}_ensembl.json",
            f"https://rest.ensembl.org/lookup/symbol/homo_sapiens/{gene}?content-type=application/json;expand=1",
            None,
        ))
    for gene, urn in MAVE_SETS.items():
        base = f"https://api.mavedb.org/api/v1/score-sets/{urn}"
        tasks.extend([
            (cache / f"{gene}_mave_meta.json", base, None),
            (cache / f"{gene}_mave_scores.csv", base + "/scores", None),
        ])
    return tasks


def download_tasks(tasks: list, workers: int = 6) -> list[dict]:
    """Fetch bounded public resources; fail before publishing incomplete datasets."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(lambda task: fetch(*task), tasks))


def write_tracks(frame: pd.DataFrame, cache: Path, output: Path) -> None:
    """Keep only annotations that match the selected reference, alternate and position."""
    keys = {
        ("chr" + row.chromosome, int(row.vcf_position) - 1, row.ref, row.alt): row.variation_id
        for row in frame.itertuples(index=False)
    }
    loci = {}
    for (chromosome, position, _, _), variant in keys.items():
        loci.setdefault((chromosome, position), []).append(variant)
    frequencies, conservation = {}, {}
    for path in sorted(cache.glob("*.json")):
        if not path.name.startswith(TRACKS):
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        track = data["track"]
        for item in data[track]:
            if track == TRACKS[0]:
                if item["chromEnd"] - item["chromStart"] != 1:
                    continue
                key = (item["chrom"], item["chromStart"], item["ref"], item["alt"])
                variant = keys.get(key)
                if variant and (values := gnomad_features(item)) is not None:
                    frequencies[variant] = {"variation_id": variant, **values}
            else:
                column = "phylop100way" if track == TRACKS[1] else "phastcons100way"
                for variant in loci.get((item["chrom"], item["start"]), []):
                    if item["end"] == item["start"] + 1:
                        conservation.setdefault(variant, {"variation_id": variant})[column] = item["value"]
    pd.DataFrame(frequencies.values()).to_csv(output / "gnomad.csv", index=False)
    pd.DataFrame(conservation.values()).to_csv(output / "conservation.csv", index=False)


def write_proteins(frame: pd.DataFrame, cache: Path, output: Path) -> dict:
    """Write joined UniProt and Ensembl features with transcript identities for audit only."""
    data = json.loads((cache / "uniprot.json").read_text(encoding="utf-8"))
    entries = {}
    for entry in data["results"]:
        for gene in entry.get("genes", []):
            value = gene.get("geneName", {}).get("value")
            if value:
                entries.setdefault(value, []).append(entry)
    protein_records, transcript_records = [], []
    for gene, rows in frame.groupby("gene"):
        ensembl = json.loads((cache / f"{gene}_ensembl.json").read_text(encoding="utf-8"))
        for row in rows.to_dict("records"):
            matches = [
                values for entry in entries.get(gene, [])
                if (values := protein_features(row["name"], entry)) is not None
            ]
            if len(matches) == 1:
                protein_records.append({"variation_id": row["variation_id"], **matches[0]})
            values = ensembl_features(row, ensembl)
            if values is not None:
                transcript_records.append({"variation_id": row["variation_id"], **values})
    pd.DataFrame(protein_records).to_csv(output / "uniprot.csv", index=False)
    pd.DataFrame(transcript_records).to_csv(output / "ensembl.csv", index=False)
    return entries


def main() -> None:
    """Download and materialize enrichment tables; training itself remains offline."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--cache-dir", type=Path)
    parser.add_argument("--clinvar", type=Path)
    args = parser.parse_args()
    build(args.data_dir, args.cache_dir, args.clinvar)


def build(data_dir: Path, cache: Path | None, raw: Path | None) -> None:
    """Build source subsets and provenance against the current dashboard snapshot."""
    cache = cache or data_dir / "raw" / "ml_cache"
    raw = raw or cache / "variant_summary.txt.gz"
    baseline = data_dir / "processed" / "genetic_variants.csv"
    output = data_dir / "ml" / "enrichment"
    output.mkdir(parents=True, exist_ok=True)
    source = fetch(raw, CLINVAR)
    candidates = select_clinvar(baseline, raw)
    candidates.to_csv(output / "candidates.csv", index=False)
    sources = download_tasks(protein_tasks(sorted(candidates.gene.unique()), cache / "proteins"))
    sources += download_tasks(track_tasks(candidates, cache / "tracks"))
    write_tracks(candidates, cache / "tracks", output)
    entries = write_proteins(candidates, cache / "proteins", output)
    from genomivelle.ml.functional_evidence import write_mave
    write_mave(candidates, entries, cache / "proteins", output, MAVE_SETS)
    filenames = ["candidates.csv", *TABLES, "mavedb.csv", "mavedb_sources.json"]
    manifest = {
        "schema_version": 1,
        "built_at": now(),
        "baseline_csv_sha256": digest(baseline),
        "clinvar_release": source,
        "assembly": "GRCh38",
        "eligible_records": len(candidates),
        "baseline_eligible_records": int(candidates.gene.isin(
            pd.read_csv(baseline, usecols=["gene"])["gene"].unique()
        ).sum()),
        "additional_genes": sorted(ADDITIONAL_GENES),
        "sources": sources,
        "files": {name: digest(output / name) for name in filenames},
        "coverage": {
            name: len(pd.read_csv(output / name)) for name in ["candidates.csv", *TABLES, "mavedb.csv"]
        },
    }
    temporary = output / "manifest.tmp"
    temporary.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    temporary.replace(output / "manifest.json")
    print(json.dumps(manifest["coverage"], indent=2), flush=True)


if __name__ == "__main__":
    main()
