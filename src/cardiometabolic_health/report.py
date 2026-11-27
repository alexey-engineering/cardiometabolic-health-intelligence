"""Render the offline dashboard, workbook, reports and presentation."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import plotly.graph_objects as go
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from plotly.offline import get_plotlyjs
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

from .export import PRIMARY, TABLES

INK = "#142d40"
TEAL = "#076d67"
MEDIUM = "#40586a"
PALE = "#eaf2f4"
PRIMARY_LABELS = ("Total diabetes", "Diagnosed", "Undiagnosed")
QUALITY_TITLE = "Data quality and analytical coverage"
TERM_LABELS = {"bmi5": "BMI per 5 kg/m²", "waist10": "Waist per 10 cm",
               "sex_labelFemale": "Female − male"}
OUTCOME_LABELS = {"systolic": "Systolic pressure", "diastolic": "Diastolic pressure",
                  "total_diabetes": "Total diabetes", "undiagnosed_diabetes": "Undiagnosed diabetes",
                  "diagnosed_diabetes": "Diagnosed diabetes"}


def frame(stage, name):
    return pd.read_csv(stage / "bi" / f"{name}.csv", keep_default_na=False, na_values=[""])


def value_label(value, unit):
    if pd.isna(value):
        return "Suppressed"
    if unit == "proportion":
        return f"{100 * value:.1f}%"
    if unit == "%":
        return f"{value:.2f}%"
    if unit == "participants":
        return f"{value:,.0f}"
    return f"{value:.1f} {unit}"


def scale(unit):
    return 100 if unit == "proportion" else 1


def interval(row):
    if pd.isna(row.lower) or pd.isna(row.upper):
        return "—"
    factor = scale(row.unit)
    return f"{row.lower * factor:.2f}–{row.upper * factor:.2f}"


def primary_table(data):
    return data.loc[data.grouping.eq("overall") & data.indicator.isin(PRIMARY)].set_index(
        "indicator"
    ).loc[list(PRIMARY)].reset_index()


def select(data, indicator, grouping="overall"):
    return data.loc[data.indicator.eq(indicator) & data.grouping.eq(grouping)]


def print_interval(row):
    return f"{value_label(row.estimate, row.unit)} (95% CI {interval(row)})"


def distribution_figure(data, destination):
    data = primary_table(data)
    values = 100 * data.estimate
    fig, ax = plt.subplots(figsize=(8, 3.5), layout="constrained")
    positions = [2, 1, 0]
    ax.errorbar(
        values, positions, xerr=[values - data.lower * 100, data.upper * 100 - values],
        fmt="o", color=TEAL, markersize=8, capsize=4, linewidth=2,
    )
    for y, value, high in zip(positions, values, data.upper, strict=True):
        ax.text(high * 100 + 0.65, y, f"{value:.1f}%", va="center", color=INK, fontsize=11)
    ax.set_yticks(positions, PRIMARY_LABELS)
    ax.set_ylim(-0.7, 2.7)
    ax.set_xlim(0, max(data.upper * 100) + 5)
    ax.set_xlabel("Weighted prevalence (%) with 95% confidence intervals")
    ax.set_title("Diabetes among U.S. adults aged 20 and older", loc="left", color=INK, weight="bold")
    ax.grid(axis="x", color=PALE)
    ax.spines[["top", "right", "left"]].set_visible(False)
    fig.savefig(destination, dpi=160, facecolor="white")
    plt.close(fig)


def survey_plot(data, indicator, groupings, title):
    fig = go.Figure()
    unit = "proportion"
    for grouping in groupings:
        subset = select(data, indicator, grouping)
        if subset.empty:
            continue
        unit = subset.iloc[0].unit
        factor = scale(unit)
        visible = not fig.data
        points = subset.loc[subset.estimate.notna()]
        fig.add_scatter(
            x=points.group,
            y=points.estimate * factor,
            mode="markers", marker={"color": TEAL, "size": 10, "symbol": "diamond"},
            name=grouping.replace("_", " ").title(), visible=visible,
            text=[
                f"95% CI {interval(row)} · n={int(row.n):,}"
                for row in points.itertuples()
            ],
            hovertemplate="%{x}<br>%{y:.2f}<br>%{text}<extra></extra>",
            error_y={
                "type": "data", "symmetric": False, "array": (points.upper - points.estimate) * factor,
                "arrayminus": (points.estimate - points.lower) * factor,
            } if points.lower.notna().all() else None,
        )
    if len(fig.data) > 1:
        fig.update_layout(updatemenus=[{
            "type": "dropdown", "x": 0, "y": 1.15,
            "buttons": [
                {"label": trace.name, "method": "update",
                 "args": [{"visible": [i == j for j in range(len(fig.data))]}]}
                for i, trace in enumerate(fig.data)
            ],
        }])
    fig.update_yaxes(title_text="Percent" if unit == "proportion" else unit,
                     rangemode="tozero" if unit == "proportion" else "normal")
    chart_style(fig, title)
    return fig


def chart_style(fig, title):
    fig.update_layout(
        title={"text": title, "x": 0, "font": {"size": 19}},
        font={"family": "system-ui, sans-serif", "color": INK},
        paper_bgcolor="white", plot_bgcolor="white", height=360,
        margin={"l": 65, "r": 25, "b": 90, "t": 90},
        showlegend=False,
    )
    fig.update_yaxes(gridcolor=PALE)


def html_table(data, fields=None):
    if fields:
        data = data[[field for field in fields if field in data]]
    return data.fillna("—").to_html(index=False, border=0, escape=True, classes=["data"])


def regression_plot(models):
    continuous = models.loc[models.unit.str.contains("mm", na=False) & models.estimate.notna()].copy()
    continuous["label"] = continuous.outcome.astype(str) + " · " + continuous.term.astype(str)
    fig = go.Figure()
    if not continuous.empty:
        fig.add_scatter(
            x=continuous.estimate, y=continuous.label, mode="markers",
            marker={"color": TEAL, "size": 9},
            error_x={
                "type": "data", "symmetric": False,
                "array": continuous.upper - continuous.estimate,
                "arrayminus": continuous.estimate - continuous.lower,
            },
        )
        fig.add_vline(x=0, line_color=MEDIUM, line_dash="dot")
    chart_style(fig, "Adjusted blood pressure differences")
    fig.update_xaxes(title_text="Difference in mm Hg per anthropometric increment", gridcolor=PALE)
    fig.update_yaxes(automargin=True)
    return fig


def dashboard(stage, data, models, quality, flow):
    def plot(indicator, groups, title):
        return survey_plot(data, indicator, groups, title).to_html(
            full_html=False, include_plotlyjs=False,
            config={"displaylogo": False, "responsive": True, "displayModeBar": False},
        )

    def section(slug, title, description, body):
        return f'<section id="{slug}"><h2>{title}</h2><p>{description}</p>{body}</section>'

    def chart_group(*charts):
        return '<div class="charts">' + "".join(charts) + "</div>"

    overall = primary_table(data)
    cards = "".join(
        f'<article><span>{label}</span><strong>{value_label(row.estimate, row.unit)}</strong>'
        f'<small>95% CI {interval(row)}%</small></article>'
        for label, row in zip(PRIMARY_LABELS, overall.itertuples(), strict=True)
    )
    overview = (
        '<div class="cards">' + cards + "</div>"
        '<img src="diabetes_prevalence.png" alt="Crude diabetes prevalence '
        'estimates and 95 percent confidence intervals">'
    )
    sections = [
        section("overview", "Executive overview",
                "Crude estimates for the diabetes domain, including adults aged 20 and older "
                "in the U.S. civilian noninstitutionalized population.", overview),
        section("diabetes", "Diabetes intelligence",
                "The detection gap uses the fasting subsample. Change the subgroup in each chart. "
                "Groups with unreliable estimates are omitted from charts and flagged in the exports.", chart_group(
                    plot("total_diabetes", ["age", "sex", "bmi"], "Total diabetes prevalence"),
                    plot("undiagnosed_diabetes", ["age", "sex", "education", "income"],
                         "Undiagnosed diabetes prevalence"),
                    plot("undiagnosed_fraction", ["overall", "age", "sex"], "Undiagnosed share of cases"),
                )),
        section("cardiovascular", "Cardiovascular profile",
                "Blood pressure uses exam weights. Lipid estimates use phlebotomy weights.",
                chart_group(
                    plot("mean_systolic", ["bmi", "age", "sex"], "Mean systolic blood pressure"),
                    plot("mean_diastolic", ["bmi", "age", "sex"], "Mean diastolic blood pressure"),
                    plot("mean_total_cholesterol", ["age", "sex", "income"], "Mean total cholesterol"),
                    plot("mean_hdl", ["age", "sex", "income"], "Mean HDL cholesterol"),
                    plot("cardiometabolic_cooccurrence", ["overall", "age", "sex"],
                         "Two or more measured alterations"),
                )),
        section("biomarkers", "Biomarker explorer",
                "Each panel uses the eligible measured domain and displays its design-based interval.",
                chart_group(
                    plot("mean_hba1c", ["bmi", "age", "sex", "age_bmi"], "Mean HbA1c"),
                    plot("median_hba1c", ["bmi", "age"], "Median HbA1c"),
                    plot("mean_fasting_glucose", ["bmi", "age", "sex"], "Mean fasting plasma glucose"),
                )),
        section("population", "Population segmentation",
                "Crude subgroup estimates reflect differences in demographic composition and coverage.",
                chart_group(
                    plot("total_diabetes", ["education", "income", "race"], "Total diabetes by subgroup"),
                    plot("obesity", ["sex", "age", "education", "income"], "Measured obesity prevalence"),
                )),
        section("adjusted", "Statistical findings",
                "Model coefficients are cross-sectional associations. Interpret each unit and interval "
                "with its model and complete-case denominator.",
                regression_plot(models).to_html(full_html=False, include_plotlyjs=False,
                                               config={"displaylogo": False, "responsive": True})
                + html_table(models, ["model", "outcome", "term", "unit", "n", "estimate",
                                      "lower", "upper", "p_adjusted", "status"])),
        section("quality", QUALITY_TITLE,
                "These are observed sample counts. Denominators vary by component and research question.",
                "<h3>Diabetes selection</h3>" + html_table(flow)
                + "<h3>Component coverage</h3>" + html_table(quality)),
    ]
    links = "".join(f'<a href="#{slug}">{label}</a>' for slug, label in
                    (("overview", "Overview"), ("diabetes", "Diabetes"), ("cardiovascular", "Cardiovascular"),
                     ("biomarkers", "Biomarkers"), ("population", "Population"),
                     ("adjusted", "Models"), ("quality", "Quality")))
    document = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Cardiometabolic Health Intelligence</title><style>
:root{--ink:#142d40;--teal:#076d67;--light:#eaf2f4;--muted:#40586a}
*{box-sizing:border-box}body{margin:0;color:var(--ink);background:#f3f7f8;
font:16px/1.55 system-ui,sans-serif}header{background:#112d3e;color:white;padding:3.5rem 6vw}
header p{color:#cae1e5;margin-bottom:0}h1{max-width:24ch;font-size:clamp(2rem,6vw,4rem);
line-height:1.08;margin:.5rem 0 1rem}nav{padding:1rem 6vw;display:flex;flex-wrap:wrap;gap:1rem;
background:white;border-bottom:1px solid #d5e1e5}a{color:var(--teal)}nav a{font-weight:650}
main,footer{max-width:1320px;margin:auto;padding:1rem clamp(12px,4vw,48px)}
section{border:1px solid #d5e1e5;border-radius:14px;padding:clamp(14px,3vw,32px);margin:1rem 0;
background:white;overflow:auto}h2{margin:0;font-size:1.65rem}h3{font-size:1.1rem}
section>p{margin-top:.5rem;color:var(--muted)}.cards,.charts{display:grid;gap:1rem}
.cards{grid-template-columns:repeat(auto-fit,minmax(160px,1fr))}
.charts{grid-template-columns:repeat(auto-fit,minmax(min(100%,390px),1fr))}
.charts>*{min-width:0}.cards article{padding:1rem;background:var(--light);border-radius:9px}
.cards strong{display:block;font-size:2rem;line-height:1.4;color:var(--teal)}
small{color:var(--muted)}img{display:block;max-width:100%;height:auto;margin:1rem auto 0}
table{width:100%;border-collapse:collapse;font-size:.85rem;text-align:left}
th,td{border-bottom:1px solid #d5e1e5;padding:.5rem}th{background:var(--light)}
footer{color:var(--muted)}
</style>"""
    document += "<script>" + get_plotlyjs() + "</script>"
    document += (
        '<header><div>NHANES · August 2021–August 2023</div><h1>Cardiometabolic Health Intelligence</h1>'
        '<p>Diabetes, biomarkers and measured cardiovascular health in U.S. adults.</p></header>'
        f'<nav aria-label="Dashboard sections">{links}</nav><main>{"".join(sections)}</main>'
        '<footer>Source: CDC/NCHS NHANES public-use files. Population research and education.</footer></html>'
    )
    (stage / "dashboard.html").write_text(document, encoding="utf-8")


