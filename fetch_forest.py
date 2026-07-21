"""
fetch_forest.py — ดาวน์โหลดพื้นที่อนุรักษ์ป่าไม้จาก GISTDA (เฉพาะกาญจนบุรี)
บันทึกเป็น 4 ไฟล์ GeoJSON สำหรับโหลดใน dashboard:
  - kanchanaburi_wildlife_sanctuary.geojson  (เขตรักษาพันธุ์สัตว์ป่า)
  - kanchanaburi_national_park.geojson       (อุทยานแห่งชาติ)
  - kanchanaburi_non_hunting_area.geojson    (เขตห้ามล่าสัตว์ป่า)
  - kanchanaburi_forest_cover.geojson        (ป่า/ไม่ใช่ป่า — ไม่มีชนิดป่า)

หลักการ: เขตรักษาพันธุ์ฯ กรองด้วยชื่อจังหวัดได้ตรงๆ (เบา, เร็ว)
  ส่วนอุทยานฯ/เขตห้ามล่าฯ เป็น polygon รวมทั้งประเทศก้อนเดียว ไม่มี field กรอง
  → ต้องโหลดทั้งไฟล์แล้ว clip ด้วย shapely ตามขอบเขตจังหวัด (Overpass) เอง
  ป่า/ไม่ใช่ป่า เป็น polygon แยกกันหลายหมื่นชิ้น กรองด้วย bbox ได้จริงแต่ต้อง paginate

ติดตั้ง: pip install requests shapely
รัน:    python fetch_forest.py
เวลา:   ~2-5 นาที (ไฟล์อุทยานฯ/เขตห้ามล่าฯ ตัวใหญ่ ~20MB ต่อไฟล์)

แหล่งข้อมูล: GISTDA ArcGIS Server (gistdaportal.gistda.or.th) — ไม่ต้อง API key
"""

import json
import time
import urllib.parse
import requests
from shapely.geometry import shape, mapping, LineString
from shapely.ops import unary_union, polygonize

BASE = "https://gistdaportal.gistda.or.th/data/rest/services/L10_Forest"
OVERPASS_MIRRORS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://lz4.overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
KAN_BBOX_ENVELOPE = "98.0,13.5,100.6,15.75"  # lon_min,lat_min,lon_max,lat_max
SIMPLIFY_TOLERANCE = 0.0003  # องศา (~33 ม.) — ลดขนาดไฟล์โดยไม่เพี้ยนรูปทรงเกินสังเกต
# overpass-api.de บล็อก default User-Agent ของ python-requests (406) — ต้องปลอมเป็น curl
HEADERS = {"User-Agent": "curl/8.7.1"}


BOUNDARY_CACHE_FILE = ".cache_kan_boundary.json"


def get_kanchanaburi_boundary():
    """ขอบเขตจังหวัดกาญจนบุรีจาก Overpass — ใช้ clip อุทยานฯ/เขตห้ามล่าฯ
    cache ไว้ในเครื่องเพราะ mirror สาธารณะ flaky มาก (406/timeout บ่อย) —
    พอสำเร็จครั้งเดียวจะไม่ต้องยิง Overpass ซ้ำอีกในรันถัดๆ ไป"""
    import os
    if os.path.exists(BOUNDARY_CACHE_FILE):
        with open(BOUNDARY_CACHE_FILE, "r", encoding="utf-8") as f:
            cached = json.load(f)
        print(f"  💾 ใช้ขอบเขตจังหวัดจาก cache: {BOUNDARY_CACHE_FILE}")
        return shape(cached)

    query = """[out:json][timeout:120];
area["name"="จังหวัดกาญจนบุรี"]["admin_level"="4"]->.a;
(relation["admin_level"="4"]["name"="จังหวัดกาญจนบุรี"];);
out geom;"""
    for attempt in range(4):
        for mirror in OVERPASS_MIRRORS:
            try:
                print(f"  กำลังลองขอบเขตจังหวัดจาก: {mirror} (รอบ {attempt+1})")
                r = requests.post(mirror, data={"data": query}, headers=HEADERS, timeout=90)
                r.raise_for_status()
                data = r.json()
                elements = data.get("elements", [])
                if not elements:
                    continue
                # relation "out geom" → members เป็น way แยกเส้น (ไม่ใช่ ring ปิดทีละเส้น)
                # ต้องเอาทุกเส้นมาประกอบเป็น ring ปิดด้วย polygonize (ทนทานกว่าการต่อปลายเอง)
                lines = []
                for el in elements:
                    if el.get("type") != "relation":
                        continue
                    for member in el.get("members", []):
                        geom = member.get("geometry")
                        if geom and len(geom) >= 2:
                            lines.append(LineString([(p["lon"], p["lat"]) for p in geom]))
                if lines:
                    polygons = list(polygonize(lines))
                    if polygons:
                        boundary = unary_union(polygons).buffer(0)
                        print(f"  ✅ ได้ขอบเขตจังหวัด ({len(lines)} ways → {len(polygons)} polygons ประกอบ)")
                        with open(BOUNDARY_CACHE_FILE, "w", encoding="utf-8") as bf:
                            json.dump(mapping(boundary), bf)
                        return boundary
                    print(f"  ❌ polygonize ไม่ได้ polygon ปิดเลย จาก {len(lines)} ways")
            except Exception as e:
                print(f"  ❌ ไม่สำเร็จ: {e}")
                time.sleep(1)
    print("  ⚠️ โหลดขอบเขตจังหวัดไม่สำเร็จ — จะใช้ bounding box แทน (จะรวมพื้นที่จังหวัดข้างเคียงบางส่วน)")
    from shapely.geometry import box
    return box(98.0, 13.5, 100.6, 15.75)


