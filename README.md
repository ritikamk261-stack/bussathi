# BusSathi

## 1. Project Title and Overview

**BusSathi** is a mobile-first, installable web application for discovering illustrative bus stops, routes, fares, and journey options around Davanagere, Karnataka.

The project combines:

- A React and TypeScript frontend
- A FastAPI and SQLAlchemy backend
- A SQLite sample transit database
- OpenStreetMap and Leaflet maps
- A separate congestion-score machine-learning pipeline
- Docker and Docker Compose deployment support
- A Render deployment configuration
- A PWA service worker and web manifest

The bundled stops, routes, schedules, fares, and geographic coordinates are **development/sample data**, not official transport information. The application labels its transit information clearly and does not claim to provide live GPS or official arrival data.

The ML training dataset is GTFS-derived Pune-area congestion data. It is not a Davanagere GPS dataset and is not used to claim real-world route delays or live passenger arrival predictions.

## 2. Problem Statement

Public transit users often need to:

- Identify nearby stops
- Understand available route options
- Compare journey duration and fare
- View basic departure information
- Save frequently used stops or routes
- Obtain guidance on a mobile device

BusSathi addresses this as an MVP by providing a mobile-friendly interface backed by sample transit records and a schedule-first API.

The project also demonstrates a separate congestion-score model workflow. It does not solve live vehicle tracking, real route optimization, official fare calculation, or verified real-time passenger ETA prediction.

## 3. Project Objectives

The implemented objectives are:

1. Provide a responsive passenger experience for phones and desktop screens.
2. Present nearby and route-based transit information without implying official status.
3. Demonstrate direct route comparison, fare comparison, walking estimates, and transfer counts.
4. Keep schedule estimates separate from live or ML-adjusted arrival claims.
5. Allow users to save stops and routes on the current device.
6. Provide dark appearance and language preference controls.
7. Demonstrate optional browser geolocation with user permission.
8. Cache the application shell through a PWA service worker.
9. Train an experimental congestion-score model from observed GTFS-derived records.
10. Support local Docker deployment and Render infrastructure configuration.

## 4. Key Features

### Implemented Features

| Feature | Implementation status | Notes |
|---|---|---|
| Nearby stop discovery | Implemented | Uses Haversine distance against SQLite stop records or frontend sample stops. |
| Geolocation | Implemented | Browser permission is requested only after the user selects the location action. |
| OpenStreetMap map | Implemented | Leaflet displays sample locations and optional user location. |
| Route search and details | Implemented | Filters route number and destination text. |
| Ordered route stops | Implemented | Displays route-stop sequences and illustrative stop timing. |
| Direct journey planning | Implemented | Finds sample routes containing the origin and destination. |
| Journey preferences | Implemented | Fastest, cheapest, and less-walking options. |
| Schedule-based departures | Implemented | Calculates departures from route frequency and current time. |
| ETA endpoint | Implemented as schedule fallback | The trained congestion model is not converted into passenger delay. |
| Saved stops/routes | Implemented | Persisted in browser local storage through Zustand. |
| Dark appearance | Implemented | Stored in `localStorage`. |
| Language preference | Implemented | Stores English, Kannada, or Hindi selection; UI translation is not complete. |
| PWA shell caching | Implemented | Registers a production service worker and caches the app shell. |
| SQLite seeding | Implemented | Seeds illustrative routes, stops, route-stop relationships, and fares. |
| Congestion-score training | Implemented as an experimental pipeline | Trains a linear ridge model on `ml/GTFS_Data.csv`. |
| Docker Compose support | Implemented | Starts API, frontend, and a SQLite volume. |
| Render Blueprint configuration | Implemented | Defines API Docker service and static frontend service. |

### Features Not Implemented as Live Services

- Official BMTC or Davanagere transit schedules
- Live bus GPS tracking
- Real passenger occupancy
- Real-time traffic integration
- Real fare authority data
- Complete language translation
- Account authentication
- Password reset or email verification
- Push notifications
- Secure public authentication and authorization

## 5. Technologies Used

### Frontend

