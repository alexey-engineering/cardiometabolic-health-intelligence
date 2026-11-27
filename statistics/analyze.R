#!/usr/bin/env Rscript

args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 2L || !file.exists(args[1]) || !dir.exists(args[2])) {
  stop("Usage: Rscript --vanilla statistics/analyze.R <participant.csv> <existing output directory>")
}
if (!requireNamespace("survey", quietly = TRUE)) {
  stop("R package survey is required in the project R library")
}
options(survey.lonely.psu = "adjust", survey.adjust.domain.lonely = TRUE)

script_arg <- grep("^--file=", commandArgs(trailingOnly = FALSE), value = TRUE)
statistics_dir <- dirname(normalizePath(sub("^--file=", "", script_arg)))
config_dir <- file.path(dirname(statistics_dir), "config")
for (file in c("survey_design.R", "prevalence.R", "regression.R")) {
  source(file.path(statistics_dir, file), encoding = "UTF-8")
}

participants <- prepare_participants(read.csv(args[1], na.strings = c("", "NA")))
designs <- setNames(lapply(names(weight_columns), function(w) make_design(participants, w)), names(weight_columns))
catalog <- read.csv(file.path(config_dir, "indicators.csv"), fileEncoding = "UTF-8")
reference <- read.csv(file.path(config_dir, "nchs_db516.csv"), fileEncoding = "UTF-8")
estimates <- with_domain_variance_audit(estimate_indicators(participants, designs, catalog))
models <- with_domain_variance_audit(analyze_models(designs))
flow <- cohort_flow(participants)
external <- reconcile(estimates, reference)

primary <- estimates[estimates$grouping == "overall" &
  estimates$indicator %in% c("total_diabetes", "diagnosed_diabetes", "undiagnosed_diabetes"), ]
diabetes_n <- tail(flow$n[flow$cohort == "diabetes"], 1)
stopifnot(!anyDuplicated(estimates[c("indicator", "grouping", "group")]),
          nrow(primary) == 3L, all(primary$n == diabetes_n),
          all(primary$status == "publishable"),
          all(is.na(estimates$estimate[estimates$status == "suppressed"])))
with(estimates, stopifnot(all(lower <= estimate & estimate <= upper, na.rm = TRUE)))
point <- setNames(primary$estimate, primary$indicator)
stopifnot(abs(point[["total_diabetes"]] - point[["diagnosed_diabetes"]] -
    point[["undiagnosed_diabetes"]]) < 1e-12)

outputs <- list(survey_estimates = estimates, regression = models, cohort_flow = flow,
                external_validation = external)
for (name in names(outputs)) {
  write.csv(outputs[[name]], file.path(args[2], paste0(name, ".csv")), row.names = FALSE, na = "", fileEncoding = "UTF-8")
}
cat(sprintf("%s; survey %s; %d estimates (%d suppressed); %d/%d benchmark rows matched\n",
             R.version.string, packageVersion("survey"), nrow(estimates), sum(estimates$status == "suppressed"),
             sum(external$status == "matched"), nrow(external)))
