import math
import os
from functools import lru_cache
from pathlib import Path
from datetime import datetime, timedelta
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session
from .db import Base, engine, get_db
from .models import Fare, Route, RouteStop, Stop
from .seed import seed_database

app = FastAPI(title="BusSathi API", version="1.0.0", description="Davanagere sample transit API. Sample schedules are not official.")
origins = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    with next(get_db()) as db:
        seed_database(db)

def stop_payload(stop: Stop):
    return {"id": stop.id, "name": stop.name, "lat": stop.lat, "lon": stop.lon, "wheelchair_accessible": stop.wheelchair_accessible, "data_source": "sample"}

def route_payload(route: Route, db: Session):
    rows = db.scalars(select(RouteStop).where(RouteStop.route_id == route.id).order_by(RouteStop.sequence)).all()
    stops = [db.get(Stop, row.stop_id) for row in rows]
    fare = db.scalar(select(Fare).where(Fare.route_id == route.id, Fare.category == "ordinary"))
    return {"id": route.id, "short_name": route.short_name, "long_name": route.long_name, "colour": route.colour, "frequency_minutes": route.frequency_minutes, "first_departure": route.first_departure, "last_departure": route.last_departure, "stops": [stop_payload(s) for s in stops if s], "fare": fare.amount if fare else 0, "data_source": "sample"}

def distance_km(lat1, lon1, lat2, lon2):
    r = 6371
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2-lat1), math.radians(lon2-lon1)
    a = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2*r*math.atan2(math.sqrt(a), math.sqrt(1-a))

@lru_cache(maxsize=1)
def load_congestion_model():
    candidates = (
        Path(__file__).resolve().parents[1] / "ml" / "models" / "congestion_sri_model.joblib",
        Path(__file__).resolve().parents[2] / "ml" / "models" / "congestion_sri_model.joblib",
        Path("/app/ml/models/congestion_sri_model.joblib"),
    )
    for model_path in candidates:
        if model_path.exists():
            try:
                import joblib
                return joblib.load(model_path)
            except Exception:
                return None
    return None

@app.get("/health")
def health():
    return {"status": "ok", "service": "bussathi-api"}

@app.get("/api/v1/stops/nearby")
def nearby_stops(lat: float = Query(14.4644), lon: float = Query(75.9218), radius: float = Query(5, gt=0, le=50), limit: int = Query(20, gt=0, le=100), db: Session = Depends(get_db)):
    result = []
    for stop in db.scalars(select(Stop)).all():
        d = distance_km(lat, lon, stop.lat, stop.lon)
        if d <= radius:
            result.append({**stop_payload(stop), "distance_km": round(d, 2), "walk_minutes": max(1, round(d * 12))})
    return sorted(result, key=lambda x: x["distance_km"])[:limit]

@app.get("/api/v1/stops/search")
def search_stops(q: str = Query(min_length=1, max_length=80), db: Session = Depends(get_db)):
    return [stop_payload(s) for s in db.scalars(select(Stop).where(Stop.name.ilike(f"%{q}%")).limit(20)).all()]

@app.get("/api/v1/stops/{stop_id}/departures")
def departures(stop_id: int, db: Session = Depends(get_db)):
    stop = db.get(Stop, stop_id)
    if not stop:
        raise HTTPException(404, "Stop not found")
    now = datetime.now().replace(second=0, microsecond=0)
    items = []
    for rs in db.scalars(select(RouteStop).where(RouteStop.stop_id == stop_id)).all():
        route = db.get(Route, rs.route_id)
        minutes = (route.frequency_minutes - (now.minute % route.frequency_minutes)) % route.frequency_minutes
        items.append({"route_id": route.id, "route": route.short_name, "colour": route.colour, "scheduled_at": (now + timedelta(minutes=minutes)).strftime("%H:%M"), "predicted_in_minutes": minutes, "source": "schedule", "status": "Scheduled", "sample_data": True})
    return {"stop": stop_payload(stop), "departures": sorted(items, key=lambda x: x["predicted_in_minutes"])}

