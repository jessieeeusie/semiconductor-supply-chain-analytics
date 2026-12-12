# Semiconductor Supply Chain Operations Analytics — Synthetic Dataset V2.2 (FROZEN)

**Educational synthetic fabless finished-goods replenishment stress-test, not real-company data or industry-calibrated evidence.** 8 SKUs, 4 suppliers, 2026-01-01 to 2026-06-30, fixed seed `20261109`.

## Begin Excel EDA
Open **`data/raw/analyst_raw_data.xlsx`**. Follow `docs/EDA_START_HERE.md`. Only the eight analyst-facing operational/policy sheets (plus a START HERE sheet) are in this workbook. The CSV directory has the eight corresponding raw tables. **Do not use `simulation/` or `reference/` to select an RCA target.**

## What changed from V2.1
**One business-model change only:** the monthly Forecast now accounts for the target month's *known calendar composition*: each weekday contributes 1.06 and each weekend contributes 0.86 to the monthly baseline. This corrects the prior inconsistency between simulated daily demand and forecast. Forecasts remain issued at prior month-end and never use realized future demand. The same seed, product/supplier parameters, demand sampling and replenishment rules were retained. **Customer demand is unchanged; forecasts and their dependent PO/inventory/shipment simulations were regenerated.** Do not combine V2.1 data with V2.2.

Formula: `forecast_units = round(base_daily_demand * seasonal_factor(month) * sum(calendar_day_factor(day) for day in target_month) * (1 + sku_forecast_bias) * uniform(0.975,1.025))`, clipped at zero. `calendar_day_factor` = 1.06 on Mon–Fri, 0.86 on Sat–Sun. The month/day calendar is known before the month starts. This remains a simple simulated forecast, not a trained forecasting model.

## Folder map
- `data/raw/`: the eight analyst-facing CSVs and Excel workbook, with hidden simulator parameters and precomputed KPIs excluded.
- `simulation/generate_data.py`: Python 3.10+ standard-library-only source simulator; run `python simulation/generate_data.py` to reproduce the **full** `simulation/csv/` source events. It also prints per-SKU outcome summaries; avoid running before your own EDA.
- `simulation/simulation_parameters.json`: auditable **snapshot**, NOT a configuration file read by the generator. The source of truth for executable rules is the Python script; SKU parameters are verified against the generated CSVs.
- `reference/`: calculated KPI check answers; do not open until after EDA. These are not unique causal answers.
- `validation/`: data-quality report, not a risk ranking.
- `docs/`: business context, field dictionary and Excel EDA workflow.
- `SHA256SUMS.txt`: file integrity fingerprints, not analysis results.

## Important model-design disclosures
The order-up-to target is intentionally lean: `nominal_lead_days + 7 + max(0, safety_cover_days - 6)`; an earlier pilot with the full safety cover produced no stockouts. This is a **designed stress test**, not a blind sample of real-world operations. No target SKU, specific stockout date, or RCA conclusion was hardcoded. A 1 January start with no pre-existing open POs can produce early warm-up effects. No backlog, partial PO receipts, manufacturing WIP, yield, capacity or cost optimization are modeled. For as-of June 30 supplier KPIs, distinguish received orders from future receipts. The observed analysis is not causal evidence about real companies.

**This is the technical data-stage README.** Replace or expand it with a hiring-manager-facing portfolio README once you complete EDA, dashboard, hypotheses and scenario tests.