| Technology | Purpose |
|---|---|
| React 19 | User interface components and state |
| TypeScript | Frontend type safety |
| Vite 8 | Development server and production build |
| Leaflet / React Leaflet | Interactive transit map |
| Framer Motion | Page transitions and interface motion |
| Zustand | Saved stops/routes and persisted state |
| Lucide React | Interface icons |
| Vitest / Testing Library | Frontend unit/component tests |
| Custom CSS | Responsive desktop and mobile layouts |
| Web Manifest / Service Worker | Installable PWA behavior |

### Backend

| Technology | Purpose |
|---|---|
| Python 3.11 | Backend runtime |
| FastAPI | REST API framework |
| Uvicorn | ASGI web server |
| SQLAlchemy 2 | ORM and database engine |
| Pydantic | API data validation |
| SQLite | Local and container database |
| pytest / HTTPX TestClient | API test execution |
| Joblib / NumPy | Loading and representing model artifacts |

### Machine Learning

| Technology | Purpose |
|---|---|
| Pandas | CSV loading and feature processing |
| NumPy | Standardization, linear solve, and metrics |
| Joblib | Model artifact serialization |
| Ridge-regularized linear regression | Predicts the SRI congestion score |

Scikit-learn is declared in `ml/requirements.txt`, but the current `ml/train_model.py` implementation does not import or use it.

### Infrastructure

| Technology | Purpose |
|---|---|
| Docker | Containerized backend and frontend builds |
| Docker Compose | Local multi-container orchestration |
| Render Blueprint | Infrastructure-as-code deployment configuration |
| GitHub | Source repository and deployment integration |
| OpenStreetMap | Public map tile source |

## 6. System Architecture

```mermaid
flowchart LR
    U[Passenger Device] --> F[React + TypeScript PWA]
    F -->|REST API calls| A[FastAPI Backend]
    F -->|Browser permission| G[Browser Geolocation]
    F -->|Tiles| O[OpenStreetMap]

    A --> D[(SQLite Database)]
    A --> S[Illustrative Transit Seed]
    A --> M[Optional SRI Congestion Artifact]

    T[ML Training Script] --> C[GTFS_Data.csv]
    C --> T
    T --> M

    subgraph Deployment
        DC[Docker Compose]
        RA[Render API Service]
        RW[Render Static Site]
    end

    DC --> F
    DC --> A
    RA --> A
    RW --> F
```

### Component Interaction

1. The frontend starts with small in-memory sample stops and routes.
2. It requests real API-backed seed data on load.
3. If API requests fail, it continues using the frontend sample network.
4. FastAPI creates/reads SQLite tables at startup.
5. `seed_database()` inserts sample records only when no route exists.
6. API endpoints use SQLAlchemy to query stops, routes, fares, and route-stop relationships.
7. The frontend transforms API responses into route, planner, saved-item, and departure views.
8. Browser geolocation is optional and used for distance-based nearby-stop requests.
9. The congestion model is trained separately and loaded as an optional artifact. It does not become a live arrival-delay model.

## 7. Actual Project Folder Structure

```text
bussathi/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── db.py
│   │   ├── main.py
│   │   ├── models.py
│   │   └── seed.py
│   ├── tests/
│   │   └── test_api.py
│   ├── .env
│   ├── bussathi.db
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── public/
│   │   ├── favicon.svg
│   │   ├── icons.svg
│   │   ├── manifest.webmanifest
│   │   ├── pwa-icon.svg
│   │   └── sw.js
│   ├── src/
│   │   ├── assets/
│   │   ├── App.tsx
│   │   ├── App.css
│   │   ├── bussathi.css
│   │   ├── index.css
│   │   ├── main.tsx
│   │   ├── App.test.tsx
│   │   └── testSetup.ts
│   ├── Dockerfile
│   ├── .env.local
│   ├── package.json
│   ├── package-lock.json
│   ├── vite.config.ts
│   └── vitest.config.ts
├── ml/
│   ├── data/
│   ├── models/
│   ├── GTFS_Data.csv
│   ├── train_model.py
│   ├── generate_synthetic.py
│   └── requirements.txt
├── data/
│   └── GTFS_Data.csv
├── docs/
│   ├── ASSUMPTIONS.md
│   ├── DEPLOY_RENDER.md
│   └── MODEL_CARD.md
├── docker-compose.yml
├── render.yaml
├── .env.example
├── .dockerignore
├── .gitignore
└── README.md
```

