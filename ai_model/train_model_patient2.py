import pandas as pd
import joblib
from sklearn.ensemble import IsolationForest
import json

print("--- AI Model Training Script (Patient 2 - XYZ) ---")

# --- Configuration ---
INPUT_FILE = "patient_xyz_789_history.json" 
PATIENT_ID = "patient_xyz_789" 
OUTPUT_MODEL_FILE = f"{PATIENT_ID}.joblib"
FEATURES = ["heartRate", "spo2", "temperature", "weight", "activity"]

# 1. Load the data
print(f"Loading data from {INPUT_FILE}...")
try:
    with open(INPUT_FILE) as f:
        data_dict = json.load(f)
    
    df = pd.DataFrame.from_dict(data_dict, orient='index')
    df = df.reset_index(drop=True)

except Exception as e:
    print(f"Error loading data: {e}")
    exit()

print(f"Successfully loaded {len(df)} data points.")

# 3. Prepare data
X_train = df[FEATURES]
X_train = X_train.dropna() 
X_train = X_train.fillna(X_train.mean())

print(f"Training on {len(X_train)} cleaned data points.")

from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

# 4. Train with Pipeline
print("Training Pipeline (Scaler + IsolationForest)...")
# Contamination=0.1
model = Pipeline([
    ('scaler', StandardScaler()),
    ('iso_forest', IsolationForest(contamination=0.1, max_samples=len(X_train), random_state=42))
])
model.fit(X_train)

# 5. Save
print(f"Training complete. Saving model as '{OUTPUT_MODEL_FILE}'...")
joblib.dump(model, OUTPUT_MODEL_FILE)

print("--- Success! ---")
print(f"Your personalized model '{OUTPUT_MODEL_FILE}' is ready.")
print("Go to your Firebase Console -> Storage and upload this file.")

