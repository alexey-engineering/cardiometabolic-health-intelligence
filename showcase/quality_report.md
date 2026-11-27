# Data quality and analytical coverage

Observed sample counts. Eligibility here screens by age and exam status. Statistical weights and fasting hour rules define the narrower analysis domains. Physiologically possible observations were retained.

## Component and variable coverage

| component | variable | unit | participant_count | age_exam_eligible_n | structurally_ineligible_n | component_present_n | component_absent_among_eligible_n | observed_among_eligible_n | missing_among_present_eligible_n | observed_outside_age_exam_eligibility_n | missing_rate_among_eligible |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BMX_L | bmi | kg/m² | 11933 | 8611 | 3322 | 8860 | 0 | 8471 | 140 | 0 | 0.0162582743003135 |
| BMX_L | waist | cm | 11933 | 8611 | 3322 | 8860 | 0 | 8190 | 421 | 0 | 0.0488909534316571 |
| BPXO_L | diastolic | mmHg | 11933 | 7801 | 4132 | 7801 | 0 | 7518 | 283 | 0 | 0.0362774003332906 |
| BPXO_L | systolic | mmHg | 11933 | 7801 | 4132 | 7801 | 0 | 7518 | 283 | 0 | 0.0362774003332906 |
| DEMO_L | education | CDC code | 11933 | 7809 | 4124 | 11933 | 0 | 7783 | 26 | 0 | 0.0033294916122422 |
| DEMO_L | pir | poverty ratio | 11933 | 11933 | 0 | 11933 | 0 | 9892 | 2041 | 0 | 0.1710382971591385 |
| DEMO_L | pregnancy | CDC code | 11933 | 1134 | 10799 | 11933 | 0 | 1106 | 28 | 0 | 0.0246913580246913 |
| DIQ_L | diabetes_response | CDC code | 11933 | 11744 | 189 | 11744 | 0 | 11736 | 8 | 0 | 0.0006811989100817 |
| FASTQX_L | fasting_hours | hours | 11933 | 8727 | 3206 | 8727 | 0 | 8632 | 95 | 0 | 0.0108857568465681 |
| FASTQX_L | fasting_minutes | minutes | 11933 | 8727 | 3206 | 8727 | 0 | 8632 | 95 | 0 | 0.0108857568465681 |
| GHB_L | hba1c | % | 11933 | 7199 | 4734 | 7199 | 0 | 6715 | 484 | 0 | 0.0672315599388804 |
| GLU_L | fasting_glucose | mg/dL | 11933 | 7199 | 4734 | 3996 | 3203 | 3672 | 324 | 0 | 0.4899291568273372 |
| HDL_L | hdl | mg/dL | 11933 | 8068 | 3865 | 8068 | 0 | 6890 | 1178 | 0 | 0.1460089241447695 |
| TCHOL_L | total_cholesterol | mg/dL | 11933 | 8068 | 3865 | 8068 | 0 | 6890 | 1178 | 0 | 0.1460089241447695 |

## Analytic domain flow

| cohort | step | stage | n | excluded |
| --- | --- | --- | --- | --- |
| diabetes | 1 | DEMO interview roster | 11933 | 0.0 |
| diabetes | 2 | Age 20+ | 7809 | 4124.0 |
| diabetes | 3 | Exclude known pregnancy | 7768 | 41.0 |
| diabetes | 4 | Positive fasting weight | 2940 | 4828.0 |
| diabetes | 5 | Valid diabetes response | 2940 | 0.0 |
| diabetes | 6 | Both biomarkers available | 2938 | 2.0 |
| audit | 1 | Positive fasting weight with food-fast duration missing | 0 | — |
| audit | 2 | Positive fasting weight with food-fast duration outside 8–<24 h | 0 | — |
| audit | 3 | Pregnancy-ascertainment sensitivity domain | 2928 | — |
| audit | 4 | Strict yes/no diabetes response sensitivity domain | 2827 | — |
| audit | 5 | Complete four-marker domain with three BP pairs | 5231 | — |
| audit | 6 | Participants with at least one complete BP pair | 5824 | — |
| audit | 7 | Participants with at least two complete BP pairs | 5818 | — |
