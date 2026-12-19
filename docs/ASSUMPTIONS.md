# BusSathi assumptions

- BusSathi is delivered first as a responsive, installable web app (PWA), not a native Android/iOS package; this matches the requested React/Vite stack and supports phones immediately.
- Davanagere transit records included in development are illustrative sample data only. They are not official schedules or fares; the UI and API mark them as sample/unverified.
- The MVP defaults to SQLite for zero-friction local setup. `DATABASE_URL` can be changed to MySQL-compatible SQLAlchemy URLs for deployment.
- Nearby and route planning work without GPS by using the sample city and manual origin/destination selection. GPS is requested only after the user taps the location action.
- The first-pass ML model is trained against reproducibly generated synthetic records; until a trained model exists, the prediction endpoint returns a schedule-based estimate with an explicit source label.
- Email verification, password reset delivery, web push, and Google sign-in require external providers and are intentionally not represented as working in this MVP.
- Public map tiles, geocoding, and walking directions are best-effort free services and use configurable URLs. The app displays attribution and retains a straight-line walking fallback.
- Authentication is enabled for local demo accounts; use a strong `SECRET_KEY` and HTTPS before any public deployment.
