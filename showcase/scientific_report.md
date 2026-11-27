# Cardiometabolic health in U.S. adults

## Abstract

We analyzed nine public-use files from NHANES August 2021–August 2023. In the fasting
diabetes domain of 2,938 adults aged 20 years and older, weighted total diabetes
prevalence was 15.8% (95% CI 13.59–18.19) and undiagnosed diabetes prevalence was
4.5% (95% CI 3.34–5.88). Anthropometry, measured blood pressure and lipid analyses
used outcome-specific eligible domains. The analysis describes cross-sectional population
associations and includes independent reconciliation with NCHS Data Brief 516.

## Background and research questions

Population surveillance can distinguish reported diagnosis from elevated glycemic markers
in people without a reported diagnosis. Questions addressed prevalence and detection gaps
(RQ01–02, RQ09), biomarker distributions (RQ03, RQ05), measured pressure and anthropometry
(RQ04), co-occurrence (RQ06), sociodemographic patterns (RQ07), adjusted associations (RQ08)
and data coverage (RQ10).

## Data sources and study population

CDC/NCHS NHANES August 2021–August 2023 survey data represent the U.S. civilian,
noninstitutionalized population. DEMO_L defines the survey design and demographic spine;
BMX_L, BPXO_L, DIQ_L, FASTQX_L, GHB_L, GLU_L, HDL_L and TCHOL_L add measures and responses.
The diabetes domain requires age 20+, no known pregnancy, positive fasting weight, an
8–<24 hour fast and complete diagnosis and glycemic data. Analyses of other outcomes
use the relevant measured domain. See [selection flow](bi/cohort_flow.csv).

## Methods

Reported diabetes is based on a prior provider diagnosis outside pregnancy. Undiagnosed
diabetes is an epidemiologic classification among respondents without reported diagnosis
using HbA1c ≥6.5% or fasting plasma glucose ≥126 mg/dL. Survey strata, PSUs and weights
enter Taylor-linearized estimates and domain analysis in R survey. Proportion intervals
follow the Korn–Graubard approach. The reliability rules withhold unstable estimates.
National age standardization uses the 2000 projected U.S. age distribution for ages
20–39, 40–59 and 60+. We use design-based means, quantiles and regression models,
with multiplicity adjustment for focal regression tests. The indicator metadata
gives the source, units, denominator, weight and interval method for each statistic.
[Indicator catalog](bi/indicators.csv)

## Data quality

HbA1c was available for 95.1% of eligible examined adults in
the sample audit. Income-to-poverty ratio was missing for 16.9%
of interviewed adults. Component eligibility and sample coverage differ from survey-weight
eligibility. The [coverage table](bi/data_quality.csv) records component absence and missing
values among present records separately. Coverage percentages describe the observed sample.

## Results

### Diabetes and detection

| Indicator | Estimate | 95% CI | Sample n | Weight |
| --- | --- | --- | --- | --- |
| Total diabetes | 15.8% | 13.59–18.19 | 2938 | WTSAF2YR |
| Diagnosed | 11.3% | 9.31–13.55 | 2938 | WTSAF2YR |
| Undiagnosed | 4.5% | 3.34–5.88 | 2938 | WTSAF2YR |

An estimated 28.4% (95% CI 21.50–36.19) of diabetes cases in the analytic domain lacked a
reported diagnosis. This fraction uses diabetes cases as its denominator.
The population prevalence of undiagnosed diabetes uses all eligible participants.

![Crude prevalence estimates with confidence intervals](diabetes_prevalence.png)

| Group | Estimate | 95% CI | Sample n | Status |
| --- | --- | --- | --- | --- |
| 20–39 | 1.3% | 0.45–3.00 | 688 | publishable |
| 40–59 | 5.6% | 3.25–8.90 | 861 | publishable |
| 60+ | 6.8% | 5.32–8.51 | 1389 | publishable |

### Biomarkers and measured co-occurrence

| Marker | Estimate | 95% CI | Sample n | Weight |
| --- | --- | --- | --- | --- |
| HbA1c | 5.72% | 5.65–5.78 | 5730 | WTPH2YR |
| Fasting glucose | 108.7 mg/dL | 106.23–111.18 | 2940 | WTSAF2YR |
| Systolic pressure | 121.3 mm Hg | 120.49–122.05 | 5824 | WTMEC2YR |
| Diastolic pressure | 74.8 mm Hg | 74.10–75.43 | 5824 | WTMEC2YR |
| Total cholesterol | 188.0 mg/dL | 185.60–190.42 | 5462 | WTPH2YR |
| HDL cholesterol | 53.6 mg/dL | 52.66–54.56 | 5462 | WTPH2YR |
| Two or more measured alterations | 28.6% | 26.46–30.89 | 5231 | WTPH2YR |

The weighted measured obesity prevalence was 40.3% (95% CI 36.31–44.32).
Co-occurrence summarizes complete cases with all four flags observable. The flags
measure obesity, elevated exam pressure, elevated HbA1c and elevated non-HDL cholesterol.
Obesity with elevated examination blood pressure occurred in
19.5% (95% CI 17.53–21.64) of that domain.

| Group | Estimate | 95% CI | Sample n | Status |
| --- | --- | --- | --- | --- |
| BMI <25 | 5.48% | 5.40–5.56 | 1493 | publishable |
| BMI 25–<30 | 5.59% | 5.53–5.65 | 1837 | publishable |
| BMI ≥30 | 5.97% | 5.90–6.05 | 2319 | publishable |

### Socioeconomic segmentation

