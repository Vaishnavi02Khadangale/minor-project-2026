import joblib
import numpy as np

print("--- AI Model Test Script ---")

# 1. Load the model you just trained
try:
    model = joblib.load('patient_model.joblib')
    print("Successfully loaded 'patient_model.joblib'")
except Exception as e:
    print(f"Error loading model: {e}")
    exit()

# 2. Define our features (must be in the same order as training)
# Features: ['heartRate', 'spO2', 'temperature']

# 3. Create a "Normal" data point
# This data is very similar to your training data
normal_data = np.array([[76, 98, 37.0]])
prediction_normal = model.predict(normal_data)

print(f"\nTesting with NORMAL data: {normal_data}")
print(f"Prediction: {prediction_normal[0]}")

if prediction_normal[0] == 1:
    print("Result: CORRECT (Model predicted Normal)")
else:
    print("Result: FAILED (Model predicted Anomaly)")

# 4. Create an "Anomaly" data point
# This data is very different (SpO2 is dangerously low)
anomaly_data = np.array([[80, 85, 36.8]])
prediction_anomaly = model.predict(anomaly_data)

print(f"\nTesting with ANOMALY data: {anomaly_data}")
print(f"Prediction: {prediction_anomaly[0]}")

if prediction_anomaly[0] == -1:
    print("Result: CORRECT (Model predicted Anomaly)")
else:
    print("Result: FAILED (Model predicted Normal)")

print("\n--- Test Complete ---")