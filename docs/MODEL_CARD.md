# Model card: transit congestion-score estimate

- **Version:** `gtfs-sri-linear-v1`
- **Purpose:** Demonstrate congestion-score regression on observed GTFS-derived records. Not real-time or operational transit prediction.
- **Training data:** `ml/GTFS_Data.csv`, containing 66,913 observed route-segment records.
- **Features:** From-stop ID, to-stop ID, arrival hour, segment time, segment speed, and number of trips.
- **Target:** `SRI` congestion score.
- **Algorithm:** Ridge-regularized linear regression, evaluated against a training-set mean baseline.
- **Evaluation:** `python ml/train_model.py` writes MAE, RMSE, R², row counts, and the model artifact to `ml/models/`.
- **Limitations:** Dataset scope and data collection quality determine applicability. The model must not be presented as live traffic or passenger delay information.
- **Intended use:** Local demo and ML-pipeline coursework only. Not suitable for safety-critical or passenger-service guarantees.
