# BusSathi

A mobile-first bus companion PWA for Davanagere, Karnataka. BusSathi helps passengers discover stops, compare sample route options, check departures and fares, and understand whether an ETA is scheduled or ML-estimated.

> **Sample-data notice:** The bundled Davanagere routes, stops, times, and fares are illustrative development data, not official transport information. Replace them with verified authority data before public use.

## Run locally

Requirements: Node.js 20.19+ (or 22.12+), Python 3.11+.

1. Copy `.env.example` to `.env` and set a unique `SECRET_KEY` before exposing the API. The backend reads this file when launched with the command below.
2. In a backend terminal, create and activate a virtual environment, install dependencies, and start the API:
	- Windows PowerShell: `cd backend; py -m venv .venv; .venv\Scripts\Activate.ps1; pip install -r requirements.txt; uvicorn app.main:app --reload --env-file ../.env`
	- macOS/Linux: `cd backend && python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && uvicorn app.main:app --reload --env-file ../.env`
3. In a second terminal, install and start the frontend: `cd frontend; npm install; npm run dev` (use `;` between commands in PowerShell, or `&&` in a POSIX shell).
4. Open the Vite URL shown in the terminal. API docs are available at `http://localhost:8000/docs`.

For container setup, use `docker compose up --build`; the frontend is served at `http://localhost:5173` and the API at `http://localhost:8000`.

## MVP features

- Nearby/sample stops and route search with honest sample-data labels.
- Route details, departures, stage fares, and journey option comparison.
- Schedule-first ETA API with an explicit source field and an ML training scaffold.
- Responsive shell designed for phone and desktop; map integrations are configuration-driven and can degrade to a city map/list view.

## Optional congestion-score model

The model is an experimental trainable estimate from the transit observations in `ml/GTFS_Data.csv`. It predicts the SRI congestion score; it is not a live GPS or passenger-delay product. In a separate Python environment, install `ml/requirements.txt`, then run `python train_model.py` from the `ml/` directory. The generated artifact and metrics are written to `ml/models/congestion_sri_model.joblib` and `ml/models/metrics.json`.

## Quality checks

- Backend: `cd backend; pytest`
- Frontend: `cd frontend; npm test` and `npm run build`

## Data and deployment

The API uses SQLite by default and honors `DATABASE_URL`. See `.env.example` for service URLs. This starter is not production-ready for real passenger data until official schedules are loaded, authentication secrets and HTTPS are configured, and the remaining privacy, security, and accessibility checks are completed.
