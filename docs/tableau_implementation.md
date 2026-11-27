# Tableau Public implementation

Use Tableau locally with the CSVs in [showcase/bi](../showcase/bi/). The Parquet
files carry the same aggregate grain for analytical tooling. The verified CSV
connection path applies to Tableau Public. [Tableau text file connector](https://help.tableau.com/current/pro/desktop/en-us/examples_text.htm)

1. Open **Connect → Text File** and select `survey_estimates.csv`. Register separate
   data sources for `regression.csv`, `cohort_flow.csv` and `data_quality.csv`. Avoid
   joining unrelated statistical grains.
2. Set `indicator`, `grouping`, `group`, `unit`, `weight` and `status` as dimensions.
   Treat `n` and `df` as sample metadata. For population charts, filter to
   `status = publishable`, one indicator and one grouping. Put `group` on the discrete
   axis. Place `estimate` on the numerical axis and `lower`, `upper`, and `n` in tooltips.
3. Use `ATTR([estimate])`, `ATTR([lower])` and `ATTR([upper])` when `group` is on the view.
   A multi-value mark indicates a grouping mistake. Format proportions as percentages.
   Format HbA1c values on their existing percentage scale.
4. Build a dot plot per biomarker and a separate diabetes panel. For intervals, add
   a Gantt mark at the lower endpoint with bar size `[upper] - [lower]`, and
   overlay the point mark with a synchronized dual axis. Keep an explicit subgroup
   dimension in the mark grain. Include a quality page using the separate sample
   tables. Show weights and denominators in the scientific tooltips.
5. Compare the overall panel against the CSV and validation report: total
   15.8%, diagnosed 11.3%, undiagnosed 4.5%, each with denominator 2,938.
   Check that each subgroup filter selects rows and that suppressed values stay blank.
6. Save a local workbook in Tableau and inspect the workbook in the native app.
   Publishing to Tableau Public or Server is optional and not included.

In Excel, select an existing formatted table and choose **Insert → PivotTable**
to inspect counts or list subgroup keys. For estimate views, prefer the existing
filterable tables. Select a table and add slicers for indicator or grouping through
**Table Design → Insert Slicer** when the Excel edition supports that UI. Use
**Data → Get Data → From Text/CSV** to import a new aggregate snapshot through
Power Query. Preserve the native keys, null estimates and percentage scale. A
Power Pivot model can use the indicator catalog with an indicator-key relationship
after establishing uniqueness. [Excel help](https://support.microsoft.com/excel)
