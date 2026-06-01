import pandas as pd
import joblib
from sklearn.ensemble import IsolationForest
import json

print("--- AI Model Training Script (v2 - 5 Sensors) ---")

# --- Configuration ---
# This is the file you export from your Firebase /history node
INPUT_FILE = "history.json" 
# This is the patient ID from your Firebase path
PATIENT_ID = "patient_abc_123" 
# The output filename will be based on the patient ID
OUTPUT_MODEL_FILE = f"{PATIENT_ID}.joblib"
# These are the 5 features your hardware is sending
FEATURES = ["heartRate", "spo2", "temperature", "weight", "activity"]

# 1. Load the REAL training data exported from Firebase
print(f"Loading data from {INPUT_FILE}...")
try:
    # Firebase history export is a dictionary of {push_id: data}
    # We must load it and convert it to a DataFrame
    with open(INPUT_FILE) as f:
        data_dict = json.load(f)
    
    # Convert the dictionary of records into a DataFrame
    df = pd.DataFrame.from_dict(data_dict, orient='index')
    df = df.reset_index(drop=True)

except Exception as e:
    print(f"\n--- ERROR ---")
    print(f"Could not load or parse '{INPUT_FILE}'.")
    print(f"Make sure you have exported the 'patients/patient_abc_123/history' node from Firebase and saved it as '{INPUT_FILE}' in this folder.")
    print(f"Error details: {e}")
    print(f"-------------")
    exit()

print(f"Successfully loaded {len(df)} data points.")

# 2. Check that all 5 features are present
if not all(col in df.columns for col in FEATURES):
    print("\n--- ERROR ---")
    print("Your data file is missing one of the required 5 features.")
    print(f"Required: {FEATURES}")
    print(f"Found: {list(df.columns)}")
    print("Please check your Arduino code and re-collect the data.")
    print(f"-------------")
    exit()

# 3. Prepare data for training
X_train = df[FEATURES]
# Clean the data: drop rows with missing values (e.g., if a sensor failed)
X_train = X_train.dropna() 
# Also fill any remaining NaNs with the mean, just in case
X_train = X_train.fillna(X_train.mean())

if len(X_train) == 0:
    print("\n--- ERROR ---")
    print("After cleaning, there is no valid data left to train on. Please check your data file.")
    print(f"-------------")
    exit()

print(f"Training on {len(X_train)} cleaned data points.")

from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

# 4. Train with Pipeline (Scaling + IsolationForest)
print("Training Pipeline (Scaler + IsolationForest)...")
# Pipeline ensures input data is scaled before reaching the model
# This fixes the issue where Weight (0-1000) dominates Temperature (34-37)
# Contamination=0.25 (Very Strict Mode: reject 25% of marginal data to force tight boundaries)
# max_samples=len(X_train): Force strict adherence to training distribution
model = Pipeline([
    ('scaler', StandardScaler()),
    ('iso_forest', IsolationForest(contamination=0.25, max_samples=len(X_train), random_state=42)) 
])
model.fit(X_train)

# 5. Save the trained model to a file
print(f"Training complete. Saving model as '{OUTPUT_MODEL_FILE}'...")
joblib.dump(model, OUTPUT_MODEL_FILE)

print("\n--- Success! ---")
print(f"Your personalized model '{OUTPUT_MODEL_FILE}' is ready.")
print("Go to your Firebase Console -> Storage and upload this file.")

