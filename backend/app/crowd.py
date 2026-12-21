"""Crowd-level estimates; all returned values are estimates, never live counts."""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import CrowdReport

MODEL_VERSION = "crowd-rf-v1"
MODEL_PATH = Path(__file__).resolve().parents[2] / "ml" / "models" / "crowd_level_v1.joblib"
LEVELS = ("Low", "Medium", "High")


def _nearby_context(stop_name: str) -> tuple[int, int, int]:
    value = stop_name.casefold()
    college = int(any(term in value for term in ("college", "biet", "institute", "university", "campus")))
    market = int(any(term in value for term in ("market", "yard", "circle")))
    school = int("school" in value)
    return school, college, market


def crowd_features(route_id: int, sequence: int, stop_name: str, hour: int, day_of_week: int, holiday: bool, reports: int) -> list[int]:
    school, college, market = _nearby_context(stop_name)
    return [route_id, sequence, hour, day_of_week, int(holiday), school, college, market, reports]


def recent_crowded_reports(db: Session, route_id: int, hour: int, now: datetime | None = None) -> int:
    since = (now or datetime.now()) - timedelta(days=30)
    return int(db.scalar(select(func.count(CrowdReport.id)).where(
        CrowdReport.route_id == route_id,
        CrowdReport.hour == hour,
        CrowdReport.created_at >= since,
        CrowdReport.rating.in_(("Standing", "Packed")),
    )) or 0)


def _load_model() -> dict[str, Any] | None:
    if not MODEL_PATH.exists():
        return None
    try:
        import joblib
        artifact = joblib.load(MODEL_PATH)
        return artifact if isinstance(artifact, dict) and "model" in artifact else None
    except Exception:
        return None


def estimate_crowd(
    db: Session,
    route_id: int,
    sequence: int,
    stop_name: str,
    hour: int | None = None,
    day_of_week: int | None = None,
    holiday: bool = False,
    now: datetime | None = None,
) -> dict[str, Any]:
    moment = now or datetime.now()
    hour = moment.hour if hour is None else hour
    day_of_week = moment.weekday() if day_of_week is None else day_of_week
    reports = recent_crowded_reports(db, route_id, hour, moment)
    features = crowd_features(route_id, sequence, stop_name, hour, day_of_week, holiday, reports)
    artifact = _load_model()
    if artifact is not None:
        try:
            model = artifact["model"]
            probabilities = model.predict_proba([features])[0]
            index = int(probabilities.argmax())
            level = str(model.classes_[index])
            confidence = float(probabilities[index])
            crowd_score = sum(float(probability) * {"Low": 0.15, "Medium": 0.5, "High": 0.85}.get(str(label), 0.5) for label, probability in zip(model.classes_, probabilities))
            version = str(artifact.get("version", MODEL_VERSION))
            source = "trained model"
        except Exception:
            artifact = None
    if artifact is None:
        # Transparent low-confidence rule fallback; it is not represented as a live observation.
        peak = int(8 <= hour <= 10 or 16 <= hour <= 19)
        school, college, market = _nearby_context(stop_name)
        route_pressure = {1: 0.16, 2: 0.10, 4: 0.04, 5: 0.08, 7: 0.12}.get(route_id, 0.0)
        score = 0.18 + 0.34 * peak + 0.18 * college + 0.12 * market + 0.1 * holiday + min(reports, 5) * 0.035 + route_pressure
        crowd_score = min(score, 1.0)
        level = "High" if score >= 0.68 else "Medium" if score >= 0.38 else "Low"
        confidence = 0.42
        version = "time-rule-fallback"
        source = "time-of-day fallback"
    return {
        "crowd_level": level,
        "crowd_confidence": round(confidence, 3),
        "crowd_score": round(crowd_score, 3),
        "crowd_version": version,
        "crowd_source": source,
        "crowd_reports_used": reports,
        "crowd_explanation": "Estimated from past trips and passenger reports when available; not live. Synthetic training data may be included.",
        "show_crowd": confidence >= 0.35,
    }
