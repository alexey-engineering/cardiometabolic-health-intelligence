weight_columns <- c(
  WTINT2YR = "interview_weight",
  WTMEC2YR = "mec_weight",
  WTPH2YR = "phlebotomy_weight",
  WTSAF2YR = "fasting_weight"
)

positive_weight <- function(weight) {
  is.finite(weight) & weight > 0
}

label_groups <- function(x, breaks, labels) {
  cut(x, breaks, labels, right = FALSE)
}

prepare_participants <- function(d) {
  required <- c(
    "seqn", "age", "sex", "race", "education", "pir", "pregnancy", "strata", "psu",
    weight_columns, "diabetes_response", "hba1c", "fasting_glucose", "fasting_hours",
    "fasting_minutes", "bmi", "waist", "systolic", "diastolic", "bp_pairs",
    "total_cholesterol", "hdl"
  )
  if (length(setdiff(required, names(d)))) {
    stop("Survey input columns missing: ", paste(setdiff(required, names(d)), collapse = ", "))
  }
  if (!nrow(d) || anyNA(d[c("seqn", "age", "sex", "strata", "psu")]) || anyDuplicated(d$seqn)) {
    stop("Survey input must have unique SEQN and complete age, sex and design identifiers")
  }
  for (name in required) {
    if (is.logical(d[[name]]) && all(is.na(d[[name]]))) d[[name]] <- as.numeric(d[[name]])
  }
  if (!all(vapply(d[required], is.numeric, logical(1)))) {
    stop("Survey input contains nonnumeric source values")
  }
  if (any(!d$sex %in% c(1, 2)) || any(d$age < 0 | d$age > 80) ||
      any(d[weight_columns] < 0, na.rm = TRUE) ||
      any(!is.finite(as.matrix(d[required])) & !is.na(d[required]))) {
    stop("Survey input contains invalid demographic, weight or measurement values")
  }
  if (any(positive_weight(d$fasting_weight) & is.na(d$fasting_glucose))) {
    stop("Positive fasting weight without a fasting glucose result")
  }

  d$adult <- d$age >= 20
  d$biomedical <- d$adult & !(d$pregnancy %in% 1)
  d$fasting <- d$biomedical & positive_weight(d$fasting_weight)
  d$interview <- d$adult & positive_weight(d$interview_weight)
  d$mec_audit <- d$adult & positive_weight(d$mec_weight)

  valid_response <- d$diabetes_response %in% c(1, 2, 3)
  d$diabetes <- d$fasting & valid_response & complete.cases(d[c("hba1c", "fasting_glucose")])
  d$diagnosed_diabetes <- ifelse(valid_response, as.integer(d$diabetes_response == 1), NA_integer_)
  d$undiagnosed_diabetes <- as.integer(
    !as.logical(d$diagnosed_diabetes) & (d$hba1c >= 6.5 | d$fasting_glucose >= 126)
  )
  d$undiagnosed_dual_positive <- as.integer(
    !as.logical(d$diagnosed_diabetes) & d$hba1c >= 6.5 & d$fasting_glucose >= 126
  )
  d$total_diabetes <- d$diagnosed_diabetes + d$undiagnosed_diabetes
  d$diabetes_cases <- d$diabetes & (d$total_diabetes %in% 1)
  d$diabetes_strict_no <- d$diabetes & d$diabetes_response %in% c(1, 2)
  pregnancy_unknown <- d$sex == 2 & d$age < 45 & !(d$pregnancy %in% 2)
  d$diabetes_known_pregnancy <- d$diabetes & !pregnancy_unknown

  d$obesity <- as.integer(d$bmi >= 30)
  elevated_bp <- d$systolic >= 130 | d$diastolic >= 80
  elevated_hba1c <- d$hba1c >= 6.5
  elevated_nonhdl <- d$total_cholesterol - d$hdl >= 190
  d$burden <- d$biomedical & (d$bp_pairs %in% 3) & positive_weight(d$phlebotomy_weight) &
    complete.cases(d[c("bmi", "systolic", "diastolic", "hba1c", "total_cholesterol", "hdl")])
  flag_count <- d$obesity + elevated_bp + elevated_hba1c + elevated_nonhdl
  d$cardiometabolic_none <- as.integer(flag_count == 0)
  d$cardiometabolic_one <- as.integer(flag_count == 1)
  d$cardiometabolic_cooccurrence <- as.integer(flag_count >= 2)
  d$obesity_and_elevated_bp <- as.integer(d$obesity == 1 & elevated_bp)
  d$obesity_and_elevated_hba1c <- as.integer(d$obesity == 1 & elevated_hba1c)
  d$elevated_bp_and_nonhdl <- as.integer(elevated_bp & elevated_nonhdl)
  d$hba1c_coverage <- as.integer(!is.na(d$hba1c))
  d$pir_missing <- as.integer(is.na(d$pir))

  d$age_band <- label_groups(d$age, c(20, 40, 60, Inf), c("20–39", "40–59", "60+"))
  d$sex_label <- factor(d$sex, c(1, 2), c("Male", "Female"))
  d$bmi_band <- label_groups(d$bmi, c(-Inf, 25, 30, Inf), c("BMI <25", "BMI 25–<30", "BMI ≥30"))
  d$education_band <- factor(
    ifelse(d$education %in% 1:3, 1, ifelse(d$education %in% c(4, 5), d$education - 2, NA)),
    1:3, c("High school or less", "Some college or associate degree", "College degree or higher")
  )
  d$income_band <- label_groups(d$pir, c(-Inf, 1.3, 3.5, Inf), c("PIR <1.30", "PIR 1.30–<3.50", "PIR ≥3.50"))
  d$race_label <- factor(
    d$race, c(1, 2, 3, 4, 6, 7),
    c("Mexican American", "Other Hispanic", "Non-Hispanic White", "Non-Hispanic Black",
      "Non-Hispanic Asian", "Other race including multiracial")
  )
  d$age_bmi_band <- interaction(d$age_band, d$bmi_band, sep = " · ", drop = TRUE)
  d$bmi5 <- (d$bmi - 25) / 5
  d$waist10 <- (d$waist - 90) / 10
  d$age10 <- (d$age - 40) / 10
  d
}

