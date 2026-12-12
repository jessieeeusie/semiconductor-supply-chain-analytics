# P001 Counterfactual Analysis

Synthetic Dataset V2.2 | January–June 2026

## Objective

Evaluate the effects of forecast underestimation and supplier delivery delays on P001 stockouts.

## Experimental design

All four scenarios use 17 target cover days.

| Scenario | Forecast | Supplier delivery |
|---|---|---|
| A — Baseline | Original | Original |
| B | Perfect monthly forecast | Original |
| C | Original | All POs on time |
| D | Perfect monthly forecast | All POs on time |

Fixed conditions include realized daily demand, initial inventory, 9-day nominal lead time, 7-day review period, 25-unit order multiple and 126-unit safety stock indicator. Replenishment quantities and receipt schedules are recalculated.

## Results

| Scenario | Unmet units |
|---|---:|
| A | 125 |
| B | 21 |
| C | 52 |
| D | 0 |

H1 and H2 demonstrate intervention effects within the simulated environment. Scenario D supplements the analysis by showing that the original 17-day policy can meet demand when both upstream risks are removed in this realization.

The original conditional hypothesis that inventory policy would remain insufficient after both improvements was not supported.

H3 is investigated separately through the target-cover sensitivity analysis under baseline risks.

## Interpretation and limitations

- Perfect monthly forecasting uses realized monthly demand as an ex-post benchmark, not information available in advance.
- The original supplier delay schedule is fixed by review date.
- All POs arriving on time does not imply zero lead time.
- Individual intervention effects cannot be simply added.
- Inventory value measures capital tied up, not holding cost.
- Findings are conditional on the synthetic model and its realized inputs.

## Reproduce

Run:

```bash
python simulate_p001_four_counterfactuals.py
```

The script requires only the Python standard library. It reproduces the original baseline, sensitivity analysis and four counterfactual scenarios.

Detailed scenario-level outputs can be regenerated using the included script.

## Supporting files

- [KPI comparison (CSV)](results/kpi_comparison.csv)
- [Detailed KPI workbook (Excel)](P001_2x2_and_Policy_KPI_Comparison.xlsx)
- [Original vs. perfect forecast](results/forecast_original_vs_perfect.csv)
- [Simulation script](simulate_p001_four_counterfactuals.py)
- [H3 inventory sensitivity analysis](../policy_sensitivity/README.md)
