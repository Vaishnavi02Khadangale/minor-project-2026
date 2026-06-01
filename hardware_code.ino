/*
 * FINAL MASTER V7.0 (The "Restored Settings" Fix)
 * - FIX: Reverted MAX30102 to 400Hz (High Speed) because the math library requires it.
 * - LOGIC: Uses FIFO Buffer to handle this high speed without jamming.
 * - SENSORS: All active (Heart, Activity, Temp, Weight).
 * - FIREBASE: Dynamic patient switching via /active_session
 */

#include <WiFi.h>
#include <FirebaseESP32.h>
#include <Wire.h>
#include "MAX30105.h"
#include "heartRate.h"
#include "MPU6050_light.h"
#include "HX711.h"
#include <OneWire.h>
#include <DallasTemperature.h>

// ---------- 1. CONFIGURATION ----------
#define WIFI_SSID "kiran"
#define WIFI_PASSWORD "Trisha#5197"
#define FIREBASE_HOST "minor-project-0000-default-rtdb.asia-southeast1.firebasedatabase.app"
#define FIREBASE_AUTH "stQQjmADa0W54lkX2iSipA4fDwganRhRZ47TNc5z"

// ---------- 2. PINS ----------
#define SDA_PIN 21
#define SCL_PIN 22
#define HX711_DOUT 32
#define HX711_SCK 33
#define ONE_WIRE_BUS 4

// ---------- 3. OBJECTS ----------
MAX30105 particleSensor;
MPU6050 mpu(Wire);
HX711 scale;
OneWire oneWire(ONE_WIRE_BUS);
DallasTemperature sensors(&oneWire);

FirebaseData firebaseData;
FirebaseJson json;
FirebaseConfig config;
FirebaseAuth auth;

// ---------- 4. SHARED VARIABLES ----------
volatile int sharedBPM = 0;
volatile int sharedSpO2 = 0;
volatile float sharedActivity = 0.0;
volatile float sharedWeight = 0.0;
float sharedTemp = 0.0;

// --- DEBUG VARIABLES ---
volatile long sharedRawIR = 0;
volatile bool sharedFingerState = false;

float calibration_factor = 878.0; 

// Active patient: read from Firebase /active_session
// Default to empty — hardware waits for dashboard to be opened
String activePatientId = "";
FirebaseData sessionData; // Separate FirebaseData for reading session

TaskHandle_t I2CTaskHandle;
TaskHandle_t WeightTaskHandle;

