// setRoles.js
const admin = require("firebase-admin");

// --- UPDATE THESE 3 VALUES ---
const SERVICE_ACCOUNT_KEY_PATH = "./serviceAccountKey.json";
const DATABASE_URL = "https://YOUR_NEW_PROJECT_URL.firebaseio.com"; // Get this from Realtime Database console
const NURSE_EMAIL = "nurse@test.com";
const FAMILY_EMAIL = "family@test.com";
const FAMILY_PATIENT_ID = "patient_test_001";
// ---------------------------

const serviceAccount = require(SERVICE_ACCOUNT_KEY_PATH);

admin.initializeApp({
  credential: admin.credential.cert(serviceAccount),
  databaseURL: "https://edi---project-default-rtdb.asia-southeast1.firebasedatabase.app/"
});

async function setRoles() {
  try {
    // Set Admin Role
    console.log(`Finding user for ${NURSE_EMAIL}...`);
    const nurseUser = await admin.auth().getUserByEmail(NURSE_EMAIL);
    await admin.auth().setCustomUserClaims(nurseUser.uid, { role: "admin" });
    console.log(`Success! ${NURSE_EMAIL} is now an admin.`);

    // Set User Role + Patient ID
    console.log(`Finding user for ${FAMILY_EMAIL}...`);
    const familyUser = await admin.auth().getUserByEmail(FAMILY_EMAIL);
    await admin.auth().setCustomUserClaims(familyUser.uid, {
      role: "user",
      patientId: FAMILY_PATIENT_ID,
    });
    console.log(
      `Success! ${FAMILY_EMAIL} is now a user linked to ${FAMILY_PATIENT_ID}.`,
    );

    console.log("\nDone.");
  } catch (error) {
    console.error("Error setting roles:", error.message);
  }
  process.exit();
}

setRoles();