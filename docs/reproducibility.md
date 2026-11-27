# Reproducibility

The reference environment is Python 3.11 on macOS ARM64 and R 4.5.0 with survey 4.5.
`requirements.lock` pins the Python runtime, build and QA dependencies. The macOS
R lock pins the official CRAN binary filenames, SHA-256 digests and R-bundled
dependency versions. Binary availability depends on CRAN's retention. A new R or
OS target requires a separately verified R library and numerical rerun.

Use the README setup, then run individual commands from the project root.

| Command after `python -m cardiometabolic_health` | Effect |
| --- | --- |
| `ingest` | Acquire authorized sources or reuse hash-verified originals |
| `validate` | Check original payload formats, hash, schema and keys |
| `transform` | Revalidate, produce Parquet and build/test DuckDB/dbt models |
| `analyze` | Rebuild through R survey and write reconciliation |
| `export` | Rebuild through aggregate CSV/Parquet generation |
| `report` | Rebuild through the offline products from available inputs |
| `run` | Execute all stages from acquisition through reports |

Aggregate outputs are under `results/runs/<id>/bi`. Successful `run` and `report`
commands update `results/latest.json`. The transform, analyze and export commands
write immutable run folders without updating that pointer. A failed stage returns a nonzero exit code,
retains a local manifest and preserves earlier releases. Each successful run
records stage durations, source provenance, tool versions and content hashes.
`showcase/` is a reviewed snapshot and is kept separate from new runs.

For notebooks, execute a successful full pipeline first. Register the environment's
kernel, then execute the seven notebooks using local Unix sockets. The package
must already be installed as described in the README.

```sh
python -m ipykernel install --sys-prefix --name cardiometabolic
python scripts/execute_notebooks.py .cache/executed-notebooks
```

The source notebooks contain code and interpretation with cleared outputs. The
notebook runner renders into a local ignored directory. No seed is required for
SQL models, deterministic survey estimates or descriptive charts.

The CI workflow uses lightweight offline fixtures. An actual survey rebuild is
a separate local verification because it acquires public data and requires R.
