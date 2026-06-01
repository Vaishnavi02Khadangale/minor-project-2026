from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
import pandas as pd
import random
import time

# --- Generate Synthetic Data (Same as generate_patient1_data.py) ---
data = []
for _ in range(5000):
    record = {
        "heartRate": random.uniform(60, 100),
        "spo2": random.uniform(95, 100),
        "temperature": random.uniform(34.5, 37.0),
        "weight": random.uniform(50.0, 1000.0),
        "activity": random.uniform(0.85, 1.30)
    }
    data.append(record)
    
df = pd.DataFrame(data)
features = ["heartRate", "spo2", "temperature", "weight", "activity"]
X_train = df[features]

# --- Test Point (The False Negative) ---
test_point = pd.DataFrame([{
    "heartRate": 90.0,
    "spo2": 98.0,
    "temperature": 39.9, # Anomaly
    "weight": 174.9,
    "activity": 1.07
}])[features]

print(f"Test Point:\n{test_point.iloc[0].to_dict()}")

# --- Tune Contamination ---
contaminations = [0.001, 0.01, 0.02, 0.03, 0.04, 0.05, 0.1]

print("\n--- Tuning Contamination ---")
for c in contaminations:
    print(f"Testing contamination={c}...")
    pipeline = Pipeline([
        ('scaler', StandardScaler()),
        ('iso_forest', IsolationForest(contamination=c, max_samples=len(X_train), random_state=42))
    ])
    pipeline.fit(X_train)
    
    score = pipeline.decision_function(test_point)[0]
    pred = pipeline.predict(test_point)[0]
    
    status = "ANOMALY (PASS)" if pred == -1 else "NORMAL (FAIL)"
    print(f"  -> Score: {score:.5f} | Prediction: {pred} -> {status}")
    
    if pred == -1:
        print(f"  *** FOUND OPTIMAL CONTAMINATION: {c} or higher ***")
        break
