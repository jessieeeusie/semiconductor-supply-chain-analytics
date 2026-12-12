# Excel EDA — Start Here

Open `data/raw/analyst_raw_data.xlsx`. Only this workbook is needed for the initial analysis.

1. Confirm the 8 data sheets (plus START HERE) and grain/key definitions in `docs/DATA_DICTIONARY.md`.
2. From `daily_demand`, calculate unmet units = customer_demand_units − shipped_units; aggregate by SKU and month.
3. Compare monthly actual demand (from daily records) with `demand_forecast` to calculate WAPE and bias.
4. Join `daily_inventory` to `inventory_policy` by product and effective date; calculate below-safety days.
5. Calculate stockout days from daily unmet units > 0 (not from below-safety).
6. From `purchase_orders`, calculate delay days and supplier late rate. Note right-censoring for June 30 reporting.
7. Rank SKUs using multiple KPIs, choose an investigation target, and record hypotheses BEFORE reading `reference/`.

For audit/reproduction read `simulation/` after initial EDA; for self-check open `reference/` only after calculating your KPIs.
