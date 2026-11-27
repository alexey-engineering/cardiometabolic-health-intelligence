# Synthetic data used only to test logic. Never used as analytic output.
if (!requireNamespace("survey", quietly = TRUE)) stop("survey is required for survey checks")
for (file in c("survey_design.R", "prevalence.R", "regression.R")) {
  source(file.path("statistics", file), encoding = "UTF-8")
}
options(survey.lonely.psu = "adjust", survey.adjust.domain.lonely = TRUE, warn = 2)

n <- 640L
i <- seq_len(n)
raw <- data.frame(
  seqn = i, age = rep(c(25, 50, 70, 17), length.out = n),
  sex = rep(c(1, 2), each = 5, length.out = n),
  race = rep(c(1, 2, 3, 4, 6, 7), length.out = n),
  education = rep(1:5, length.out = n), pir = (i %% 7) * 0.7, pregnancy = rep(NA_real_, n),
  strata = rep(1:16, each = 40), psu = rep(1:2, each = 20, length.out = n),
  interview_weight = rep(1, n), mec_weight = i %% 3 + 1,
  phlebotomy_weight = i %% 5 + 1, fasting_weight = i %% 11 + 1,
  diabetes_response = rep(c(1, 2, 2, 3, 2, 2, 2), length.out = n),
  hba1c = 5 + ((i * 3) %% 17) / 10, fasting_glucose = 90 + (i %% 39),
  fasting_hours = rep(9, n), fasting_minutes = rep(0, n),
  bmi = 22 + 0.5 * (i %% 25), waist = 78 + (i %% 31),
  systolic = 110 + i %% 59, diastolic = 70 + (i %% 33), bp_pairs = rep(3, n),
  total_cholesterol = 140 + i %% 151, hdl = 45 + i %% 32
)
raw$fasting_weight[4] <- 0
raw$pregnancy[5] <- 1
raw$diabetes_response[6] <- 9
raw$hba1c[7] <- NA
raw$diabetes_response[9] <- 3
raw$hba1c[9] <- 6.5
raw$hba1c[11] <- 5.2
raw$fasting_glucose[11] <- 126

d <- prepare_participants(raw)
stopifnot(!any(d$diabetes[c(4:7)]), d$diabetes[9], !d$diabetes_strict_no[9],
          d$undiagnosed_diabetes[9] == 1, d$undiagnosed_diabetes[11] == 1,
          d$total_diabetes[1] == 1, d$undiagnosed_diabetes[1] == 0)
flow <- cohort_flow(d)
stages <- flow[flow$cohort == "diabetes", ]
stopifnot(sum(stages$excluded) == n - sum(d$diabetes))
designs <- setNames(lapply(names(weight_columns), function(w) make_design(d, w)), names(weight_columns))
stopifnot(sum(designs$WTSAF2YR$variables$age < 20) > 0L,
          nrow(designs$WTSAF2YR$variables) == n - 1,
          nrow(designs$WTPH2YR$variables) == n)
expect <- with(d[d$diabetes, ], weighted.mean(total_diabetes, fasting_weight))
catalog <- read.csv("config/indicators.csv", fileEncoding = "UTF-8")
estimates <- with_domain_variance_audit(estimate_indicators(d, designs, catalog))
overall <- subset(estimates, indicator == "total_diabetes" & grouping == "overall")
standard <- subset(estimates, indicator == "total_diabetes" & grouping == "age_adjusted")
crude_by_age <- subset(estimates, indicator == "total_diabetes" & grouping == "age")
stopifnot(
  overall$status == "publishable", overall$df == 16, overall$n == sum(d$diabetes),
  abs(overall$estimate - expect) < 1e-12, overall$lower < overall$estimate,
  overall$estimate < overall$upper, overall$n_eff <= overall$n,
  abs(standard$estimate - sum(standard_age[crude_by_age$group] * crude_by_age$estimate)) < 1e-12,
  all(is.na(estimates$estimate[estimates$status == "suppressed"]))
)

small <- select_domain(designs$WTSAF2YR, designs$WTSAF2YR$variables$seqn > 600)
small <- select_domain(small, small$variables$diabetes)
suppressed <- indicator_row(catalog[1, ], "overall", "Test", small$variables, small)
stopifnot(suppressed$status == "suppressed", is.na(suppressed$estimate))
ci <- kg_interval(0.2, 100, 300, 15)
stopifnot(isTRUE(all.equal(ci, c(qbeta(0.025, 20, 81), qbeta(0.975, 21, 80)))))
effective <- 105 * (qt(0.975, 99) / qt(0.975, 15))^2
stopifnot(isTRUE(all.equal(kg_interval(0.2, 100, 105, 15),
                           c(qbeta(0.025, 0.2 * effective, 0.8 * effective + 1),
                             qbeta(0.975, 0.2 * effective + 1, 0.8 * effective)))))
stopifnot(width_suppression(0.2, 0.3), width_suppression(0.03, 0.06),
          !width_suppression(0.02, 0.05))

models <- analyze_models(designs)
linear <- subset(models, model == "systolic_bmi")
stopifnot(linear$status == "publishable", is.finite(linear$weighted_rmse),
          linear$p_adjusted >= linear$p_value)
reference <- read.csv("config/nchs_db516.csv")
external <- reconcile(estimates, reference)
stopifnot(nrow(external) == 6, all(external$status == "discrepancy"))
cat("Survey checks passed: weighting, domains, phenotypes, attrition, age standardization, intervals, models and benchmark gates\n")
