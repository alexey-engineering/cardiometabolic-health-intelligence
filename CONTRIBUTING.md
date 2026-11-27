# Contributing

Follow the local setup in [README](README.md). Run the offline pytest suite and Ruff before proposing
a change. Run the full pipeline when modifying source contracts, cohort definitions or analytical models.

Add a dbt model only when the grain or transformation has a clear responsibility. Document keys,
units and lineage. Changes to survey weights, estimands or suppression rules require a source reference,
a deliberate review of the benchmark and an update to the indicator catalog.

When reporting an error, include the command, package versions and stage. Use aggregate evidence and
keep participant rows, local paths and credentials out of any public discussion.
