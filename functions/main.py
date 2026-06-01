# functions/main.py

import firebase_admin
from firebase_admin import credentials, storage, db
from firebase_functions import db_fn, params

from twilio.rest import Client
import pandas as pd
import joblib
import numpy as np
import os
import tempfile

# Initialize Firebase Admin SDK
try:
    firebase_admin.initialize_app(options={
        'databaseURL': 'https://edi---project-default-rtdb.asia-southeast1.firebasedatabase.app'
    })
except ValueError:
    pass # App already initialized

# ---------------------------------------------------------
# MODULE-LEVEL MODEL CACHE
# Lives OUTSIDE all functions so it persists between calls
# on the same warm Cloud Function container instance.
# On a cold start (new container), it re-downloads once.
# This eliminates the 1.1 MB download every 5 seconds.
# ---------------------------------------------------------
_model_cache = {}

# ---------------------------------------------------------
# HELPER: Smart Data Mapper
# (Required to map 'iv_level' -> 'weight', etc.)
# ---------------------------------------------------------
def get_feature_value(data, primary_key, aliases, default=0.0):
    if primary_key in data:
        return float(data[primary_key])
    for alias in aliases:
        if alias in data:
            return float(data[alias])
    return float(default)

# ---------------------------------------------------------
# FUNCTION 1: The Sentry (Pure ML Model)
# ---------------------------------------------------------
@db_fn.on_value_written(
    reference="/patients/{patientId}/vitals",
    region="asia-southeast1",
    instance="edi---project-default-rtdb",
    secrets=["TWILIO_SID", "TWILIO_TOKEN", "TWILIO_PHONE"]
)
def on_new_vitals(event: db_fn.Event[db_fn.Change]) -> None:
    """
    STRICT ML VERSION:
    1. Downloads the model.
    2. Predicts using ONLY the model.
    3. If model fails/missing -> Logs Error & STOPS (No fallback).
    """
    patient_id = event.params['patientId']
    
    # 1. Get Data & Handle Deletions
    vitals = event.data.after
    if not vitals:
        print("No data (deletion).")
        return

    # --- INFINITE LOOP PREVENTION ---
    vitals_before = event.data.before
    if vitals_before:
        sensor_keys = ['heartRate', 'spo2', 'temperature', 'weight', 'activity', 'iv_level', 'IV']
        is_same_data = True
        for k in sensor_keys:
            if vitals.get(k) != vitals_before.get(k):
                is_same_data = False
                break
        
        if is_same_data and "status" in vitals:
            print("Loop Prevention: Sensor data unchanged. Stopping.")
            return

    print(f"DEBUG: Processing vitals for {patient_id}")

    # 2. Archive to History — REMOVED
    # History is now captured locally via data_capture/capture_vitals.py
    # This was the cause of explosive Firebase bandwidth usage.
    # Do NOT restore this block.

    # 3. PREPARE DATA FOR MODEL
    # Map incoming JSON keys to the exact 5 features the model needs
    feature_order = ['heartRate', 'spo2', 'temperature', 'weight', 'activity']
    
    input_values = {}
    input_values['heartRate'] = get_feature_value(vitals, 'heartRate', ['hr', 'bpm'])
    input_values['spo2'] = get_feature_value(vitals, 'spo2', ['oxygen', 'O2'])
    input_values['temperature'] = get_feature_value(vitals, 'temperature', ['temp', 'body_temp'])
    input_values['weight'] = get_feature_value(vitals, 'weight', ['iv_level', 'IV', 'grams', 'load_cell']) 
    input_values['activity'] = get_feature_value(vitals, 'activity', ['motion', 'gyro'])

    print(f"DEBUG: Input Features -> {input_values}")

    # --- HYBRID LOGIC: STRICT RULE ENFORCEMENT ---
    # User requested strict ranges for these 3 sensors.
    # If out of bounds, we flag anomaly IMMEDIATELY without asking ML.
    # Temp: 34.5 - 37.0
    # Weight: 50 - 1000
    # Activity: 0.85 - 1.30
    
    is_rule_anomaly = False
    rule_reason = ""
    
    t = input_values['temperature']
    w = input_values['weight']
    a = input_values['activity']
    
    if not (34.5 <= t <= 37.0):
        is_rule_anomaly = True
        rule_reason = f"Temperature {t} out of range (34.5-37.0)"
    elif not (50.0 <= w <= 1000.0):
        is_rule_anomaly = True
        rule_reason = f"Weight {w} out of range (50-1000)"
    elif not (0.85 <= a <= 1.30):
        is_rule_anomaly = True
        rule_reason = f"Activity {a} out of range (0.85-1.30)"
        
    if is_rule_anomaly:
        print(f"🤖 RULE DECISION: ANOMALY ({rule_reason})")
        status = "Anomaly"
        
        # Update DB and Return (Skip ML)
        current_status = vitals.get("status")
        if current_status != status:
            print(f"Updating Status: {current_status} -> {status}")
            db.reference(f"/patients/{patient_id}/vitals/status").set(status)
            if rule_reason:
                db.reference(f"/patients/{patient_id}/vitals/anomalyReason").set(rule_reason)
        else:
            print("Status unchanged (Anomaly).")
        return

    # 4. LOAD MODEL & PREDICT (Strict Mode, with Cache)
    # _model_cache is a module-level dict — persists across calls on the same
    # container instance. Only downloads on first call (cold start).
    model = None
    try:
        # Define Bucket & Filename
        bucket_name = "edi---project.firebasestorage.app"
        model_name = f"{patient_id}.joblib"

        if patient_id not in _model_cache:
            # --- COLD PATH: First call for this patient on this container ---
            print(f"Cache MISS for {patient_id}. Downloading model...")
            bucket = storage.bucket(bucket_name)
            blob = bucket.blob(model_name)

            # Check if model exists
            if not blob.exists():
                print(f"❌ CRITICAL ERROR: Model file '{model_name}' NOT FOUND in '{bucket_name}'.")
                print("Aborting prediction. No fallback rules applied.")
                return # STOP HERE

            # Download Model once and store in module-level cache
            _, temp_local_filename = tempfile.mkstemp()
            blob.download_to_filename(temp_local_filename)
            _model_cache[patient_id] = joblib.load(temp_local_filename)
            os.remove(temp_local_filename) # Cleanup temp file
            print(f"✅ Model downloaded and cached for {patient_id}.")
        else:
            # --- WARM PATH: Model already in memory, zero bandwidth ---
            print(f"Cache HIT for {patient_id}. Skipping download.")

        model = _model_cache[patient_id]
        print("✅ SUCCESS: AI Model ready.")

        # Run Prediction
        df = pd.DataFrame([input_values])
        df = df[feature_order] # Ensure strict column order
        
        prediction = model.predict(df) # -1 = Anomaly, 1 = Normal
        
        if prediction[0] == -1:
            status = "Anomaly"
            print("🤖 AI DECISION: ANOMALY (-1)")
        else:
            status = "Normal"
            print("🤖 AI DECISION: Normal (1)")

        # 5. Update Database
        # This only happens if the lines above succeeded without error
        current_status = vitals.get("status")
        if current_status != status:
            print(f"Updating Status: {current_status} -> {status}")
            db.reference(f"/patients/{patient_id}/vitals/status").set(status)
        else:
            print("Status unchanged.")

    except Exception as e:
        print(f"❌ EXECUTION FAILED: {e}")
        print("Since hardcoded rules are disabled, the status was NOT updated.")


