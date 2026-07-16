// ═══════════════════════════════════════════════════════
//  KAN PM2.5 Sensor Firmware v2.0
//  ESP32 + PMS5003 + SHT31 → AirGradient Cloud API
//  รองรับทั้ง WiFi และ 4G SIM7600
//
//  สร้างสำหรับโครงการ Kanchanaburi Fire Dashboard
//  ดร.เนติยา การะเกตุ — 2026
//
//  Libraries ที่ต้องติดตั้งใน Arduino IDE:
//    - ArduinoJson (Benoit Blanchon) v7.x
//    - Adafruit SHT31 Library
//    - Adafruit BusIO
//    - TinyGSM (vshymanskyy) — สำหรับ 4G เท่านั้น
// ═══════════════════════════════════════════════════════

#include "config.h"
#include <ArduinoJson.h>
#include <Wire.h>
#include <Adafruit_SHT31.h>

// ─── Network Layer — WiFi หรือ 4G ───────────────────────
#ifdef USE_4G
  #define TINY_GSM_MODEM_SIM7600
  #include <TinyGsmClient.h>
  HardwareSerial simSerial(1);           // UART1 สำหรับ SIM7600
  TinyGsm        modem(simSerial);
  TinyGsmClient  gsmClient(modem);
  bool           netReady = false;
#else
  #include <WiFi.h>
  #include <HTTPClient.h>
#endif

// ─── PMS5003 ────────────────────────────────────────────
HardwareSerial pmsSerial(2);             // UART2 สำหรับ PMS5003
Adafruit_SHT31 sht31;

struct PMS5003Data {
  uint16_t pm01, pm25, pm10;
  bool valid;
};

// ─── Global State ───────────────────────────────────────
String deviceId;
unsigned long lastSendMs = 0;

// ════════════════════════════════════════════════════════
//  SETUP
// ════════════════════════════════════════════════════════

void setup() {
  Serial.begin(115200);
  delay(500);

  pinMode(LED_GREEN, OUTPUT);
  pinMode(LED_RED,   OUTPUT);
  digitalWrite(LED_RED, HIGH);

  log("=== KAN PM2.5 Sensor v2.0 ===");
  log("Station: " + String(STATION_NAME));

  #ifdef USE_4G
    log("Mode: 4G SIM7600");
  #else
    log("Mode: WiFi");
  #endif

  // PMS5003 — UART2
  pmsSerial.begin(9600, SERIAL_8N1, PMS_RX_PIN, PMS_TX_PIN);
  log("PMS5003 on GPIO" + String(PMS_RX_PIN));

  // SHT31 — I2C
  Wire.begin(SHT31_SDA, SHT31_SCL);
  if (sht31.begin(0x44)) { log("SHT31 OK"); }
  else { log("SHT31 not found"); }

  // Device ID จาก Chip ID
  uint64_t chipid = ESP.getEfuseMac();
  char macStr[13];
  sprintf(macStr, "%04X%08X", (uint16_t)(chipid>>32), (uint32_t)chipid);
  deviceId = String(macStr);
  log("Device ID: " + deviceId);

  // เชื่อมต่อ Network
  connectNetwork();

  log("Ready — ส่งข้อมูลทุก " + String(SEND_INTERVAL_MS/1000) + "s");
  digitalWrite(LED_RED, LOW);
}

// ════════════════════════════════════════════════════════
//  LOOP
// ════════════════════════════════════════════════════════

void loop() {
  // ตรวจสอบการเชื่อมต่อ
  #ifdef USE_4G
    if (!modem.isNetworkConnected()) {
      log("4G หลุด — กำลังเชื่อมใหม่...");
      digitalWrite(LED_GREEN, LOW);
      connectNetwork();
    }
  #else
    if (WiFi.status() != WL_CONNECTED) {
      log("WiFi หลุด — กำลังเชื่อมใหม่...");
      digitalWrite(LED_GREEN, LOW);
      connectNetwork();
    }
  #endif

  unsigned long now = millis();
  if (now - lastSendMs >= SEND_INTERVAL_MS || lastSendMs == 0) {
    lastSendMs = now;

    PMS5003Data pms = readPMS5003();
    float temp = sht31.readTemperature();
    float hum  = sht31.readHumidity();

    if (pms.valid) {
      log("PM2.5=" + String(pms.pm25) + " PM10=" + String(pms.pm10) +
          " T=" + String(temp,1) + "°C H=" + String(hum,1) + "%");

      bool sent = sendToAirGradient(pms, temp, hum);
      if (sent) { blinkLED(LED_GREEN, 2); }
      else      { blinkLED(LED_RED,   3); }
    } else {
      log("PMS5003 อ่านค่าไม่ได้");
      blinkLED(LED_RED, 5);
    }
  }

  delay(100);
}

// ════════════════════════════════════════════════════════
//  NETWORK — WiFi หรือ 4G SIM7600
// ════════════════════════════════════════════════════════

