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

def verify_personalization():
    # Patient 1: Normal Person (Baseline HR ~75)
    patient_normal = "patient_abc_123"
    
    # Patient 2: Athlete (Baseline HR ~50-120? User said high range is normal)
    # Let's assume the user trained it such that 120 is NORMAL for this athlete.
    patient_athlete = "patient_xyz_789"
    
    # Test Data: High Heart Rate (120 bpm)
    # This should be ANOMALY for Normal Person
    # This should be NORMAL for Athlete
    test_data = {
        "heartRate": 120,
        "spo2": 98,
        "temperature": 37.0,
        "weight": 70.0,
        "activity": 0.5,
        "timestamp": {".sv": "timestamp"}
    }
    
    print(f"\n--- Testing Personalization with HR={test_data['heartRate']} ---")
    
    # 1. Send to Normal Patient
    print(f"Sending to {patient_normal} (Normal Person)...")
    ref_normal = db.reference(f"/patients/{patient_normal}/vitals")
    ref_normal.update(test_data)
    
    # 2. Send to Athlete Patient
    print(f"Sending to {patient_athlete} (Athlete)...")
    ref_athlete = db.reference(f"/patients/{patient_athlete}/vitals")
    ref_athlete.update(test_data)
    
    print("Waiting 5s for Cloud Functions...")
    time.sleep(5)
    
    # 3. Check Results
    snap_normal = ref_normal.get()
    snap_athlete = ref_athlete.get()
    
    print(f"\nResults:")
    print(f"{patient_normal} Status: {snap_normal.get('status')} (Expected: Anomaly)")
    print(f"{patient_athlete} Status: {snap_athlete.get('status')} (Expected: Normal)")
    
    if snap_normal.get('status') == "Anomaly" and snap_athlete.get('status') == "Normal":
        print("\nSUCCESS: Personalization verified! The system correctly distinguished between patients.")
    else:
        print("\nFAILURE: Personalization check failed.")
        if snap_normal.get('status') != "Anomaly":
            print(f" - {patient_normal} failed to detect anomaly.")
        if snap_athlete.get('status') != "Normal":
            print(f" - {patient_athlete} falsely detected anomaly.")

if __name__ == "__main__":
    verify_personalization()