def _excel_value(value):
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value


def _worksheet(book, name, title, subtitle, data, table_id):
    ws = book.create_sheet(name)
    ncols = len(data.columns)
    for row, value in enumerate((title, subtitle), start=1):
        ws.append([value])
        ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=max(ncols, 3))
    ws["A1"].font = Font(name="Calibri", size=19, bold=True, color="FFFFFF")
    ws["A1"].fill = PatternFill("solid", fgColor=INK[1:])
    ws["A2"].alignment = Alignment(wrap_text=True, vertical="center")
    ws["A2"].font = Font(color=MEDIUM[1:], italic=True)
    ws.row_dimensions[1].height = 31
    ws.row_dimensions[2].height = 28
    ws.append([])
    ws.append(list(data.columns))
    for row in data.itertuples(index=False, name=None):
        ws.append([_excel_value(value) for value in row])
    if len(data):
        table = Table(displayName=table_id, ref=f"A4:{get_column_letter(ncols)}{ws.max_row}")
        table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
        ws.add_table(table)
    ws.freeze_panes = "B5"
    ws.sheet_view.showGridLines = False
    for i, col in enumerate(data, start=1):
        typical = data[col].dropna().astype(str).str.len()
        width = max(len(str(col)) + 3, int(typical.quantile(.9)) + 2 if len(typical) else 11)
        ws.column_dimensions[get_column_letter(i)].width = min(65, width)
    return ws


