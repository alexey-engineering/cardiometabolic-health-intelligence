"""Offline contracts. Private participant rows in these fixtures are synthetic."""

from hashlib import sha256
from http.client import HTTPMessage
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import duckdb
import pandas as pd
import pytest

from cardiometabolic_health import ingestion
from cardiometabolic_health.transform import SAS_XPORT_ZERO, build_models

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "url",
    [
        "http://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.xpt",
        "https://127.0.0.1/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.xpt",
        "https://wwwn.cdc.gov.example.net/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.xpt",
        "https://wwwn.cdc.gov@example.net/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.xpt",
        "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/GHB_L.xpt",
        "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFileſ/DEMO_L.xpt",
        "https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.xpt?redirect=1",
    ],
)
def test_invalid_destination_is_rejected(url):
    with pytest.raises(ingestion.AcquisitionError):
        ingestion.approved_url(url, "DEMO_L")


def test_redirect_is_rejected_before_second_connection(monkeypatch, tmp_path):
    calls = []

    class RedirectResponse:
        status = 302
        headers = {"Location": "https://127.0.0.1/private"}

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    class FakeConnection:
        def __init__(self, host, **kwargs):
            calls.append(host)

        def request(self, *args, **kwargs):
            return None

        def getresponse(self):
            return RedirectResponse()

        def close(self):
            return None

    monkeypatch.setattr(ingestion, "PublicHTTPSConnection", FakeConnection)
    destination = tmp_path / "test.xpt"
    with pytest.raises(ingestion.AcquisitionError, match="destination rejected"):
        ingestion.download_once("DEMO_L", destination)
    assert calls == ["wwwn.cdc.gov"]
    assert not destination.exists()


def test_private_dns_result_is_rejected(monkeypatch):
    monkeypatch.setattr(
        ingestion.socket,
        "getaddrinfo",
        lambda *args, **kwargs: [
            (ingestion.socket.AF_INET, 1, 6, "", ("8.8.8.8", 443)),
            (ingestion.socket.AF_INET, 1, 6, "", ("10.20.30.40", 443)),
        ],
    )
    with pytest.raises(ingestion.AcquisitionError, match="outside the public Internet"):
        ingestion.public_addresses(ingestion.HOST)


def test_truncation_and_size_validation(tmp_path):
    bytes_received = b"test" * 80
    headers = HTTPMessage()
    headers["Content-Type"] = "application/octet-stream"
    headers["Content-Length"] = str(len(bytes_received))
    with BytesIO(bytes_received) as body:
        response = SimpleNamespace(headers=headers, read1=body.read1)
        digest = ingestion.stream_response(response, tmp_path / "valid.xpt")
    assert digest == sha256(bytes_received).hexdigest()

    with BytesIO(bytes_received[:-1]) as body:
        response = SimpleNamespace(headers=headers, read1=body.read1)
        with pytest.raises(ingestion.AcquisitionError, match="incomplete"):
            ingestion.stream_response(response, tmp_path / "truncated.xpt")

    headers.replace_header("Content-Length", str(ingestion.MAX_BYTES + 1))
    with BytesIO() as body:
        response = SimpleNamespace(headers=headers, read1=body.read1)
        with pytest.raises(ingestion.AcquisitionError, match="byte limit"):
            ingestion.stream_response(response, tmp_path / "large.xpt")
    assert not (tmp_path / "large.xpt").exists()


def test_xpt_header_rejects_http_200_html(tmp_path):
    bad_xpt = tmp_path / "bad.xpt"
    bad_xpt.write_bytes(b"<!DOCTYPE html>".ljust(80))
    with pytest.raises(ingestion.AcquisitionError, match="SAS XPORT v5 header"):
        ingestion.read_source(bad_xpt, "DEMO_L", {"columns": ["SEQN"], "expected_rows": 1})


