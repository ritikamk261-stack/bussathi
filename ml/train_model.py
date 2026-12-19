"""Train a congestion-score model from observed transit dataset records."""

from pathlib import Path
import json

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "GTFS_Data.csv"
MODEL_DIR = ROOT / "models"
FEATURES = ["stop_id_from", "stop_id_to", "hour", "time", "speed", "Number_of_trips"]
TARGET = "SRI"

if not DATA.exists():
    raise SystemExit(f"Training dataset is missing: {DATA}. Place the GTFS-derived CSV in ml/GTFS_Data.csv.")

frame = pd.read_csv(DATA)
missing = {"stop_id_from", "stop_id_to", "arrival_time", "time", "speed", "SRI", "Number_of_trips"} - set(frame.columns)
if missing:
    raise ValueError(f"Training CSV is missing required columns: {sorted(missing)}")

frame = frame.replace([np.inf, -np.inf], np.nan).dropna(subset=["stop_id_from", "stop_id_to", "arrival_time", "time", "speed", "Number_of_trips", TARGET])
arrival = pd.to_datetime(frame["arrival_time"], format="%H:%M:%S", errors="coerce")
valid = arrival.notna()
frame = frame.loc[valid].copy()
frame["hour"] = arrival.loc[valid].dt.hour

frame[FEATURES] = frame[FEATURES].apply(pd.to_numeric, errors="coerce")
frame[TARGET] = pd.to_numeric(frame[TARGET], errors="coerce")
frame = frame.dropna(subset=FEATURES + [TARGET])

indices = np.random.default_rng(42).permutation(len(frame))
split = int(len(frame) * 0.8)
train_idx, test_idx = indices[:split], indices[split:]
x_train = frame.iloc[train_idx][FEATURES].to_numpy(dtype=np.float64)
x_test = frame.iloc[test_idx][FEATURES].to_numpy(dtype=np.float64)
y_train = frame.iloc[train_idx][TARGET].to_numpy(dtype=np.float64)
y_test = frame.iloc[test_idx][TARGET].to_numpy(dtype=np.float64)

mean = x_train.mean(axis=0)
scale = x_train.std(axis=0)
scale[scale == 0] = 1.0
x_train_scaled = (x_train - mean) / scale
x_test_scaled = (x_test - mean) / scale

train_design = np.column_stack([np.ones(len(x_train_scaled)), x_train_scaled])
test_design = np.column_stack([np.ones(len(x_test_scaled)), x_test_scaled])
weights = np.linalg.solve(train_design.T @ train_design + np.eye(train_design.shape[1]) * 1e-6,
                          train_design.T @ y_train)
predictions = test_design @ weights
baseline_predictions = np.full(len(y_test), y_train.mean())

mae = float(np.mean(np.abs(y_test - predictions)))
rmse = float(np.sqrt(np.mean((y_test - predictions) ** 2)))
y_mean = float(y_test.mean())
r2 = float(1 - np.sum((y_test - predictions) ** 2) / np.sum((y_test - y_mean) ** 2))
metrics = {
    "model_version": "gtfs-sri-linear-v1",
    "data_kind": "observed_gtfs_derived",
    "target": TARGET,
    "algorithm": "ridge-regularized linear regression",
    "training_rows": int(len(x_train)),
    "test_rows": int(len(x_test)),
    "features": FEATURES,
    "baseline_mae": round(float(np.mean(np.abs(y_test - baseline_predictions))), 3),
    "model_mae": round(mae, 3),
    "model_rmse": round(rmse, 3),
    "model_r2": round(r2, 3),
}

artifact = {"mean": mean, "scale": scale, "weights": weights, "features": FEATURES, "target": TARGET}
MODEL_DIR.mkdir(parents=True, exist_ok=True)
joblib.dump(artifact, MODEL_DIR / "congestion_sri_model.joblib")
(MODEL_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
print(json.dumps(metrics, indent=2))