# ---------------------------------------------------------
# FUNCTION 2: The Alerter (Twilio SMS)
# ---------------------------------------------------------
@db_fn.on_value_written(
    reference="/patients/{patientId}/vitals/status",
    region="asia-southeast1",
    instance="edi---project-default-rtdb",
    secrets=["TWILIO_SID", "TWILIO_TOKEN", "TWILIO_PHONE"]
)
def on_anomaly_detected(event: db_fn.Event[db_fn.Change]) -> None:
    patient_id = event.params['patientId']
    status_after = event.data.after
    status_before = event.data.before

    # Only Alert on Transition to Anomaly
    if status_after == "Anomaly" and status_before != "Anomaly":
        print(f"🚨 CRITICAL ALERT for {patient_id}")
        
        try:
            TWILIO_SID = os.environ.get("TWILIO_SID")
            TWILIO_TOKEN = os.environ.get("TWILIO_TOKEN")
            TWILIO_PHONE = os.environ.get("TWILIO_PHONE")
            
            if not all([TWILIO_SID, TWILIO_TOKEN, TWILIO_PHONE]):
                print("Missing Twilio Secrets")
                return

            patient_ref = db.reference(f"/patients/{patient_id}")
            patient_data = patient_ref.get()
            caregivers = patient_data.get("caregivers", {})
            patient_name = patient_data.get("profile", {}).get("name", "Patient")

            client = Client(TWILIO_SID, TWILIO_TOKEN)
            msg_body = f"URGENT: ML Model detected anomaly for {patient_name}."

            for name, phone in caregivers.items():
                try:
                    client.messages.create(body=msg_body, from_=TWILIO_PHONE, to=phone)
                    print(f"SMS sent to {name}")
                except Exception as e:
                    print(f"SMS Failed to {name}: {e}")
                    
        except Exception as e:
            print(f"Twilio Error: {e}")