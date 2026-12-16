"""Verify clean-install ingestion uses the exact reproducible dashboard snapshot."""

import hashlib
import json
from pathlib import Path

from genomivelle.ingest import bundled_snapshot


def test_bundled_snapshot():
    """Load the real bundled data without altering its bytes or labels."""
    root = Path(__file__).resolve().parents[1] / "data"
    metadata = json.loads(
        (root / "metadata" / "dataset_metadata.json").read_text(encoding="utf-8")
    )
    source = root / "processed" / "genetic_variants.csv"
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    result = bundled_snapshot(root, metadata["source"], set(metadata["genes"]))
    assert result is not None
    frame, selected = result
    assert len(frame) == metadata["records"] == 69959
    assert selected == metadata
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before
    assert bundled_snapshot(root, metadata["source"], {"APOE"}) is None
