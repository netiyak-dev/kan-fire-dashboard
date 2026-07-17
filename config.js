/**
 * Kanchanaburi Fire Dashboard — API Configuration (template)
 *
 * วิธีใช้: สร้างไฟล์ keys.local.js (gitignore ไว้แล้ว) ข้างๆ ไฟล์ HTML
 * ใส่ key จริงตามรูปแบบนี้ — dashboard จะโหลดอัตโนมัติ:
 *
 *   window.LOCAL_KEYS = {
 *     TOMORROW_KEY:    '...',
 *     GISTDA_KEY:      '...',
 *     WAQI_TOKEN:      '...',
 *     GOOGLE_MAPS_KEY: '...',   // ไม่บังคับ
 *     SHEETS_URL:      '...',   // ไม่บังคับ — บันทึกกลาง ดู backend/SETUP.md
 *   };
 *
 * ⚠️ อย่า commit key จริงขึ้น GitHub — เก็บไว้ใน keys.local.js เท่านั้น
 */

const CONFIG = {

  // ─── Tomorrow.io ───────────────────────────────────────────────
  // ใช้สำหรับ: ทิศทางลม, ความเร็วลม, ความชื้น, ฝน ทุก 15 นาที
  // ลงทะเบียนฟรีที่: https://app.tomorrow.io
  // Free tier: 500 calls/day, 25 calls/hour
  TOMORROW_KEY: 'YOUR_TOMORROW_IO_KEY_HERE',

  // ─── WAQI / aqicn.org ──────────────────────────────────────────
  // ใช้สำหรับ: PM2.5 + AQI บนแผนที่ (bounds query ครอบคลุมกาญจนบุรี)
  // ลงทะเบียนฟรีที่: https://aqicn.org/data-platform/token/
  // Free tier: 1,000 requests/second (non-commercial)
  WAQI_TOKEN: 'YOUR_WAQI_TOKEN_HERE',

  // ─── GISTDA ────────────────────────────────────────────────────
  // ใช้สำหรับ: ชั้นข้อมูลพืชเกษตร (อ้อย ข้าว ข้าวโพด มันสำปะหลัง)
  // ลงทะเบียนฟรีที่: https://api-gateway.gistda.or.th/v2
  GISTDA_KEY: 'YOUR_GISTDA_KEY_HERE',

  // ─── Google Maps (ไม่บังคับ) ───────────────────────────────────
  // ใช้สำหรับ: แผนที่ฐาน Google ถนน/ดาวเทียม (ชื่อสถานที่ภาษาไทย)
  // สมัคร: console.cloud.google.com → เปิดใช้ "Map Tiles API" → สร้าง API key
  // ต้องผูก billing กับ Google Cloud; มี quota ฟรีรายเดือน
  // ถ้าไม่ใส่ ตัวเลือก Google จะถูกซ่อน (ยังใช้ดาวเทียม Esri ได้ฟรี)
  GOOGLE_MAPS_KEY: 'YOUR_GOOGLE_MAPS_KEY_HERE',

  // ─── บันทึกกลาง Google Sheets (ไม่บังคับ) ─────────────────────
  // ใช้สำหรับ: บันทึกจุดความร้อนกลางที่ทุกเครื่องเห็นตรงกัน
  // วิธีติดตั้ง (~10 นาที ฟรี): ดู backend/SETUP.md
  // ⚠️ URL นี้คือกุญแจเขียนข้อมูล — อย่า commit ขึ้น GitHub
  SHEETS_URL: 'YOUR_APPS_SCRIPT_WEB_APP_URL_HERE',

  // ─── พื้นที่กาญจนบุรี ──────────────────────────────────────────
  // ศูนย์กลางแผนที่
  KAN_LON: 99.5316,
  KAN_LAT: 14.0023,

  // Bounding box [west, south, east, north]
  KAN_BBOX: [97.5, 13.5, 100.5, 16.0],

  // ─── อัปเดต ─────────────────────────────────────────────────────
  // ความถี่ดึงข้อมูลใหม่ (มิลลิวินาที) — ค่าเริ่มต้น 15 นาที
  REFRESH_MS: 15 * 60 * 1000,

};

/**
 * ── ไม่ต้องมี key ──────────────────────────────────────────────
 *
 * Tamfire GeoServer (hotspot VIIRS)
 *   https://tamfire.net/geoserver/tamfire/ows
 *
 * Air4Thai / กรมควบคุมมลพิษ (PM2.5 ground stations)
 *   https://air4thai.pcd.go.th/services/getNewAQI_JSON.php
 *
 * Overpass API (OpenStreetMap POI — โรงเรียน ชุมชน สถานีดับเพลิง)
 *   https://overpass-api.de/api/interpreter
 *
 * OSRM Routing (เส้นทางเข้าดับไฟ)
 *   https://router.project-osrm.org/route/v1/driving/
 *
 * MapLibre GL JS (base map + terrain)
 *   CDN: https://unpkg.com/maplibre-gl@3.6.2/
 */
