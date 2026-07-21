# CHANGELOG — Kanchanaburi Fire Dashboard

---

## [Phase 3.1] — 2026-07-21

### เพิ่ม
- ชนิดป่าแยกรายพื้นที่อนุรักษ์จริง (ไม่ใช่แค่ระดับจังหวัด) — พบชุดข้อมูล DNP
  (`catalog.dnp.go.th/dataset/type_forest`) ที่แจกแจงชนิดป่าตามชื่อพื้นที่จริง 18 แห่งในกาญจนบุรี
  `fetch_forest_type_by_area.py` เติมข้อมูลนี้เข้าไปใน popup:
  - เขตรักษาพันธุ์สัตว์ป่าทั้ง 4 เขต — จับคู่ตรงด้วยชื่อ ได้ตารางชนิดป่าจริงของแต่ละเขต
  - อุทยานแห่งชาติ — เทียบพื้นที่จาก CSV กับก้อน GIS พบว่าก้อนเล็กตรงกับ "เฉลิมรัตนโกสินทร์"
    มากที่สุด (สอดคล้องกับข้อมูลสัตว์ป่าที่มีเฉพาะอุทยานนี้ + ขนาดจริงจากแหล่งอื่น) จึงตั้งชื่อ
    เฉพาะให้ ส่วนก้อนใหญ่ (คลัสเตอร์) แนบรายชื่อ+สัดส่วนชนิดป่าของอีก 7 อุทยานเป็นข้อมูลเสริม
  - เขตห้ามล่าสัตว์ป่า — พื้นที่ไม่ตรงกับก้อนใดเป็นพิเศษ จึงแสดงรายชื่อที่รู้จักในภาพรวมแทน

---

## [Phase 3.0] — 2026-07-21

### เพิ่ม
- ชั้นข้อมูลพื้นที่อนุรักษ์ป่าไม้ (เฉพาะกาญจนบุรี): เขตรักษาพันธุ์สัตว์ป่า, อุทยานแห่งชาติ,
  เขตห้ามล่าสัตว์ป่า, ป่า/ไม่ใช่ป่า — ดึงและ clip จาก GISTDA ArcGIS Server (`fetch_forest.py`)
- ข้อมูลสัตว์ป่าที่พบในพื้นที่อนุรักษ์ (จาก DNP) แสดงเมื่อคลิกพื้นที่บนแผนที่ (`fetch_species.py`)
- สถิติองค์ประกอบชนิดป่าระดับจังหวัด (ป่าเบญจพรรณ/ป่าดิบเขา/ป่าเต็งรัง ฯลฯ) hand-transcribed
  จากรายงานฉบับสมบูรณ์กรมป่าไม้ปี 2561 (`build_forest_type_stats.py`) — คลิกขอบเขตจังหวัดดูตารางเต็ม
- ระบบแจ้งเตือนเมื่อ hotspot เข้าใกล้เขตอนุรักษ์ป่าไม้/สัตว์ป่า (point-in-polygon + ระยะถึงขอบ)
  แยก array จาก sensitiveAreas เดิมเพื่อไม่ให้ชนกัน (school/village/fireStation ยังทำงานตามปกติ)

### หมายเหตุ
- ต้อง `pip install requests shapely` เพิ่มสำหรับสคริปต์ใหม่ (ไม่กระทบผู้ใช้ทั่วไปที่แค่เปิด HTML)
- ขอบเขต GIS ของอุทยานฯ/เขตห้ามล่าฯ ในกาญจนบุรีไม่มีชื่อเฉพาะรายพื้นที่จากต้นทาง (แหล่งข้อมูลจำกัด)
  จึงระบุเป็นกลุ่ม/ลำดับพื้นที่แทนการเดาชื่อ — ดูรายละเอียดใน docstring ของ `fetch_forest.py`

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
