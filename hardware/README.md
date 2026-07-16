# 🛠️ คู่มือสร้าง PM2.5 Sensor — Kanchanaburi Fire Dashboard

เครื่องตรวจฝุ่น DIY ราคา ~฿800/unit ทำจาก ESP32 + PMS5003  
เชื่อมต่อ AirGradient Cloud → ข้อมูลขึ้นแผนที่ dashboard อัตโนมัติ

---

## ภาพรวมระบบ

```
[PMS5003]──UART──┐
[SHT31]───I2C───┤ ESP32 ──WiFi/4G──► AirGradient API ──► Dashboard Map
[LED Status]────┘
```

ทุก 2 นาที ESP32 จะอ่านค่าฝุ่นและส่งขึ้น AirGradient Cloud  
Dashboard ดึงข้อมูลจาก API `api.airgradient.com/public/api/v1/world/locations/measures/current?bbox=...`

---

## ชิ้นส่วนที่ต้องซื้อ → `bill_of_materials.md`

## การต่อสาย → `wiring.md`

## Flash Firmware → `firmware/README.md`

---

## ลำดับการทำ

1. ซื้อชิ้นส่วนตาม BOM
2. ต่อสายตาม wiring guide
3. ติดตั้ง Arduino IDE + libraries
4. แก้ไข `firmware/config.h` (WiFi, ชื่อจุด, พิกัด)
5. Flash firmware เข้า ESP32
6. เปิดเครื่อง → รอ 30 วินาที → ข้อมูลจะขึ้นบนแผนที่

---

## แต่ละจุดติดตั้ง (แนะนำ)

| จุด | ตำแหน่ง | config.h |
|-----|---------|---------|
| KAN-01 | โรงเรียนบ้านหนองรี | `STATION_NAME "KAN-01"` |
| KAN-02 | ชุมชนบ้านท่าขนุน | `STATION_NAME "KAN-02"` |
| KAN-03 | จุดบัญชาการ อ.ไทรโยค | `STATION_NAME "KAN-03"` |

ติดตั้งกี่จุดก็ได้ — แต่ละ ESP32 ใช้ MAC address เป็น ID ไม่ซ้ำกัน
