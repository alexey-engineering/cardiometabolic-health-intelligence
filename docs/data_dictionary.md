# Data dictionary

The warehouse uses the CDC participant identifier as the primary key in each component projection. Component keys reference the DEMO population. The marts preserve this one-to-one or one-to-zero relationship. The aggregate quality mart has one record per profiled variable. Source codebooks and population definitions are linked in [Data sources](data_sources.md).

## Participant model

| Field | Source | Representation |
| --- | --- | --- |
| `seqn` | DEMO_L `SEQN` and corresponding key in every component | Positive integer, unique, required. Participant-level data stay local. |
| `age` | DEMO_L `RIDAGEYR` | Whole years at screening, required. Age 80 represents 80 years and older. |
| `age_group` | Derived from `age` | Under 20, 20–39, 40–59, 60+. |
| `sex` | DEMO_L `RIAGENDR` | CDC recorded sex/category code, 1 male and 2 female, required. |
| `race` | DEMO_L `RIDRETH3` | Race and Hispanic origin codes 1, 2, 3, 4, 6 and 7, required. |
| `education` | DEMO_L `DMDEDUC2` | Age 20+, codes 1–5 ordered from less than ninth grade to college graduate or above. Codes 7 and 9 represent refused and unknown. Nullable. |
| `pir` | DEMO_L `INDFMPIR` | Family income-to-poverty ratio, top-coded at 5, nullable. |
| `pregnancy` | DEMO_L `RIDEXPRG` | MEC status reported for women aged 20–44. 1 pregnant, 2 not pregnant, 3 cannot ascertain; nullable. Screening and examination age can differ at boundaries. |
| `exam_status` | DEMO_L `RIDSTATR` | 1 interviewed only, 2 interviewed and examined, required. |
| `strata`, `psu` | DEMO_L `SDMVSTRA`, `SDMVPSU` | Required masked stratum and pseudo-PSU codes. PSU is nested within stratum. |
| `interview_weight`, `mec_weight` | DEMO_L `WTINT2YR`, `WTMEC2YR` | Survey weights. MEC weight is zero for interview-only records. |
| `phlebotomy_weight` | GHB_L, TCHOL_L, HDL_L `WTPH2YR` | Common phlebotomy weight, compared across overlapping records before coalescing. Zero means no specimen. Nullable when the component is absent. |
| `fasting_weight` | GLU_L `WTSAF2YR` | Fasting-subsample MEC weight. Zero flags an ineligible result or no specimen, nullable when no GLU row exists. |
| `hba1c` | GHB_L `LBXGH` | Glycohemoglobin percent, nullable. |
| `fasting_glucose` | GLU_L `LBXGLU` | Plasma glucose in mg/dL, nullable. The paired SI value `fasting_glucose_mmol` remains in staging for unit checks. |
| `fasting_hours`, `fasting_minutes` | FASTQX_L `PHAFSTHR`, `PHAFSTMN` | Food-fast duration. Hour code 30 means at least 30 hours. Minutes are 0–59. Nullable. |
| `exam_session` | FASTQX_L `PHDSESNZ` | 0 morning, 1 afternoon/evening, nullable. |
| `diabetes_response` | DIQ_L `DIQ010` | 1 yes, 2 no, 3 borderline, 7 refused, 9 unknown, nullable. The question excludes pregnancy-related diagnosis where applicable. |
| `diabetes_insulin`, `diabetes_pills` | DIQ_L `DIQ050`, `DIQ070` | Current insulin or diabetes-pill use, codes 1 yes, 2 no, 7 refused, 9 unknown. Questionnaire skips remain missing. |
| `bmi`, `waist` | BMX_L `BMXBMI`, `BMXWAIST` | BMI in kg/m² and waist circumference in cm, nullable. |
| `body_measure_status` | BMX_L `BMDSTATS` | 1 complete for age, 2 weight and height only, 3 other partial examination, 4 no body measures, nullable. |
| `systolic`, `diastolic` | BPXO_L `BPXOSY1–3`, `BPXODI1–3` | Mean across complete systolic/diastolic reading pairs, in mmHg. Null when there is no complete pair. |
| `bp_pairs` | Derived from BPXO readings | Integer 0–3. |
| `total_cholesterol`, `hdl` | TCHOL_L `LBXTC`, HDL_L `LBDHDD` | mg/dL, nullable. The paired SI values remain in staging for unit checks. |
| `<component>_present` | Component key after joining | 1 when a source row exists, 0 when absent. Item availability is measured separately. |

## Model and quality semantics

- Raw XPTs preserve all published columns. The typed DuckDB projections select only fields needed for analysis and validation. dbt staging views rename the fields, and private Parquet files mirror those views.
- The loader normalizes exactly `2^-260` to zero. Pandas 2.3.3 returns that floating-point artifact for some zero values in these SAS XPORT files. The observed occurrences match the corresponding CDC frequencies, including 3,073 MEC zero weights and 635 fasting-subsample zero weights.
- `int_blood_pressure` preserves the participant grain and averages each set of three attempted readings using complete same-attempt pairs. It retains a zero pair count where no measurements are available.
- `mart_cardiometabolic` is the unfiltered survey universe. It uses left joins and preserves positive and zero weights, eligibility flags, status codes and missing values. The R analysis defines and applies the research cohorts.
- `mart_data_quality` reports the coverage denominator using screening age and MEC status. For pregnancy and questionnaire items, indeterminate responses are counted as missing within the applicable age and sex criteria. Structural exclusions, component absence, item missingness and observation availability have distinct counts. For fasting glucose, absence also captures people who were not selected into the fasting subsample.
- Unit consistency checks use the published conversion factors 0.05551 for glucose and 0.02586 for cholesterol. Glucose SI precision in the release is consistent with three significant digits. The model retains positive biomedical extremes.
