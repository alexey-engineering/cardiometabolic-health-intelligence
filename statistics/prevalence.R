standard_age <- c("20–39" = 77670, "40–59" = 72816, "60+" = 45364) / 195850
group_columns <- c(
  sex = "sex_label", age = "age_band", bmi = "bmi_band", education = "education_band",
  income = "income_band", race = "race_label", age_bmi = "age_bmi_band"
)

domain_df <- function(d) {
  nrow(unique(d[c("strata", "psu")])) - length(unique(d$strata))
}

kg_interval <- function(p, n, unbounded_n_eff, df) {
  adjusted <- min(n, unbounded_n_eff * (qt(0.025, n - 1) / qt(0.025, df))^2)
  cases <- p * adjusted
  other <- adjusted - cases
  c(qbeta(0.025, cases, other + 1), qbeta(0.975, cases + 1, other))
}

width_suppression <- function(p, width) {
  width >= 0.30 || (width > 0.05 && width / p > 1.30)
}

proportion_stats <- function(design, outcome, standardized) {
  d <- design$variables
  f <- reformulate(outcome)
  n <- nrow(d)
  df <- domain_df(d)

  if (standardized) {
    sizes <- table(d$age_band)[names(standard_age)]
    if (any(sizes < 1)) return(list(reason = "age group missing for direct standardization"))
    estimates <- survey::svyby(f, ~age_band, design, survey::svymean, covmat = TRUE)
    shares <- standard_age[as.character(estimates$age_band)]
    p_i <- as.numeric(coef(estimates))
    p <- sum(shares * p_i)
    variance <- as.numeric(crossprod(shares, vcov(estimates) %*% shares))
    srs_variance <- sum(shares^2 * p_i * (1 - p_i) / as.numeric(sizes[names(shares)]))
  } else {
    estimate <- survey::svymean(f, design)
    p <- as.numeric(coef(estimate))
    variance <- as.numeric(vcov(estimate))
    srs_variance <- p * (1 - p) / n
  }

  if (p <= 0 || p >= 1) return(list(reason = "boundary estimate requires statistical review"))
  if (!is.finite(variance) || variance <= 0 || df <= 0) {
    return(list(reason = "undefined variance or insufficient domain degrees of freedom"))
  }
  raw_n_eff <- n * srs_variance / variance
  n_eff <- min(n, raw_n_eff)
  if (n_eff < 30) return(list(n_eff = n_eff, reason = "effective denominator <30"))
  interval <- kg_interval(p, n, raw_n_eff, df)
  width <- diff(interval)
  if (width_suppression(p, width)) {
    return(list(n_eff = n_eff, reason = "confidence interval too wide"))
  }
  reason <- if (width_suppression(1 - p, width)) "complement fails reliability checks" else ""
  list(estimate = p, lower = interval[1], upper = interval[2], se = sqrt(variance), n_eff = n_eff, reason = reason)
}

