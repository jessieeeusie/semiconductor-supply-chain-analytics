# P001 Inventory Buffer Sensitivity Analysis

Synthetic Dataset V2.2 | January–June 2026

## Objective

Evaluate H3: whether increasing inventory buffers reduces stockouts under the original demand and supplier risks, and examine the associated service–capital trade-off.

## Experimental design

Compare target cover days from 17 to 21 days.

Fixed conditions:

- Initial inventory and realized daily demand
- Original monthly forecasts
- Review period and nominal supplier lead time
- Order multiples
- Common supplier delay calendar

Only P001 target cover days are changed. Downstream replenishment, receipts, shipments, unmet demand and inventory are recalculated.

## Results

| Cover days | Stockout days | Unmet units | Fill rate | Avg. inventory value |
|---:|---:|---:|---:|---:|
| 17 | 14 | 125 | 96.30% | $25,511 |
| 18 | 8 | 71 | 97.90% | $29,065 |
| 19 | 4 | 46 | 98.64% | $33,043 |
| 20 | 2 | 21 | 99.38% | $37,625 |
| 21 | 0 | 0 | 100.00% | $42,568 |

Increasing target cover reduced stockouts but increased inventory capital.

The analysis demonstrates an intervention effect within the simulated model, rather than establishing a universally optimal inventory policy.

## Methodology and limitations

- Baseline PO review dates retain their original delays, including zero delays.
- Previously unused review dates receive deterministic delay draws based on the original supplier parameters.
- The same delay calendar is applied across all scenarios.
- Average inventory value equals average daily closing inventory multiplied by the unit cost of $310.
- Inventory value measures capital tied up, not holding cost.
- A 99% fill rate is an illustrative benchmark, not an actual company target.
- This is a fixed synthetic stress scenario, not a statistical estimate of an optimal policy.

## Validation

The 17-day scenario reproduces the original P001 inventory and stockout results. All scenarios pass inventory balance, demand conservation, receipt and continuity checks.

## Reproduce

Run:

```bash
python simulate_p001_cover_17_to_21.py
```

The script requires only the Python standard library. Detailed scenario outputs can be regenerated from the included script.

## Supporting files

- [KPI comparison (CSV)](p001_simulation_output/p001_cover_sensitivity/kpi_comparison.csv)
- [Detailed KPI workbook (Excel)](P001_KPI_Comparison_17_to_21.xlsx)
- [Fixed supplier delay calendar](p001_simulation_output/p001_cover_sensitivity/supplier_delay_by_review_date.csv)
- [Simulation script](simulate_p001_cover_17_to_21.py)
