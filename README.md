# 🔥 Kanchanaburi Fire Decision Dashboard

ระบบแผนที่ตัดสินใจดับไฟป่าสำหรับทีมงานจังหวัดกาญจนบุรี พัฒนาเป็น single-file HTML ไม่ต้องติดตั้ง server

---

## การใช้งาน

เปิดไฟล์ `kanchanaburi_fire_dashboard.html` ในเบราว์เซอร์ (Chrome / Edge แนะนำ)

---

## ฟีเจอร์หลัก

### Monitor Tab
- **Hotspot realtime** — ดึงจาก Tamfire GeoServer (VIIRS/MODIS) อัปเดตทุก 15 นาที
- **ขนาดจุดไฟ** — scale ตามค่า FRP (Fire Radiative Power, หน่วย MW)
- **ทิศทางลม** — Tomorrow.io API ทุก 15 นาที พร้อม compass needle + ลูกศรบนแผนที่
- **Fire spread arrows** — แสดงทิศทางที่ไฟจะลาม (ตรงข้าม wind origin)
- **PM2.5** — WAQI (aqicn.org) + Air4Thai (กรมควบคุมมลพิษ) แสดงบนแผนที่เป็น colored circles
- **Alert system** — แจ้งเตือนเมื่อ hotspot เข้าใกล้โรงเรียน / ชุมชน / พื้นที่เสี่ยง (Overpass API)

### Plan Tab
- **Simulation Mode** — จำลองจุดไฟและทิศทางลมเพื่อฝึกซ้อมแผน
- **Planning Mode** — วาง pin จุดบัญชาการ / จุดเฝ้าระวัง บนแผนที่
- **Watch Point** — ตั้งชื่อจุด ใส่ชื่อหัวหน้า เบอร์ติดต่อ LINE Notify token
- **Multi-route** — คำนวณเส้นทางจากทุกจุดเข้าหา hotspot ที่ใกล้ที่สุดพร้อมกัน (OSRM)
- **LINE Notify** — ส่งแจ้งเตือนอัตโนมัติเมื่อไฟเข้ารัศมีจุดเฝ้าระวัง

### Layer Toggles
- Hotspot (VIIRS / Tamfire forest layer)
- Fire spread arrows
- PM2.5 stations
- Sensitive areas (โรงเรียน / ชุมชน / สถานีดับเพลิง)
- Route / hillshade terrain

---

## API Keys ที่ต้องตั้งค่า

ดู `config.js` และแก้ค่าในส่วน `/* === USER CONFIG === */` ของ HTML

| ตัวแปร | แหล่งที่มา | วิธีได้รับ |
|--------|-----------|-----------|
| `TOMORROW_KEY` | Tomorrow.io | https://app.tomorrow.io → สร้าง API key ฟรี |
| `WAQI_TOKEN` | WAQI / aqicn.org | https://aqicn.org/data-platform/token/ → ลงทะเบียนฟรี |

**ไม่ต้องใช้ key:** Tamfire GeoServer, Air4Thai, OSRM, Overpass API, MapLibre

---

## Data Sources

| ข้อมูล | แหล่ง | Endpoint |
|--------|------|---------|
| Hotspot (VIIRS) | Tamfire / GISTDA | `https://tamfire.net/geoserver/tamfire/ows` |
| Wind / Weather | Tomorrow.io | `https://api.tomorrow.io/v4/weather/realtime` |
| PM2.5 (ภาพรวม) | WAQI / aqicn.org | `https://api.waqi.info/map/bounds/` |
| PM2.5 (ground) | Air4Thai / กรมควบคุมมลพิษ | `https://air4thai.pcd.go.th/services/getNewAQI_JSON.php` |
| POI (โรงเรียน/ชุมชน) | OpenStreetMap Overpass | `https://overpass-api.de/api/interpreter` |
| Routing | OSRM (OSM) | `https://router.project-osrm.org/route/v1/driving/` |
| Terrain / Hillshade | AWS SRTM | tile URL ใน map style |
| Base map | MapLibre GL JS v3.6.2 | CDN / OpenMapTiles |

---

## พื้นที่ครอบคลุม (Bounding Box)

```
ตะวันตก: 97.5°E   ตะวันออก: 100.5°E
ใต้: 13.5°N        เหนือ: 16.0°N
ศูนย์กลาง: 14.0023°N, 99.5316°E (อ.เมืองกาญจนบุรี)
```

---

## โครงสร้างไฟล์

```
kanchanaburi_fire_dashboard/
├── kanchanaburi_fire_dashboard.html   ← ไฟล์หลัก (single-file app)
├── config.js                          ← API keys (อย่า commit ขึ้น git)
├── CHANGELOG.md                       ← ประวัติการพัฒนา
└── README.md                          ← ไฟล์นี้
```

---

## ข้อควรระวัง

- `TOMORROW_KEY` ใน HTML ปัจจุบันอยู่ใน plain text — **อย่า deploy บน public server โดยไม่ย้ายไปไว้ที่ backend**
- WAQI `demo` token มี rate limit ต่ำมาก ใช้ได้แค่ทดสอบ ควรเปลี่ยนเป็น token จริง
- Tamfire WFS อาจมี downtime บางช่วง ข้อมูล hotspot จะไม่อัปเดตในช่วงนั้น
- OSRM routing ใช้ OpenStreetMap ถนนบางสายในป่าอาจไม่มีข้อมูล

---

## ผู้พัฒนา

ดร.เนติยา การะเกตุ (Netiya Karaket, Ph.D.)  
Kanchanaburi Fire Management Project — 2026
