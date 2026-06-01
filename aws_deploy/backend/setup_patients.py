"""
setup_patients.py — Initialize patient data in the new Firebase project.
Run once after deployment to set up patient profiles.
"""
import firebase_admin
from firebase_admin import credentials, db, auth

cred = credentials.Certificate('serviceAccountKey.json')
firebase_admin.initialize_app(cred, {
    'databaseURL': 'https://minor-project-0000-default-rtdb.asia-southeast1.firebasedatabase.app'
})

# Patient profiles (same as original)
patients = {
    'patient_abc_123': {
        'profile': {'name': 'Kanak Ghotekar', 'age': 22, 'condition': 'Post-Surgery Recovery'},
        'vitals': {'heartRate': 75, 'spo2': 98, 'temperature': 36.5, 'weight': 500, 'activity': 1.0, 'status': 'Normal', 'timestamp': 0},
        'caregivers': {'Mom': '+918788731651'}
    },
    'patient_xyz_789': {
        'profile': {'name': 'Test Patient 2', 'age': 35, 'condition': 'Cardiac Monitoring'},
        'vitals': {'heartRate': 72, 'spo2': 97, 'temperature': 36.3, 'weight': 450, 'activity': 1.0, 'status': 'Normal', 'timestamp': 0},
        'caregivers': {'Doctor': '+918788731651'}
    }
}

for pid, data in patients.items():
    db.reference(f'/patients/{pid}').set(data)
    print(f"✅ Created {pid}: {data['profile']['name']}")

print("\n✅ Patient data initialized in Firebase!")
print("\nNow set admin role on your email:")
print("  curl http://<EC2_IP>/api/set_admin/your_email@gmail.com")