void connectNetwork() {
#ifdef USE_4G
  // เปิด SIM7600 ด้วย PWR_KEY pulse
  log("เปิด SIM7600...");
  pinMode(SIM_PWR_PIN, OUTPUT);
  digitalWrite(SIM_PWR_PIN, LOW);
  delay(100);
  digitalWrite(SIM_PWR_PIN, HIGH);
  delay(1000);
  digitalWrite(SIM_PWR_PIN, LOW);
  delay(3000);   // รอ modem boot

  simSerial.begin(SIM_BAUD, SERIAL_8N1, SIM_RX_PIN, SIM_TX_PIN);
  modem.restart();
  delay(1000);

  log("Modem: " + modem.getModemInfo());

  log("เชื่อม GPRS APN: " + String(SIM_APN));
  if (!modem.gprsConnect(SIM_APN, "", "")) {
    log("4G ไม่สำเร็จ — ตรวจสอบ SIM และ APN");
    digitalWrite(LED_RED, HIGH);
    return;
  }
  String ip = modem.localIP().toString();
  log("4G OK — IP: " + ip);
  int csq = modem.getSignalQuality();
  log("Signal: " + String(csq) + "/31");
  digitalWrite(LED_GREEN, HIGH);
  digitalWrite(LED_RED, LOW);
  netReady = true;

#else
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  log("เชื่อม WiFi: " + String(WIFI_SSID));
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 30) {
    delay(500); Serial.print("."); attempts++;
  }
  Serial.println();
  if (WiFi.status() == WL_CONNECTED) {
    log("WiFi OK — IP: " + WiFi.localIP().toString());
    log("RSSI: " + String(WiFi.RSSI()) + " dBm");
    digitalWrite(LED_GREEN, HIGH);
    digitalWrite(LED_RED, LOW);
  } else {
    log("WiFi ไม่สำเร็จ");
    digitalWrite(LED_RED, HIGH);
  }
#endif
}

// ════════════════════════════════════════════════════════
//  HTTP POST → AirGradient
// ════════════════════════════════════════════════════════

bool sendToAirGradient(PMS5003Data pms, float temp, float hum) {
  String url = "http://" + String(AIRGRADIENT_HOST) +
               "/sensors/airgradient:" + deviceId + "/measures";

  JsonDocument doc;
  doc["pm01"] = pms.pm01;
  doc["pm02"] = pms.pm25;
  doc["pm10"] = pms.pm10;
  if (!isnan(temp)) doc["atmp"] = round(temp * 10) / 10.0;
  if (!isnan(hum))  doc["rhum"] = round(hum  * 10) / 10.0;
  doc["serialno"] = deviceId;
  doc["firmware"] = "KAN-v2.0";

  #ifdef USE_4G
    doc["signal"] = modem.getSignalQuality();
  #else
    doc["wifi"] = WiFi.RSSI();
  #endif

  String payload;
  serializeJson(doc, payload);
  log("POST " + url);

  int code = -1;

#ifdef USE_4G
  // TinyGSM HTTP
  modem.gprsConnect(SIM_APN, "", "");
  TinyGsmClient client(modem);
  // Manual HTTP POST ผ่าน TinyGsmClient
  if (client.connect(AIRGRADIENT_HOST, 80)) {
    String path = "/sensors/airgradient:" + deviceId + "/measures";
    client.println("POST " + path + " HTTP/1.1");
    client.println("Host: " + String(AIRGRADIENT_HOST));
    client.println("Content-Type: application/json");
    client.println("Content-Length: " + String(payload.length()));
    client.println("Connection: close");
    client.println();
    client.print(payload);
    unsigned long t = millis();
    while (client.connected() && millis()-t < 5000) {
      if (client.available()) {
        String line = client.readStringUntil('\n');
        if (line.startsWith("HTTP/")) {
          code = line.substring(9, 12).toInt();
          break;
        }
      }
    }
    client.stop();
  }
#else
  HTTPClient http;
  http.begin(url);
  http.addHeader("Content-Type", "application/json");
  code = http.POST(payload);
  http.end();
#endif

  log("HTTP " + String(code));
  return (code == 200);
}

// ════════════════════════════════════════════════════════
//  PMS5003 Reader
// ════════════════════════════════════════════════════════

PMS5003Data readPMS5003() {
  PMS5003Data data = {0, 0, 0, false};
  uint8_t buf[32];
  unsigned long timeout = millis() + 2000;
  while (millis() < timeout) {
    if (pmsSerial.available() >= 32) {
      if (pmsSerial.read() == 0x42 && pmsSerial.peek() == 0x4D) {
        pmsSerial.read();
        for (int i = 0; i < 30; i++) buf[i] = pmsSerial.read();
        uint16_t checksum = 0x42 + 0x4D;
        for (int i = 0; i < 28; i++) checksum += buf[i];
        if (checksum == ((buf[28]<<8)|buf[29])) {
          data.pm01 = (buf[8] <<8)|buf[9];
          data.pm25 = (buf[10]<<8)|buf[11];
          data.pm10 = (buf[12]<<8)|buf[13];
          data.valid = true;
          return data;
        }
      }
    }
    delay(10);
  }
  return data;
}

// ════════════════════════════════════════════════════════
//  Utilities
// ════════════════════════════════════════════════════════

void log(String msg) {
  if (DEBUG_SERIAL)
    Serial.println("[" + String(millis()/1000) + "s] " + msg);
}

void blinkLED(int pin, int times) {
  for (int i = 0; i < times; i++) {
    digitalWrite(pin, HIGH); delay(150);
    digitalWrite(pin, LOW);  delay(150);
  }
}
