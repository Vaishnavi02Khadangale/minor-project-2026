import json
import random
import time

# Configuration
OUTPUT_FILE = "patient_xyz_789_history.json"
NUM_RECORDS = 5000

# Patient 2 Baseline (High Heart Rate - e.g., Tachycardia or Athlete under load)
# Using similar normal ranges for sensors but higher HR
def generate_record():
    return {
        "heartRate": random.uniform(80, 120), # Tachycardia Baseline
        "spo2": random.uniform(95, 100),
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

print(f"Generated {NUM_RECORDS} records for patient_xyz_789 in {OUTPUT_FILE}")
print("Baseline Heart Rate: ~110 bpm")
