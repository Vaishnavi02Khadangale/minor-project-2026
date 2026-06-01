"""
MediSense AI — Flask Backend (Replaces Firebase Cloud Functions)
================================================================
Runs on EC2. Listens to Firebase RTDB for vitals changes,
runs Isolation Forest ML predictions, writes status back,
and sends Twilio SMS alerts on anomaly transitions.
"""
import os, json, time, threading
import numpy as np
import pandas as pd
import joblib
import firebase_admin
from firebase_admin import credentials, db
from flask import Flask, jsonify
from flask_cors import CORS

# ── Config ────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SERVICE_KEY = os.path.join(BASE_DIR, 'serviceAccountKey.json')
FIREBASE_DB_URL = 'https://minor-project-0000-default-rtdb.asia-southeast1.firebasedatabase.app'
KNOWN_PATIENTS = ['patient_abc_123', 'patient_xyz_789']

# Set these environment variables in production
TWILIO_SID   = os.environ.get('TWILIO_SID')
TWILIO_TOKEN = os.environ.get('TWILIO_TOKEN')
TWILIO_PHONE = os.environ.get('TWILIO_PHONE')

# ── Flask App ─────────────────────────────────────────────────
app = Flask(__name__)
CORS(app)

# ── Firebase Init ─────────────────────────────────────────────
cred = credentials.Certificate(SERVICE_KEY)
firebase_admin.initialize_app(cred, {'databaseURL': FIREBASE_DB_URL})

# ── Model Cache ───────────────────────────────────────────────
_model_cache = {}
MODELS_DIR = os.path.join(BASE_DIR, 'models')

def load_model(patient_id):
    if patient_id in _model_cache:
        return _model_cache[patient_id]
    model_path = os.path.join(MODELS_DIR, f'{patient_id}.joblib')
    if os.path.exists(model_path):
        _model_cache[patient_id] = joblib.load(model_path)
        print(f"✅ Model loaded: {patient_id}")
        return _model_cache[patient_id]
    print(f"⚠️ No model found for {patient_id}")
    return None

# ── Helper: get feature value with aliases ────────────────────
def get_fv(data, key, aliases, default=0.0):
    if key in data: return float(data[key])
    for a in aliases:
        if a in data: return float(data[a])
    return float(default)

# ── Core ML Prediction Logic (same as Cloud Function) ─────────
def process_vitals(patient_id, vitals):
    """Hybrid rule + ML prediction — identical to original Cloud Function."""
    if not vitals or not isinstance(vitals, dict):
        return

    # Extract features
    inp = {
        'heartRate':   get_fv(vitals, 'heartRate', ['hr', 'bpm']),
        'spo2':        get_fv(vitals, 'spo2', ['oxygen', 'O2']),
        'temperature': get_fv(vitals, 'temperature', ['temp', 'body_temp']),
        'weight':      get_fv(vitals, 'weight', ['iv_level', 'IV', 'grams', 'load_cell']),
        'activity':    get_fv(vitals, 'activity', ['motion', 'gyro']),
    }

    # ── RULE-BASED CHECKS (strict ranges) ──
    t, w, a = inp['temperature'], inp['weight'], inp['activity']
    rule_reason = ""
    if not (34.5 <= t <= 37.0):
        rule_reason = f"Temperature {t} out of range (34.5-37.0)"
    elif not (50.0 <= w <= 1000.0):
        rule_reason = f"Weight {w} out of range (50-1000)"
    elif not (0.85 <= a <= 1.30):
        rule_reason = f"Activity {a} out of range (0.85-1.30)"

    if rule_reason:
        status = "Anomaly"
        print(f"🤖 RULE: {patient_id} → ANOMALY ({rule_reason})")
        current = vitals.get('status')
        if current != status:
            db.reference(f'/patients/{patient_id}/vitals/status').set(status)
            db.reference(f'/patients/{patient_id}/vitals/anomalyReason').set(rule_reason)
            send_sms_alert(patient_id)
        return

    # ── ML PREDICTION ──
    model = load_model(patient_id)
    if not model:
        print(f"⚠️ No model for {patient_id}, skipping ML")
        return

    feature_order = ['heartRate', 'spo2', 'temperature', 'weight', 'activity']
    df = pd.DataFrame([inp])[feature_order]
    prediction = model.predict(df)  # -1 = Anomaly, 1 = Normal

    status = "Anomaly" if prediction[0] == -1 else "Normal"
    print(f"🤖 ML: {patient_id} → {status} (pred={prediction[0]})")

    current = vitals.get('status')
    if current != status:
        db.reference(f'/patients/{patient_id}/vitals/status').set(status)
        if status == "Anomaly":
            db.reference(f'/patients/{patient_id}/vitals/anomalyReason').set("ML model detected anomaly")
            send_sms_alert(patient_id)

