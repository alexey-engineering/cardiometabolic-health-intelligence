"""Load validated public-use components and build the local DuckDB marts."""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import duckdb
import pandas as pd

from .ingestion import atomic_json, local_path, source_config, verified_sources

LOG = logging.getLogger(__name__)
SAS_XPORT_ZERO = 2.0**-260
CONNECTION_SETTINGS = {
    "threads": 2,
    "memory_limit": "512MB",
    "autoinstall_known_extensions": False,
    "autoload_known_extensions": False,
}


def build_models(root: Path, frames: dict[str, pd.DataFrame], scratch: Path) -> tuple[Path, dict]:
    """Build and test the dbt models over verified frames or explicit test fixtures."""
    config = source_config(root)
    database = scratch / "cardiometabolic.duckdb"
    with duckdb.connect(str(database), config=CONNECTION_SETTINGS) as connection:
        connection.execute("create schema bronze")
        for dataset, spec in config["datasets"].items():
            # Pandas decodes all-zero IBM transport values as 2^-260 for these files.
            # The exact encoding artifact matches the source codebook zero frequencies.
            frame = frames[dataset][spec["columns"]].replace(SAS_XPORT_ZERO, 0.0)
            frame = frame.rename(columns=str.lower).astype({"seqn": "int64"})
            connection.register("source_component", frame)
            connection.table("source_component").create(f"bronze.{dataset.lower()}")
            connection.unregister("source_component")
    dbt_directory = local_path(root, "dbt_project")
    dbt_program = Path(sys.executable).with_name("dbt")
    target = scratch / "dbt_target"
    environment = {
        key: os.environ[key] for key in ("PATH", "TMPDIR", "LANG", "LC_ALL") if key in os.environ
    }
    environment.update(
        CMH_DUCKDB_PATH=str(database),
        DBT_SEND_ANONYMOUS_USAGE_STATS="false",
        DBT_LOG_PATH=str(scratch / "dbt_logs"),
        DBT_PARTIAL_PARSE="false",
    )
    result = subprocess.run(
        [
            str(dbt_program),
            "build",
            "--project-dir",
            str(dbt_directory),
            "--profiles-dir",
            str(dbt_directory),
            "--target-path",
            str(target),
            "--no-use-colors",
        ],
        cwd=root,
        env=environment,
        check=False,
        capture_output=True,
        text=True,
        timeout=180,
    )
    if result.returncode:
        raise RuntimeError(f"dbt build failed ({result.returncode}):\n{result.stdout}\n{result.stderr}")
    metadata = json.loads((target / "run_results.json").read_text(encoding="utf-8"))
    return database, metadata


def transform(root: Path, output_dir: Path) -> dict:
    manifests, frames = verified_sources(root)
    warehouse = local_path(root, "warehouse")
    warehouse.mkdir(parents=True, exist_ok=True)
    warehouse_db = local_path(root, "warehouse", "cardiometabolic.duckdb")
    processed = local_path(root, "data", "processed")
    processed.mkdir(parents=True, exist_ok=True)
    interim = local_path(root, "data", "interim")
    interim.mkdir(parents=True, exist_ok=True)
    participant_csv = local_path(root, "data", "processed", "participants.csv")
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=warehouse, prefix=".transform-") as temp:
        scratch = Path(temp)
        database, metadata = build_models(root, frames, scratch)
        with duckdb.connect(str(database), read_only=True, config=CONNECTION_SETTINGS) as connection:
            participant_count = connection.execute(
                "select count(*) from mart_cardiometabolic"
            ).fetchone()[0]
            participants_path = scratch / "participants.csv"
            connection.execute(
                "copy (select * from mart_cardiometabolic order by seqn) to ? (format csv, header)",
                [str(participants_path)],
            )
            for dataset in frames:
                table = f"stg_{dataset.lower().removesuffix('_l')}"
                connection.table(table).write_parquet(str(scratch / f"{table}.parquet"))
            quality = connection.execute(
                "select * from mart_data_quality order by component, variable"
            ).fetchdf()
            domain = (
                connection.execute("""
                select count(*) filter (where age >= 20) adult_count,
                       count(*) filter (where exam_status = 2) examined_count,
                       count(*) filter (where fasting_weight > 0) positive_fasting_weight_count,
                       count(*) filter (where age >= 20 and fasting_weight > 0)
                           adult_positive_fasting_weight_count
                from mart_cardiometabolic
            """)
                .fetchdf()
                .to_dict("records")[0]
            )
        tests = [row for row in metadata["results"] if row["unique_id"].startswith("test.")]
        models = [row for row in metadata["results"] if row["unique_id"].startswith("model.")]
        summary = {
            "status": "passed",
            "survey_participant_count": participant_count,
            "records_removed_in_warehouse_join": 0,
            "dbt_tests_passed": sum(row["status"] == "pass" for row in tests),
            "dbt_models_built": sum(row["status"] == "success" for row in models),
            "dbt_version": metadata["metadata"]["dbt_version"],
            "dbt_assertions": [
                {"test": row["unique_id"].split(".")[2], "status": row["status"]} for row in tests
            ],
            "counts": domain,
            "sources": manifests,
            "notes": [
                "Eligibility by screening age and examination status is a coverage proxy. "
                "Actual component eligibility can use age at examination and protocol-specific criteria.",
                "GLU_L absence among age/exam eligible rows combines nonselection into the fasting "
                "subsample with component absence. The fasting-weight counts use WTSAF2YR > 0.",
                "Education codes 7 and 9, diabetes-response codes 7 and 9, and unknown pregnancy "
                "status count as missing for item coverage. The staged records preserve those codes.",
                "Positive but extreme biomedical measurements remain in the data. Unit validation "
                "uses official conversion factors and the published precision of the SI fields.",
                "Pandas XPT zero decoding was normalized for the exact 2^-260 artifact before "
                "staging. CDC codebook zero counts confirm the correction.",
            ],
        }
        os.replace(database, warehouse_db)
        os.replace(participants_path, participant_csv)
        for parquet in scratch.glob("stg_*.parquet"):
            os.replace(parquet, local_path(root, "data", "interim", parquet.name))
        # Write report through an atomic file replacement on the output volume.
        with tempfile.TemporaryDirectory(dir=output_dir) as export_temp:
            csv_path = Path(export_temp) / "data_quality.csv"
            quality.to_csv(csv_path, index=False)
            os.replace(csv_path, output_dir / "data_quality.csv")
        atomic_json(output_dir / "data_quality.json", summary)
    LOG.info("Warehouse built and tested with %d participants", participant_count)
    return summary
