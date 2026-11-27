# Data sources

The pipeline uses nine public-use components from the CDC National Center for Health Statistics (NCHS), National Health and Nutrition Examination Survey, August 2021–August 2023. Every component uses the participant key `SEQN` and has at most one record per participant. The component roster was checked against the [official release catalog](https://wwwn.cdc.gov/nchs/nhanes/search/datapage.aspx?Cycle=2021-2023).

| Component | CDC codebook | Rows | Release population and weight |
| --- | --- | ---: | --- |
| DEMO_L | [Demographic Variables and Sample Weights](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DEMO_L.htm) | 11,933 | All interviewed participants. `WTINT2YR` for interview indicators and `WTMEC2YR` for examination indicators. |
| BMX_L | [Body Measures](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/BMX_L.htm) | 8,860 | Examined participants. BMI and waist measures are eligible from age 2. `WTMEC2YR`. |
| BPXO_L | [Blood Pressure – Oscillometric Measurements](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/BPXO_L.htm) | 7,801 | Examined participants aged 8 or older, subject to arm-condition exclusions. `WTMEC2YR`. |
| GHB_L | [Glycohemoglobin](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/GHB_L.htm) | 7,199 | Examined participants aged 12 or older. `WTPH2YR`. |
| GLU_L | [Plasma Fasting Glucose](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/GLU_L.htm) | 3,996 | Fasting subsample aged 12 or older. Positive `WTSAF2YR` requires a specimen and an 8 to less than 24 hour fast. |
| TCHOL_L | [Cholesterol – Total](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/TCHOL_L.htm) | 8,068 | Examined participants aged 6 or older. `WTPH2YR`. |
| HDL_L | [Cholesterol – High-Density Lipoprotein](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/HDL_L.htm) | 8,068 | Examined participants aged 6 or older. `WTPH2YR`. |
| DIQ_L | [Diabetes](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/DIQ_L.htm) | 11,744 | Interviewed participants aged 1 or older with question-specific eligibility. `WTINT2YR` for interview-only estimates. |
| FASTQX_L | [Fasting Questionnaire](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2021/DataFiles/FASTQX_L.htm) | 8,727 | Examined participants aged 1 or older. `WTMEC2YR` for MEC analyses or `WTSAF2YR` for fasting-subset analyses. |

Each estimator uses the weight for its most restrictive eligible component. Positive observation weights, eligibility filters and response requirements are applied for the specific analytical domain. [CDC guidance for the 2021–2023 cycle](https://wwwn.cdc.gov/Nchs/Nhanes/continuousnhanes/overviewbrief.aspx?cycle=2021-2023).

## Acquisition record

The source contract in [sources.json](../config/sources.json) enumerates identifiers, required columns, release row counts, populations and weights. First acquisition validates the TLS certificate and hostname, verifies that DNS resolves to public addresses, applies time and byte limits, validates the SAS XPORT header and tabular contract, and records the SHA-256 digest before promoting an immutable local bundle.

Each original payload and its manifest reside under `data/raw/<DATASET>/`. The consolidated `data/manifests/sources.json` records bytes, SHA-256, shape and UTC acquisition time. Validation checks the cached originals against their local receipts before modeling. A SHA-256 receipt detects subsequent changes to that local copy.

Source and staging files stay local. Public reports contain aggregate results and acquisition metadata. The [NCHS Data User Agreement](https://www.cdc.gov/nchs/policy/data-user-agreement.html) specifies statistical-use conditions and prohibits attempts to identify participants.