@app.get("/api/v1/routes")
def routes(q: str | None = None, db: Session = Depends(get_db)):
    query = select(Route).order_by(Route.short_name)
    if q:
        query = query.where(Route.short_name.ilike(f"%{q}%") | Route.long_name.ilike(f"%{q}%"))
    return [route_payload(route, db) for route in db.scalars(query).all()]

@app.get("/api/v1/routes/{route_id}")
def route_detail(route_id: int, db: Session = Depends(get_db)):
    route = db.get(Route, route_id)
    if not route:
        raise HTTPException(404, "Route not found")
    return route_payload(route, db)

@app.get("/api/v1/fares/calculate")
def calculate_fare(route_id: int, category: str = "ordinary", stages: int = 1, db: Session = Depends(get_db)):
    fare = db.scalar(select(Fare).where(Fare.route_id == route_id, Fare.category == category))
    if not fare:
        raise HTTPException(404, "Fare category not available for this route")
    return {"route_id": route_id, "category": category, "stages": max(1, min(stages, 10)), "amount": round(fare.amount * max(1, min(stages, 10)) / 2, 2), "currency": "INR", "data_source": "sample"}

@app.get("/api/v1/predict/eta")
def predict_eta(route_id: int, stop_id: int, db: Session = Depends(get_db)):
    route = db.get(Route, route_id)
    rs = db.scalar(select(RouteStop).where(RouteStop.route_id == route_id, RouteStop.stop_id == stop_id))
    if not route or not rs:
        raise HTTPException(404, "Route or stop not found on this route")
    now = datetime.now()
    wait = (route.frequency_minutes - now.minute % route.frequency_minutes) % route.frequency_minutes
    model = load_congestion_model()
    delay = 0
    source = "schedule fallback"
    version = None
    explanation = "No delay model is installed; showing the sample timetable estimate."
    if model is not None:
        explanation = "Congestion model artifact is available, but this endpoint does not convert SRI estimates into passenger delay; showing the schedule estimate."
    arrival = now + timedelta(minutes=wait + delay)
    return {"route_id": route_id, "stop_id": stop_id, "predicted_arrival": arrival.isoformat(timespec="minutes"), "delay_minutes": delay, "confidence_interval_minutes": [max(0, wait + delay - 3), wait + delay + 5], "source": source, "model_version": version, "explanation": explanation}

@app.get("/api/v1/plan")
def plan(from_stop: int, to_stop: int, preference: str = "fastest", db: Session = Depends(get_db)):
    if from_stop == to_stop:
        raise HTTPException(422, "Choose two different stops")
    start_routes = db.scalars(select(RouteStop).where(RouteStop.stop_id == from_stop)).all()
    end_routes = db.scalars(select(RouteStop).where(RouteStop.stop_id == to_stop)).all()
    candidates = []
    for start in start_routes:
        for end in end_routes:
            if start.route_id == end.route_id:
                route = db.get(Route, start.route_id)
                fare = db.scalar(select(Fare).where(Fare.route_id == route.id, Fare.category == "ordinary"))
                stops_count = abs(end.sequence - start.sequence)
                duration = max(8, stops_count * 8)
                candidates.append({"route_id": route.id, "route": route.short_name, "colour": route.colour, "duration_minutes": duration, "fare": round((fare.amount if fare else 10) * max(1, stops_count) / 5, 2), "transfers": 0, "walking_minutes": 4, "reason": "Direct ride with no transfers", "legs": [stop_payload(db.get(Stop, from_stop)), stop_payload(db.get(Stop, to_stop))]})
    unique = {item["route_id"]: item for item in candidates}
    options = list(unique.values())
    if preference == "cheapest":
        options.sort(key=lambda x: (x["fare"], x["duration_minutes"]))
    elif preference == "least_walking":
        options.sort(key=lambda x: (x["walking_minutes"], x["duration_minutes"]))
    else:
        options.sort(key=lambda x: (x["duration_minutes"], x["fare"]))
    return {"options": options[:4], "data_source": "sample", "note": "Illustrative routes and schedules; verify with the operator before travel."}
