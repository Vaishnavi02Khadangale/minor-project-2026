import json
import random
import time

# Configuration
OUTPUT_FILE = "history.json" # For patient_abc_123
NUM_RECORDS = 5000

# Patient 1 Baseline (Normal/Standard)
# Heart Rate: 60-100 (Avg 75)
# SpO2: > 95
# Temp: 34.5 - 37.0
# Weight: 50 - 1000 g
# Activity: 0.85 - 1.30
def generate_record():
    return {
        "heartRate": random.uniform(60, 100), # Normal Range
        "spo2": random.uniform(95, 100),      # Normal Range
        "temperature": random.uniform(34.5, 37.0),
        "weight": random.uniform(50.0, 1000.0),
        "activity": random.uniform(0.85, 1.30),
        "timestamp": int(time.time() * 1000) - random.randint(0, 1000000)
    }

data = {}
for i in range(NUM_RECORDS):
    push_id = f"mock_history_{i}"
    data[push_id] = generate_record()

with open(OUTPUT_FILE, "w") as f:
    json.dump(data, f, indent=2)

print(f"Generated {NUM_RECORDS} records for patient_abc_123 in {OUTPUT_FILE}")
print("Temp: 34.5-37.0 | Weight: 60-1000g | Activity: 0.85-1.35")
