from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

from risk_engine import calculate_risk

FEATURE_COLUMNS: list[str] = [
    "type",
    "amount",
    "oldbalanceOrg",
    "newbalanceOrig",
    "oldbalanceDest",
    "newbalanceDest",
]

# Maps pipeline output names to the original model features.
FEATURE_LABELS: dict[str, str] = {
    "num__amount": "Amount",
    "num__oldbalanceOrg": "Sender balance before",
    "num__newbalanceOrig": "Sender balance after",
    "num__oldbalanceDest": "Receiver balance before",
    "num__newbalanceDest": "Receiver balance after",
    "cat__type_CASH_OUT": "Transaction type: CASH_OUT",
    "cat__type_DEBIT": "Transaction type: DEBIT",
    "cat__type_PAYMENT": "Transaction type: PAYMENT",
    "cat__type_TRANSFER": "Transaction type: TRANSFER",
}


class FraudPredictor:
    """Loads a trained scikit-learn pipeline and scores transactions."""

    def __init__(self, model_path: str | Path) -> None:
        self.model = joblib.load(model_path)
        self.preprocessor = self.model.named_steps["prep"]
        self.classifier = self.model.named_steps["clf"]

    def predict_and_score(self, transaction_data: dict[str, Any]) -> dict[str, Any]:
        """
        Convert one transaction into the pipeline DataFrame, predict fraud,
        and attach the risk level from the existing risk engine.
        """
        df_input = pd.DataFrame(
            [{column: transaction_data[column] for column in FEATURE_COLUMNS}],
            columns=FEATURE_COLUMNS,
        )

        # The saved Pipeline applies the same ColumnTransformer used in training:
        # StandardScaler for numeric columns and OneHotEncoder(drop="first") for type.
        prediction_value = int(self.model.predict(df_input)[0])
        fraud_probability = float(self.model.predict_proba(df_input)[0][1])

        risk_results = calculate_risk(fraud_probability)
        risk_factors = self.explain_prediction(df_input)

        return {
            "prediction": "Fraud" if prediction_value == 1 else "Not Fraud",
            "prediction_value": prediction_value,
            "fraud_probability": round(fraud_probability, 4),
            "risk_level": risk_results["risk_level"],
            "risk_factors": risk_factors,
        }

    def explain_prediction(self, df_input: pd.DataFrame) -> list[dict[str, Any]]:
        """
        Rank encoded features by their Logistic Regression log-odds contribution.

        contribution = coefficient * transformed_feature_value
        Positive contribution increases predicted fraud risk.
        Inactive one-hot columns (value 0) are omitted.
        """
        transformed = np.asarray(self.preprocessor.transform(df_input)).ravel()
        coefficients = np.asarray(self.classifier.coef_[0])
        feature_names = list(self.preprocessor.get_feature_names_out())
        contributions = coefficients * transformed

        factors: list[dict[str, Any]] = []
        ranked = np.argsort(-np.abs(contributions))
        for index in ranked:
            contribution = float(contributions[index])
            if abs(contribution) < 1e-9:
                continue

            encoded_name = feature_names[index]
            factors.append(
                {
                    "feature": FEATURE_LABELS.get(encoded_name, encoded_name),
                    "encoded_feature": encoded_name,
                    "effect": "increases_risk" if contribution > 0 else "decreases_risk",
                    "contribution": round(contribution, 4),
                }
            )

        return factors[:5]


if __name__ == "__main__":
    predictor = FraudPredictor("fraud_model.pkl")

    tx1 = {
        "type": "TRANSFER",
        "amount": 9000000.0,
        "oldbalanceOrg": 9000000.0,
        "newbalanceOrig": 0.0,
        "oldbalanceDest": 0.0,
        "newbalanceDest": 0.0,
    }
    tx2 = {
        "type": "PAYMENT",
        "amount": 50.0,
        "oldbalanceOrg": 1000.0,
        "newbalanceOrig": 950.0,
        "oldbalanceDest": 0.0,
        "newbalanceDest": 0.0,
    }
    tx3 = {
        "type": "CASH_OUT",
        "amount": 150000.0,
        "oldbalanceOrg": 200000.0,
        "newbalanceOrig": 50000.0,
        "oldbalanceDest": 100.0,
        "newbalanceDest": 150100.0,
    }
    tx4 = {
        "type": "TRANSFER",
        "amount": 500.0,
        "oldbalanceOrg": 1000.0,
        "newbalanceOrig": 500.0,
        "oldbalanceDest": 500.0,
        "newbalanceDest": 1000.0,
    }

    for i, tx in enumerate([tx1, tx2, tx3, tx4], 1):
        res = predictor.predict_and_score(tx)
        print(f"Transaction {i} Result: {res}")
