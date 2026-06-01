import firebase_admin
from firebase_admin import credentials, auth
import sys

# Initialize Firebase Admin
# We try to load from a service account key first (for local use without gcloud)
try:
    cred = credentials.Certificate("serviceAccountKey.json")
    firebase_admin.initialize_app(cred)
    print("Initialized with serviceAccountKey.json")
except Exception:
    try:
        # Fallback to default credentials (e.g. if deployed or gcloud is present)
        firebase_admin.initialize_app()
        print("Initialized with Default Credentials")
    except ValueError:
        pass # Already initialized

def set_admin_role(email):
    try:
        user = auth.get_user_by_email(email)
        auth.set_custom_user_claims(user.uid, {'role': 'admin'})
        print(f"Success! User {email} is now an ADMIN.")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python set_admin.py <email>")
    else:
        email = sys.argv[1]
        set_admin_role(email)
