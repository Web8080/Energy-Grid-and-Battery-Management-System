# Demand forecast evaluation

Dataset: synthetic hourly demand generated in code, seed 42, 8,760 hours.
Split: chronological 80/20. Train 6,873 rows, held-out test 1,719 rows.

| Metric | Value |
|---|---|
| MAE | 0.992 kW |
| RMSE | 1.2463 kW |
| R2 | 0.9432 |
| MAPE | 3.494% |
| Naive same-hour-yesterday MAE | 2.0021 kW |

Synthetic data measures fit to the generated pattern, not real grid demand.
Retrain and re-evaluate on real meter and market data before any real use.
