"""
fetch_poi.py — ดาวน์โหลด POI (โรงเรียน/วัด/อบต) จาก OpenStreetMap
บันทึกเป็น kanchanaburi_poi.geojson สำหรับโหลดใน dashboard

ติดตั้ง: pip install requests
รัน:    python fetch_poi.py
"""

import requests
import json
import time

# ─── Query ───────────────────────────────────────────────
# ใช้ area จังหวัดกาญจนบุรีแทน bbox → เบาและเร็วกว่า
QUERY = """[out:json][timeout:120];
area["name"="จังหวัดกาญจนบุรี"]["admin_level"="4"]->.a;
(
  node["amenity"="school"](area.a);
  way["amenity"="school"](area.a);
  node["amenity"="place_of_worship"]["religion"="buddhist"](area.a);
  way["amenity"="place_of_worship"]["religion"="buddhist"](area.a);
  node["office"="government"](area.a);
  node["amenity"="townhall"](area.a);
  way["office"="government"](area.a);
  way["amenity"="townhall"](area.a);
);
out center;"""

MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]

OUTPUT_FILE = "kanchanaburi_poi.geojson"

# ─── Fetch ───────────────────────────────────────────────
data = None
for mirror in MIRRORS:
    try:
        print(f"กำลังลอง: {mirror}")
        r = requests.post(
            mirror,
            data={"data": QUERY},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=130
        )
        r.raise_for_status()
        data = r.json()
        print(f"  ✅ สำเร็จ — ได้ {len(data.get('elements', []))} รายการ")
        break
    except Exception as e:
        print(f"  ❌ ไม่สำเร็จ: {e}")
        time.sleep(2)

if not data:
    print("\n⚠️  ทุก mirror ไม่ตอบสนอง")
    print("   ลองรัน script นี้ใหม่อีกครั้ง หรือลองใช้ mobile hotspot แทน WiFi")
    exit(1)

# ─── Convert → GeoJSON ──────────────────────────────────
features = []
for e in data.get("elements", []):
    lat = e.get("lat") or (e.get("center") or {}).get("lat")
    lon = e.get("lon") or (e.get("center") or {}).get("lon")
    if not lat or not lon:
        continue

    tags   = e.get("tags", {})
    amenity  = tags.get("amenity", "")
    religion = tags.get("religion", "")
    office   = tags.get("office", "")
    name = tags.get("name:th") or tags.get("name") or f"OSM #{e['id']}"

    if amenity == "school":
        subtype = "โรงเรียน"
    elif amenity == "place_of_worship" and religion == "buddhist":
        subtype = "วัด / สำนักสงฆ์"
    elif office == "government" or amenity == "townhall":
        if "เทศบาล" in name:
            subtype = "เทศบาล"
        elif "อำเภอ" in name:
            subtype = "ที่ว่าการอำเภอ"
        else:
            subtype = "อบต"
    else:
        continue  # ไม่ใช่ POI ที่ต้องการ

    features.append({
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [lon, lat]},
        "properties": {
            "name": name,
            "subtype": subtype,
            "amenity": amenity,
            "religion": religion,
            "office": office
        }
    })

# ─── Save ────────────────────────────────────────────────
geojson = {"type": "FeatureCollection", "features": features}
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(geojson, f, ensure_ascii=False, indent=2)

schools = sum(1 for f in features if f["properties"]["subtype"] == "โรงเรียน")
temples = sum(1 for f in features if "วัด" in f["properties"]["subtype"])
abts    = len(features) - schools - temples

print(f"\n✅ บันทึกแล้ว: {OUTPUT_FILE}")
print(f"   🏫 โรงเรียน : {schools}")
print(f"   🛕 วัด      : {temples}")
print(f"   🏛 อบต/เทศบาล: {abts}")
print(f"\n→ เปิด dashboard → Tab Layers → กด 📂 โหลดไฟล์ → เลือก {OUTPUT_FILE}")
