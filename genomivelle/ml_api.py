"""Serve verified research reports without importing or deserializing models."""

import hashlib
import json
import os
import re
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

router = APIRouter(prefix="/api/ml", tags=["Machine learning research"])


def report_directory() -> tuple[Path, dict]:
    """Resolve the latest completed run and reject reports from stale snapshots."""
    data = Path(os.environ.get("GENOMIVELLE_DATA_DIR", "data"))
    root = data / "ml"
    try:
        pointer_path = root / "latest.json"
        if pointer_path.is_file():
            pointer = json.loads(pointer_path.read_text(encoding="utf-8"))
            run_id = pointer["run_id"]
            if not isinstance(run_id, str) or not re.fullmatch(r"[a-f0-9]{32}", run_id):
                raise ValueError("Invalid run ID")
            directory = root / "runs" / run_id
            origin = "local"
        else:
            directory = root / "reference"
            run_id = None
            origin = "bundled"
        report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
        if (
            report["schema_version"] != 1
            or not isinstance(report["run_id"], str)
            or not re.fullmatch(r"[a-f0-9]{32}", report["run_id"])
            or (run_id is not None and report["run_id"] != run_id)
        ):
            raise ValueError("Invalid report")
        enrichment = root / "enrichment" / "manifest.json"
        if enrichment.is_file() and report.get("benchmark_version") != 2:
            directory = root / "reference"
            report = json.loads((directory / "report.json").read_text(encoding="utf-8"))
            origin = "bundled"
        if enrichment.is_file():
            with enrichment.open("rb") as stream:
                enrichment_digest = hashlib.file_digest(stream, "sha256").hexdigest()
            if report.get("enrichment_manifest_sha256") != enrichment_digest:
                raise HTTPException(409, "Enrichment changed. Retraining is required.")
            manifest = json.loads(enrichment.read_text(encoding="utf-8"))
            if report.get("enrichment_files") != manifest["files"]:
                raise HTTPException(409, "Enrichment files changed. Retraining is required.")
            for filename, expected in manifest["files"].items():
                if Path(filename).name != filename:
                    raise ValueError("Invalid annotation filename")
                with (enrichment.parent / filename).open("rb") as stream:
                    actual = hashlib.file_digest(stream, "sha256").hexdigest()
                if actual != expected:
                    raise HTTPException(409, "Annotation checksum changed. Retraining is required.")
        elif report.get("benchmark_version") == 2:
            raise HTTPException(409, "Enrichment files unavailable.")
        metadata = json.loads(
            (data / "metadata" / "dataset_metadata.json").read_text(encoding="utf-8")
        )
        with (data / "processed" / "genetic_variants.csv").open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if (
            report["source_snapshot_sha256"] != metadata["sha256"]
            or report["training_csv_sha256"] != digest
        ):
            raise HTTPException(409, "Snapshot has changed. Retraining is required.")
        return directory, {**report, "origin": origin}
    except FileNotFoundError as error:
        raise HTTPException(404, "No completed benchmark. Run the trainer first.") from error
    except (ValueError, KeyError, TypeError, OSError) as error:
        raise HTTPException(503, "Research artifacts are unavailable.") from error


@router.get("/report")
def report():
    """Return holdout and cross-validation metrics for the current snapshot."""
    _, result = report_directory()
    return result


@router.get("/holdout.csv")
def holdout_csv():
    """Download only the labeled held-out evaluation observations."""
    directory, _ = report_directory()
    path = directory / "holdout.csv"
    if not path.is_file():
        raise HTTPException(404, "Holdout predictions unavailable.")
    return FileResponse(
        path,
        media_type="text/csv",
        filename="genomivelle-holdout-evaluation.csv",
    )


@router.get("/external-holdout.csv")
def external_holdout_csv():
    """Download the additional untouched-gene validation cohort."""
    directory, _ = report_directory()
    path = directory / "external_holdout.csv"
    if not path.is_file():
        raise HTTPException(404, "Additional holdout unavailable.")
    return FileResponse(
        path,
        media_type="text/csv",
        filename="genomivelle-external-holdout.csv",
    )