make_design <- function(d, weight) {
  weight_column <- weight_columns[[weight]]
  eligible <- d[positive_weight(d[[weight_column]]), ]
  if (!nrow(eligible)) stop("No participants with positive ", weight)
  survey::svydesign(
    id = ~psu, strata = ~strata, weights = reformulate(weight_column),
    data = eligible, nest = TRUE
  )
}

# Subset a constructed design so excluded participants carry zero linearized influence.
select_domain <- function(design, logical_mask) {
  design[which(logical_mask), ]
}

with_domain_variance_audit <- function(expr) {
  adjusted <- 0L
  result <- withCallingHandlers(expr, warning = function(warning) {
    lonely_domain <- grepl("^Stratum [(][0-9]+[)] has only one PSU at stage 1$", conditionMessage(warning))
    if (lonely_domain && identical(getOption("survey.lonely.psu"), "adjust") &&
        isTRUE(getOption("survey.adjust.domain.lonely"))) {
      adjusted <<- adjusted + 1L
      invokeRestart("muffleWarning")
    }
  })
  if (adjusted > 0L) {
    message(sprintf("Survey used centered variance adjustment on %d single-PSU stratum contributions.", adjusted))
  }
  result
}

cohort_flow <- function(d) {
  age_ok <- d$adult
  pregnancy_ok <- d$biomedical
  weight_ok <- d$fasting
  response_ok <- weight_ok & d$diabetes_response %in% c(1, 2, 3)
  stages <- list(
    "DEMO interview roster" = rep(TRUE, nrow(d)),
    "Age 20+" = age_ok,
    "Exclude known pregnancy" = pregnancy_ok,
    "Positive fasting weight" = weight_ok,
    "Valid diabetes response" = response_ok,
    "Both biomarkers available" = d$diabetes
  )
  remaining <- vapply(stages, sum, numeric(1))
  flow <- data.frame(
    cohort = "diabetes", step = seq_along(remaining), stage = names(remaining),
    n = unname(remaining), excluded = c(0, -diff(unname(remaining)))
  )
  fasting_duration <- d$fasting_hours + d$fasting_minutes / 60
  other_counts <- c(
    "Positive fasting weight with food-fast duration missing" = sum(weight_ok & is.na(fasting_duration)),
    "Positive fasting weight with food-fast duration outside 8–<24 h" =
      sum(weight_ok & !is.na(fasting_duration) & (fasting_duration < 8 | fasting_duration >= 24)),
    "Pregnancy-ascertainment sensitivity domain" = sum(d$diabetes_known_pregnancy),
    "Strict yes/no diabetes response sensitivity domain" = sum(d$diabetes_strict_no),
    "Complete four-marker domain with three BP pairs" = sum(d$burden),
    "Participants with at least one complete BP pair" = sum(d$biomedical & d$bp_pairs >= 1, na.rm = TRUE),
    "Participants with at least two complete BP pairs" = sum(d$biomedical & d$bp_pairs >= 2, na.rm = TRUE)
  )
  rbind(flow, data.frame(
    cohort = "audit", step = seq_along(other_counts), stage = names(other_counts),
    n = unname(other_counts), excluded = NA_integer_
  ))
}
