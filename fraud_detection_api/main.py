from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from fraud_prediction import FraudPredictor
from schemas import HealthResponse, PredictionResponse, TransactionRequest

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "fraud_model.pkl"

predictor: FraudPredictor | None = None
model_load_error: str | None = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Load the trained model once when the API starts."""
    global predictor, model_load_error

    try:
        predictor = FraudPredictor(MODEL_PATH)
        model_load_error = None
        logger.info("Fraud model loaded from %s", MODEL_PATH)
    except Exception as exc:
        predictor = None
        model_load_error = str(exc)
        logger.exception("Failed to load fraud model from %s", MODEL_PATH)

    yield
    predictor = None


app = FastAPI(
    title="Fraud Detection API",
    description="Production API for scoring financial transactions for fraud risk.",
    version="1.0.0",
    lifespan=lifespan,
)

# Allow the HTML/CSS/JS frontend to call this API from any localhost port
# during local development (Live Server, python -m http.server, etc.).
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home() -> dict[str, str]:
    return {"message": "Fraud Detection API is running"}


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    loaded = predictor is not None
    return HealthResponse(
        status="ok" if loaded else "error",
        model_loaded=loaded,
    )


@app.post("/predict", response_model=PredictionResponse)
def predict(transaction: TransactionRequest) -> PredictionResponse:
    if predictor is None:
        detail = "Model is not loaded."
        if model_load_error:
            detail = f"{detail} {model_load_error}"
        raise HTTPException(status_code=503, detail=detail)

    try:
        result = predictor.predict_and_score(transaction.model_dump())
        return PredictionResponse(**result)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Prediction failed")
        raise HTTPException(
            status_code=500,
            detail=f"Prediction failed: {exc}",
        ) from exc
