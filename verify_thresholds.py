import json
import firebase_admin
from firebase_admin import credentials, db
import time

# Initialize Firebase
if not firebase_admin._apps:
    cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred, {
        'databaseURL': 'https://edi---project-default-rtdb.asia-southeast1.firebasedatabase.app'
    })

def verify_thresholds():
    patient_id = "patient_abc_123"
    ref = db.reference(f"/patients/{patient_id}/vitals")
    
    # 1. Test Low IV Threshold
    print("\n--- Testing Low IV Threshold (Weight < 50) ---")
    data_low_iv = {
        "heartRate": 75,
        "spo2": 98,
        "temperature": 36.5,
        "weight": 40.0, # Below 50
        "activity": 0.5,
        "timestamp": {".sv": "timestamp"}
    }
    ref.update(data_low_iv)
    print("Pushed Low IV data. Waiting 5s...")
    time.sleep(5)
    
    snapshot = ref.get()
    print(f"Status: {snapshot.get('status')}")
    print(f"Reason: {snapshot.get('anomalyReason')}")
    
    if snapshot.get('status') == "Anomaly" and "Low IV" in snapshot.get('anomalyReason', ""):
        print("SUCCESS: Low IV detected.")
    else:
        print("FAILURE: Low IV not detected.")

    # 2. Test Fall Detection Threshold
    print("\n--- Testing Fall Detection Threshold (Activity > 1.4) ---")
    data_fall = {
        "heartRate": 110,
        "spo2": 95,
        "temperature": 37.0,
        "weight": 500.0,
        "activity": 1.8, # Above 1.4
        "timestamp": {".sv": "timestamp"}
    }
    ref.update(data_fall)
    print("Pushed Fall data. Waiting 5s...")
    time.sleep(5)
    
    snapshot = ref.get()
    print(f"Status: {snapshot.get('status')}")
    print(f"Reason: {snapshot.get('anomalyReason')}")
    
    if snapshot.get('status') == "Anomaly" and "Fall Detected" in snapshot.get('anomalyReason', ""):
        print("SUCCESS: Fall detected.")
    else:
        print("FAILURE: Fall not detected.")

if __name__ == "__main__":
    verify_thresholds()