## 8. Modules Description

### Frontend modules

#### `main.tsx`

- Mounts the React application.
- Registers `/sw.js` for production PWA builds.
- Imports global application CSS.

#### `App.tsx`

Contains the main UI and application state for:

- Tabs
- Stops and routes
- Search
- Geolocation
- Journey planning
- Departures
- ETA display
- Saved stops/routes
- Appearance
- Language selection
- API fallback behavior

#### `App.css` and `bussathi.css`

Provide responsive application styling for desktop and mobile layouts.

#### `App.test.tsx`

Tests nearby stops, route search, and dark appearance persistence.

### Backend modules

#### `db.py`

Creates the SQLAlchemy engine and database sessions.

Default local database:

```text
sqlite:///./bussathi.db
```

Docker database:

```text
sqlite:////data/bussathi.db
```

#### `models.py`

Defines SQLAlchemy entities:

- `Stop`
- `Route`
- `RouteStop`
- `Fare`

#### `seed.py`

Seeds eight illustrative routes and deterministic Davanagere-area stops.

It inserts only when no route record exists.

#### `main.py`

Implements application startup and REST endpoints.

It also:

- Configures CORS
- Builds JSON route payloads
- Calculates Haversine distances
- Loads the optional congestion model artifact
- Calculates schedule-based waits
- Produces direct journey options

### Machine-learning modules

#### `train_model.py`

Trains the congestion-score model and writes:

- `ml/models/congestion_sri_model.joblib`
- `ml/models/metrics.json`

#### `generate_synthetic.py`

Creates synthetic arrival-delay records for a legacy separate experiment.

It is not called by `train_model.py`.

## 9. Complete System Workflow

### Application startup

```text
Frontend startup
  -> Load built-in sample stops/routes
  -> Request routes and nearby stops from FastAPI
  -> Replace sample state if API responses succeed
  -> Continue with sample fallback if API calls fail

Backend startup
  -> Read DATABASE_URL
  -> Create SQLAlchemy engine and tables
  -> Open a database session
  -> Seed sample records if needed
  -> Start Uvicorn endpoints
```

### Nearby stop workflow

```text
User opens Home or requests location
  -> Browser optionally obtains coordinates
  -> Frontend sends latitude and longitude to the nearby-stops API
  -> Backend calculates Haversine distance
  -> Backend sorts and limits nearby stops
  -> Frontend displays distance and walking estimates
```

### Route workflow

```text
User opens Routes
  -> Frontend requests route list
  -> User searches by route number or destination
  -> User selects a route
  -> Backend loads route-stop relationships
  -> Frontend displays ordered stops and sample timing
```

### Departure workflow

```text
User selects a stop
  -> Frontend requests the stop departures endpoint
  -> Backend finds RouteStop relationships
  -> Backend calculates next sample departure using route frequency
  -> Frontend displays scheduled_at and source: schedule
```

### Journey planning workflow

```text
User selects origin and destination
  -> Frontend sends plan request
  -> Backend finds direct routes shared by both stops
  -> Backend calculates stop count, duration, fare, and walking estimate
  -> Backend sorts according to preference
  -> Frontend displays top route options
```

### ETA workflow

```text
User expands a journey option
  -> Frontend requests predict/eta
  -> Backend calculates timetable wait
  -> Backend checks for the congestion model artifact
  -> No delay is applied to the schedule wait
  -> Response is explicitly identified as schedule fallback
```

### ML workflow

```text
Load ml/GTFS_Data.csv
  -> Remove invalid and missing values
  -> Parse arrival time
  -> Derive arrival hour
  -> Select numeric features
  -> Split 80/20 with seed 42
  -> Standardize training features
  -> Fit ridge-regularized linear regression
  -> Calculate MAE, RMSE, and R-squared
  -> Save joblib artifact and metrics JSON
```

## 10. Installation and Setup

### Requirements

- Python 3.11 or compatible supported runtime
- Node.js 20.19+ or 22.12+
- npm
- Docker and Docker Compose for container execution
- SQLite is used by default

### Clone or open the project

```powershell
cd C:\Users\RITIKA\Documents\buss
```

