import sys
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

API_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(API_DIR))

from main import app

VALID_TRANSACTION = {
    "type": "PAYMENT",
    "amount": 50.0,
    "oldbalanceOrg": 1000.0,
    "newbalanceOrig": 950.0,
    "oldbalanceDest": 0.0,
    "newbalanceDest": 0.0,
}


@pytest.fixture(scope="module")
def client() -> Generator[TestClient, None, None]:
    with TestClient(app) as test_client:
        yield test_client


def test_home_endpoint(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Fraud Detection API is running"}


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert "status" in payload
    assert "model_loaded" in payload
    assert isinstance(payload["model_loaded"], bool)


def test_valid_prediction(client: TestClient) -> None:
    response = client.post("/predict", json=VALID_TRANSACTION)
    assert response.status_code == 200
    payload = response.json()
    assert payload["prediction"] in {"Fraud", "Not Fraud"}
    assert payload["prediction_value"] in {0, 1}
    assert isinstance(payload["fraud_probability"], float)
    assert 0.0 <= payload["fraud_probability"] <= 1.0
    assert payload["risk_level"] in {"LOW", "MEDIUM", "HIGH"}
    assert isinstance(payload["risk_factors"], list)


def test_example_transfer_prediction(client: TestClient) -> None:
    example = {
        "type": "TRANSFER",
        "amount": 500.0,
        "oldbalanceOrg": 1000.0,
        "newbalanceOrig": 500.0,
        "oldbalanceDest": 500.0,
        "newbalanceDest": 1000.0,
    }
    response = client.post("/predict", json=example)
    assert response.status_code == 200
    payload = response.json()
    assert payload["fraud_probability"] == 0.77
    assert payload["risk_level"] == "HIGH"
    assert payload["risk_factors"][0]["encoded_feature"] == "cat__type_TRANSFER"
    assert payload["risk_factors"][0]["effect"] == "increases_risk"


def test_invalid_negative_amount(client: TestClient) -> None:
    payload = dict(VALID_TRANSACTION)
    payload["amount"] = -10.0
    response = client.post("/predict", json=payload)
    assert response.status_code == 422


def test_invalid_transaction_type(client: TestClient) -> None:
    payload = dict(VALID_TRANSACTION)
    payload["type"] = "INVALID_TYPE"
    response = client.post("/predict", json=payload)
    assert response.status_code == 422