def _format_estimates(ws, data):
    for row, item in enumerate(data.itertuples(index=False), start=5):
        for column in ("estimate", "lower", "upper", "published", "published_lower", "published_upper"):
            if column in data:
                cell = ws.cell(row, data.columns.get_loc(column) + 1)
                cell.number_format = "0.0%" if item.unit == "proportion" else "0.00"
    if "status" in data and ws.max_row >= 5:
        c = get_column_letter(data.columns.get_loc("status") + 1)
        ws.conditional_formatting.add(
            f"{c}5:{c}{ws.max_row}", CellIsRule(
                operator="equal", formula=['"publishable"'], fill=PatternFill("solid", fgColor="DFF3EC")
            ),
        )


def workbook(stage, data, models, quality, reference, catalog):
    book = Workbook()
    book.remove(book.active)
    overall = primary_table(data)[["indicator", "estimate", "lower", "upper", "unit", "n", "weight"]]
    overall["indicator"] = list(PRIMARY_LABELS)
    ws = _worksheet(book, "Executive Summary", "Cardiometabolic Health Intelligence",
                    "NHANES 2021–2023 · Weighted estimates with 95% confidence intervals.",
                    overall, "ExecutiveSummary")
    _format_estimates(ws, overall)
    chart = BarChart()
    chart.title = "Crude diabetes prevalence"
    chart.y_axis.title = "Weighted proportion"
    chart.y_axis.numFmt = "0%"
    chart.add_data(Reference(ws, min_col=2, min_row=4, max_row=7), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=5, max_row=7))
    chart.legend = None
    chart.height = 8
    ws.add_chart(chart, "A10")

    sheets = [
        ("Demographics", data.loc[data.grouping.isin(["sex", "age", "education", "income", "race"])],
         "Estimates by age, sex, education, income and race or ethnicity."),
        ("Diabetes", data.loc[data.indicator.str.contains("diabetes|diagnosed")],
         "Review each denominator and its eligibility rules."),
        ("Biomarkers", data.loc[data.indicator.str.startswith(("mean_", "median_", "cardiometabolic_"))],
         "Means, medians and measured co-occurrence use outcome-specific weights."),
    ]
    for name, table, subtitle in sheets:
        _format_estimates(_worksheet(book, name, name, subtitle, table, name), table)
    _worksheet(book, "Data Quality", "Data quality", "Observed sample counts by component.",
               quality, "DataQuality")
    _worksheet(book, "Statistical Results", "Design-based regressions",
               "Outcome-specific complete cases. Intervals are design based.", models, "Models")
    _worksheet(book, "Methodology", "Indicator metadata",
               "Use the supplied estimates and intervals at their native grain.", catalog, "Methods")
    bench = reference.copy()
    bench["computed_abs_diff"] = None
    check = _worksheet(book, "External Validation", "NCHS Data Brief 516",
                       "The final column recalculates the absolute difference from the supplied point values.",
                       bench, "Reconciliation")
    _format_estimates(check, bench)
    est = get_column_letter(bench.columns.get_loc("estimate") + 1)
    pub = get_column_letter(bench.columns.get_loc("published") + 1)
    diff = bench.columns.get_loc("computed_abs_diff") + 1
    for row in range(5, check.max_row + 1):
        check.cell(row, diff, f'=IF(COUNT({est}{row},{pub}{row})=2,ABS({est}{row}-{pub}{row}),"")')
        check.cell(row, diff).number_format = "0.000%"
    book.save(stage / "cardiometabolic_analytics.xlsx")


