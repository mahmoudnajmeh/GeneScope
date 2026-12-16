"""Download, normalize and publish an authentic NCBI ClinVar snapshot."""

import hashlib
import json
import os
import shutil
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from genomivelle.core import COLUMNS, normalize
from genomivelle.db import connect


def download(url: str, target: Path) -> str:
    """Stream the official compressed file and calculate its SHA-256 digest."""
    temp = target.with_suffix(".part")
    request = urllib.request.Request(
        url, headers={"User-Agent": "Genomivelle/1.0 educational analytics"}
    )
    try:
        with (
            urllib.request.urlopen(request, timeout=120) as response,
            temp.open("wb") as output,
        ):
            shutil.copyfileobj(response, output, length=1024 * 1024)
        digest = hashlib.sha256()
        with temp.open("rb") as handle:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
        temp.replace(target)
        return digest.hexdigest()
    finally:
        temp.unlink(missing_ok=True)


def main():
    """Import the curated records in a database transaction and export host files."""
    url = os.environ["CLINVAR_URL"]
    genes = {
        g.strip().upper() for g in os.environ["CLINVAR_GENES"].split(",") if g.strip()
    }
    if not genes:
        raise ValueError("CLINVAR_GENES must not be empty")
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            "CREATE TABLE IF NOT EXISTS snapshot "
            "(source text, retrieved_at timestamptz, sha256 text, genes text)"
        )
        root = Path("data")
        for folder in ("raw", "processed", "metadata"):
            (root / folder).mkdir(parents=True, exist_ok=True)
        target = root / "raw" / "variant_summary.txt.gz"
        if not target.exists() and (root / "variant_summary.txt.gz").exists():
            shutil.copyfile(root / "variant_summary.txt.gz", target)
        if not target.exists() or os.environ.get("FORCE_REFRESH") == "1":
            print("Downloading official ClinVar data.", flush=True)
            digest = download(url, target)
        else:
            with target.open("rb") as handle:
                digest = hashlib.file_digest(handle, "sha256").hexdigest()
        chunks = pd.read_csv(
            target,
            sep="\t",
            dtype=str,
            usecols=lambda c: c in set(COLUMNS) | {"Assembly"},
            chunksize=100000,
            keep_default_na=False,
        )
        frame = pd.concat(
            (normalize(chunk, genes) for chunk in chunks), ignore_index=True
        ).drop_duplicates(["variation_id", "gene"])
        if frame.empty:
            raise RuntimeError("No matching records; previous snapshot unchanged")
        cursor.execute("DROP TABLE IF EXISTS variants")
        cursor.execute(
            "CREATE TABLE variants (variation_id text, gene text, chromosome text, "
            "position bigint, significance text, review text, conditions text, "
            "evaluated date, variant_type text, name text, category text, "
            "PRIMARY KEY (variation_id, gene))"
        )
        fields = list(COLUMNS.values()) + ["category"]
        with cursor.copy("COPY variants (" + ",".join(fields) + ") FROM STDIN") as copy:
            for row in frame[fields].itertuples(index=False, name=None):
                copy.write_row(
                    tuple(
                        None
                        if pd.isna(v)
                        else int(v)
                        if i == 3
                        else v.date()
                        if i == 7
                        else v
                        for i, v in enumerate(row)
                    )
                )
        cursor.execute("DELETE FROM snapshot")
        cursor.execute(
            "INSERT INTO snapshot VALUES (%s, now(), %s, %s)",
            (url, digest, ",".join(sorted(genes))),
        )
        processed = root / "processed" / "genetic_variants.csv"
        frame.to_csv(processed.with_suffix(".tmp"), index=False)
        processed.with_suffix(".tmp").replace(processed)
        metadata = {
            "source": url,
            "sha256": digest,
            "assembly": "GRCh38",
            "genes": sorted(genes),
            "records": len(frame),
            "processed_at": datetime.now(timezone.utc).isoformat(),
        }
        (root / "metadata" / "dataset_metadata.json").write_text(
            json.dumps(metadata, indent=2), encoding="utf-8"
        )
        print(f"Loaded {len(frame):,} variant-gene records.", flush=True)


if __name__ == "__main__":
    main()
