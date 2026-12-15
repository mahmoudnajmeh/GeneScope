"""Download and ingest an authentic NCBI ClinVar snapshot atomically."""
import hashlib
import os
from pathlib import Path
import shutil
import urllib.request
import pandas as pd
from genescope.core import COLUMNS, normalize
from genescope.db import connect


def download(url: str, target: Path) -> str:
    """Stream the official compressed file and calculate its SHA-256 digest."""
    temp = target.with_suffix(".part")
    request = urllib.request.Request(url, headers={"User-Agent": "GeneScope/1.0 educational analytics"})
    try:
        with urllib.request.urlopen(request, timeout=120) as response, temp.open("wb") as output:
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
    """Create a reproducible snapshot and preserve the previous one on failure."""
    url = os.environ["CLINVAR_URL"]
    genes = {g.strip().upper() for g in os.environ["CLINVAR_GENES"].split(",") if g.strip()}
    if not genes:
        raise ValueError("CLINVAR_GENES must not be empty")
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute("CREATE TABLE IF NOT EXISTS snapshot (source text, retrieved_at timestamptz, sha256 text, genes text)")
        cursor.execute("SELECT source, genes FROM snapshot LIMIT 1")
        previous = cursor.fetchone()
        if previous == (url, ",".join(sorted(genes))) and os.environ.get("FORCE_REFRESH") != "1":
            print("Existing snapshot retained.")
            return
        target = Path("data/variant_summary.txt.gz")
        print("Downloading official ClinVar data.", flush=True)
        digest = download(url, target)
        chunks = pd.read_csv(target, sep="\t", dtype=str, usecols=lambda c: c in set(COLUMNS) | {"Assembly"}, chunksize=100000, keep_default_na=False)
        frame = pd.concat((normalize(chunk, genes) for chunk in chunks), ignore_index=True).drop_duplicates(["variation_id", "gene"])
        if frame.empty:
            raise RuntimeError("No matching records; previous snapshot unchanged")
        cursor.execute("DROP TABLE IF EXISTS variants")
        cursor.execute("CREATE TABLE variants (variation_id text, gene text, chromosome text, position bigint, significance text, review text, conditions text, evaluated date, variant_type text, name text, category text, PRIMARY KEY (variation_id, gene))")
        fields = list(COLUMNS.values()) + ["category"]
        with cursor.copy("COPY variants (" + ",".join(fields) + ") FROM STDIN") as copy:
            for row in frame[fields].itertuples(index=False, name=None):
                copy.write_row(tuple(None if pd.isna(v) else int(v) if i == 3 else v.date() if i == 7 else v for i, v in enumerate(row)))
        cursor.execute("DELETE FROM snapshot")
        cursor.execute("INSERT INTO snapshot VALUES (%s, now(), %s, %s)", (url, digest, ",".join(sorted(genes))))
        print(f"Loaded {len(frame):,} variant-gene records.", flush=True)


if __name__ == "__main__":
    main()
