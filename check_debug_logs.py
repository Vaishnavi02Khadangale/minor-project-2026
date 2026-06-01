import firebase_admin
from firebase_admin import credentials, db
import json

# Initialize Firebase
if not firebase_admin._apps:
    cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred, {
        'databaseURL': 'https://edi---project-default-rtdb.asia-southeast1.firebasedatabase.app'
    })

def check_debug_logs():
    patient_id = "patient_xyz_789"
    ref = db.reference(f"/patients/{patient_id}/debug_log")
    
    logs = ref.get()
    if logs:
        print(json.dumps(logs, indent=2))
    else:
        print("No debug logs found.")

if __name__ == "__main__":
    check_debug_logs()