def table_md(headers, rows):
    def row(values):
        return "| " + " | ".join(str(value).replace("|", r"\|") for value in values) + " |"

    return "\n".join([row(headers), row(["---"] * len(headers)), *(row(values) for values in rows)])


def results_by_group(data, indicator, grouping):
    readings = select(data, indicator, grouping)
    return table_md(
        ["Group", "Estimate", "95% CI", "Sample n", "Status"],
        [(row.group, value_label(row.estimate, row.unit), interval(row), row.n, row.status)
         for row in readings.itertuples()],
    )


def render_reports(stage, data, models, reference, flow, quality):
    overall = primary_table(data)
    total, diagnosed, undiagnosed = list(overall.itertuples(index=False))
    def estimate(indicator):
        return select(data, indicator).iloc[0]

    gap = estimate("undiagnosed_fraction")
    bmi_hba = select(data, "mean_hba1c", "bmi")
    cooccur = estimate("cardiometabolic_cooccurrence")
    obesity = estimate("obesity")
    obesity_pressure = estimate("obesity_and_elevated_bp")
    detection_by_age = select(data, "undiagnosed_diabetes", "age").set_index("group")
    youngest, oldest = detection_by_age.loc["20–39"], detection_by_age.loc["60+"]
    n_reconciled = reference.status.eq("matched").sum()
    benchmark = table_md(
        ["Indicator", "Type", "Published", "Published 95% CI", "Independent", "Independent 95% CI",
         "Absolute difference (pp)", "Status"],
        [(row.indicator, row.grouping, f"{100 * row.published:.1f}%",
          f"{100 * row.published_lower:.1f}–{100 * row.published_upper:.1f}%",
          value_label(row.estimate, row.unit), interval(row), f"{100 * row.abs_diff:.3f}", row.status)
         for row in reference.itertuples()],
    )
    basic = table_md(
        ["Indicator", "Estimate", "95% CI", "Sample n", "Weight"],
        [(label, value_label(row.estimate, row.unit), interval(row), row.n, row.weight)
         for label, row in zip(PRIMARY_LABELS, overall.itertuples(), strict=True)],
    )
    paired = table_md(
        ["Marker", "Estimate", "95% CI", "Sample n", "Weight"],
        [(label, value_label(row.estimate, row.unit), interval(row), row.n, row.weight)
         for label, row in [
             ("HbA1c", estimate("mean_hba1c")), ("Fasting glucose", estimate("mean_fasting_glucose")),
             ("Systolic pressure", estimate("mean_systolic")), ("Diastolic pressure", estimate("mean_diastolic")),
             ("Total cholesterol", estimate("mean_total_cholesterol")), ("HDL cholesterol", estimate("mean_hdl")),
             ("Two or more measured alterations", cooccur),
         ]],
    )
    associations = table_md(
        ["Model", "Outcome", "Term", "Unit", "Sample n", "Estimate", "95% CI", "Adjusted p", "Status"],
        [(row.model, row.outcome, row.term, row.unit, row.n,
          f"{row.estimate:.3f}" if pd.notna(row.estimate) else "Suppressed",
          interval(row), f"{row.p_adjusted:.3g}" if pd.notna(row.p_adjusted) else "—", row.status)
         for row in models.itertuples()],
    )
    sensitivities = table_md(
        ["Alternative", "Estimate", "95% CI", "Sample n"],
        [(row.indicator, value_label(row.estimate, row.unit), interval(row), row.n)
         for row in data.loc[
             data.grouping.eq("overall") & data.indicator.isin(
                 ["total_diabetes_strict_no", "total_diabetes_known_pregnancy", "undiagnosed_dual_positive"]
             )
         ].itertuples()],
    )
    n_assessed = int(estimate("analytical_sample_size").estimate)
    coverage = estimate("laboratory_coverage_hba1c")
    income_missing = estimate("missing_data_rate_income")
    scientific = f"""# Cardiometabolic health in U.S. adults

## Abstract

We analyzed nine public-use files from NHANES August 2021–August 2023. In the fasting
diabetes domain of {n_assessed:,} adults aged 20 years and older, weighted total diabetes
prevalence was {print_interval(total)} and undiagnosed diabetes prevalence was
{print_interval(undiagnosed)}. Anthropometry, measured blood pressure and lipid analyses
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

HbA1c was available for {value_label(coverage.estimate, coverage.unit)} of eligible examined adults in
the sample audit. Income-to-poverty ratio was missing for {value_label(income_missing.estimate, income_missing.unit)}
of interviewed adults. Component eligibility and sample coverage differ from survey-weight
eligibility. The [coverage table](bi/data_quality.csv) records component absence and missing
values among present records separately. Coverage percentages describe the observed sample.

## Results

### Diabetes and detection

{basic}

An estimated {print_interval(gap)} of diabetes cases in the analytic domain lacked a
reported diagnosis. This fraction uses diabetes cases as its denominator.
The population prevalence of undiagnosed diabetes uses all eligible participants.

![Crude prevalence estimates with confidence intervals](diabetes_prevalence.png)

{results_by_group(data, "undiagnosed_diabetes", "age")}

### Biomarkers and measured co-occurrence

{paired}

The weighted measured obesity prevalence was {print_interval(obesity)}.
Co-occurrence summarizes complete cases with all four flags observable. The flags
measure obesity, elevated exam pressure, elevated HbA1c and elevated non-HDL cholesterol.
Obesity with elevated examination blood pressure occurred in
{print_interval(obesity_pressure)} of that domain.

{results_by_group(data, "mean_hba1c", "bmi") if not bmi_hba.empty else ""}

### Socioeconomic segmentation

{results_by_group(data, "total_diabetes", "education")}

{results_by_group(data, "undiagnosed_diabetes", "income")}

These crude summaries are descriptive. Group differences may reflect age composition,
income missingness and differences in sample coverage. The interval estimates should
be considered before using a subgroup estimate to prioritize investigation.

### Adjusted associations and sensitivity

{associations}

Logistic estimates are odds ratios, and linear estimates are changes in measured units
per modeled increment. Covariate adjustment addresses measured differences in the analysis
sample. Complete-case exclusion and omitted covariates remain potential sources of bias.
The quadratic checks found curvature in the BMI associations with measured blood pressure.
The linear estimates summarize the average association over the observed BMI range.

{sensitivities}

## External validation

{benchmark}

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
"""
    executive = f"""# Executive brief

This analysis estimates the burden of diabetes and measured cardiometabolic alterations
among U.S. adults aged 20 and older using NHANES August 2021–August 2023.

- **Total diabetes.** {print_interval(total)} among adults in the fasting analysis domain.
- **Reported diagnosis.** {print_interval(diagnosed)} of the same population.
- **Undiagnosed diabetes.** {print_interval(undiagnosed)} of the same population.
  Among people meeting the survey definition for diabetes, {print_interval(gap)} had
  no reported diagnosis.
- **Multiple measured alterations.** {print_interval(cooccur)} among adults with
  all four measurements available in the phlebotomy analysis domain.

## Where to look next

The estimated prevalence of undiagnosed diabetes was {print_interval(youngest)} at ages
20–39 and {print_interval(oldest)} at ages 60 and older. Use the age, education and income
estimates with their intervals and denominator counts to decide where to investigate testing
and follow-up. The [dashboard](dashboard.html) gives the supported subgroup estimates.
The survey measured participants once. These estimates support population surveillance
and program evaluation, with clinical confirmation and longitudinal evidence needed for
individual and causal questions.

## Confidence in the estimates

{n_reconciled} of {len(reference)} national comparisons met the project's prespecified reconciliation
criteria against NCHS Data Brief 516. The [scientific report](scientific_report.md) explains how eligibility,
missing data and complex survey weights affect the results.
"""
    (stage / "scientific_report.md").write_text(scientific, encoding="utf-8")
    (stage / "executive_report.md").write_text(executive, encoding="utf-8")
    quality_md = (
        "# Data quality and analytical coverage\n\nObserved sample counts. Eligibility here screens "
        "by age and exam status. Statistical weights and fasting hour rules define the narrower "
        "analysis domains. Physiologically possible observations were retained.\n\n"
        "## Component and variable coverage\n\n"
        + table_md(list(quality.columns), quality.fillna("—").itertuples(index=False, name=None))
        + "\n\n## Analytic domain flow\n\n"
        + table_md(list(flow.columns), flow.fillna("—").itertuples(index=False, name=None)) + "\n"
    )
    (stage / "quality_report.md").write_text(quality_md, encoding="utf-8")
    (stage / "validation_report.md").write_text(
        "# Validation against NCHS Data Brief 516\n\n" + benchmark +
        "\n\nSee the [reconciliation data](bi/external_validation.csv) for exact differences, "
        "denominators, prespecified tolerances and explanations.\n", encoding="utf-8",
    )