### Backend setup

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --env-file ../.env
```

The backend normally runs at:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### Frontend setup

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

The Vite URL is normally:

```text
http://127.0.0.1:5173
```

### ML setup

```powershell
cd ml
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python train_model.py
```

### Docker setup

```powershell
docker compose up --build
```

Docker Compose exposes:

- Frontend: `http://localhost:5173`
- Backend: `http://localhost:8000`

## 11. Instructions to Run the Project

### Run locally without Docker

1. Start the FastAPI backend.
2. Start the Vite frontend.
3. Open the Vite URL.
4. Browse nearby stops, routes, journey planning, saved items, and settings.
5. Confirm API health at `http://127.0.0.1:8000/health`.

### Run the ML training pipeline

```powershell
cd ml
python train_model.py
```

The script reads `ml/GTFS_Data.csv` and writes artifacts under `ml/models/`.

### Run tests

Backend:

```powershell
cd backend
pytest
```

Frontend:

```powershell
cd frontend
npm test
npm run build
```

## 12. Input and Output Description

### Frontend inputs

| Input | Source | Use |
|---|---|---|
| Origin stop | Select control | Journey planning |
| Destination stop | Select control | Journey planning |
| Journey preference | Planner buttons | Sorting options |
| Stop/route search | Text inputs | Search and filtering |
| Geolocation | Browser API | Find nearby stops |
| Saved stop/route | Bookmark controls | Persistent local shortlist |
| Theme preference | Profile setting | Light/dark appearance |
| Language preference | Profile setting | Store selected language |

### Backend inputs

| Endpoint input | Type | Purpose |
|---|---|---|
| Latitude/longitude | Query floats | Nearby-stop calculation |
| Radius | Query float | Optional search limit |
| Stop ID | Path parameter | Departures and search |
| Route ID | Query parameter | Route details or ETA |
| Origin/destination ID | Query integers | Journey planning |
| Preference | Query string | Option sorting |
| Category/stages | Query parameters | Fare calculation |

### Backend outputs

| Output | Description |
|---|---|
| Stop payload | ID, name, coordinates, accessibility and sample source |
| Route payload | Route name, colour, frequency, stops and fare |
| Departure payload | Schedule text, route, status and source |
| ETA payload | Arrival estimate, delay, source and explanation |
| Planner payload | Ordered direct route options |
| Health payload | API status |

### ML inputs and outputs

| Item | Description |
|---|---|
| Dataset | `ml/GTFS_Data.csv` |
| Features | Stop IDs, arrival hour, segment time, speed and trip count |
| Target | `SRI` |
| Model artifact | `congestion_sri_model.joblib` |
| Metrics artifact | `metrics.json` |
| Reported metrics | MAE, RMSE and R-squared |

## 13. AI/ML Models and Algorithms

### Congestion-score model

The implemented model is a ridge-regularized linear regression solved with NumPy.

The pipeline:

1. Reads the GTFS-derived CSV.
2. Removes infinite and missing model inputs.
3. Derives the hour from `arrival_time`.
4. Uses six features:
   - `stop_id_from`
   - `stop_id_to`
   - `hour`
   - `time`
   - `speed`
   - `Number_of_trips`
5. Splits the data randomly: 80% training and 20% testing.
6. Standardizes feature columns using training mean and standard deviation.
7. Adds an intercept column.
8. Solves the ridge-regularized least-squares system.
9. Saves preprocessing values and weights as a Joblib dictionary.

### Verified evaluation

The existing `metrics.json` reports:

| Metric | Value |
|---|---:|
| Training rows | 53,148 |
| Test rows | 13,288 |
| Baseline MAE | 6.978 |
| Model MAE | 5.2 |
| Model RMSE | 24.656 |
| Model R-squared | 0.196 |

These values indicate an experimental model only. No real-time accuracy claim should be made from this result.

### Synthetic generator

`generate_synthetic.py` remains available as a separate synthetic experiment. It generates a `delay_minutes` target using hour, weekday, rain, and route/stop values.

It is not the current source of the congestion model.

## 14. Dependencies

### Backend dependencies

```text
fastapi>=0.115,<1
uvicorn[standard]>=0.30,<1
sqlalchemy>=2.0,<3
pydantic>=2.8,<3
python-dotenv>=1.0,<2
joblib>=1.4,<2
numpy>=1.26,<3
pytest>=8,<9
httpx>=0.27,<1
```

