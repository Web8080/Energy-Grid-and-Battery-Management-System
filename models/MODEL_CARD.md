# Demand forecaster model card

- Model: ridge regression, coefficients in demand_forecaster.npz, SHA256 in MANIFEST.json.
- Training data: synthetic hourly demand generated in code, seed 42. No real grid data.
- Evaluation: chronological held-out test, MAE 0.992 kW, R2 0.9432. See evaluation/results/.
- Intended use: simulation and schedule planning demonstrations only.
- Limitations: not validated on real demand, weather, tariffs or battery hardware.
  Must be retrained on real data and reviewed before influencing real devices.
