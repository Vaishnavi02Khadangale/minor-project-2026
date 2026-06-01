# data_capture/ — Local Patient Vitals Storage

This folder replaces the Firebase `/history` node.  
All vitals data is saved locally here during a demo session.

---

## Files Created Automatically

| File | Description |
|---|---|
| `patient_abc_123_vitals.json` | All vitals for Patient 1 (JSON array) |
| `patient_abc_123_vitals.csv` | Same, CSV format (best for ML retraining) |
| `patient_xyz_789_vitals.json` | All vitals for Patient 2 (JSON array) |
| `patient_xyz_789_vitals.csv` | Same, CSV format |

---

## How to Run

```bash
# From the EDI/ root folder:
cd "EDI 8-12-25 final vk 14-05-26\EDI"
python data_capture/capture_vitals.py
```

**Keep this running during your demo.** It will:
1. Watch Firebase `/active_session` every 3 seconds
2. When a patient dashboard is opened → start listening to that patient's vitals
3. Save every reading to the correct local file
4. When dashboard switches patients → automatically switch file

---

## Using Data for Model Retraining

```python
import pandas as pd
from sklearn.ensemble import IsolationForest
import joblib

# Load the captured data
df = pd.read_csv('data_capture/patient_abc_123_vitals.csv')

# Select features (same 5 the model uses)
features = ['heartRate', 'spo2', 'temperature', 'weight', 'activity']
X = df[features].dropna()

# Retrain
model = IsolationForest(contamination=0.05, random_state=42)
model.fit(X)

# Save new model
joblib.dump(model, 'patient_abc_123.joblib')
print("Model retrained and saved!")
```

---

## Why This Approach?

| Old Approach | New Approach |
|---|---|
| Store history in Firebase `/history` | Store history locally in this folder |
| 40 GB bandwidth / night | ~0 MB bandwidth for history |
| ₹4,000 bill | ₹0 for history storage |
| Data lost if Firebase cleaned | Data permanently on your laptop |
| Grows forever in cloud | Easy to manage locally |
