# Semiconductor Supply Chain Analytics

**English** | [繁體中文](README.zh-TW.md)

*Stockout Root Cause Analysis, Inventory Trade-offs & Operational Decision Support*

A simulated fabless semiconductor supply chain, from stockout diagnosis and scenario analysis to actionable risk monitoring.

**[Live interactive dashboard](https://YOUR-GITHUB-USERNAME.github.io/semiconductor-supply-chain-analytics/)** · [Analysis evidence](analysis/README.md) · [Data pipeline](processing/README.md)

> Synthetic data (V2.2) | 8 products · 4 suppliers · Jan–Jun 2026 | Portfolio V1.0

## Executive summary

- **Prioritized a business problem:** 7 of 8 products experienced stockouts, totaling 502 unmet units. Selected P001 for RCA because it had the most stockout days.
- **Quantified intervention effects:** in separate simulated interventions, perfect monthly forecasts reduced P001 unmet demand from 125 to 21 units (−83.2%); all POs arriving on time reduced it from 125 to 52 (−58.4%); increasing target cover from 17 to 20 days reduced it from 125 to 21 (−83.2%), with USD 12,114 more average inventory capital. The 20-day scenario illustrates the service–capital trade-off, not a selected policy.
- **Turned analysis into decisions:** built an interactive four-view control tower with rule-based early warnings, exception worklists, recommended actions and responsible roles.

## 1. Business problem & prioritization

Excel-based exploratory analysis assessed inventory, demand forecasts and supplier deliveries. Stockouts were prioritized as a customer-facing service outcome that can reflect problems across these upstream processes.

| Portfolio KPI | Jan–Jun 2026 |
|---|---:|
| Products with stockouts | 7 / 8 |
| Unmet demand | 502 units |
| Stockout product-days | 41 |
| Overall fill rate | 98.31% |
| Forecast WAPE | 6.66% |
| On-time delivery (received POs) | 74.47% |

Overall fill rate = total shipped units ÷ total actual demand units (29,281 ÷ 29,783 = 98.31%).

Two Pareto charts distinguish **severity (unmet units)** from **frequency (stockout days)**. Four products account for 84.7% of unmet units and 82.9% of stockout product-days. P001 (14 days, 125 units) was selected for frequent-stockout diagnosis; P002 (9 days, 152 units) remains a separate priority for volume impact.

<p><img src="analysis/eda/pareto_unmet_units.png" width="49%" alt="Pareto of unmet units"><img src="analysis/eda/pareto_stockout_days.png" width="49%" alt="Pareto of stockout days"></p>

## 2. Root cause analysis & counterfactual simulation

A fishbone framework mapped potential causes across demand planning, supplier delivery, inventory policy, logistics, data/systems, and process execution. Three hypotheses were prioritized by business relevance, initial signals and data availability.

| Hypothesis | Initial evidence | Test |
|---|---|---|
| H1 — Persistent underforecasting worsens stockouts | Six consecutive underforecast months; WAPE and signed bias both 9.14% | Perfect monthly forecast benchmark |
| H2 — Delivery delays worsen stockouts | 2 late POs out of 24 for P001 | All POs arrive on time |
| H3 — Limited inventory buffers worsen stockouts | Closing stock below safety stock on 85.08% of days | Increase target cover while keeping baseline demand, forecast and supplier-delay shocks fixed |

### 2.1 H1 & H2: 2×2 counterfactual simulation

| P001 scenario (17-day cover) | Stockout days | Unmet units | Fill rate |
|---|---:|---:|---:|
| Baseline | 14 | 125 | 96.30% |
| Perfect monthly forecast | 3 | 21 | 99.38% |
| All POs on time | 9 | 52 | 98.46% |
| Both improvements | 0 | 0 | 100.00% |

The interventions hold realized demand and the original policy fixed; replenishment quantities and receipts are recalculated. Effects are conditional on the simulated inputs and are not additive. The combined scenario supplements H1/H2: with both upstream risks removed, 17-day cover was sufficient in this realization. The original conditional hypothesis that the policy would still be insufficient was not supported. This is distinct from H3 below, which tests the buffer under baseline risks.

### 2.2 H3: Inventory buffer — intervention, sensitivity & trade-off

Holding baseline demand, forecasts, and review-date supplier delay shocks fixed, varied P001 target cover to evaluate the buffer's causal effect within the model.

| Cover (days) | Stockout days | Unmet units | Fill rate | Avg. inventory value |
|---:|---:|---:|---:|---:|
| 17 | 14 | 125 | 96.30% | $25,511 |
| 18 | 8 | 71 | 97.90% | $29,065 |
| 19 | 4 | 46 | 98.64% | $33,043 |
| 20 | 2 | 21 | 99.38% | $37,625 |
| 21 | 0 | 0 | 100.00% | $42,568 |

A larger buffer reduced stockouts under the original operating risks. This confirms an intervention effect, not that 17 days is inherently wrong. If a 99% fill-rate target were used as an illustrative benchmark, 20 days would be the lowest tested cover meeting it in this realization. No actual company target or optimal policy is established. Inventory value measures capital tied up, not holding cost.

### 2.3 Why did these factors arise?

Adapted 5 Whys to follow each confirmed factor to the model's evidence boundary, without treating unobserved real-world causes as established facts.

| Factor | Model-level mechanism | Real-world evidence still needed |
|---|---|---|
| Forecast underestimation | Fixed −9.8% forecast bias assumption and realized random demand/forecast draws | (1) Check data freshness, input correctness, forecast versions and customer/order updates; (2) investigate changes in demand patterns; (3) review forecasting assumptions, parameters and bias correction |
| Supplier delays | S01's 12% delay probability and sampled 1–3 day delays | Production capacity, schedules and milestones → inspection and shipment records → transport milestones → receiving records |
| Limited inventory buffer | Target stock = daily forecast × target cover; cover = nominal lead time + review period + max(0, safety cover − 6) | Service-level target and policy rationale; historical demand/forecast errors and actual lead-time variability; replenishment constraints (e.g. MOQ); inventory and shortage costs |

The final formula intentionally creates a lean-inventory stress scenario. These results establish simulated mechanisms, not root causes at a real company.

[Counterfactual and sensitivity evidence](analysis/README.md)

## 3. Business recommendations

| Area | Near-term risk mitigation | Longer-term process improvement |
|---|---|---|
| Demand planning | Confirm near-term demand with sales; assess forecast adjustments and supply coverage with material planning | Verify data and process integrity, investigate demand-pattern changes, then review forecasting assumptions, parameters and bias correction |
| Supplier performance | Confirm latest ETAs for critical and overdue POs; coordinate expedited or partial deliveries as needed | Investigate delivery delays, evaluate supplier reliability and agree on corrective actions |
| Inventory management | Expedite critical receipts; assess alternative supply and shortage allocation when feasible | Recalibrate inventory policy using demand and lead-time variability, service targets, replenishment constraints and costs |

Alternative sourcing, customer allocation and cost-based inventory decisions require additional operational data.

## 4. Operational decision support

The P001 RCA identifies business-relevant risk factors: demand underestimation, delivery delays and limited inventory buffers. These motivate common monitoring rules across all eight products and four suppliers in a **rule-based early-warning prototype**. This does not establish identical root causes, intervention effects or calibrated thresholds for every product or supplier. An as-of-date selector supports historical replay; drill-downs connect risk signals to suggested actions.

| View | Decision supported |
|---|---|
| Control Tower | Assess overall performance and prioritize exceptions |
| Inventory Risk & Action Center | Project seven-day stockout risk; identify priority POs and suggest recovery actions |
| Demand Planning Risk & Action Center | Flag ≥3 consecutive completed underforecast months or MTD demand deviation >10% from day 7 |
| Supplier Performance | Identify critical and overdue open POs; review delivery performance and prioritize supplier follow-up |

Inventory projections use end-of-day on-hand stock, monthly forecasts issued on or before the as-of date (distributed as daily rates, carrying the latest available rate forward when necessary), and scheduled receipts of non-overdue open POs. A non-overdue PO due within seven days is critical if omitting its receipt increases projected unmet demand. Overdue POs are excluded from the baseline projection but remain in the worklist; if the product already has projected unmet demand, an overdue PO is also flagged as critical as a conservative product-risk proxy, not a measured PO-specific incremental impact. The overdue and critical flags may overlap.

**Try the demo:** select June 30 → Supplier S03 → P003 in the PO worklist to inspect inventory exposure and recovery actions.

## 5. Data, reproducibility & limitations

**Tools:** Excel · Python (pandas, NumPy, Jupyter) · HTML/CSS/JavaScript

- [Synthetic dataset, generator and data dictionary](dataset/README.md)
- [EDA evidence and executable scenario analysis](analysis/README.md)
- [Processing pipeline (11 CSV tables) and validation](processing/README.md)
- [Data processing validation report](processing/validation_report.json)

The standalone dashboard embeds frozen processed data; it is not connected to a live ERP system and does not execute actions or update supplier ETAs. The pipeline validator checks data integrity and risk-rule calculations, not operational forecast accuracy. Perfect monthly forecasts are ex-post benchmarks unavailable in advance; findings depend on a synthetic design and one realization.

**Future work:**
- Validate risk factors across representative products and suppliers; define shared and segment-specific indicators and calibrate thresholds.
- Use chronological development and validation periods to calibrate risk rules, then evaluate on an independent later test period using precision, recall and warning lead time, including results by product/supplier segment.
- Improve inputs and uncertainty modeling with daily demand forecasts, customer orders, revised supplier ETAs and demand/lead-time variability; integrate operational systems.
- Evaluate commercial outcomes using service levels, stockout losses and inventory costs.

Further calibration and operational validation are required before production use.
