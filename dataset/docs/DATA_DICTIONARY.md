# Data Dictionary — Analyst Raw Data

All dates ISO YYYY-MM-DD, units are integer finished-goods units. Primary keys noted.

| Sheet | Grain / Key | Fields | Origin |
|---|---|---|---|
| products | SKU / product_id | product_id, product_name, unit_cost_usd | Synthetic business records / policy |
| suppliers | Supplier / supplier_id | supplier_id, supplier_name, nominal_lead_days | Synthetic business records / policy |
| product_supplier | SKU–supplier / product_id+supplier_id | product_id, supplier_id | Synthetic business records / policy |
| inventory_policy | SKU–effective date / product_id+effective_from | product_id, effective_from, effective_to, safety_stock_units, review_period_days, order_multiple_units, planning_lead_days, target_cover_days | Synthetic business records / policy |
| demand_forecast | SKU–target month / product_id+target_month | product_id, forecast_created_on, target_month, forecast_demand_units | Synthetic business records / policy |
| daily_demand | SKU–day / product_id+date | date, product_id, customer_demand_units, shipped_units | Synthetic business records / policy |
| purchase_orders | PO / po_id | po_id, product_id, supplier_id, order_date, promised_receipt_date, actual_receipt_date, quantity_units | Synthetic business records / policy |
| daily_inventory | SKU–day / product_id+date | date, product_id, opening_inventory_units, receipts_units, shipped_units, closing_inventory_units | Synthetic business records / policy |

**Not included in analyst raw data:** simulated baseline demand, demand CV, simulator forecast bias, supplier delay probability, simulator maximum delay, actual monthly demand, unmet units, late days, stockout flags, below-safety flags and analysis KPI.
