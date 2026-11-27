fit_model <- function(design, id, outcome, focal, adjustment, cohort, weight, unit, logistic = FALSE,
                      min_pairs = 1) {
  d <- design$variables
  terms <- c(focal, adjustment)
  model_data <- d[[cohort]] & complete.cases(d[c(outcome, terms)])
  if (outcome %in% c("systolic", "diastolic")) {
    model_data <- model_data & !is.na(d$bp_pairs) & d$bp_pairs >= min_pairs
  }
  domain <- select_domain(design, model_data)
  d <- domain$variables
  df <- domain_df(d)
  result <- data.frame(
    model = id, outcome = outcome, term = focal, unit = unit, weight = weight, n = nrow(d), df = df,
    estimate = NA_real_, lower = NA_real_, upper = NA_real_, p_value = NA_real_,
    p_adjusted = NA_real_, status = "suppressed", reason = "",
    method = if (logistic) "Survey quasi-binomial logistic" else "Survey Gaussian linear",
    weighted_rmse = NA_real_, quadratic_p = NA_real_
  )
  if (result$n < 30 || df < 8 || (logistic && min(table(factor(d[[outcome]], levels = c(0, 1)))) < 10)) {
    result$reason <- "insufficient denominator, outcome counts or domain degrees of freedom"
    return(result)
  }
  factor_terms <- terms[vapply(d[terms], is.factor, logical(1))]
  if (any(vapply(d[factor_terms], function(x) length(unique(x)) < 2L, logical(1)))) {
    result$reason <- "fewer than two observed levels in a model factor"
    return(result)
  }

  family <- if (logistic) quasibinomial() else gaussian()
  model <- survey::svyglm(reformulate(terms, outcome), design = domain, family = family)
  coefficient <- coef(model)
  idx <- which(names(coefficient) == focal | startsWith(names(coefficient), focal))
  if (!model$converged || anyNA(coefficient) || length(idx) != 1L) {
    result$reason <- "model did not converge or terms were aliased"
    return(result)
  }
  coefficient <- coefficient[idx]
  se <- sqrt(diag(vcov(model)))[idx]
  if (!is.finite(coefficient) || !is.finite(se) || se <= 0 ||
      (logistic && any(fitted(model) < 1e-8 | fitted(model) > 1 - 1e-8))) {
    result$reason <- "unstable uncertainty or extreme logistic fitted values"
    return(result)
  }
  interval <- as.numeric(coefficient) + c(-1, 1) * qt(0.975, df) * se
  values <- c(coefficient, interval)
  if (logistic) {
    values <- exp(values)
  } else {
    result$weighted_rmse <- sqrt(weighted.mean(residuals(model, type = "response")^2, weights(domain)))
  }
  if (is.numeric(d[[focal]]) && length(unique(d[[focal]])) >= 3L) {
    quadratic <- sprintf("I(%s^2)", focal)
    expanded <- survey::svyglm(reformulate(c(terms, quadratic), outcome), design = domain, family = family)
    if (expanded$converged && !anyNA(coef(expanded))) {
      result$quadratic_p <- survey::regTermTest(expanded, reformulate(quadratic), df = df)$p
    }
  }
  result[c("estimate", "lower", "upper")] <- as.list(values)
  result$p_value <- 2 * pt(-abs(coefficient / se), df)
  result$term <- names(coefficient)
  result$status <- "publishable"
  result
}

analyze_models <- function(designs) {
  mec <- designs[["WTMEC2YR"]]
  fasting <- designs[["WTSAF2YR"]]
  adjustments <- c("age10", "sex_label", "education_band", "income_band")
  sbp <- function(id, predictor, min_pairs = 1) {
    fit_model(mec, id, "systolic", predictor, adjustments, "biomedical",
              "WTMEC2YR", "mm Hg", min_pairs = min_pairs)
  }
  contrasts <- lapply(c("total_diabetes", "diagnosed_diabetes", "undiagnosed_diabetes"), function(outcome) {
    fit_model(fasting, paste0(outcome, "_sex_contrast"), outcome, "sex_label", character(),
              "diabetes", "WTSAF2YR", "proportion")
  })
  adjusted <- list(
    sbp("systolic_bmi", "bmi5"),
    sbp("systolic_waist", "waist10"),
    fit_model(mec, "diastolic_bmi", "diastolic", "bmi5", adjustments, "biomedical",
              "WTMEC2YR", "mm Hg"),
    fit_model(fasting, "total_diabetes_bmi", "total_diabetes", "bmi5", adjustments, "diabetes",
              "WTSAF2YR", "odds ratio", logistic = TRUE)
  )
  results <- do.call(rbind, c(adjusted, contrasts, list(sbp("systolic_bmi_two_pairs", "bmi5", 2))))
  tested <- results$model != "systolic_bmi_two_pairs"
  results$p_adjusted[tested] <- p.adjust(results$p_value[tested], method = "holm", n = sum(tested))
  results
}
