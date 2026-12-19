import sys
from pathlib import Path
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.main import app

def test_api_health_and_sample_routes():
    with TestClient(app) as client:
        assert client.get("/health").json()["status"] == "ok"
        response = client.get("/api/v1/routes")
        assert response.status_code == 200
        assert len(response.json()) >= 8
        assert all(route["data_source"] == "sample" for route in response.json())
        stop_ids = {stop["id"] for route in response.json() for stop in route["stops"]}
        assert len(stop_ids) >= 60

def test_nearby_stops_are_available():
    with TestClient(app) as client:
        response = client.get("/api/v1/stops/nearby", params={"lat": 14.4644, "lon": 75.9218})
        assert response.status_code == 200
        assert response.json()

def test_planner_returns_distinct_direct_options():
    with TestClient(app) as client:
        result = client.get("/api/v1/plan", params={"from_stop": 1, "to_stop": 6})
        assert result.status_code == 200
        options = result.json()["options"]
        assert len(options) >= 2
        assert len({option["route_id"] for option in options}) == len(options)
