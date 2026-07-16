# วิธี Flash Firmware เข้า ESP32

---

## ขั้นตอนที่ 1 — ติดตั้ง Arduino IDE

1. ดาวน์โหลด **Arduino IDE 2.x** จาก https://www.arduino.cc/en/software
2. เปิด Arduino IDE → ไปที่ **File → Preferences**
3. ใส่ URL ด้านล่างในช่อง "Additional boards manager URLs":
   ```
   https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
   ```
4. ไปที่ **Tools → Board → Boards Manager** → ค้นหา `esp32` → ติดตั้ง **esp32 by Espressif Systems**

---

## ขั้นตอนที่ 2 — ติดตั้ง Libraries

ไปที่ **Tools → Manage Libraries** แล้วติดตั้ง:

| Library | โดย | ใช้เมื่อ |
|---------|-----|---------|
| ArduinoJson | Benoit Blanchon | ทุกกรณี |
| Adafruit SHT31 Library | Adafruit | ทุกกรณี |
| Adafruit BusIO | Adafruit | ทุกกรณี (ติดมากับ SHT31) |
| **TinyGSM** | vshymanskyy | **4G เท่านั้น** |

---

## ขั้นตอนที่ 3 — แก้ไข config.h

### เลือกโหมดการเชื่อมต่อ (บรรทัดแรก)

```cpp
// มี WiFi → ใช้บรรทัดนี้
#define USE_WIFI

// ไม่มี WiFi → comment USE_WIFI ออก แล้วเปิด USE_4G
// #define USE_WIFI
#define USE_4G
```

### WiFi (USE_WIFI)
```cpp
#define WIFI_SSID       "ชื่อ WiFi"
#define WIFI_PASSWORD   "รหัส WiFi"
```

### 4G SIM7600 (USE_4G)
```cpp
#define SIM_APN         "internet"   // AIS/DTAC/TRUE ใช้ "internet" เหมือนกัน
// Pins ไม่ต้องแก้ถ้าต่อสายตาม wiring.md
```

### ทุกโหมด — ตั้งค่าจุดติดตั้ง
```cpp
#define STATION_NAME    "KAN-01"     // ชื่อจุด
#define LOCATION_LAT    14.0023      // พิกัด lat (จาก Google Maps)
#define LOCATION_LON    99.5316      // พิกัด lon
```

> ทำสำเนา `config.h` สำหรับแต่ละ unit เปลี่ยนแค่ `STATION_NAME` และพิกัด

---

## ขั้นตอนที่ 4 — เปิดโปรเจกต์

1. เปิด Arduino IDE
2. **File → Open** → เลือก `kan_pm25.ino`
3. ตรวจว่า `config.h` อยู่ในโฟลเดอร์เดียวกัน

---

## ขั้นตอนที่ 5 — ตั้งค่า Board

ไปที่ **Tools** แล้วตั้งค่า:

| Setting | ค่า |
|---------|-----|
| Board | ESP32 Dev Module |
| Upload Speed | 921600 |
| CPU Frequency | 240MHz |
| Flash Size | 4MB (32Mb) |
| Partition Scheme | Default 4MB with spiffs |
| Port | COMx (Windows) หรือ /dev/ttyUSB0 (Linux/Mac) |

---

## ขั้นตอนที่ 6 — Flash

1. เสียบ ESP32 เข้า USB
2. กด **Upload** (ลูกศรขวา ►) หรือ `Ctrl+U`
3. รอ compile + upload (~30 วินาที)
4. เมื่อเห็น `Hard resetting via RTS pin...` = สำเร็จ

> ถ้า upload ไม่ได้ → กดปุ่ม BOOT ค้างไว้ระหว่าง upload แล้วปล่อย

---

## ขั้นตอนที่ 7 — ตรวจสอบ

เปิด **Serial Monitor** (`Ctrl+Shift+M`) ตั้ง baud rate **115200**

```
[0s] === KAN PM2.5 Sensor v1.0 ===
[0s] Station: KAN-01
[1s] PMS5003 initialized on GPIO16
[1s] SHT31 OK
[1s] Device ID: A4CF12345678
[2s] กำลังเชื่อม WiFi: MyWiFi
[4s] WiFi OK — IP: 192.168.1.105
[4s] RSSI: -52 dBm
[4s] Setup complete — ส่งข้อมูลทุก 120 วินาที
[4s] PM1.0=8 PM2.5=15 PM10=20 Temp=28.5°C RH=65.2%
[4s] POST http://hw.airgradient.com/sensors/airgradient:A4CF12345678/measures
[5s] HTTP 200
```

- **HTTP 200** = ส่งข้อมูลสำเร็จ ✅
- **LED เขียวกะพริบ 2 ครั้ง** = ส่งสำเร็จ
- **LED แดงกะพริบ 3 ครั้ง** = ส่งไม่สำเร็จ (ตรวจ WiFi)
- **LED แดงกะพริบ 5 ครั้ง** = PMS5003 อ่านค่าไม่ได้ (ตรวจสาย)

---

## ขั้นตอนที่ 8 — ยืนยันบน Dashboard

รอ ~2 นาที แล้วรีเฟรช Kanchanaburi Fire Dashboard  
จุด PM2.5 สีใหม่จะปรากฏบนแผนที่ในพื้นที่กาญจนบุรี

---

## ปัญหาที่พบบ่อย

| อาการ | สาเหตุ | วิธีแก้ |
|------|--------|--------|
| `SHT31 not found` | สาย SDA/SCL ผิด | ตรวจ GPIO21=SDA, GPIO22=SCL |
| PM2.5 = 0 ตลอด | PMS5003 ไม่ทำงาน | ตรวจ VCC=5V (ไม่ใช่ 3.3V) |
| WiFi ไม่เชื่อม | SSID/Password ผิด | แก้ config.h แล้ว flash ใหม่ |
| HTTP 400/500 | Format JSON ผิด | ดู Serial Monitor หา error |
| Port ไม่ขึ้น | Driver ยังไม่ติด | ติดตั้ง CP210x driver จาก Silicon Labs |

---

## CP210x Driver (Windows)

ถ้า COM Port ไม่ขึ้นใน Device Manager ให้ติดตั้ง driver:  
https://www.silabs.com/developers/usb-to-uart-bridge-vcp-drivers

สำหรับ Mac: ดาวน์โหลด signed driver จาก Silicon Labs เช่นกัน