def _color(hex_value):
    return RGBColor.from_string(hex_value.lstrip("#").upper())


def _text(slide, text, x, y, w, h, *, size, color, bold=False):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    shape.text_frame.word_wrap = True
    shape.text_frame.clear()
    for index, line in enumerate(text.split("\n")):
        paragraph = shape.text_frame.paragraphs[0] if index == 0 else shape.text_frame.add_paragraph()
        paragraph.text = line
        paragraph.font.name = "Aptos"
        paragraph.font.size = Pt(size)
        paragraph.font.bold = bold
        paragraph.font.color.rgb = _color(color)
        paragraph.space_after = Pt(10)
    return shape


def presentation(stage, data):
    deck = Presentation()
    deck.slide_width = Inches(13.333)
    deck.slide_height = Inches(7.5)
    deck.core_properties.title = "Cardiometabolic Health Intelligence"
    deck.core_properties.author = ""
    deck.core_properties.subject = "NHANES August 2021–August 2023"
    total, diagnosed, undiagnosed = list(primary_table(data).itertuples(index=False))
    gap = select(data, "undiagnosed_fraction").iloc[0]
    cooccur = select(data, "cardiometabolic_cooccurrence").iloc[0]
    hb = select(data, "mean_hba1c", "bmi")
    age = select(data, "total_diabetes", "age")
    age_lines = "\n".join(
        f"{row.group} years  ·  {print_interval(row)}"
        for row in age.loc[age.estimate.notna()].itertuples()
    )
    hb_lines = "\n".join(
        f"{row.group}  ·  {print_interval(row)}"
        for row in hb.loc[hb.estimate.notna()].itertuples()
    )
    slides = [
        ("Cardiometabolic Health Intelligence", "Diabetes and cardiometabolic health in U.S. adults\n"
         "NHANES  ·  August 2021–August 2023"),
        ("Why study the detection gap?", "Survey biomarkers identify adults whose measurements meet an "
         "epidemiologic definition and who report no prior diagnosis.\n"
         "Population surveillance helps frame follow-up questions about testing and access."),
        ("Research questions", "How common were total, diagnosed and undiagnosed diabetes?\n"
         "How did biomarkers vary with age, body mass and socioeconomic measures?\n"
         "Which cross-sectional associations persisted after adjustment?"),
        ("Data and analytic population", f"NHANES public-use files link nine CDC/NCHS components.\n"
         f"The primary fasting analysis included {total.n:,} adults aged 20 years and older.\n"
         "Biomarker and blood pressure analyses used outcome-specific eligible samples."),
        ("Survey design", "Domain estimates preserve strata and primary sampling units.\n"
         "The fasting, phlebotomy, examination and interview weights serve distinct analyses.\n"
         "Confidence intervals express sampling uncertainty."),
        ("Diabetes prevalence", ""),
        ("Undiagnosed diabetes", f"{print_interval(undiagnosed)} of adults in the fasting domain.\n"
         f"{print_interval(gap)} of total epidemiologic diabetes cases.\n"
         "The estimates describe two different denominators."),
        ("Adiposity and glycemic markers", hb_lines + "\n"
         f"Multiple measured alterations  ·  {print_interval(cooccur)}"),
        ("Age and population segmentation", age_lines + "\n"
         "Education and income estimates are available with subgroup denominators and reliability flags."),
        ("Study limitations", "One-time measurements and self-reported diagnosis can misclassify status.\n"
         "Missing income, laboratory nonresponse and sparse subgroups affect interpretation.\n"
         "The cross-sectional design supports association and surveillance analyses."),
        ("Program questions to evaluate", "Examine where diagnostic access or follow-up differs across "
         "age and socioeconomic groups.\n"
         "Use additional sources and prospective evidence to evaluate any proposed program change."),
        ("Conclusions", f"Estimated total diabetes prevalence was {value_label(total.estimate, total.unit)}.\n"
         f"Estimated diagnosed prevalence was {value_label(diagnosed.estimate, diagnosed.unit)}.\n"
         "The dashboard and scientific report preserve denominators, uncertainty and source lineage."),
    ]
    for number, (title, body) in enumerate(slides, start=1):
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = _color(INK if number == 1 else "#ffffff")
        if number == 1:
            _text(slide, title, 0.85, 1.7, 10.5, 2.1, size=50, color="#ffffff", bold=True)
            _text(slide, body, 0.90, 4.35, 11.5, 1.65, size=25, color="#cbe7e8")
            continue
        _text(slide, title, 0.78, 0.66, 11.8, 1.00, size=36, color=INK, bold=True)
        if number == 6:
            slide.shapes.add_picture(str(stage / "diabetes_prevalence.png"),
                                     Inches(1.0), Inches(1.72), width=Inches(10.9))
        else:
            _text(slide, body, 0.88, 1.97, 11.4, 4.7, size=24, color=MEDIUM)
        _text(slide, "CDC/NCHS NHANES  ·  August 2021–August 2023",
              0.85, 6.85, 11.5, 0.36, size=11, color=TEAL)
    deck.save(stage / "executive_presentation.pptx")


def report(root: Path, stage: Path):
    data, models, flow, quality, reference = (frame(stage, name) for name in TABLES)
    models["term"] = models.term.replace(TERM_LABELS)
    models["outcome"] = models.outcome.replace(OUTCOME_LABELS)
    contrasts = models.unit.eq("proportion")
    models.loc[contrasts, ["estimate", "lower", "upper"]] *= 100
    models.loc[contrasts, "unit"] = "percentage points"
    catalog = frame(stage, "indicators")
    distribution_figure(data, stage / "diabetes_prevalence.png")
    dashboard(stage, data, models, quality, flow)
    workbook(stage, data, models, quality, reference, catalog)
    render_reports(stage, data, models, reference, flow, quality)
    presentation(stage, data)