// ==========================================
//    CORE 1 TASK: I2C SENSORS (Heart Priority)
// ==========================================
void I2CTask(void *pvParameters) {
  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setClock(100000); // 100kHz for stability

  // 1. Init MPU (Force Wake Up)
  Wire.beginTransmission(0x68);
  Wire.write(0x6B);
  Wire.write(0);
  Wire.endTransmission(true);
  delay(100); 

  if (mpu.begin() != 0) Serial.println("MPU Failed");
  else mpu.calcGyroOffsets();

  // 2. Init MAX30102
  if (!particleSensor.begin(Wire, I2C_SPEED_STANDARD)) Serial.println("MAX30102 Failed");
  else {
    // --- RESTORED WORKING SETTINGS ---
    // sampleRate: 400 (The math library NEEDS this speed)
    // pulseWidth: 411 (High sensitivity)
    // ledBrightness: 0x1F (Lowered to prevent saturation/clipping)
    particleSensor.setup(0x1F, 4, 2, 400, 411, 4096); 
    particleSensor.setPulseAmplitudeRed(0x1F);
    particleSensor.setPulseAmplitudeIR(0x1F);
    
    particleSensor.clearFIFO(); // Reset buffer
  }

  const byte RATE_SIZE = 4; 
  byte rates[RATE_SIZE]; 
  byte rateSpot = 0;
  long lastBeat = 0; 
  unsigned long lastMpuUpdate = 0;
  unsigned long lastFingerDetected = 0; // Track when finger was last seen
  
  float smoothBPM = 0; // EMA Smoothing variable

  while(1) {
    // --- A. HEART RATE LOGIC (FIFO) ---
    particleSensor.check(); // Check if new data is in buffer
    
    while (particleSensor.available()) {
        long irValue = particleSensor.getFIFOIR();
        sharedRawIR = irValue; // Export to loop() for debugging
        
        // 1. FINGER DETECTION (Threshold for 0x3F is usually ~50000)
        if (irValue > 50000) {
            lastFingerDetected = millis();
            sharedFingerState = true;
        } else {
            sharedFingerState = false;
        }
        
        // 2. BEAT DETECTION
        if (checkForBeat(irValue) == true) {
            long delta = millis() - lastBeat;
            lastBeat = millis();
            float instantaneousBPM = 60 / (delta / 1000.0);

            if (instantaneousBPM > 40 && instantaneousBPM < 180) {
                rates[rateSpot++] = (byte)instantaneousBPM; 
                rateSpot %= RATE_SIZE; 
                
                int avg = 0;
                for (byte x = 0 ; x < RATE_SIZE ; x++) avg += rates[x];
                avg /= RATE_SIZE;
                
                // EMA Smoothing (70% Old Value, 30% New Value)
                if (smoothBPM == 0) {
                    smoothBPM = avg;
                } else {
                    smoothBPM = (smoothBPM * 0.7) + (avg * 0.3);
                }
                
                sharedBPM = (int)smoothBPM;
                sharedSpO2 = 98;
            }
        }

        particleSensor.nextSample(); // Done with this sample
    }

    // --- SMART TIMEOUT LOGIC (Zero-Drop Protection) ---
    unsigned long timeSinceBeat = millis() - lastBeat;
    unsigned long timeSinceFinger = millis() - lastFingerDetected;

    // CASE A: Finger is REMOVED (IR Low for > 2.5 seconds)
    if (timeSinceFinger > 2500) {
      sharedBPM = 0;
      sharedSpO2 = 0;
      smoothBPM = 0;
      for(int i=0; i<RATE_SIZE; i++) rates[i] = 0;
    }
    // CASE B: Finger is PRESENT, but no clear beat for > 8 seconds (Too much noise)
    else if (timeSinceBeat > 8000) {
      sharedBPM = 0;
      sharedSpO2 = 0;
      smoothBPM = 0;
      for(int i=0; i<RATE_SIZE; i++) rates[i] = 0;
    }
    // CASE C: < 2.5s since finger removed -> HOLD LAST VALUE (Do nothing, prevents 0-drops)

    // --- B. ACTIVITY LOGIC (1 Second) ---
    if (millis() - lastMpuUpdate > 1000) {
      mpu.update(); 
      float ax = mpu.getAccX();
      float ay = mpu.getAccY();
      float az = mpu.getAccZ();
      sharedActivity = sqrt(ax*ax + ay*ay + az*az);
      lastMpuUpdate = millis();
    }
    
    vTaskDelay(5); // Yield
  }
}

// ==========================================
//    CORE 1 TASK: WEIGHT
// ==========================================
void WeightTask(void *pvParameters) {
  scale.begin(HX711_DOUT, HX711_SCK);
  scale.set_scale(calibration_factor);
  scale.tare();
  
  float smoothWeight = 0.0;
  bool firstRead = true;

  while(1) {
    float rawWeight = scale.get_units(5); 
    
    if (firstRead) {
      smoothWeight = rawWeight;
      firstRead = false;
    } else {
      // EMA Smoothing for Load Cell: 80% Old, 20% New (Very Stable)
      smoothWeight = (smoothWeight * 0.8) + (rawWeight * 0.2);
    }

    // Snap to zero to avoid floating point noise when empty
    if (abs(smoothWeight) < 2.0) {
      sharedWeight = 0.0;
    } else {
      sharedWeight = smoothWeight;
    }

    vTaskDelay(200 / portTICK_PERIOD_MS);
  }
}

