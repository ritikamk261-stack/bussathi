# BusSathi crowd-level model card

## Purpose

Estimate a coarse **Low / Medium / High** crowd hint for a route and stop. It is not a passenger count, occupancy sensor, or live feed. The UI must label every model result as **Estimated**.

## Model

- Algorithm: scikit-learn `RandomForestClassifier`.
- Artifact/version: `crowd_level_v1.joblib`, `crowd-rf-v1`.
- Features: route ID, stop sequence, hour, weekday, holiday flag, school/college/market name heuristics, and crowded passenger reports for that route/time in the prior 30 days.
- Labels: Empty and Seats available → Low; Standing → Medium; Packed → High.
- Training command: `python ml/train_crowd_model.py` from the repository root (or `python train_crowd_model.py` from `ml/`).

## Data and limitations

Real ratings from the crowd feedback table are included when available. The trainer fills the training set to at least 600 rows using a deterministic, explicitly synthetic generator. Synthetic patterns make 8–10 AM and 4–7 PM, college stops, and weekend market locations busier. Metrics report the count of real reports and synthetic examples separately. Synthetic rows are not observations of actual BusSathi passengers.

If the artifact is absent or invalid, the API uses a transparent time-of-day heuristic with low confidence. Clients must hide the dot below the API's confidence threshold. The fallback is an estimate, never live.

## Evaluation and monitoring

The training script writes holdout accuracy and data counts to `ml/models/crowd_metrics.json`. The result is a simple split from generated/feedback records, not an independent field validation. Do not describe accuracy as real-world accuracy until validated against a sufficiently large, representative, consented feedback sample.
