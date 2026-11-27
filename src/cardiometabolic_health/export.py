"""Validate and export disclosure-safe facts for spreadsheet and BI consumers."""

import re
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

TABLES = ("survey_estimates", "regression", "cohort_flow", "data_quality", "external_validation")
ESTIMATE_KEYS = ["indicator", "grouping", "group"]
ESTIMATE_FIELDS = {
    *ESTIMATE_KEYS, "unit", "weight", "n", "n_eff", "df", "estimate", "lower", "upper", "status",
}
SENSITIVE_DETAIL = {
    "estimate", "lower", "upper", "se", "p_value", "p_adjusted",
    "events", "event_n", "n_events", "numerator", "n_eff", "ci_width", "relative_ci_width",
}
PRIMARY = ("total_diabetes", "diagnosed_diabetes", "undiagnosed_diabetes")


def estimates_check(table):
    missing = ESTIMATE_FIELDS.difference(table.columns)
    if table.empty or missing or table.duplicated(ESTIMATE_KEYS).any():
        raise ValueError(f"Invalid estimate grain or fields. Missing fields: {sorted(missing)}")
    if table[["n", "status", *ESTIMATE_KEYS]].isna().any().any() or (table["n"] < 0).any():
        raise ValueError("Invalid survey denominators or labels")
    released = table.loc[table.status.eq("publishable")]
    if not np.isfinite(released.estimate).all():
        raise ValueError("A released estimate is missing or non-finite")
    with_ci = released.loc[released.weight.ne("none")]
    bounds = with_ci[["lower", "estimate", "upper"]]
    if not np.isfinite(bounds).all().all() or (
        with_ci.lower.gt(with_ci.estimate + 1e-10) | with_ci.upper.lt(with_ci.estimate - 1e-10)
    ).any():
        raise ValueError("Invalid confidence interval metadata")
    proportions = released.loc[released.unit.eq("proportion"), ["lower", "estimate", "upper"]]
    if not proportions.stack().between(0, 1).all():
        raise ValueError("Proportions must be in [0, 1]")
    crude = released.loc[
        released.grouping.eq("overall") & released.indicator.isin(PRIMARY)
    ].set_index("indicator")
    if not set(PRIMARY).issubset(crude.index):
        raise ValueError("Missing publishable primary crude estimates")
    values = crude.estimate
    if not np.isclose(values[PRIMARY[0]], values[PRIMARY[1]] + values[PRIMARY[2]], atol=1e-10):
        raise ValueError("Diabetes partitions do not reconcile")


def disclosure_check(frame):
    for field in frame:
        if re.search(r"(^|_)(seqn|participant_id|psu|strata)($|_)", field.lower()):
            raise ValueError(f"Field {field} cannot appear in an aggregate export")


def redact(frame):
    """Unreliable estimates keep only their denominator and reason."""
    result = frame.copy()
    suppressed = result.status.ne("publishable")
    for field in SENSITIVE_DETAIL.intersection(result.columns):
        result.loc[suppressed, field] = np.nan
    return result


def export(root: Path, stage: Path):
    aggregate = stage / "bi"
    aggregate.mkdir()
    for name in TABLES:
        frame = pd.read_csv(stage / f"{name}.csv", keep_default_na=False, na_values=[""])
        disclosure_check(frame)
        if name == "survey_estimates":
            estimates_check(frame)
        if name in {"survey_estimates", "regression"}:
            frame = redact(frame)
        frame.to_csv(aggregate / f"{name}.csv", index=False)
        with duckdb.connect() as db:
            db.register("aggregate_input", frame)
            db.table("aggregate_input").write_parquet(str(aggregate / f"{name}.parquet"))
    catalog = root / "config/indicators.csv"
    if catalog.exists():
        (aggregate / catalog.name).write_bytes(catalog.read_bytes())
