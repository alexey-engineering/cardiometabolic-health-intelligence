"""Stage orchestration and immutable local releases."""

import argparse
import hashlib
import json
import logging
import os
import platform
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from time import monotonic
from uuid import uuid4

from . import ingestion, transform

LOG = logging.getLogger("cardiometabolic_health")
PIPELINE = ("ingest", "validate", "transform", "analyze", "export", "report")
VERSIONS = ("pandas", "numpy", "duckdb", "dbt-core", "dbt-duckdb", "plotly", "openpyxl", "python-pptx")


def write_json(path, content):
    path.write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8")


def sha256_file(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def code_manifest(root):
    files = set()
    for folder, suffixes in (
        ("src", {".py"}), ("config", {".json", ".csv", ".yml"}),
        ("statistics", {".R", ".json", ".lock"}), ("dbt_project", {".sql", ".yml"}),
    ):
        files.update(path for path in (root / folder).rglob("*")
                     if path.suffix in suffixes and not {"target", "logs"}.intersection(path.parts))
    files.update(path for path in root.glob("*.lock") if path.is_file())
    return {path.relative_to(root).as_posix(): sha256_file(path) for path in sorted(files)}


def run_r(root, output):
    env = os.environ.copy()
    library = root / ".r-library"
    if library.is_dir():
        env["R_LIBS_USER"] = str(library)
    # The runner and both paths are fixed under the selected project.
    subprocess.run(  # nosec B603 B607
        ["Rscript", "--vanilla", "statistics/analyze.R",
         str(root / "data/processed/participants.csv"), str(output)],
        cwd=root, env=env, check=True, timeout=240,
    )
    versions = subprocess.check_output(  # nosec B603 B607
        ["Rscript", "--vanilla", "-e", 'cat(R.version.string, "| survey", '
         'as.character(utils::packageVersion("survey")))'],
        cwd=root, env=env, text=True, timeout=20,
    )
    (output / "r_runtime.txt").write_text(versions + "\n", encoding="utf-8")


def export_products(root, stage):
    from .export import export

    export(root, stage)


def render_products(root, stage):
    from .report import report

    report(root, stage)


@contextmanager
def single_writer(root):
    """Serialize access to the shared local modeling workspace."""
    import fcntl

    work = ingestion.local_path(root, ".work")
    work.mkdir(exist_ok=True, mode=0o700)
    with ingestion.local_path(root, ".work", "pipeline.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("Another pipeline process is using this project") from exc
        yield


def execute(root, command):
    root = root.resolve()
    if not ingestion.local_path(root, "config", "sources.json").is_file():
        raise ValueError("Select the project root containing config/sources.json")
    if command == "ingest":
        return ingestion.ingest(root)
    if command == "validate":
        return ingestion.validate(root)

    steps = list(PIPELINE if command == "run" else PIPELINE[1:PIPELINE.index(command) + 1])
    run_id = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
    runs = ingestion.local_path(root, "results", "runs")
    latest = ingestion.local_path(root, "results", "latest.json")
    runs.mkdir(parents=True, exist_ok=True)
    stage_dir = Path(tempfile.mkdtemp(prefix="stage-", dir=ingestion.local_path(root, ".work")))
    destination = runs / run_id
    manifest = {
        "run_id": run_id,
        "command": command,
        "platform": platform.system() + " " + platform.machine(),
        "python": platform.python_version(),
        "packages": {key: version(key) for key in VERSIONS},
        "steps": [],
        "code_sha256": code_manifest(root),
    }
    actions = {
        "ingest": lambda: ingestion.ingest(root),
        "validate": lambda: ingestion.validate(root),
        "transform": lambda: transform.transform(root, stage_dir),
        "analyze": lambda: run_r(root, stage_dir),
        "export": lambda: export_products(root, stage_dir),
        "report": lambda: render_products(root, stage_dir),
    }
    try:
        for step in steps:
            LOG.info("%s started", step)
            started = monotonic()
            line = {"stage": step, "status": "FAILED"}
            manifest["steps"].append(line)
            try:
                actions[step]()
                line["status"] = "EXECUTED"
            finally:
                line["seconds"] = round(monotonic() - started, 3)
            LOG.info("%s finished in %.2fs", step, line["seconds"])
        source_manifest = ingestion.local_path(root, "data", "manifests", "sources.json")
        (stage_dir / "sources.json").write_bytes(source_manifest.read_bytes())
        manifest["status"] = "EXECUTED"
        manifest["output_sha256"] = {
            file.relative_to(stage_dir).as_posix(): sha256_file(file)
            for file in sorted(stage_dir.rglob("*")) if file.is_file()
        }
        write_json(stage_dir / "run_manifest.json", manifest)
        stage_dir.rename(destination)
        if command in {"run", "report"}:
            pointer = root / ".work" / (run_id + ".json")
            write_json(pointer, {"run_id": run_id, "path": destination.relative_to(root).as_posix()})
            pointer.replace(latest)
        return destination
    except Exception as exc:
        manifest["status"] = "FAILED"
        manifest["error_type"] = type(exc).__name__
        if stage_dir.is_dir():
            write_json(stage_dir / "run_manifest.json", manifest)
            LOG.error("Run %s failed. Local evidence is under .work/%s", run_id, stage_dir.name)
        else:
            LOG.error("Run %s exists but the latest pointer could not be promoted", run_id)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=(*PIPELINE, "run"))
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="Project source directory")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        with single_writer(args.root.resolve()):
            result = execute(args.root, args.command)
        if isinstance(result, Path):
            print(result)
        return 0
    except Exception:
        LOG.exception("Pipeline stopped")
        return 1


if __name__ == "__main__":
    sys.exit(main())