| Group | Estimate | 95% CI | Sample n | Status |
| --- | --- | --- | --- | --- |
| High school or less | 19.6% | 15.76–24.01 | 932 | publishable |
| Some college or associate degree | 17.2% | 14.07–20.71 | 884 | publishable |
| College degree or higher | 10.7% | 7.81–14.15 | 1122 | publishable |

| Group | Estimate | 95% CI | Sample n | Status |
| --- | --- | --- | --- | --- |
| PIR <1.30 | 3.0% | 1.66–4.92 | 485 | publishable |
| PIR 1.30–<3.50 | 6.2% | 3.87–9.36 | 969 | publishable |
| PIR ≥3.50 | 3.6% | 2.17–5.47 | 1121 | publishable |

These crude summaries are descriptive. Group differences may reflect age composition,
income missingness and differences in sample coverage. The interval estimates should
be considered before using a subgroup estimate to prioritize investigation.

### Adjusted associations and sensitivity

| Model | Outcome | Term | Unit | Sample n | Estimate | 95% CI | Adjusted p | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| systolic_bmi | Systolic pressure | BMI per 5 kg/m² | mm Hg | 5023 | 0.593 | 0.17–1.02 | 0.0196 | publishable |
| systolic_waist | Systolic pressure | Waist per 10 cm | mm Hg | 4919 | 0.413 | 0.13–0.69 | 0.0196 | publishable |
| diastolic_bmi | Diastolic pressure | BMI per 5 kg/m² | mm Hg | 5023 | 1.890 | 1.53–2.25 | 6.84e-08 | publishable |
| total_diabetes_bmi | Total diabetes | BMI per 5 kg/m² | odds ratio | 2547 | 1.543 | 1.45–1.64 | 8.02e-10 | publishable |
| total_diabetes_sex_contrast | Total diabetes | Female − male | percentage points | 2938 | -4.310 | -6.66–-1.96 | 0.00686 | publishable |
| diagnosed_diabetes_sex_contrast | Diagnosed diabetes | Female − male | percentage points | 2938 | -3.167 | -5.07–-1.26 | 0.0119 | publishable |
| undiagnosed_diabetes_sex_contrast | Undiagnosed diabetes | Female − male | percentage points | 2938 | -1.143 | -2.56–0.28 | 0.107 | publishable |
| systolic_bmi_two_pairs | Systolic pressure | BMI per 5 kg/m² | mm Hg | 5019 | 0.578 | 0.16–0.99 | — | publishable |

Logistic estimates are odds ratios, and linear estimates are changes in measured units
per modeled increment. Covariate adjustment addresses measured differences in the analysis
sample. Complete-case exclusion and omitted covariates remain potential sources of bias.
The quadratic checks found curvature in the BMI associations with measured blood pressure.
The linear estimates summarize the average association over the observed BMI range.

| Alternative | Estimate | 95% CI | Sample n |
| --- | --- | --- | --- |
| total_diabetes_strict_no | 15.2% | 13.03–17.55 | 2827 |
| undiagnosed_dual_positive | 1.8% | 1.30–2.35 | 2938 |
| total_diabetes_known_pregnancy | 15.8% | 13.61–18.27 | 2928 |

## External validation

| Indicator | Type | Published | Published 95% CI | Independent | Independent 95% CI | Absolute difference (pp) | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| diagnosed_diabetes | age_adjusted | 10.1% | 8.3–12.1% | 10.1% | 8.35–12.14 | 0.029 | matched |
| diagnosed_diabetes | overall | 11.3% | 9.3–13.5% | 11.3% | 9.31–13.55 | 0.000 | matched |
| total_diabetes | age_adjusted | 14.3% | 12.1–16.7% | 14.3% | 12.14–16.71 | 0.010 | matched |
| total_diabetes | overall | 15.8% | 13.6–18.2% | 15.8% | 13.59–18.19 | 0.013 | matched |
| undiagnosed_diabetes | age_adjusted | 4.2% | 2.9–5.7% | 4.2% | 2.95–5.74 | 0.019 | matched |
| undiagnosed_diabetes | overall | 4.5% | 3.3–5.9% | 4.5% | 3.34–5.88 | 0.013 | matched |

The table compares independently computed crude and directly standardized point estimates
and interval endpoints. The [reconciliation export](bi/external_validation.csv) includes
predeclared tolerances, methods and discrepancy explanations.

## Discussion and limitations

The detection gap reflects both survey-reported diagnosis and a one-time measurement.
Measurement variability, missing data and access to testing may affect comparisons.
Regression estimates describe complete-case cross-sectional associations. The cycle
excludes institutionalized populations and cannot establish incidence, temporal ordering,
causal effects or individual diagnoses. Sparse groups have wider intervals or are suppressed.
The pressure measurements and combined marker flags summarize this examination and are
sensitive to the measurement and threshold definitions.

## Conclusions

A single survey design supports population-level inference across several related outcomes
when each denominator and weight is preserved. The reported estimates and uncertainty can
guide follow-up surveillance and assess where additional evidence is needed.

## References

- [CDC/NCHS NHANES August 2021–August 2023 data and dictionaries](https://wwwn.cdc.gov/nchs/nhanes/search/datapage.aspx?Cycle=2021-2023)
- [Gwira, Fryar and Gu. NCHS Data Brief 516](https://www.cdc.gov/nchs/products/databriefs/db516.htm)
- [CDC NHANES weighting tutorial](https://wwwn.cdc.gov/nchs/nhanes/tutorials/weighting.aspx)
- [NCHS Data Presentation Standards for Proportions](https://stacks.cdc.gov/view/cdc/47786)
- [Lumley and colleagues. R survey package](https://cran.r-project.org/package=survey)