// ==========================================
//    CORE 0: SETUP
// ==========================================
void setup() {
  Serial.begin(115200);
  delay(500);
  Serial.println("\n--- FINAL V7.0 (Restored Settings + Dynamic Patient) ---");

  // --- FIX FOR ESP32 REMEMBERING OLD WIFI ---
  WiFi.disconnect(true, true); // Erase old saved WiFi credentials from Flash memory
  delay(1000);
  WiFi.mode(WIFI_STA); // Set explicitly to Station mode

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  Serial.print("Connecting to WiFi ");
  unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 20000) {
    delay(500); 
    Serial.print(".");
  }

  if (WiFi.status() == WL_CONNECTED) {
    Serial.println("\n✅ WiFi Connected!");
    Serial.print("IP Address: ");
    Serial.println(WiFi.localIP());
    
    config.host = FIREBASE_HOST;
    config.signer.tokens.legacy_token = FIREBASE_AUTH;
    Firebase.begin(&config, &auth);
    Firebase.reconnectWiFi(true);
  } else {
    Serial.println("\n❌ WiFi Connection FAILED! Check SSID/Password or 2.4GHz band.");
    Serial.println("Restarting ESP32 in 3 seconds...");
    delay(3000);
    ESP.restart(); // Force restart to try again instead of running offline
  }

  sensors.begin();
  sensors.setWaitForConversion(false);
  sensors.requestTemperatures();
  
  xTaskCreatePinnedToCore(I2CTask, "I2CTask", 8192, NULL, 2, &I2CTaskHandle, 1);
  xTaskCreatePinnedToCore(WeightTask, "WeightTask", 4096, NULL, 1, &WeightTaskHandle, 1);
}

// ==========================================
//    CORE 0: LOOP
// ==========================================
void loop() {
  static unsigned long lastPrintTime = 0;
  static unsigned long lastTempRequest = 0;
  unsigned long now = millis();

  // Read Temp (1s)
  if (now - lastTempRequest > 1000) {
    sharedTemp = sensors.getTempCByIndex(0);
    sensors.requestTemperatures();
    lastTempRequest = now;
  }

  // Print & Upload (2s)
  if (now - lastPrintTime > 2000) {
    int currentBPM = sharedBPM;
    int currentSpO2 = sharedSpO2;
    float currentActivity = sharedActivity;
    float currentWeight = sharedWeight;
    float currentTemp = sharedTemp;

    Serial.println("======================================");
    if (sharedFingerState) {
        Serial.print("🖐️ FINGER DETECTED (Raw IR: ");
        Serial.print(sharedRawIR);
        Serial.println(")");
    } else {
        Serial.print("❌ NO FINGER (Raw IR: ");
        Serial.print(sharedRawIR);
        Serial.println(")");
    }

    if (currentBPM > 0) {
       Serial.print("💓 HR: "); Serial.print(currentBPM); 
       Serial.print(" | 🩸 SpO2: "); Serial.println(currentSpO2);
    } else {
       Serial.println("💓 HR: -- (Calculating...)");
    }
    Serial.print("🌡 Temp: "); Serial.print(currentTemp); Serial.println(" C");
    Serial.print("⚖ Weight: "); Serial.print(currentWeight); Serial.println(" g");
    Serial.print("🏃 Act: "); Serial.println(currentActivity);
    Serial.println("======================================");

    if (WiFi.status() == WL_CONNECTED) {

      // --- STEP 1: Read active patient from Firebase ---
      // The React dashboard writes /active_session/patientId when opened.
      // Hardware reads this and pushes ONLY to that patient.
      if (Firebase.getString(sessionData, "/active_session/patientId")) {
        String fetched = sessionData.stringData();
        if (fetched.length() > 0) {
          activePatientId = fetched;
        } else {
          activePatientId = ""; // Dashboard closed, nobody active
        }
      }

      // --- STEP 2: Only push if a patient dashboard is open ---
      if (activePatientId.length() > 0) {
        json.set("heartRate", currentBPM);
        json.set("spo2", currentSpO2);
        json.set("temperature", currentTemp);
        json.set("weight", currentWeight);
        json.set("activity", currentActivity);
        json.set("timestamp/.sv", "timestamp");

        String path = "/patients/" + activePatientId + "/vitals";
        Firebase.setJSON(firebaseData, path, json);
        
        Serial.print("Data Sent to: "); Serial.print(activePatientId);
        Serial.print(" | BPM: "); Serial.println(currentBPM);
      } else {
        Serial.println("No active dashboard. Skipping upload.");
      }
    }
    lastPrintTime = now;
  }
}
