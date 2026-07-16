# CHANGELOG — Kanchanaburi Fire Dashboard

---

## [Phase 2.3] — 2026-07-14

### เพิ่ม
- PM2.5 แสดงบนแผนที่โดยตรง (ไม่ต้อง toggle) ตั้งแต่เปิดหน้า
- WAQI (aqicn.org) เป็นแหล่ง PM2.5 หลัก ครอบคลุมพื้นที่กาญจนบุรีได้ดีกว่า Air4Thai
- Air4Thai ยังคงทำงานเป็น fallback / secondary source
- Popup PM2.5 แสดงแหล่งข้อมูล (WAQI / Air4Thai) และหน่วยที่ถูกต้อง

### แก้
- ตัด PM2.5 ออกจาก windOverlay box (ด้านล่างขวา) เหลือแค่ทิศทางไฟลาม
- label บนแผนที่ไม่แสดง "μg" เพราะ WAQI ใช้ AQI ไม่ใช่ μg/m³

---

## [Phase 2.2] — 2026-07-14

### เพิ่ม
- Wind overlay box บนแผนที่ (bottom-right) แสดงทิศทางไฟลาม + PM2.5
- Fire spread arrows สั้นลง (0.045–0.08°) ตามคำแนะนำ
- ลูกศร ▶ บนเส้น fire spread ชี้ทิศทางที่ไฟจะไป

### แก้
- ลูกศรลมใน panel และ overlay ชี้ทิศทางที่ไฟ "จะลามไป" (ไม่ใช่ทิศทางลมมา)

---

## [Phase 2.1] — 2026-07

### เพิ่ม
- PM2.5 Air4Thai layer บนแผนที่ (colored circles + AQI label)
- Alert engine — Haversine distance check เมื่อ hotspot เข้าใกล้พื้นที่เสี่ยง
- Overpass API ดึง POI โรงเรียน / ชุมชน / สถานีดับเพลิง
- LINE Notify — ส่งแจ้งเตือนอัตโนมัติผ่าน token จุดเฝ้าระวัง
- OSRM Multi-route — คำนวณเส้นทางจากทุกจุดพร้อมกัน (Promise.all)

---

## [Phase 1.3] — 2026-07

### เพิ่ม
- Watch point tool (👁) — วางจุดเฝ้าระวัง พร้อม form ชื่อ/เบอร์/LINE token
- Command point tool (⭐) — จุดบัญชาการ
- แสดง watch circle รัศมี 5 กม. บนแผนที่
- Popup แก้ไขข้อมูลจุดได้ภายหลัง
- Multi-route เข้าหา hotspot ที่ใกล้ที่สุดพร้อมกันทุกจุด

---

## [Phase 1.2] — 2026-07

### เพิ่ม
- Compass needle redesign — ลูกศรสามเหลี่ยมชี้ทิศทางลม
- Wind arrow character (↓↙←↖↑↗→↘) ใน panel
- Scale hotspot circle ตามค่า FRP (Fire Radiative Power, MW)
- FRP label แสดงค่า MW ใต้จุดไฟ

---

## [Phase 1.1] — 2026-07

### เพิ่ม
- Simulation Mode — จำลอง hotspot + ลม เพื่อฝึกซ้อมแผน
- Planning Mode — click-to-place จุดบนแผนที่ (hotspot / ทีม / จุดเฝ้าระวัง)
- Countdown timer อัปเดตถัดไป

---

## [Phase 1.0] — 2026-07

### เริ่มต้น
- Realtime hotspot map จาก Tamfire GeoServer WFS (VIIRS + MODIS)
- Wind direction + speed ทุก 15 นาที จาก Tomorrow.io
- Hillshade terrain (AWS SRTM tiles)
- Fire spread prediction — simplified Rothermel (spread direction)
- Bounding box: กาญจนบุรี + ตะวันตกไทย [97.5, 13.5, 100.5, 16.0]
