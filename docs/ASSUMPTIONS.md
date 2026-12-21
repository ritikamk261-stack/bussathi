# BusSathi assumptions

- BusSathi is delivered first as a responsive, installable web app (PWA), not a native Android/iOS package; this matches the requested React/Vite stack and supports phones immediately.
- Davanagere transit records included in development are illustrative sample data only. They are not official schedules or fares; the UI and API mark them as sample/unverified.
- The MVP defaults to SQLite for zero-friction local setup. `DATABASE_URL` can be changed to MySQL-compatible SQLAlchemy URLs for deployment.
- Nearby and route planning work without GPS by using the sample city and manual origin/destination selection. GPS is requested only after the user taps the location action.
- The existing SRI regression experiment reads the prepared GTFS-derived CSV and is not used to calculate passenger delay or a live ETA. Crowd levels are a separate experimental classifier; until its artifact exists, the API uses a low-confidence time-of-day estimate.
- The app currently has no account/authentication backend. Language and saved-item preferences persist on the device; account synchronization after login is not available until authentication is implemented.
- The assistant calls Claude only when `ANTHROPIC_API_KEY` is configured server-side; otherwise a rule-based, tool-backed fallback responds. Only unanswered questions and explicit feedback are persisted, with coordinate-like location strings redacted.
- Crowd-report ratings are approximate voluntary reports. Training fills the dataset to at least 600 rows with clearly synthetic records; model outputs are estimates, never live passenger counts.
- Public map tiles, geocoding, and walking directions are best-effort free services and use configurable URLs. The app displays attribution and retains a straight-line walking fallback.
- There is no operator/admin dashboard in the current frontend. Token-protected API endpoints expose unanswered questions and crowd-model metrics for a future admin UI; set `ADMIN_TOKEN` before exposing them.
