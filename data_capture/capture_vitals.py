"""
capture_vitals.py
=================
Local Data Capture Script — replaces Firebase /history storage.

HOW IT WORKS:
  1. Connects to YOUR Firebase using serviceAccountKey.json
  2. Watches /active_session to know which patient's dashboard is open
  3. Listens to that patient's /vitals node in real-time
  4. Appends EVERY new reading to a local JSON file AND CSV file:
       data_capture/patient_abc_123_vitals.json
       data_capture/patient_abc_123_vitals.csv
       data_capture/patient_xyz_789_vitals.json
       data_capture/patient_xyz_789_vitals.csv

WHY LOCAL FILES:
  - Firebase /history was costing you 40 GB/night due to bandwidth
  - Local files = zero Firebase bandwidth, unlimited storage, zero cost
  - These files can be used to retrain the Isolation Forest model later

HOW TO USE:
  1. Update FIREBASE_DB_URL below with your database URL
  2. Make sure serviceAccountKey.json is in the EDI/ root folder
  3. Run this script BEFORE opening the hardware:
       python data_capture/capture_vitals.py
  4. Keep it running during your demo — it logs everything
  5. Press Ctrl+C to stop

OUTPUT FILES:
  Each patient gets its own .json and .csv file in this folder.
  The CSV is the easiest format for model retraining with pandas.
"""

import json
import csv
import os
import time
import threading
from datetime import datetime
import firebase_admin
from firebase_admin import credentials, db

# =============================================
# CONFIGURATION — UPDATE THESE BEFORE RUNNING
# =============================================
# Path to serviceAccountKey.json (relative to where you run this script)
SERVICE_ACCOUNT_PATH = os.path.join(os.path.dirname(__file__), '..', 'serviceAccountKey.json')

# Your Firebase Realtime Database URL — REPLACE WITH YOUR OWN
FIREBASE_DB_URL = 'https://edi---project-default-rtdb.asia-southeast1.firebasedatabase.app'

# Output folder (same folder as this script)
OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))

# All possible patient IDs to capture (add more if needed)
KNOWN_PATIENTS = ['patient_abc_123', 'patient_xyz_789']
# =============================================

def get_output_paths(patient_id: str):
    """Returns (json_path, csv_path) for a patient."""
    base = os.path.join(OUTPUT_DIR, f'{patient_id}_vitals')
    return base + '.json', base + '.csv'


def load_existing_json(json_path: str) -> list:
    """Load existing records from JSON file, or return empty list."""
    if os.path.exists(json_path):
        try:
            with open(json_path, 'r') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return []
    return []


def append_to_files(patient_id: str, vitals: dict):
    """Append a single vitals reading to both JSON and CSV files."""
    json_path, csv_path = get_output_paths(patient_id)

    # --- Add metadata ---
    record = {
        'captured_at': datetime.now().isoformat(),
        'patient_id': patient_id,
        'heartRate': vitals.get('heartRate', 0),
        'spo2': vitals.get('spo2', 0),
        'temperature': vitals.get('temperature', 0),
        'weight': vitals.get('weight', 0),
        'activity': vitals.get('activity', 0),
        'status': vitals.get('status', 'Unknown'),
        'timestamp': vitals.get('timestamp', 0),
    }

    # --- Append to JSON ---
    records = load_existing_json(json_path)
    records.append(record)
    with open(json_path, 'w') as f:
        json.dump(records, f, indent=2)

    # --- Append to CSV ---
    csv_fields = ['captured_at', 'patient_id', 'heartRate', 'spo2', 'temperature', 'weight', 'activity', 'status', 'timestamp']
    file_exists = os.path.exists(csv_path)
    with open(csv_path, 'a', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=csv_fields)
        if not file_exists:
            writer.writeheader()
        writer.writerow(record)


