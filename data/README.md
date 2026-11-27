# Local data workspace

The pipeline acquires the nine certified public-use NHANES files under `raw/`.
The manifest in `manifests/` records verified source URLs, SHA-256 digests and
validated dimensions. `interim/` and `processed/` contain private local Parquet
projections and the participant-grain survey input. The generated DuckDB
warehouse is under `warehouse/` at the project root. Generate these paths
through the pipeline. The reviewed aggregate outputs are under `showcase/`.