indicator_row <- function(spec, grouping, group, d, design = NULL) {
  method <- if (grouping == "age_adjusted") {
    "Direct age standardization; Korn–Graubard 95% CI"
  } else {
    switch(
      spec$method, prevalence = "Taylor linearization; Korn–Graubard 95% CI",
      mean = "Design-weighted mean; Taylor t 95% CI",
      median = "Design-weighted median; Woodruff 95% CI",
      sample_rate = "Observed sample proportion; no CI", sample_n = "Observed sample count; no CI"
    )
  }
  row <- data.frame(
    indicator = spec$indicator, grouping = grouping, group = group, unit = spec$unit,
    weight = spec$weight, n = nrow(d), n_eff = NA_real_,
    df = if (is.null(design)) NA_integer_ else domain_df(d),
    estimate = NA_real_, lower = NA_real_, upper = NA_real_, se = NA_real_,
    status = "suppressed", reason = "", method = method, cohort = spec$cohort
  )
  if (spec$method == "sample_n") {
    row$estimate <- nrow(d)
  } else if (spec$method == "sample_rate") {
    if (nrow(d)) row$estimate <- mean(d[[spec$outcome]]) else row$reason <- "empty sampled denominator"
  } else if (nrow(d) < 30 || is.na(row$df) || row$df < 8) {
    row$reason <- "denominator <30 or domain degrees of freedom <8"
  } else if (spec$method == "prevalence") {
    result <- proportion_stats(design, spec$outcome, grouping == "age_adjusted")
    row[names(result)] <- result
  } else {
    f <- reformulate(spec$outcome)
    if (spec$method == "mean") {
      result <- survey::svymean(f, design)
      interval <- confint(result, df = row$df)
      row$se <- as.numeric(survey::SE(result))
    } else {
      result <- survey::svyquantile(f, design, quantiles = 0.5, ci = TRUE, df = row$df)
      interval <- confint(result)
    }
    metrics <- c(as.numeric(coef(result)), as.numeric(interval))
    if (all(is.finite(metrics))) {
      row[c("estimate", "lower", "upper")] <- as.list(metrics)
    } else {
      row$reason <- "interval unavailable"
      row$se <- NA_real_
    }
  }
  if (is.finite(row$estimate)) row$status <- "publishable"
  row
}

estimate_indicators <- function(d, designs, catalog) {
  allowed_methods <- c("prevalence", "mean", "median", "sample_rate", "sample_n")
  stopifnot(!anyDuplicated(catalog$indicator), all(catalog$outcome %in% names(d)),
            all(catalog$cohort %in% names(d)), all(catalog$method %in% allowed_methods),
            all(catalog$weight %in% c(names(designs), "none")),
            all((catalog$weight == "none") == (catalog$method %in% c("sample_rate", "sample_n"))))

  per_indicator <- function(i) {
    spec <- catalog[i, ]
    design <- designs[[spec$weight]]
    base <- if (is.null(design)) d else design$variables
    eligible <- base[[spec$cohort]] & is.finite(base[[spec$outcome]])
    collect <- function(grouping, group, mask) {
      domain <- if (is.null(design)) NULL else select_domain(design, mask)
      indicator_row(spec, grouping, group, base[which(mask), ], domain)
    }
    rows <- list(collect("overall", "All adults", eligible))
    for (grouping in strsplit(spec$groupings, "|", fixed = TRUE)[[1]]) {
      if (grouping == "age_adjusted") {
        rows <- c(rows, list(collect(grouping, "All adults", eligible)))
      } else {
        group_labels <- base[[group_columns[[grouping]]]]
        grouped_rows <- lapply(levels(group_labels), function(group) {
          collect(grouping, group, eligible & group_labels == group)
        })
        rows <- c(rows, grouped_rows)
      }
    }
    do.call(rbind, rows)
  }
  do.call(rbind, lapply(seq_len(nrow(catalog)), per_indicator))
}

reconcile <- function(estimates, reference) {
  keys <- c("indicator", "grouping", "group")
  result <- merge(reference, estimates[c(keys, "unit", "method", "weight", "n", "estimate", "lower", "upper")], by = keys, all.x = TRUE)
  result$abs_diff <- abs(result$estimate - result$published)
  result$relative_diff <- result$abs_diff / result$published
  n_matches <- !is.na(result$n) & result$n == result$published_n
  point_matches <- !is.na(result$abs_diff) & result$abs_diff <= result$estimate_tolerance
  ci_matches <- !is.na(result$lower) & !is.na(result$upper) &
    abs(result$lower - result$published_lower) <= result$ci_tolerance &
    abs(result$upper - result$published_upper) <= result$ci_tolerance
  result$status <- ifelse(n_matches & point_matches & ci_matches, "matched", "discrepancy")
  result$explanation <- ifelse(
    result$status == "matched", "Denominator and point/interval tolerances met.",
    paste0(
      ifelse(n_matches, "", "Denominator mismatch. "),
      ifelse(point_matches, "", "Estimate outside tolerance or unavailable. "),
      ifelse(ci_matches, "", "Interval outside tolerance or unavailable. ")
    )
  )
  result
}
