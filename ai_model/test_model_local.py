import joblib
import pandas as pd
import numpy as np

def test_local_model():
    model_path = "patient_xyz_789.joblib"
    try:
        model = joblib.load(model_path)
        print(f"Loaded model from {model_path}")
    except Exception as e:
        print(f"Failed to load model: {e}")
        return

    # Test Data: High Heart Rate (120 bpm)
    # Features: ["heartRate", "spo2", "temperature", "weight", "activity"]
    features = ["heartRate", "spo2", "temperature", "weight", "activity"]
    test_data = {
        "heartRate": [120],
        "spo2": [98],
        "temperature": [37.0],
        "weight": [70.0],
        "activity": [0.5]
    }
    df = pd.DataFrame(test_data)
    
    # print(f"Testing with data:\n{df}")
    
    prediction = model.predict(df)[0]
    print(f"Prediction: {prediction} (1=Normal, -1=Anomaly)")

if __name__ == "__main__":
    test_local_model()
