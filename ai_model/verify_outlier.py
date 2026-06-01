import joblib
import pandas as pd
import numpy as np

# Load the model
try:
    model = joblib.load("patient_abc_123.joblib")
    print("Model loaded successfully.")
except Exception as e:
    print(f"Error loading model: {e}")
    exit()

# Define the features (Order matters!)
# features = ["heartRate", "spo2", "temperature", "weight", "activity"]
features = ["heartRate", "spo2", "temperature", "weight", "activity"]

# The point user reported as "Normal" (False Negative)
# HR 90, SpO2 98, Temp 39.9, Weight 174.9, Activity 1.07
test_point = {
    "heartRate": 90.0,
    "spo2": 98.0,
    "temperature": 39.9, # THIS SHOULD BE AN ANOMALY
    "weight": 174.9,
    "activity": 1.07
}

df = pd.DataFrame([test_point])
df = df[features]

print(f"Testing Point: {test_point}")

# Predict
prediction = model.predict(df)
decision_function = model.decision_function(df)

print(f"Prediction: {prediction[0]} (-1 = Anomaly, 1 = Normal)")
print(f"Anomaly Score: {decision_function[0]} (Lower is more anomalous)")

if prediction[0] == 1:
    print("RESULT: FAILED. Model thinks 39.9C is NORMAL.")
else:
    print("RESULT: PASSED. Model correctly identifies 39.9C as ANOMALY.")