# ── Twilio SMS Alert ──────────────────────────────────────────
def send_sms_alert(patient_id):
    try:
        from twilio.rest import Client
        patient_data = db.reference(f'/patients/{patient_id}').get()
        if not patient_data:
            return
        caregivers = patient_data.get('caregivers', {})
        patient_name = patient_data.get('profile', {}).get('name', 'Patient')
        client = Client(TWILIO_SID, TWILIO_TOKEN)
        msg = f"URGENT: ML Model detected anomaly for {patient_name}."
        for name, phone in caregivers.items():
            try:
                client.messages.create(body=msg, from_=TWILIO_PHONE, to=phone)
                print(f"📱 SMS sent to {name} ({phone})")
            except Exception as e:
                print(f"SMS failed to {name}: {e}")
    except Exception as e:
        print(f"Twilio error: {e}")

# ── Firebase RTDB Listener ────────────────────────────────────
_last_timestamps = {}

def start_vitals_listener(patient_id):
    """Listen for changes on /patients/{id}/vitals in real-time."""
    def on_change(event):
        vitals = event.data
        if not vitals or not isinstance(vitals, dict):
            return
        # Deduplicate: skip if same data (prevent infinite loops)
        ts = vitals.get('timestamp')
        if ts == _last_timestamps.get(patient_id):
            return
        # Skip if only status changed (our own write)
        sensor_keys = ['heartRate', 'spo2', 'temperature', 'weight', 'activity']
        has_sensor = any(k in vitals for k in sensor_keys)
        if not has_sensor:
            return
        _last_timestamps[patient_id] = ts
        try:
            process_vitals(patient_id, vitals)
        except Exception as e:
            print(f"❌ Error processing {patient_id}: {e}")

    ref = db.reference(f'/patients/{patient_id}/vitals')
    ref.listen(on_change)
    print(f"👂 Listening: /patients/{patient_id}/vitals")

def start_all_listeners():
    """Start listeners for all known patients in background threads."""
    for pid in KNOWN_PATIENTS:
        load_model(pid)  # Pre-load models
    for pid in KNOWN_PATIENTS:
        t = threading.Thread(target=start_vitals_listener, args=(pid,), daemon=True)
        t.start()
    print(f"✅ All {len(KNOWN_PATIENTS)} listeners active")

# ── Flask Routes ──────────────────────────────────────────────
@app.route('/api/health')
def health():
    return jsonify({
        'status': 'ok',
        'service': 'medisense-ai',
        'patients': KNOWN_PATIENTS,
        'models_loaded': list(_model_cache.keys()),
    })

@app.route('/api/patients')
def get_patients():
    data = db.reference('/patients').get()
    if not data:
        return jsonify([])
    patients = []
    for pid, pdata in data.items():
        patients.append({
            'id': pid,
            'name': pdata.get('profile', {}).get('name', 'Unknown'),
            'status': pdata.get('vitals', {}).get('status', 'Unknown'),
        })
    return jsonify(patients)

@app.route('/api/set_admin/<email>')
def set_admin(email):
    """Quick helper to set admin role on a Firebase user."""
    try:
        from firebase_admin import auth as fb_auth
        user = fb_auth.get_user_by_email(email)
        fb_auth.set_custom_user_claims(user.uid, {'role': 'admin'})
        return jsonify({'success': True, 'message': f'{email} is now admin'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# ── Auto-start listeners on import (works with gunicorn) ──────
_listeners_started = False

def ensure_listeners():
    global _listeners_started
    if not _listeners_started:
        _listeners_started = True
        start_all_listeners()

# Start listeners when module is first loaded by gunicorn worker
ensure_listeners()

# ── Main ──────────────────────────────────────────────────────
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5003))
    print(f"🚀 MediSense API on http://0.0.0.0:{port}")
    app.run(host='0.0.0.0', port=port, debug=False)