class VitalsCapturer:
    def __init__(self):
        self.current_patient_id = None
        self.vitals_listener = None
        self.last_timestamp = None
        self.lock = threading.Lock()
        self.total_captured = {p: 0 for p in KNOWN_PATIENTS}

    def on_vitals_change(self, event):
        """Called whenever /patients/{id}/vitals changes in Firebase."""
        with self.lock:
            if not self.current_patient_id:
                return
            vitals = event.data
            if not vitals or not isinstance(vitals, dict):
                return
            # Deduplicate: skip if same timestamp as last reading
            ts = vitals.get('timestamp')
            if ts == self.last_timestamp:
                return
            self.last_timestamp = ts

            append_to_files(self.current_patient_id, vitals)
            self.total_captured[self.current_patient_id] = self.total_captured.get(self.current_patient_id, 0) + 1

            hr = vitals.get('heartRate', '?')
            spo2 = vitals.get('spo2', '?')
            temp = vitals.get('temperature', '?')
            status = vitals.get('status', '?')
            count = self.total_captured[self.current_patient_id]
            print(f"  [{datetime.now().strftime('%H:%M:%S')}] {self.current_patient_id} | "
                  f"HR:{hr} SpO2:{spo2} Temp:{temp} Status:{status} | "
                  f"Total saved: {count}")

    def switch_patient(self, new_patient_id: str | None):
        """Switch the vitals listener to a different patient."""
        with self.lock:
            if new_patient_id == self.current_patient_id:
                return

            # Stop old listener
            if self.vitals_listener:
                self.vitals_listener.close()
                self.vitals_listener = None
                print(f"  Stopped listening to: {self.current_patient_id}")

            self.current_patient_id = new_patient_id
            self.last_timestamp = None

            if new_patient_id:
                # Start new listener
                vitals_ref = db.reference(f'/patients/{new_patient_id}/vitals')
                self.vitals_listener = vitals_ref.listen(self.on_vitals_change)
                json_path, csv_path = get_output_paths(new_patient_id)
                print(f"\n  Now listening to: {new_patient_id}")
                print(f"  Saving to: {json_path}")
                print(f"  Saving to: {csv_path}")
            else:
                print("\n  No active dashboard. Waiting...")


def main():
    print("=" * 60)
    print("  Digital Nurse — Local Vitals Capture Script")
    print("=" * 60)
    print(f"  Firebase DB : {FIREBASE_DB_URL}")
    print(f"  Output Dir  : {OUTPUT_DIR}")
    print("  Press Ctrl+C to stop.\n")

    # Initialize Firebase Admin SDK
    if not firebase_admin._apps:
        cred = credentials.Certificate(SERVICE_ACCOUNT_PATH)
        firebase_admin.initialize_app(cred, {'databaseURL': FIREBASE_DB_URL})
        print("  Firebase connected.\n")

    capturer = VitalsCapturer()
    current_session = None

    # Poll /active_session every 3 seconds to detect patient switches
    print("  Watching /active_session for patient changes...\n")
    try:
        while True:
            try:
                session = db.reference('/active_session').get()
                new_patient = session.get('patientId') if session else None
            except Exception as e:
                print(f"  [ERROR] Could not read active_session: {e}")
                new_patient = current_session

            if new_patient != current_session:
                current_session = new_patient
                capturer.switch_patient(new_patient)

            time.sleep(3)

    except KeyboardInterrupt:
        print("\n\n  Capture stopped by user.")
        if capturer.vitals_listener:
            capturer.vitals_listener.close()

        print("\n  Summary of records captured:")
        for pid in KNOWN_PATIENTS:
            count = capturer.total_captured.get(pid, 0)
            json_path, csv_path = get_output_paths(pid)
            if count > 0:
                print(f"    {pid}: {count} readings")
                print(f"      JSON: {json_path}")
                print(f"      CSV:  {csv_path}")
        print("\n  Use these CSV files with ai_model/train_model.py to retrain.\n")


if __name__ == '__main__':
    main()
