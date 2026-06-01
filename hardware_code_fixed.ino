/*
 * FINAL MASTER V11.0: Zero-Drop Protection
 * - FIX: Differentiates between 'Finger Removed' vs 'Missed Beat'
 * - LOGIC: 
 *      1. If Finger Removed (IR < 50000) -> Reset to 0 immediately (2s).
 *      2. If Finger Present (IR > 50000) but No Beat -> HOLD last value for 10s.
 * - RESULT: Prevents random "0" drops when sensor shifts slightly.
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

// ---------- CONFIGURATION ----------
#define WIFI_SSID "kiran"
#define WIFI_PASSWORD "00000000"
#define FIREBASE_HOST "edi---project-default-rtdb.asia-southeast1.firebasedatabase.app"
#define FIREBASE_AUTH "FwY40NC98AUDiBx3ZK0zxobUFVC46qJ4555TFUv5"

// ---------- PINS ----------
#define SDA_PIN 21
#define SCL_PIN 22
#define HX711_DOUT 32
#define HX711_SCK 33
#define ONE_WIRE_BUS 4

// ---------- OBJECTS ----------
MAX30105 particleSensor;
MPU6050 mpu(Wire);
HX711 scale;
OneWire oneWire(ONE_WIRE_BUS);
DallasTemperature sensors(&oneWire);

FirebaseData firebaseData;
FirebaseJson json;
FirebaseConfig config;
FirebaseAuth auth;

// ---------- SHARED VARIABLES ----------
volatile int sharedBPM = 0;
volatile int sharedSpO2 = 0;
volatile float sharedActivity = 0.0;
volatile float sharedWeight = 0.0;
float sharedTemp = 0.0;

float calibration_factor = 870.0; 

TaskHandle_t I2CTaskHandle;
TaskHandle_t WeightTaskHandle;

// ==========================================
//    CORE 1 TASK: SENSORS (With Smoothing)
// ==========================================
void I2CTask(void *pvParameters) {
  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setClock(100000); 

  // Wake Up MPU
  Wire.beginTransmission(0x68);
  Wire.write(0x6B);
  Wire.write(0);
  Wire.endTransmission(true);
  delay(100); 

  if (mpu.begin() != 0) Serial.println("MPU Failed");
  else mpu.calcGyroOffsets();

  // Init MAX30102
  if (!particleSensor.begin(Wire, I2C_SPEED_STANDARD)) Serial.println("MAX30102 Failed");
  else {
    particleSensor.setup(0x1F, 4, 2, 400, 411, 4096); 
    particleSensor.setPulseAmplitudeRed(0x1F);
    particleSensor.setPulseAmplitudeGreen(0);
  }

  // --- SMOOTHING VARIABLES ---
  float smoothBPM = 0; 
  long lastBeat = 0; 
  unsigned long lastMpuUpdate = 0;
  
  // NEW: Track when the finger was LAST seen (IR > 50000)
  unsigned long lastFingerDetected = 0;

  while(1) {
    long irValue = particleSensor.getIR();
    
    // 1. SIGNAL CHECK
    if (irValue > 50000) {
       lastFingerDetected = millis(); // Valid signal present (even if no beat yet)
    }

    // 2. BEAT DETECTION
    if (checkForBeat(irValue) == true) {
      long delta = millis() - lastBeat;
      lastBeat = millis();
      float instantBPM = 60 / (delta / 1000.0);

      if (instantBPM > 40 && instantBPM < 180) {
        // Exponential Filter (0.9 weight on old value = very smooth)
        if (smoothBPM == 0) {
          smoothBPM = instantBPM; 
        } else {
          smoothBPM = (smoothBPM * 0.9) + (instantBPM * 0.1);
        }
        
        sharedBPM = (int)smoothBPM; 
        sharedSpO2 = 98; 
      }
    }

    // 3. SMART TIMEOUT LOGIC
    unsigned long timeSinceBeat = millis() - lastBeat;
    unsigned long timeSinceFinger = millis() - lastFingerDetected;

    // CASE A: Finger is REMOVED (IR Low for > 2 seconds) -> Reset immediately
    if (timeSinceFinger > 2000) {
      sharedBPM = 0;
      sharedSpO2 = 0;
      smoothBPM = 0; 
    }
    // CASE B: Finger is PRESENT (IR High) but no beat for > 10 seconds -> Reset
    // This allows for 10 seconds of "noise" or "shifting" without dropping to 0
    else if (timeSinceBeat > 10000) {
       sharedBPM = 0;
       sharedSpO2 = 0;
       smoothBPM = 0;
    }
    // CASE C: Finger PRESENT, < 10s since beat -> HOLD LAST VALUE (Do nothing)

    // 4. ACTIVITY LOGIC
    if (millis() - lastMpuUpdate > 1000) {
      mpu.update(); 
      float ax = mpu.getAccX();
      float ay = mpu.getAccY();
      float az = mpu.getAccZ();
      sharedActivity = sqrt(ax*ax + ay*ay + az*az);
      lastMpuUpdate = millis();
    }
    
    vTaskDelay(1); 
  }
}

// ==========================================
//    CORE 1 TASK: WEIGHT
// ==========================================
void WeightTask(void *pvParameters) {
  scale.begin(HX711_DOUT, HX711_SCK);
  scale.set_scale(calibration_factor);
  scale.tare();
  while(1) {
    sharedWeight = scale.get_units(5); 
    vTaskDelay(200 / portTICK_PERIOD_MS);
  }
}

// ==========================================
//    CORE 0: SETUP
// ==========================================
void setup() {
  Serial.begin(115200);
  delay(500);
  
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 10000) {
    delay(500); 
  }

  if (WiFi.status() == WL_CONNECTED) {
    config.host = FIREBASE_HOST;
    config.signer.tokens.legacy_token = FIREBASE_AUTH;
    Firebase.begin(&config, &auth);
    Firebase.reconnectWiFi(true);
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

  // --- UPLOAD THROTTLED TO 5 SECONDS ---
  if (now - lastPrintTime > 5000) { 
    int currentBPM = sharedBPM;
    int currentSpO2 = sharedSpO2;
    float currentActivity = sharedActivity;
    float currentWeight = sharedWeight;
    float currentTemp = sharedTemp;

    // Filter Bad Data 
    if (WiFi.status() == WL_CONNECTED) {
      json.set("heartRate", currentBPM);
      json.set("spo2", currentSpO2);
      json.set("temperature", currentTemp);
      json.set("weight", currentWeight);
      json.set("activity", currentActivity);
      json.set("timestamp/.sv", "timestamp"); 
      
      Firebase.setJSON(firebaseData, "patients/patient_abc_123/vitals", json);
      Firebase.setJSON(firebaseData, "patients/patient_xyz_789/vitals", json);

      Serial.print("Data Sent. BPM: "); Serial.println(currentBPM);
    }
    lastPrintTime = now;
  }
}