def test_raw_original_drift_fails_before_parsing(tmp_path):
    bundle = tmp_path / "data" / "raw" / "DEMO_L"
    bundle.mkdir(parents=True)
    source = bundle / "DEMO_L.xpt"
    source.write_bytes(b"changed")
    ingestion.atomic_json(
        bundle / "source.json",
        {
            "dataset": "DEMO_L",
            "url": ingestion.source_url("DEMO_L"),
            "dictionary_url": ingestion.source_url("DEMO_L", "htm"),
            "size_bytes": 7,
            "sha256": sha256(b"initial").hexdigest(),
        },
    )
    with pytest.raises(ingestion.AcquisitionError, match="hash"):
        ingestion.verify_bundle(tmp_path, "DEMO_L", {})


def test_local_path_escape(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    (root / "data").symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(ingestion.AcquisitionError, match="escapes project"):
        ingestion.local_path(root, "data", "raw")
    with pytest.raises(ingestion.AcquisitionError, match="escapes project"):
        ingestion.local_path(root, "..", "unauthorized")


@pytest.fixture
def synthetic_components():
    columns = {name: spec["columns"] for name, spec in ingestion.source_config(ROOT)["datasets"].items()}
    missing = float("nan")
    data = {
        "DEMO_L": [
            [1, 20, 1, 3, 1, 2.0, missing, 2, 173, 1, 10, 11],
            [2, 60, 2, 4, 4, 3.0, missing, 2, 173, 2, 20, 21],
            [3, SAS_XPORT_ZERO, 1, 7, missing, missing, missing, 1, 174, 1, 30, SAS_XPORT_ZERO],
            [4, 40, 2, 6, 5, 4.0, 2, 2, 174, 2, 40, 41],
        ],
        "BMX_L": [[1, 1, 28, 90], [2, 1, 31, 100], [4, 4, missing, missing]],
        "BPXO_L": [[1, 120, 70, 100, 60, missing, missing], [4, 126, 76, 140, missing, 130, 78]],
        "GHB_L": [[1, 12, 5.1], [4, 42, 6.9]],
        "GLU_L": [[1, 14, 100, 5.55], [4, SAS_XPORT_ZERO, 99, 5.50]],
        "TCHOL_L": [[1, 12, 200, 5.17], [4, 42, 150, 3.88]],
        "HDL_L": [[1, 12, 50, 1.29], [4, 42, 60, 1.55]],
        "DIQ_L": [[1, 3, missing, 2], [2, 2, missing, missing], [4, 1, 2, 1]],
        "FASTQX_L": [[1, 9, SAS_XPORT_ZERO, SAS_XPORT_ZERO], [4, 6, 30, 0]],
    }
    return {name: pd.DataFrame(rows, columns=columns[name]) for name, rows in data.items()}


def test_offline_dbt_build_uses_component_specific_availability(tmp_path, synthetic_components):
    database, metadata = build_models(ROOT, synthetic_components, tmp_path)
    assert all(r["status"] in {"success", "pass"} for r in metadata["results"])
    with duckdb.connect(str(database), read_only=True) as db:
        assert db.execute("select count(*) from mart_cardiometabolic").fetchone() == (4,)
        assert db.execute("""
            select age, mec_weight, bmx_present, hdl_present, fasting_weight
            from mart_cardiometabolic where seqn = 3
        """).fetchone() == (0, 0, 0, 0, None)
        assert db.execute("""
            select bp_pairs, systolic, diastolic, fasting_weight
            from mart_cardiometabolic where seqn = 4
        """).fetchone() == (2, 128.0, 77.0, 0)
        assert db.execute("""
            select age_exam_eligible_n, component_absent_among_eligible_n, observed_among_eligible_n
            from mart_data_quality where variable = 'fasting_glucose'
        """).fetchone() == (3, 1, 2)


def test_offline_dbt_stops_on_unit_inconsistency(tmp_path, synthetic_components):
    synthetic_components["GLU_L"].loc[0, "LBDGLUSI"] = 12.0
    with pytest.raises(RuntimeError, match="dbt build failed") as error:
        build_models(ROOT, synthetic_components, tmp_path)
    assert "FAIL 1 measurement_contract" in str(error.value)