def arcgis_query(layer_url, where=None, geometry_envelope=None, out_fields="*",
                  result_offset=None, result_record_count=None):
    params = {"outFields": out_fields, "f": "geojson", "outSR": "4326"}
    if where:
        params["where"] = where
    if geometry_envelope:
        params["geometry"] = geometry_envelope
        params["geometryType"] = "esriGeometryEnvelope"
        params["inSR"] = "4326"
        params["spatialRel"] = "esriSpatialRelIntersects"
    if not where and not geometry_envelope:
        params["where"] = "1=1"
    if result_offset is not None:
        params["resultOffset"] = result_offset
    if result_record_count is not None:
        params["resultRecordCount"] = result_record_count
    url = f"{layer_url}/query?{urllib.parse.urlencode(params)}"
    r = requests.get(url, headers=HEADERS, timeout=60)
    r.raise_for_status()
    return r.json()


def save_geojson(features, filename):
    fc = {"type": "FeatureCollection", "features": features}
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(fc, f, ensure_ascii=False, indent=1)
    print(f"  ✅ บันทึกแล้ว: {filename} ({len(features)} features)")


def cached_arcgis_query(layer_url, cache_file, **kwargs):
    """cache ผลดิบจากประเทศทั้งหมด (~20MB) ไว้ในเครื่อง กันดาวน์โหลดซ้ำตอนปรับ NAME_LOOKUP"""
    import os
    if os.path.exists(cache_file):
        print(f"  💾 ใช้ cache: {cache_file}")
        with open(cache_file, "r", encoding="utf-8") as f:
            return json.load(f)
    print(f"  🌐 กำลังดาวน์โหลดทั้งประเทศ (ครั้งเดียว, จะ cache ไว้)…")
    data = arcgis_query(layer_url, **kwargs)
    with open(cache_file, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return data


def split_and_clip(nationwide_geojson, boundary):
    """ตัด geometry รวมทั้งประเทศ (1 ก้อน) ด้วยขอบเขตจังหวัด แล้วแยกเป็นชิ้นๆ (แต่ละอุทยาน/เขต)"""
    pieces = []
    for f in nationwide_geojson.get("features", []):
        geom = shape(f["geometry"]).buffer(0)
        clipped = geom.intersection(boundary)
        if clipped.is_empty:
            continue
        parts = list(clipped.geoms) if hasattr(clipped, "geoms") else [clipped]
        for part in parts:
            if part.area < 1e-8:  # กรองเศษเสี้ยวเล็กจิ๋วจาก floating-point ตัดขอบ
                continue
            part = part.simplify(SIMPLIFY_TOLERANCE, preserve_topology=True)
            pieces.append((part, dict(f.get("properties") or {})))
    return pieces


# ═══════════════════════════════════════════════════════
#  Phase A — เขตรักษาพันธุ์สัตว์ป่า (กรองชื่อจังหวัดได้ตรงๆ)
# ═══════════════════════════════════════════════════════
def phase_a_wildlife_sanctuary():
    print("\n🦌 Phase A: เขตรักษาพันธุ์สัตว์ป่า (กาญจนบุรี)")
    where = "changwat_t LIKE '%กาญจนบุรี%'"
    data = arcgis_query(f"{BASE}/L10_WLDS_MNRE_xxk/MapServer/0", where=where)
    features = data.get("features", [])
    names = set()
    for f in features:
        props = f.setdefault("properties", {})
        name = (props.get("for_name_t") or "").strip()
        props["name"] = name
        props["name_key"] = name
        try:
            geom = shape(f["geometry"])
            c = geom.centroid
            props["centroid_lon"], props["centroid_lat"] = c.x, c.y
            f["geometry"] = mapping(geom.simplify(SIMPLIFY_TOLERANCE, preserve_topology=True))
        except Exception:
            pass
        names.add(name)
    print(f"  พบ {len(features)} features, {len(names)} เขต: {', '.join(sorted(names))}")
    save_geojson(features, "kanchanaburi_wildlife_sanctuary.geojson")
    return features


DEG_TO_M = 111320  # ประมาณ ต่อ 1 องศา ที่เส้นศูนย์สูตร (ใช้ค่าคงที่พอสำหรับพื้นที่ประมาณ ไม่ใช่ผังที่ดินแม่นยำ)


def area_rai(shapely_geom, lat_ref):
    import math
    return shapely_geom.area * (DEG_TO_M ** 2) * math.cos(math.radians(lat_ref)) / 1600


# ═══════════════════════════════════════════════════════
#  Phase B — อุทยานแห่งชาติ (ทั้งประเทศเป็น 1 polygon ก้อนเดียว ต้อง clip+แยกชิ้นเอง)
# ═══════════════════════════════════════════════════════
# หมายเหตุสำคัญ: แหล่งข้อมูล GISTDA เดิม "ไม่มี field ชื่ออุทยานรายแห่ง" (มีแค่ label รวม
# "อุทยานแห่งชาติ ปี พ.ศ.2557") หลัง clip ตามขอบเขตจังหวัดแล้วแยกตาม connected-components
# พบว่าอุทยานฝั่งตะวันตกของกาญจนบุรี (ทองผาภูมิ/เขาแหลม/ไทรโยค ฯลฯ) มีอาณาเขตติดกันจริง
# (ยืนยันจาก Wikipedia: Thong Pha Phum "neighboring Khao Laem National Park, Sai Yok
# National Park") จึงถูกรวมเป็น polygon เดียวโดย GIS เอง — ไม่ใช่บั๊ก แต่เป็นข้อจำกัดของ
# แหล่งข้อมูลที่ไม่มีเส้นแบ่งย่อยรายอุทยาน การเดาชื่อเฉพาะเจาะจงทีละก้อนจึงเสี่ยงผิดพลาด
# (ใช้งานเพื่อตอบสนองไฟป่า ความแม่นยำสำคัญกว่าความสวยงามของชื่อ) → ใช้ป้ายชื่อกลุ่ม/ทั่วไป
# พร้อม area คำนวณจริง แทนการฟันธงชื่ออุทยานเดี่ยวที่ยืนยันไม่ได้ 100%
def phase_b_national_park(boundary):
    print("\n🌳 Phase B: อุทยานแห่งชาติ (กาญจนบุรี)")
    raw = cached_arcgis_query(f"{BASE}/L10_NPRK_MNRE_50k/MapServer/0",
                               ".cache_nprk_raw.json", where="1=1")
    pieces = split_and_clip(raw, boundary)
    print(f"  clip แล้วได้ {len(pieces)} ชิ้น")
    features = []
    for i, (part, props) in enumerate(sorted(pieces, key=lambda p: -p[0].area)):
        c = part.centroid
        rai = area_rai(part, c.y)
        if rai < 500:  # เศษเสี้ยวเล็กจิ๋วตามแนวขอบจังหวัด ไม่ใช่อุทยานจริง
            continue
        if rai > 500_000:
            name = "กลุ่มอุทยานแห่งชาติฝั่งตะวันตก (ทองผาภูมิ/เขาแหลม/ไทรโยค/ศรีนครินทร์ — เขตแดนติดต่อกัน)"
            note = "ข้อมูล GIS ต้นทางไม่มีเส้นแบ่งย่อยรายอุทยาน จึงรวมเป็นก้อนเดียว"
        else:
            name = f"อุทยานแห่งชาติ (พื้นที่ #{i+1})"
            note = "ข้อมูล GIS ต้นทางไม่มีชื่อเฉพาะอุทยาน — ระบุตามลำดับขนาดพื้นที่"
        print(f"    centroid=({c.x:.4f}, {c.y:.4f})  พื้นที่≈{rai:,.0f} ไร่  → {name}")
        props.update({"name": name, "name_key": name, "area_rai_calc": round(rai, 1),
                      "name_note": note, "centroid_lon": c.x, "centroid_lat": c.y})
        features.append({"type": "Feature", "geometry": mapping(part), "properties": props})
    save_geojson(features, "kanchanaburi_national_park.geojson")
    return features


# ═══════════════════════════════════════════════════════
#  Phase C — เขตห้ามล่าสัตว์ป่า (เหมือน Phase B: 1 polygon รวมทั้งประเทศ, ไม่มีชื่อรายเขต)
# ═══════════════════════════════════════════════════════
def phase_c_non_hunting_area(boundary):
    print("\n🚫 Phase C: เขตห้ามล่าสัตว์ป่า (กาญจนบุรี)")
    raw = cached_arcgis_query(f"{BASE}/L10_NHTA_DNP_50k/MapServer/0",
                               ".cache_nhta_raw.json", where="1=1")
    pieces = split_and_clip(raw, boundary)
    print(f"  clip แล้วได้ {len(pieces)} ชิ้น")
    features = []
    for i, (part, props) in enumerate(sorted(pieces, key=lambda p: -p[0].area)):
        c = part.centroid
        rai = area_rai(part, c.y)
        if rai < 300:
            continue
        name = f"เขตห้ามล่าสัตว์ป่า (พื้นที่ #{i+1})"
        print(f"    centroid=({c.x:.4f}, {c.y:.4f})  พื้นที่≈{rai:,.0f} ไร่  → {name}")
        props.update({"name": name, "name_key": name, "area_rai_calc": round(rai, 1),
                      "name_note": "ข้อมูล GIS ต้นทางไม่มีชื่อเฉพาะเขต — ระบุตามลำดับขนาดพื้นที่",
                      "centroid_lon": c.x, "centroid_lat": c.y})
        features.append({"type": "Feature", "geometry": mapping(part), "properties": props})
    save_geojson(features, "kanchanaburi_non_hunting_area.geojson")
    return features


# ═══════════════════════════════════════════════════════
#  Phase D — ป่า/ไม่ใช่ป่า (79,094 polygon แยกกันทั่วประเทศ, กรอง bbox ได้จริง, ต้อง paginate)
# ═══════════════════════════════════════════════════════
def phase_d_forest_cover(boundary):
    print("\n🌲 Phase D: ป่า/ไม่ใช่ป่า (กาญจนบุรี, ไม่มีชนิดป่า)")
    layer = f"{BASE}/L10_Forest_GISTDA_50k/MapServer/0"
    all_features = []
    offset = 0
    page_size = 1000
    while True:
        data = arcgis_query(layer, geometry_envelope=KAN_BBOX_ENVELOPE,
                             result_offset=offset, result_record_count=page_size)
        page = data.get("features", [])
        all_features.extend(page)
        print(f"  ดึงหน้า offset={offset}: {len(page)} features (รวม {len(all_features)})")
        if len(page) < page_size:
            break
        offset += page_size
        time.sleep(0.2)

    print(f"  clip {len(all_features)} features ตามขอบเขตจังหวัด แล้วลดความละเอียด…")
    features = []
    for f in all_features:
        try:
            geom = shape(f["geometry"]).buffer(0)
            clipped = geom.intersection(boundary)
            if clipped.is_empty:
                continue
            # ป่า/ไม่ใช่ป่า เป็นแค่ backdrop อ้างอิง ไม่ต้องละเอียดเท่าขอบเขตพื้นที่คุ้มครอง
            # → ใช้ tolerance หยาบกว่า (~111 ม.) ลดขนาดไฟล์ลงมาก (มี 1,487 features)
            simplified = clipped.simplify(0.001, preserve_topology=True)
            if simplified.is_empty:
                continue
            props = dict(f.get("properties") or {})
            features.append({"type": "Feature", "geometry": mapping(simplified), "properties": props})
        except Exception:
            continue
    print(f"  เหลือ {len(features)} features หลัง clip+simplify")
    save_geojson(features, "kanchanaburi_forest_cover.geojson")
    return features


if __name__ == "__main__":
    phase_a_wildlife_sanctuary()
    _boundary = get_kanchanaburi_boundary()
    phase_b_national_park(_boundary)
    phase_c_non_hunting_area(_boundary)
    phase_d_forest_cover(_boundary)
