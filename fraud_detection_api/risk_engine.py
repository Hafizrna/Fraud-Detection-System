from typing import Any


def calculate_risk(fraud_probability: float) -> dict[str, Any]:
    """
    Calculates risk level and decision based on fraud probability.

    Args:
        fraud_probability: Probability value between 0 and 1.

    Returns:
        dict: Contains probability percentage, risk level, and decision.
    """
    if not isinstance(fraud_probability, (int, float)):
        raise ValueError("Probability must be a numeric value.")

    if not (0 <= fraud_probability <= 1):
        raise ValueError("Probability must be between 0 and 1.")

    if fraud_probability < 0.30:
        risk_level = "LOW"
        decision = "ALLOW"
    elif 0.30 <= fraud_probability < 0.70:
        risk_level = "MEDIUM"
        decision = "REVIEW"
    else:
        risk_level = "HIGH"
        decision = "BLOCK"

    return {
        "fraud_probability_pct": round(fraud_probability * 100, 2),
        "risk_level": risk_level,
        "decision": decision,
    }
