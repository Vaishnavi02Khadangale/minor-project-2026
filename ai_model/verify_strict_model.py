import joblib
import pandas as pd
import os

# Test Case 1: The User's Problem
# HR=111, others perfect.
test_case_anomaly = pd.DataFrame([{
    'heartRate': 100.0, # The boundary requested
    'spo2': 98.0,
    'temperature': 35.3,
    'weight': 217.0,
    'activity': 1.05
}, {
    'heartRate': 111.0, # The original reported value
    'spo2': 98.0,
    'temperature': 35.3,
    'weight': 217.0,
    'activity': 1.05
}, {
    'heartRate': 80.0,  # A perfectly normal case
    'spo2': 98.0,
    'temperature': 35.3,
    'weight': 217.0,
    'activity': 1.05
}])

features = ['heartRate', 'spo2', 'temperature', 'weight', 'activity']
test_case_anomaly = test_case_anomaly[features]

model_file = 'patient_abc_123.joblib'

if os.path.exists(model_file):
    print(f"Testing model: {model_file}")
    model = joblib.load(model_file)
    
    preds = model.predict(test_case_anomaly)
    scores = model.decision_function(test_case_anomaly)
    
    print("\n--- Results ---")
    for i, (pred, score) in enumerate(zip(preds, scores)):
        hr = test_case_anomaly.iloc[i]['heartRate']
        status = "NORMAL" if pred == 1 else "ANOMALY"
        print(f"HR={hr}: {status} (Score={score:.4f})")
else:
    print("Model file not found.")
