import joblib
import pandas as pd
from backend.risk_engine import calculate_risk

class FraudPredictor:
    def __init__(self, model_path):
        self.model = joblib.load(model_path)

    def predict_and_score(self, transaction_data: dict):
        # Convert dict to DataFrame for the pipeline
        df_input = pd.DataFrame([transaction_data])
        
        # Get probability of class 1 (Fraud)
        # pipeline handles preprocessing (OneHot/StandardScaler) automatically
        prob = self.model.predict_proba(df_input)[0][1]
        
        # Pass to Risk Engine
        risk_results = calculate_risk(prob)
        
        return risk_results

if __name__ == '__main__':
    # Example test cases
    predictor = FraudPredictor('backend/fraud_model.pkl')
    
    # Example 1: Large Transfer (Likely High Risk in this dataset)
    tx1 = {'type': 'TRANSFER', 'amount': 9000000.0, 'oldbalanceOrg': 9000000.0, 'newbalanceOrig': 0.0, 'oldbalanceDest': 0.0, 'newbalanceDest': 0.0}
    
    # Example 2: Small Payment (Likely Low Risk)
    tx2 = {'type': 'PAYMENT', 'amount': 50.0, 'oldbalanceOrg': 1000.0, 'newbalanceOrig': 950.0, 'oldbalanceDest': 0.0, 'newbalanceDest': 0.0}
    
    # Example 3: Mid-size Cash Out
    tx3 = {'type': 'CASH_OUT', 'amount': 150000.0, 'oldbalanceOrg': 200000.0, 'newbalanceOrig': 50000.0, 'oldbalanceDest': 100.0, 'newbalanceDest': 150100.0}

    for i, tx in enumerate([tx1, tx2, tx3], 1):
        res = predictor.predict_and_score(tx)
        print(f"Transaction {i} Result: {res}")