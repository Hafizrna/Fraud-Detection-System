from typing import Literal

from pydantic import BaseModel, Field

TransactionType = Literal["PAYMENT", "TRANSFER", "CASH_OUT", "DEBIT", "CASH_IN"]


class TransactionRequest(BaseModel):
    type: TransactionType
    amount: float = Field(..., ge=0, description="Transaction amount. Must be >= 0.")
    oldbalanceOrg: float = Field(..., ge=0, description="Origin account balance before the transaction.")
    newbalanceOrig: float = Field(..., ge=0, description="Origin account balance after the transaction.")
    oldbalanceDest: float = Field(..., ge=0, description="Destination account balance before the transaction.")
    newbalanceDest: float = Field(..., ge=0, description="Destination account balance after the transaction.")


class RiskFactor(BaseModel):
    feature: str
    encoded_feature: str
    effect: str
    contribution: float


class PredictionResponse(BaseModel):
    prediction: str
    prediction_value: int
    fraud_probability: float
    risk_level: str
    risk_factors: list[RiskFactor]


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
