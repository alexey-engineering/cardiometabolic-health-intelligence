"""Integration boundaries for disclosure, reconciliation and local promotion."""

import json

import pandas as pd
import pytest

from cardiometabolic_health import cli, export


def test_release_preserves_denominator_and_redacts_suppressed_fields():
    data = pd.DataFrame({
        "n": [100, 55], "estimate": [0.3, 0.1], "lower": [0.24, 0.0],
        "upper": [0.36, 0.2], "status": ["publishable", "suppressed"], "p_value": [0.05, 0.04],
    })
    released = export.redact(data)
    assert released.loc[0, "estimate"] == 0.3
    assert released.loc[1, "n"] == 55
    assert released.loc[1, ["estimate", "lower", "upper", "p_value"]].isna().all()
    with pytest.raises(ValueError, match="aggregate export"):
        export.disclosure_check(pd.DataFrame({"SEQN": [1]}))


def test_failed_run_keeps_latest_pointer(tmp_path, monkeypatch):
    (tmp_path / "config").mkdir()
    (tmp_path / "config/sources.json").write_text("{}")
    (tmp_path / "results").mkdir()
    latest = tmp_path / "results/latest.json"
    latest.write_text('{"run_id": "previous"}')
    monkeypatch.setattr(cli.ingestion, "ingest", lambda root: None)

    def invalid_source(root):
        raise ValueError("Mocked invalid payload")

    monkeypatch.setattr(cli.ingestion, "validate", invalid_source)
    with cli.single_writer(tmp_path), pytest.raises(ValueError, match="Mocked invalid payload"):
        cli.execute(tmp_path, "run")
    assert json.loads(latest.read_text()) == {"run_id": "previous"}
    manifest, = (tmp_path / ".work").glob("stage-*/run_manifest.json")
    failed = json.loads(manifest.read_text())
    assert failed["status"] == "FAILED"
    assert failed["steps"][-1]["stage"] == "validate"
    assert not list((tmp_path / "results/runs").iterdir())


def test_writer_rejects_symbolic_link(tmp_path):
    location = tmp_path / "project"
    location.mkdir()
    (location / ".work").symlink_to(tmp_path)
    with pytest.raises(ValueError, match="Path escapes project root"):
        with cli.single_writer(location):
            pytest.fail("unexpected access outside the project")
