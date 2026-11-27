# Cardiometabolic Health Intelligence

A reproducible analysis of diabetes, glycemic biomarkers and measured cardiovascular health in U.S. adults using August 2021–August 2023 NHANES.

![Survey-weighted prevalence of total, diagnosed and undiagnosed diabetes, with 95% confidence intervals](showcase/diabetes_prevalence.png)

## Overview

The project examines how prevalent diabetes and measured cardiometabolic alterations were during the survey cycle and how they varied across age, body mass and socioeconomic groups. It is designed for researchers and population-health analysts who need estimates with interpretable denominators, uncertainty and source lineage. [Research questions](docs/research_questions.md)

## Key findings

- **Total diabetes prevalence was 15.8%** (95% CI 13.6–18.2%) among adults aged 20 or older, estimated from the eligible fasting domain of 2,938 participants.
- **Undiagnosed diabetes prevalence was 4.5%** (95% CI 3.3–5.9%). An estimated **28.4%** (95% CI 21.5–36.2%) of adults meeting the epidemiologic diabetes definition had no reported diagnosis.
- **Undiagnosed prevalence rose across the observed age groups**, from 1.3% (95% CI 0.5–3.0%) in adults aged 20–39 to 6.8% (95% CI 5.3–8.5%) in adults aged 60 or older.
- **Two or more measured cardiometabolic alterations occurred in 28.6%** (95% CI 26.5–30.9%) of the eligible phlebotomy analysis domain with all four measures. [Scientific report](showcase/scientific_report.md)

## Sources and methods

Nine public-use components from CDC/NCHS supply demographics and survey design (`DEMO_L`), body measurements (`BMX_L`), oscillometric blood pressure (`BPXO_L`), HbA1c (`GHB_L`), glucose (`GLU_L`), total and HDL cholesterol (`TCHOL_L`, `HDL_L`), reported diabetes (`DIQ_L`) and fasting information (`FASTQX_L`). The [data inventory](showcase/sources.json) contains the verified download URLs, codebooks, sizes and SHA-256 hashes. Use is subject to the NCHS Data User Agreement. [CDC cycle catalog](https://wwwn.cdc.gov/nchs/nhanes/search/datapage.aspx?Cycle=2021-2023) · [Data User Agreement](https://www.cdc.gov/nchs/policy/data-user-agreement.html)

Python validates the SAS transport files. DuckDB and dbt preserve every demographic row through left joins and build the participant and quality marts. R survey uses outcome-specific interview, exam, phlebotomy and fasting weights. Estimates carry domain denominators and intervals. Reliability rules suppress statistically unstable estimates. Plotly renders the offline dashboard. The workbook and presentation read the same aggregate results. [Methods](docs/methodology.md) · [Data dictionary](docs/data_dictionary.md) · [Indicator catalog](docs/kpi_catalog.md)

```mermaid
flowchart LR
  CDC["CDC public-use XPTs"] --> B["Bronze · Verified immutable inputs"]
  B --> S["Silver · Typed Parquet and dbt staging"]
  S --> G["Gold · DuckDB participant marts and quality checks"]
  G --> R["R survey · Domains, estimates and reconciliation"]
  R --> A["Aggregate CSV/Parquet"]
  A --> O["Dashboard · Workbook · Reports · Slides"]
```

## Run locally

The verified setup uses Python 3.11 and R 4.5.0 on macOS ARM64. Run from the project root. The first build requires HTTPS access to PyPI, CRAN and the CDC.

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m pip install --no-build-isolation --no-deps -e .
python scripts/setup_r.py
python -m cardiometabolic_health run
python -m pytest
R_LIBS_USER="$PWD/.r-library" Rscript --vanilla tests/survey_checks.R
```

The pipeline prints an immutable result folder. Open its `dashboard.html` directly in a browser and keep `diabetes_prevalence.png` beside it. The staged commands and local notebook execution are documented in the [reproducibility guide](docs/reproducibility.md).

## Outputs

| Deliverable | Artifact |
| --- | --- |
| Interactive dashboard | [Offline HTML](showcase/dashboard.html) |
| Scientific and executive reports | [Scientific report](showcase/scientific_report.md) · [Executive brief](showcase/executive_report.md) |
| Presentation and workbook | [12-slide presentation](showcase/executive_presentation.pptx) · [Excel analytics workbook](showcase/cardiometabolic_analytics.xlsx) |
| Survey results | [Estimates CSV](showcase/bi/survey_estimates.csv) · [Estimates Parquet](showcase/bi/survey_estimates.parquet) · [Regressions](showcase/bi/regression.csv) |
| Quality and verification | [Quality report](showcase/quality_report.md) · [External validation](showcase/validation_report.md) · [Public output hashes](showcase/manifest.json) |
| Analysis notebooks | [Seven notebooks](notebooks/) |
| BI integration | [Tableau implementation guide](docs/tableau_implementation.md) |

## Validation and limitations

The three crude and three age-standardized estimates matched the denominator and prespecified point and interval tolerances in NCHS Data Brief 516. The eligible cohort had 2,938 participants. The sample excludes institutionalized populations. Survey-reported diagnosis, one-visit measurements, selective biomarker availability and missing income affect interpretation. Small domains carry reliability flags or suppression. The estimates describe a single cross-sectional period and support population research and education. Clinical diagnosis, incidence and causal inference fall outside the analysis. [NCHS Data Brief 516](https://www.cdc.gov/nchs/products/databriefs/db516.htm) · [Validation report](showcase/validation_report.md)

The offline dashboard and aggregate BI files are ready for local review. A [Tableau implementation guide](docs/tableau_implementation.md) describes how to build a native workbook from them; none is included. Raw XPTs, the local DuckDB warehouse and participant-grain exports are excluded.

## Repository map

- `src/cardiometabolic_health/` acquires, validates and orchestrates the pipeline and rendered products.
- `dbt_project/`, `config/` and `statistics/` define the data models, source contracts and survey estimands.
- `tests/` and `notebooks/` contain repeatable verification and exploration.
- `showcase/` contains reviewed aggregate results. `docs/` explains methodology, verification and BI implementation.

## License and citation

Copyright © 2026 Alejandro Montalvo. All rights reserved. The source data remain subject to the NCHS Data User Agreement. To reference this analysis, cite: Alejandro Montalvo, *Cardiometabolic Health Intelligence*, v0.1.0. Cite the original data as National Center for Health Statistics, *National Health and Nutrition Examination Survey, August 2021–August 2023*. See the [references](docs/references.md) for the benchmark and survey guidance.