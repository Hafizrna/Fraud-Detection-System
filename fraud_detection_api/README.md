# Fraud Detection API

A production-style FastAPI backend that scores financial transactions for fraud using a trained scikit-learn pipeline and the existing risk engine.

The API loads `fraud_model.pkl` once at startup. Each `/predict` request is validated, converted into a pandas DataFrame with the same feature names the model was trained on, then scored with `model.predict()` and `model.predict_proba()`. The fraud probability is passed to `calculate_risk()` in `risk_engine.py` to produce the final risk level (`LOW`, `MEDIUM`, or `HIGH`).

## Project structure

```
fraud_detection_api/
├── main.py                 # FastAPI routes and startup model loading
├── fraud_model.pkl         # Trained scikit-learn Pipeline (unchanged)
├── fraud_prediction.py     # ML prediction helper
├── risk_engine.py          # Risk level calculation
├── schemas.py              # Pydantic request and response models
├── requirements.txt        # Python dependencies
├── README.md               # This file
└── tests/
    └── test_api.py         # FastAPI TestClient tests
```

## Installation

### 1. Open the API folder

```bash
cd fraud_detection_api
```

### 2. Create a virtual environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

## How to run the FastAPI server

From the `fraud_detection_api/` directory, with the virtual environment activated:

```bash
uvicorn main:app --reload
```

The API will start at:

- http://127.0.0.1:8000

Interactive Swagger docs:

- http://127.0.0.1:8000/docs

ReDoc:

- http://127.0.0.1:8000/redoc

## API endpoints

### `GET /`

Health-style home message confirming the service is running.

**Response:**

```json
{
  "message": "Fraud Detection API is running"
}
```

### `GET /health`

Returns application status and whether the trained model loaded successfully.

**Response:**

```json
{
  "status": "ok",
  "model_loaded": true
}
```

If the pickle file is missing or cannot be loaded, `status` is `"error"` and `model_loaded` is `false`.

### `POST /predict`

Scores one transaction.

**Request body fields:**

| Field | Type | Rules |
| --- | --- | --- |
| `type` | string | One of `PAYMENT`, `TRANSFER`, `CASH_OUT`, `DEBIT`, `CASH_IN` |
| `amount` | number | Must be `>= 0` |
| `oldbalanceOrg` | number | Must be `>= 0` |
| `newbalanceOrig` | number | Must be `>= 0` |
| `oldbalanceDest` | number | Must be `>= 0` |
| `newbalanceDest` | number | Must be `>= 0` |

Invalid input returns HTTP `422` with Pydantic validation details.

If the model is not loaded, the endpoint returns HTTP `503`.

**Example request JSON:**

```json
{
  "type": "TRANSFER",
  "amount": 9000000.0,
  "oldbalanceOrg": 9000000.0,
  "newbalanceOrig": 0.0,
  "oldbalanceDest": 0.0,
  "newbalanceDest": 0.0
}
```

**Example response JSON:**

```json
{
  "prediction": "Fraud",
  "prediction_value": 1,
  "fraud_probability": 0.9234,
  "risk_level": "HIGH"
}
```

If the model predicts class `0`:

- `prediction` is `"Not Fraud"`
- `prediction_value` is `0`

**Risk levels** (from the existing `calculate_risk()` function):

- `LOW` — fraud probability below `0.30`
- `MEDIUM` — fraud probability from `0.30` up to (but not including) `0.70`
- `HIGH` — fraud probability `0.70` or higher

## Running tests

From the `fraud_detection_api/` directory:

```bash
pytest tests/test_api.py
```

## Notes

- `fraud_model.pkl` must stay in the same folder as `main.py`.
- Do not retrain or replace the pickle unless you intentionally update the model.
- The pipeline already includes `ColumnTransformer`, `StandardScaler`, `OneHotEncoder(drop="first")`, and `LogisticRegression`. The API does not preprocess features again.
- `requirements.txt` pins `scikit-learn==1.6.1` because that is the version used to train `fraud_model.pkl`. A newer scikit-learn version may fail to load the pickle.
