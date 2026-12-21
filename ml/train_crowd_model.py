"""Train the versioned crowd-level classifier from ratings plus labelled synthetic examples."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import joblib
import numpy as np

MODEL_VERSION = "crowd-rf-v1"
FEATURES = ["route_id", "sequence", "hour", "day_of_week", "holiday", "school_nearby", "college_nearby", "market_nearby", "crowded_reports_30d"]
LABELS = ("Low", "Medium", "High")
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
os.environ.setdefault("DATABASE_URL", f"sqlite:///{PROJECT_ROOT / 'bussathi.db'}")


def generate_synthetic_records(count: int, seed: int = 47) -> tuple[np.ndarray, np.ndarray]:
    """Return explicitly synthetic examples with rush-hour/campus/market crowd patterns."""
    rng = np.random.default_rng(seed)
    rows: list[list[int]] = []
    labels: list[str] = []
    for _ in range(count):
        route_id = int(rng.integers(1, 9))
        sequence = int(rng.integers(0, 20))
        hour = int(rng.integers(5, 23))
        day = int(rng.integers(0, 7))
        holiday = int(rng.random() < 0.06)
        school = int(rng.random() < 0.12)
        college = int(rng.random() < 0.22)
        market = int(rng.random() < 0.16)
        reports = int(rng.poisson(1.0))
        peak = int(8 <= hour <= 10 or 16 <= hour <= 19)
        market_day = int(market and day in (4, 5, 6))
        route_pressure = {1: 0.16, 2: 0.10, 4: 0.04, 5: 0.08, 7: 0.12}.get(route_id, 0.0)
        score = 0.10 + 0.36 * peak + 0.20 * college + 0.10 * school + 0.16 * market_day + 0.10 * holiday + min(reports, 5) * 0.035 + route_pressure + rng.normal(0, 0.12)
        label = "High" if score >= 0.68 else "Medium" if score >= 0.39 else "Low"
        rows.append([route_id, sequence, hour, day, holiday, school, college, market, reports])
        labels.append(label)
    return np.asarray(rows, dtype=float), np.asarray(labels)


def train_crowd_model(real_reports: list[dict[str, Any]] | None = None, model_path: str | Path | None = None) -> dict[str, Any]:
    """Train from real reports when available; fill the minimum training set synthetically."""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import accuracy_score
    from sklearn.model_selection import train_test_split

    real_reports = real_reports or []
    real_rows: list[list[int]] = []
    real_labels: list[str] = []
    label_map = {"Empty": "Low", "Seats available": "Low", "Standing": "Medium", "Packed": "High"}
    for report in real_reports:
        label = label_map.get(str(report.get("rating")))
        if label:
            real_rows.append([int(report.get(key, 0)) for key in FEATURES])
            real_labels.append(label)
    target_total = max(600, len(real_rows))
    synthetic_x, synthetic_y = generate_synthetic_records(target_total - len(real_rows))
    x = np.concatenate((np.asarray(real_rows, dtype=float).reshape((-1, len(FEATURES))), synthetic_x))
    y = np.concatenate((np.asarray(real_labels), synthetic_y))
    x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.2, random_state=47, stratify=y)
    model = RandomForestClassifier(n_estimators=120, max_depth=10, min_samples_leaf=2, class_weight="balanced", random_state=47, n_jobs=-1)
    model.fit(x_train, y_train)
    accuracy = float(accuracy_score(y_test, model.predict(x_test)))
    artifact = {"model": model, "version": MODEL_VERSION, "features": FEATURES, "accuracy": accuracy, "real_reports_used": len(real_rows), "synthetic_examples_used": int(len(synthetic_x))}
    if model_path:
        destination = Path(model_path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(artifact, destination)
        destination.with_name("crowd_metrics.json").write_text(json.dumps({key: value for key, value in artifact.items() if key != "model"}, indent=2), encoding="utf-8")
    return artifact


def load_recent_real_reports() -> list[dict[str, Any]]:
    """Read anonymized crowd ratings from the feedback table; never include coordinates."""
    from datetime import datetime, timedelta
    from sqlalchemy import select
    from backend.app.db import SessionLocal
    from backend.app.models import CrowdReport, RouteStop, Stop
    db = SessionLocal()
    try:
        cutoff = datetime.utcnow() - timedelta(days=30)
        reports = db.execute(select(CrowdReport, RouteStop.sequence, Stop.name).join(
            RouteStop, (RouteStop.route_id == CrowdReport.route_id) & (RouteStop.stop_id == CrowdReport.stop_id)
        ).join(Stop, Stop.id == CrowdReport.stop_id).where(CrowdReport.created_at >= cutoff)).all()
        from backend.app.crowd import crowd_features
        return [{"rating": report.rating, **dict(zip(FEATURES, crowd_features(report.route_id, sequence, name, report.hour, report.created_at.weekday(), False, 0)))} for report, sequence, name in reports]
    finally:
        db.close()


if __name__ == "__main__":
    output = Path(__file__).resolve().parent / "models" / "crowd_level_v1.joblib"
    trained = train_crowd_model(load_recent_real_reports(), output)
    print(f"Saved {trained['version']} to {output}; accuracy={trained['accuracy']:.3f}; real reports={trained['real_reports_used']}; synthetic={trained['synthetic_examples_used']}")
