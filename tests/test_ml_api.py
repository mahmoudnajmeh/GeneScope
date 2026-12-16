"""Verify safe artifact handling and protection against stale benchmark results."""

import hashlib
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from genomivelle.api import app

RUN_ID = "a" * 32


@pytest.fixture
def artifact_data(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("GENOMIVELLE_DATA_DIR", str(tmp_path))
    (tmp_path / "processed").mkdir()
    (tmp_path / "metadata").mkdir()
    (tmp_path / "ml" / "reference").mkdir(parents=True)
    source = tmp_path / "processed" / "genetic_variants.csv"
    source.write_text("variation_id,gene\n1,BRCA1\n", encoding="utf-8")
    (tmp_path / "metadata" / "dataset_metadata.json").write_text(
        json.dumps({"sha256": "source-digest"}), encoding="utf-8"
    )
    ref = tmp_path / "ml" / "reference"
    (ref / "report.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "run_id": RUN_ID,
                "source_snapshot_sha256": "source-digest",
                "training_csv_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            }
        ),
        encoding="utf-8",
    )
    (ref / "holdout.csv").write_text("variation_id,label\n1,0\n", encoding="utf-8")
    return tmp_path


def test_missing_artifact(tmp_path, monkeypatch):
    monkeypatch.setenv("GENOMIVELLE_DATA_DIR", str(tmp_path))
    assert TestClient(app).get("/api/ml/report").status_code == 404


def test_reference_and_export(artifact_data):
    with TestClient(app) as client:
        response = client.get("/api/ml/report")
        assert response.status_code == 200
        assert response.json()["origin"] == "bundled"
        exported = client.get("/api/ml/holdout.csv")
        assert exported.status_code == 200
        assert "variation_id,label" in exported.text


def test_stale_snapshot(artifact_data):
    source = artifact_data / "processed" / "genetic_variants.csv"
    source.write_text("changed", encoding="utf-8")
    assert TestClient(app).get("/api/ml/report").status_code == 409


def test_invalid_pointer(artifact_data):
    pointer = artifact_data / "ml" / "latest.json"
    pointer.write_text(json.dumps({"run_id": "../reference"}), encoding="utf-8")
    assert TestClient(app).get("/api/ml/report").status_code == 503


def test_enrichment_mismatch_invalidates_report(artifact_data):
    directory = artifact_data / "ml" / "enrichment"
    directory.mkdir()
    content = b"variation_id,feature\n1,0.2\n"
    (directory / "sample.csv").write_bytes(content)
    files = {"sample.csv": hashlib.sha256(content).hexdigest()}
    manifest = directory / "manifest.json"
    manifest.write_text(json.dumps({"files": files}), encoding="utf-8")
    ref = artifact_data / "ml" / "reference" / "report.json"
    report = json.loads(ref.read_text(encoding="utf-8"))
    report.update({
        "benchmark_version": 2,
        "enrichment_manifest_sha256": hashlib.sha256(manifest.read_bytes()).hexdigest(),
        "enrichment_files": files,
    })
    ref.write_text(json.dumps(report), encoding="utf-8")
    with TestClient(app) as client:
        assert client.get("/api/ml/report").status_code == 200
        (directory / "sample.csv").write_bytes(b"modified")
        assert client.get("/api/ml/report").status_code == 409
