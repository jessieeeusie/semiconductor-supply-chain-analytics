# Data Quality Report — V2.2 (PASS)

- 8 products × 181 days = **1,448** daily demand and inventory records; 48 product-month forecasts; 202 purchase orders.
- Customer demand = shipped + unmet; inventory opening + receipts − shipped = closing ≥ 0.
- Forecast creation dates precede target months; PO dates follow order ≤ promised ≤ actual.
- Monthly forecasts incorporate known target-month weekday/weekend counts. No realized target-month demand used in forecast construction.
- Analyst raw CSVs contain the intended columns only; simulator parameters and derived KPIs remain separate.
- Daily customer-demand draws remain identical to V2.1; dependent operational outputs were rerun for V2.2.

**Caveats:** Arithmetic consistency is not industry realism. No pre-period open POs; early warm-up effects possible. Future PO actual receipts should not be treated as known in earlier as-of analyses. This report intentionally omits SKU risk rankings.
