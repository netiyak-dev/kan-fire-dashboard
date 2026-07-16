"""
fetch_agri.py — ดาวน์โหลดข้อมูลพืชเกษตรจาก GISTDA API (grid point sampling)
บันทึกเป็น kanchanaburi_agri.geojson สำหรับโหลดใน dashboard

หลักการ: GISTDA API เป็น point-query (ถาม pixel ทีละจุดว่ามีพืชนั้นไหม)
  → สร้าง grid 0.15° ทั่วกาญจนบุรี → query ทีละจุด → รวมจุดที่ตอบว่า "มี"
  → ผลลัพธ์เป็น GeoJSON point features แสดงบนแผนที่เป็น dot cluster

ติดตั้ง: pip install requests
รัน:    python fetch_agri.py
เวลา:   ~5-10 นาที (ประมาณ 600+ requests)

API Key: ลงทะเบียนฟรีที่ https://api-gateway.gistda.or.th/v2
"""

import requests, json, sys, time, math, os
from itertools import product

# ─── API Key ──────────────────────────────────────────
# ตั้งค่า: export GISTDA_API_KEY="key ของคุณ" ก่อนรัน
API_KEY = os.environ.get("GISTDA_API_KEY", "YOUR_GISTDA_KEY_HERE")

# ─── พื้นที่กาญจนบุรี + grid ──────────────────────────
LON_MIN, LON_MAX = 98.0, 100.6
LAT_MIN, LAT_MAX = 13.5, 15.75
GRID_STEP = 0.15   # ~16 กม. ต่อจุด

# ─── Endpoints (จากเอกสาร GISTDA opendata) ────────────
CROPS = {
    "sugarcane": {"ep": "agriculture/sugarcane-weekly-40m", "label": "อ้อย",         "emoji": "🌿"},
    "rice":      {"ep": "agriculture/rice-weekly-40m",      "label": "ข้าว",          "emoji": "🌾"},
    "maize":     {"ep": "agriculture/maize-weekly-40m",     "label": "ข้าวโพด",       "emoji": "🌽"},
    "cassava":   {"ep": "agriculture/cassava-weekly-40m",   "label": "มันสำปะหลัง",  "emoji": "🍠"},
}

BASE = "https://api-gateway.gistda.or.th/api/2.0/resources/gi-service/v2.2/"
OUTPUT_FILE = "kanchanaburi_agri.geojson"
DELAY = 0.15   # วินาที ระหว่าง request

# ─── ตรวจ key ─────────────────────────────────────────
if not API_KEY:
    print("⚠️  กรุณาใส่ API Key (บรรทัด API_KEY = ...)")
    print("   ลงทะเบียนฟรีที่: https://api-gateway.gistda.or.th/v2")
    sys.exit(1)

# ─── สร้าง grid ───────────────────────────────────────
def frange(start, stop, step):
    n = int(math.ceil((stop - start) / step))
    return [round(start + i * step, 6) for i in range(n + 1)]

grid = list(product(frange(LON_MIN, LON_MAX, GRID_STEP),
                    frange(LAT_MIN, LAT_MAX, GRID_STEP)))
print(f"Grid: {len(grid)} จุด × {len(CROPS)} พืช = ~{len(grid)*len(CROPS)} requests")
print(f"เวลาประมาณ: {len(grid)*len(CROPS)*DELAY/60:.0f} นาที\n")

# ─── Query ────────────────────────────────────────────
session = requests.Session()
all_features = []
counts = {}

for crop_key, meta in CROPS.items():
    print(f"{meta['emoji']} {meta['label']} ({len(grid)} จุด)…")
    url = BASE + meta["ep"]
    found = errors = 0

    for i, (lon, lat) in enumerate(grid):
        try:
            r = session.get(url, params={"lat": lat, "lon": lon, "api_key": API_KEY},
                            timeout=15)
            r.raise_for_status()
            data = r.json()

            # GISTDA point API returns: {"value": 0/1, ...} or {"data": {"value": ...}}
            v = data.get("value") or (data.get("data") or {}).get("value") or 0
            if v and int(float(v)) >= 1:
                all_features.append({
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [lon, lat]},
                    "properties": {"crop": crop_key, "cropLabel": meta["label"],
                                   "value": int(float(v))}
                })
                found += 1

        except requests.HTTPError as e:
            code = e.response.status_code
            if code == 401:
                print(f"\n❌ API Key ไม่ถูกต้อง — หยุด"); sys.exit(1)
            errors += 1
        except Exception:
            errors += 1

        if (i + 1) % 50 == 0:
            print(f"   {i+1}/{len(grid)} — พบ {found} จุด")
        time.sleep(DELAY)

    counts[crop_key] = found
    print(f"   ✅ พบ {found} จุด (ข้ามไป {errors})\n")

# ─── Save ─────────────────────────────────────────────
if not all_features:
    print("⚠️  ไม่พบข้อมูล — ตรวจสอบ API Key หรือ network")
    sys.exit(1)

geojson = {"type": "FeatureCollection", "features": all_features}
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(geojson, f, ensure_ascii=False, indent=2)

total = sum(counts.values())
print(f"✅ บันทึกแล้ว: {OUTPUT_FILE} ({total} จุด)")
for k, m in CROPS.items():
    print(f"   {m['emoji']} {m['label']:20s}: {counts[k]}")
print(f"\n→ วางไฟล์ในโฟลเดอร์เดียวกับ dashboard")
print("  เปิดผ่าน: python -m http.server 8080")
