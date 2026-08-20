import sys
import os
sys.path.append(os.path.abspath('.'))
from backend.risk_engine import calculate_risk

def run_tests():
    test_cases = [
        (0.10, 'LOW', 'ALLOW'),
        (0.50, 'MEDIUM', 'REVIEW'),
        (0.82, 'HIGH', 'BLOCK')
    ]

    print("--- Running Functional Tests ---")
    for prob, expected_level, expected_decision in test_cases:
        result = calculate_risk(prob)
        assert result['risk_level'] == expected_level
        assert result['decision'] == expected_decision
        print(f"PASS: Input {prob} -> {result['risk_level']} / {result['decision']}")

    print("
--- Running Validation Tests ---")
    for invalid_val in [-0.1, 1.5, 'string']:
        try:
            calculate_risk(invalid_val)
            print(f"FAIL: {invalid_val} should have raised an error")
        except ValueError as e:
            print(f"PASS: Correctly caught error for {invalid_val}: {e}")
        except Exception as e:
            print(f"PASS: Caught generic error for {invalid_val}: {type(e).__name__}")

if __name__ == '__main__':
    run_tests()