# Indicator catalog

The [versioned catalog](../config/indicators.csv) specifies the definition, purpose,
formula, numerator, denominator, eligible cohort, weight, source, unit, period,
method and presentation rules. The [aggregate estimates](../showcase/bi/survey_estimates.csv)
add domain, sample size, effective sample size, design degrees of freedom, confidence
bounds, method and reliability status. The `proportion` unit uses a value from 0 to 1.
`%` is the measured HbA1c scale.

The main diabetes prevalence estimates share the fasting cohort denominator.
The undiagnosed fraction conditions on epidemiologic diabetes cases. Laboratory
coverage, missingness and sample size describe observed records. Dashboard
filters select precomputed rows by their native keys. Combining published
subgroups requires a new design-based estimate from the correct cohort.
