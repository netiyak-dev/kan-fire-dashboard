// ═══════════════════════════════════════════════════════
//  KAN PM2.5 Sensor — Configuration v2.0
//  แก้ไขค่าเหล่านี้ก่อน flash เข้า ESP32
// ═══════════════════════════════════════════════════════

#ifndef CONFIG_H
#define CONFIG_H

// ─── เลือกโหมดการเชื่อมต่อ ─────────────────────────────
// เปิดทีละอัน: comment อีกอันออก
#define USE_WIFI          // WiFi — มี router ใกล้ๆ
// #define USE_4G         // 4G SIM — ไม่มี WiFi (ป่า/ชุมชนห่างไกล)

// ─── WiFi (ใช้เมื่อ USE_WIFI) ───────────────────────────
#define WIFI_SSID         "YOUR_WIFI_SSID"
#define WIFI_PASSWORD     "YOUR_WIFI_PASSWORD"

// ─── 4G SIM7600 (ใช้เมื่อ USE_4G) ──────────────────────
#define SIM_APN           "internet"   // AIS/DTAC/TRUE ใช้ "internet" เหมือนกัน
#define SIM_RX_PIN        26           // ESP32 GPIO26 ← SIM7600 TX
#define SIM_TX_PIN        27           // ESP32 GPIO27 → SIM7600 RX
#define SIM_PWR_PIN        4           // ESP32 GPIO4 → SIM7600 PWR_KEY (pulse เปิด)
#define SIM_BAUD        115200

// ─── ชื่อจุดติดตั้ง ─────────────────────────────────────
// ตัวอย่าง: "KAN-01-NongRee", "KAN-02-ThaKhanun", "KAN-03-Saiyo"
#define STATION_NAME      "KAN-01"

// ─── พิกัด GPS ──────────────────────────────────────────
// หาได้จาก Google Maps → กดค้างบนแผนที่ → คัดลอกพิกัด
#define LOCATION_LAT      14.0023
#define LOCATION_LON      99.5316

// ─── Sensor Pins ────────────────────────────────────────
#define PMS_RX_PIN        16    // ESP32 GPIO16 ← PMS5003 TX
#define PMS_TX_PIN        17    // GPIO17 → PMS5003 RX (ไม่ใช้งาน)
#define SHT31_SDA         21    // I2C SDA
#define SHT31_SCL         22    // I2C SCL
#define LED_GREEN         18    // LED เขียว = Online
#define LED_RED            5    // LED แดง = Error

// ─── การส่งข้อมูล ────────────────────────────────────────
#define SEND_INTERVAL_MS  120000   // ส่งทุก 2 นาที
#define AIRGRADIENT_HOST  "hw.airgradient.com"

// ─── Serial Debug ────────────────────────────────────────
#define DEBUG_SERIAL      true

#endif
