import json
import random
import os

# Configuration for "Patient 1" (Strict Heart Rate)
# User wants 100 to be an ANOMALY.
# So we generate training data strictly BELOW that.
NUM_SAMPLES = 5000
OUTPUT_FILE = "history.json"

ranges = {
    "heartRate": (60.0, 90.0),    # Tuned: 60-90 makes 100 a clear outlier (+10 deviation)
    "spo2": (95.0, 100.0),        # High SpO2 is normal
    "temperature": (34.5, 37.0),  # Standard body temp
    "weight": (50.0, 1000.0),     # Broad weight range
    "activity": (0.85, 1.30)      # Normal motion index
}

print(f"Generating {NUM_SAMPLES} records with strict HR (60-95)...")

data = {}
for i in range(NUM_SAMPLES):
    record = {
        "heartRate": random.uniform(*ranges["heartRate"]),
        "spo2": random.uniform(*ranges["spo2"]),
        "temperature": random.uniform(*ranges["temperature"]),
        "weight": random.uniform(*ranges["weight"]),
        "activity": random.uniform(*ranges["activity"]),
        "timestamp": 1765150000000 + (i * 1000) # Fake timestamp
    }
    data[f"mock_history_{i}"] = record

# Overwrite the existing history.json
with open(OUTPUT_FILE, 'w') as f:
    json.dump(data, f, indent=2)

print(f"Successfully saved to {OUTPUT_FILE}")
