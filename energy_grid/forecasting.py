"""
Energy Demand Forecasting
Author: Victor Ibhafidon

Trains a ridge regression demand forecaster on a deterministic synthetic
hourly series, labelled synthetic everywhere. Chronological held-out split.
The artifact is a portable .npz of coefficients, never a pickle.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def synthetic_series(hours: int = 8760, seed: int = 42) -> np.ndarray:
    rng = np.random.default_rng(seed)
    t = np.arange(hours)
    demand = (
        28
        + 7 * np.sin(2 * np.pi * (t % 24) / 24 - 1.2)
        + 5 * np.exp(-(((t % 24) - 18.5) ** 2) / 6)
        + 3 * np.sin(2 * np.pi * t / (24 * 7))
        + 2.5 * np.sin(2 * np.pi * t / (24 * 365) + 0.7)
        + rng.normal(0, 1.1, hours)
    )
    return np.maximum(5.0, demand)


def make_features(series: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    rows, targets = [], []
    for t in range(168, len(series)):
        hour, dow = t % 24, (t // 24) % 7
        rows.append([
            math.sin(2 * math.pi * hour / 24), math.cos(2 * math.pi * hour / 24),
            math.sin(2 * math.pi * dow / 7), math.cos(2 * math.pi * dow / 7),
            series[t - 1], series[t - 24], series[t - 168],
            float(np.mean(series[t - 24:t])),
        ])
        targets.append(series[t])
    return np.array(rows), np.array(targets)


def train_and_evaluate(hours: int = 8760, seed: int = 42) -> dict:
    series = synthetic_series(hours, seed)
    X, y = make_features(series)
    split = int(len(X) * 0.8)
    model = Ridge(alpha=1.0).fit(X[:split], y[:split])
    pred = model.predict(X[split:])
    naive = X[split:, 5]  # same hour yesterday
    metrics = {
        "dataset": "synthetic hourly demand, seed 42, generated in code",
        "hours": hours, "train_rows": int(split), "test_rows": int(len(X) - split),
        "split": "chronological 80/20, test held out",
        "mae_kw": round(float(mean_absolute_error(y[split:], pred)), 4),
        "rmse_kw": round(float(math.sqrt(mean_squared_error(y[split:], pred))), 4),
        "r2": round(float(r2_score(y[split:], pred)), 4),
        "mape_percent": round(float(np.mean(np.abs((y[split:] - pred) / y[split:])) * 100), 3),
        "naive_yesterday_mae_kw": round(float(mean_absolute_error(y[split:], naive)), 4),
    }
    return {"model": model, "metrics": metrics}


def save_artifact(out_dir: Path) -> dict:
    result = train_and_evaluate()
    model, metrics = result["model"], result["metrics"]
    out_dir.mkdir(parents=True, exist_ok=True)
    artifact = out_dir / "demand_forecaster.npz"
    np.savez(artifact, coef=model.coef_, intercept=np.array([model.intercept_]))
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    manifest = {"artifact": artifact.name, "sha256": digest, "metrics": metrics,
                "format": "numpy npz coefficients, no pickle"}
    (out_dir / "MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    print(json.dumps(save_artifact(Path("models")), indent=2))