### ML dependencies

```text
pandas>=2.2,<4
numpy>=2.0,<3
scikit-learn>=1.5,<2
joblib>=1.4,<2
```

The current training script uses Pandas, NumPy, and Joblib. Scikit-learn is installed by the ML requirements file but is not used by the script.

### Selected frontend dependencies

```text
react
react-dom
typescript
vite
leaflet
react-leaflet
zustand
framer-motion
lucide-react
vitest
@testing-library/react
```

## 15. Testing and Evaluation

### Backend tests

The backend test suite verifies:

- `/health` returns an OK status.
- Route listing returns sample routes.
- At least eight routes are available.
- Stop sets contain at least 60 IDs.
- Nearby stop endpoint returns a result.
- Journey planning returns distinct direct options.

### Frontend tests

The frontend test suite verifies:

- Nearby stops appear with a sample-data label.
- Route navigation and route search work.
- Dark appearance preference persists in local storage.

### ML evaluation

The project reports MAE, RMSE, R-squared, training row count, and test row count in `ml/models/metrics.json`.

The held-out test split is not a temporal, geographic, or route-separated evaluation. It is a random record-level split.

## 16. Limitations

1. Transit records are illustrative and not official.
2. Bus locations are not live.
3. Arrival and departure times are schedule approximations.
4. The ML model is trained on GTFS-derived Pune-area data, not Davanagere operational records.
5. The ETA endpoint does not apply the congestion score to arrival delay.
6. SQLite does not provide durable multi-instance deployment storage.
7. The frontend's default API URL can differ between local, tunnel, Docker, and Render environments.
8. Browser PWA caching does not guarantee a complete offline API experience.
9. Language preferences are stored but the UI is not fully translated.
10. Authentication is not implemented.
11. No official fare source or ticketing integration exists.
12. Public geolocation accuracy is device-dependent.
13. Map tiles and external services may be unavailable or subject to provider limits.
14. The schedule seeder has no external data synchronization mechanism.
15. Docker native dependencies can encounter host-specific application-control restrictions outside Linux containers.

## 17. Future Enhancements

The following are recommended but are not currently verified implementations:

- Integrate official GTFS or GTFS-Realtime feeds.
- Add live GPS and vehicle position updates.
- Replace the sample database with official authority schedules.
- Train and evaluate a stop-level delay model using historical timestamps.
- Use temporal route/date holdouts instead of a random data split.
- Add calibrated confidence intervals and uncertainty reporting.
- Convert the congestion model into a documented delay feature rather than displaying it separately.
- Integrate real walking and routing APIs.
- Add authenticated passenger profiles.
- Add trip reminders and push notifications.
- Implement complete Kannada and Hindi translations.
- Add accessible route and wheelchair-access information from real operators.
- Use PostgreSQL or a managed database for durable deployment.
- Add CI/CD for backend tests, frontend tests, and builds.
- Add a production CORS policy and secret-key validation.
- Improve PWA offline API caching and synchronization.
- Add monitoring, logs, and model artifact versioning.
- Add an operator/admin workflow for route and schedule updates.

## 18. Applications

BusSathi can demonstrate:

- Mobile transit information systems
- React and FastAPI full-stack integration
- PWA application behavior
- SQLAlchemy database seeding
- REST API design
- Leaflet map integration
- Browser geolocation
- Local persistence with Zustand
- Experimental ML model training
- Dockerized application deployment
- Frontend/backend test automation
- Render infrastructure configuration

For public use, official schedule, fare, route, and GPS sources must be integrated and verified.

## 19. Conclusion

BusSathi is a complete MVP-level demonstration project with a React PWA frontend, FastAPI backend, SQLite database, Docker support, tests, and a separate congestion-score ML pipeline.

The implemented application already demonstrates stop discovery, route browsing, journey planning, schedule-first ETA behavior, saved items, and responsive UI. It also includes honest sample-data labeling and service-worker support.

It should be understood as a development prototype rather than an operational transit authority platform. Its strongest current value is as a reproducible full-stack and ML demonstration. Operational accuracy requires verified schedules, real stop geometry, live or historical vehicle data, official fares, and robust deployment infrastructure.
