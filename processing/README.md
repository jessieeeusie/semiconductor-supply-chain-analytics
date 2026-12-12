# Processing V2 — decision-support data pipeline

The dashboard uses 11 CSV tables derived from the [frozen V2.2 raw workbook](../dataset/data/raw/analyst_raw_data.xlsx). The original analyst-facing raw sheets are unchanged.

## Reproduce

From this directory, install dependencies with `python -m pip install -r requirements.txt`. Run the notebook `processing.ipynb` or:

```bash
python process.py ../dataset/data/raw/analyst_raw_data.xlsx output
python validate.py ../dataset/data/raw/analyst_raw_data.xlsx output validation_report.json
```

The processor writes the CSVs; the notebook orchestrates processing and validation. Run in normal Python mode (not -O).

| Tables | Grain |
|---|---|
| inventory_snapshot, demand_snapshot | Product / as-of date |
| supplier_snapshot | Supplier / as-of date |
| open_po_snapshot | Open PO / as-of date |
| inventory_projection | Product / as-of date / future day |
| monthly_demand_performance | Product / month |
| po_delivery_performance | PO |
| daily_history | Product / date |
| products, suppliers, product_supplier | Dimension / mapping |

## Information timing and risk rules

- End-of-day as-of date. An open PO was ordered by that date and has not yet been received. Due today and unreceived is overdue.
- Seven-day inventory projection uses monthly forecasts issued on or before the as-of date, distributed across calendar days; carry the latest available rate forward when needed. Exclude overdue and not-yet-placed POs from projected receipts.
- A non-overdue PO due within seven days is critical if removing its receipt increases projected unmet demand within the horizon. An overdue PO remains in the open-PO worklist and is critical when its product already has projected unmet demand (a conservative product-risk proxy, not a PO-specific incremental estimate). Overdue and critical flags may overlap; their counts are not additive.
- Inventory Critical: projected unmet demand; Warning: no projected unmet demand, but stock below safety stock. Current stockouts are also shown as an observed signal.
- Demand Warning: at least three consecutive completed underforecast months, or MTD deviation above 10% from day 7. Warning takes precedence over insufficient history.
- Supplier Critical: at least one critical PO; Warning: overdue POs only.
- Historical tables contain future outcomes relative to earlier as-of dates. Limit completed months and received POs to the selected cutoff. Never sum cumulative snapshots across dates; compute aggregate rates from numerators and denominators.

## Validation

The independent validator reads the raw workbook and CSVs, reconstructs as-of membership, projections and PO removal scenarios, and checks inventory, demand, supplier KPIs and raw integrity. See [validation_report.json](validation_report.json). A failed check raises an exception. Checks cover this dataset, not arbitrary input schemas, all edge cases or production alert accuracy.

## Dashboard

- [Live interactive dashboard](https://jessieeeusie.github.io/semiconductor-supply-chain-analytics/)
- Local viewing: open `index.html` in a web browser after downloading the repository.

The dashboard embeds the frozen processed outputs and supports historical replay. It is not connected to a live ERP system or a Power BI report. Changing CSVs does not automatically rebuild the HTML.
