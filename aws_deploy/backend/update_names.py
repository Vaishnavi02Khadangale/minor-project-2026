import firebase_admin
from firebase_admin import credentials, db

try:
    firebase_admin.get_app()
except:
    cred = credentials.Certificate('serviceAccountKey.json')
    firebase_admin.initialize_app(cred, {'databaseURL': 'https://minor-project-0000-default-rtdb.asia-southeast1.firebasedatabase.app'})

db.reference('/patients/patient_abc_123/profile/name').set('Vaishnavi')
db.reference('/patients/patient_xyz_789/profile/name').set('Pranjal')
print('Done: patient_abc_123 = Vaishnavi, patient_xyz_789 = Pranjal')
