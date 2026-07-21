"""
fetch_forest_type_by_area.py — เติมข้อมูลชนิดป่า (ป่าเบญจพรรณ/ป่าดิบแล้ง/ป่าไผ่ ฯลฯ)
แยกตามพื้นที่อนุรักษ์แต่ละแห่ง เข้าไปในไฟล์ที่ fetch_forest.py สร้างไว้แล้ว

รัน fetch_forest.py ก่อนเสมอ (ต้องมี kanchanaburi_wildlife_sanctuary.geojson,
kanchanaburi_national_park.geojson, kanchanaburi_non_hunting_area.geojson อยู่แล้ว)

หลักการ: catalog.dnp.go.th/dataset/type_forest มีตาราง CSV แยกชนิดป่าตามชื่อ
พื้นที่อนุรักษ์จริง (ไม่ใช่แค่ระดับจังหวัดเหมือน build_forest_type_stats.py) — กรอง
เฉพาะกาญจนบุรีได้ 18 พื้นที่ที่มีชื่อจริง (เอราวัณ, ไทรโยค, เฉลิมรัตนโกสินทร์, ฯลฯ)

การจับคู่:
  - เขตรักษาพันธุ์สัตว์ป่า (4 เขต) — จับคู่ตรงด้วยชื่อ (name_key เดียวกับที่ fetch_forest.py
    ใส่ไว้แล้ว); ทุ่งใหญ่นเรศวร รวมด้านตะวันออก+ตะวันตกเป็นก้อนเดียว (สัดส่วนพื้นที่ต่างกันมาก
    เพราะฝั่งตะวันออกอยู่นอกกาญจนบุรีเป็นส่วนใหญ่)
  - อุทยานแห่งชาติ — ขอบเขต GIS ไม่มีชื่อรายอุทยาน (รวมเป็น 2 ก้อน: กลุ่มใหญ่ฝั่งตะวันตก +
    ก้อนเล็ก) เทียบพื้นที่รวมจาก CSV ต่ออุทยานกับพื้นที่ที่คำนวณได้จาก GIS แต่ละก้อน พบว่า
    ก้อนเล็ก (~42,153 ไร่) ใกล้เคียง "เฉลิมรัตนโกสินทร์" (~34,202 ไร่, 81%) มากที่สุดในบรรดา
    8 อุทยาน (อุทยานอื่นใหญ่กว่านี้ 7-30 เท่า) สอดคล้องกับหลักฐานอีก 2 ทาง: (1) เฉลิมรัตนโกสินทร์
    เป็นอุทยานเดียวใน 8 แห่งที่มีข้อมูลสัตว์ป่าจาก DNP (fetch_species.py) (2) ขนาดจริงของ
    เฉลิมรัตนโกสินทร์ ~36,875-59 ตร.กม. ตรงกับช่วงนี้ → ตั้งชื่อก้อนเล็กตามนี้ (พร้อม caveat
    เรื่องความคลาดเคลื่อน 19% จากคนละแหล่ง/ปีสำรวจ) ส่วนก้อนใหญ่ยังใช้ป้ายกลุ่มเดิม แต่แนบ
    รายชื่อ+สัดส่วนชนิดป่าของอีก 7 อุทยานไว้เป็นข้อมูลเสริม (ไม่ผูกพิกัดเจาะจง)
  - เขตห้ามล่าสัตว์ป่า — พื้นที่รวมจาก CSV ไม่ใกล้เคียงกับก้อน GIS ก้อนไหนเป็นพิเศษ (อาจเพราะ
    บางเขตขึ้นทะเบียนคนละจังหวัดกับที่ตั้งจริง) จึงไม่ฟันธงชื่อรายก้อน แค่แนบรายชื่อที่รู้จัก
    ไว้เป็นข้อมูลอ้างอิงทั่วไป

ติดตั้ง: pip install requests
รัน:    python fetch_forest_type_by_area.py
"""

import csv
import io
import json
from collections import defaultdict
import requests

HEADERS = {"User-Agent": "curl/8.7.1"}
TYPE_FOREST_CSV_RAI = "https://catalog.dnp.go.th/dataset/0e3bda02-a7d1-442a-b36d-296fc073b696/resource/2ddb028a-c14c-4fd5-99d7-de74c4a27e46/download/.csv"
SURVEY_YEAR = 2566
CHALOEM_RATTANAKOSIN_AREA_RAI = 42153  # พื้นที่ก้อนเล็กที่คำนวณจาก GIS (fetch_forest.py Phase B)

SANCTUARY_NAME_MAP = {
    "สลักพระ": ["สลักพระ"],
    "ห้วยขาแข้ง": ["ห้วยขาแข้ง"],
    "อุ้มผาง": ["อุ้มผาง"],
    "ทุ่งใหญ่นเรศวร": ["ทุ่งใหญ่นเรศวร ด้านตะวันตก", "ทุ่งใหญ่นเรศวร ด้านตะวันออก"],
}
NATIONAL_PARK_NAMES = ["ทองผาภูมิ", "พุเตย", "ลำคลองงู", "เขาแหลม", "เขื่อนศรีนครินทร์",
                       "เฉลิมรัตนโกสินทร์", "เอราวัณ", "ไทรโยค"]
NON_HUNTING_NAMES = ["ถ้ำละว้า-ถ้ำดาวดึงส์", "บึงเกริงกะเวียและหนองน้ำซับ",
                     "อุทยานสมเด็จพระศรีนครินทร์", "ศรีสวัสดิ์"]


def fetch_breakdown_by_area():
    """โหลด CSV แล้วรวมพื้นที่ (ไร่) ต่อ (ชื่อพื้นที่, ชนิดป่า) — มีหลายแถวย่อยต่อชื่อ+ชนิด"""
    print("🌲 กำลังดึงชนิดป่าแยกตามพื้นที่อนุรักษ์ (DNP catalog: type_forest)…")
    r = requests.get(TYPE_FOREST_CSV_RAI, headers=HEADERS, timeout=60)
    r.raise_for_status()
    text = r.content.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    totals = defaultdict(lambda: defaultdict(float))
    for row in reader:
        if "กาญจนบุรี" not in (row.get("จังหวัด") or ""):
            continue
        name = row["ชื่อพื้นที่"].strip()
        ftype = row["ชนิดป่า"].strip()
        try:
            v = float(row["จำนวนพื้นที่(ไร่)"])
        except (ValueError, TypeError):
            v = 0
        totals[name][ftype] += v
    print(f"  พบ {len(totals)} พื้นที่ในกาญจนบุรี")
    return totals


def breakdown_json(totals, names):
    """รวมหลายชื่อเข้าด้วยกัน (เช่น ทุ่งใหญ่ ตอ.+ตต.) → list [{name,area_rai,percent}] เรียงมาก→น้อย"""
    combined = defaultdict(float)
    for name in names:
        for ftype, area in totals.get(name, {}).items():
            combined[ftype] += area
    total = sum(combined.values())
    if total <= 0:
        return None
    rows = [{"name": k, "area_rai": round(v, 1), "percent": round(v / total * 100, 2)}
            for k, v in sorted(combined.items(), key=lambda kv: -kv[1])]
    return {"total_rai": round(total, 1), "types": rows}


def load_fc(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_fc(fc, path):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(fc, f, ensure_ascii=False, indent=1)


def enrich_sanctuaries(totals):
    path = "kanchanaburi_wildlife_sanctuary.geojson"
    fc = load_fc(path)
    n = 0
    for f in fc["features"]:
        key = f["properties"].get("name_key") or f["properties"].get("name")
        names = SANCTUARY_NAME_MAP.get(key)
        if not names:
            continue
        bd = breakdown_json(totals, names)
        if bd:
            f["properties"]["forest_type_breakdown"] = json.dumps(bd, ensure_ascii=False)
            f["properties"]["forest_type_year"] = SURVEY_YEAR
            n += 1
    save_fc(fc, path)
    print(f"  ✅ {path}: เติมข้อมูลชนิดป่า {n} features")


def enrich_national_parks(totals):
    path = "kanchanaburi_national_park.geojson"
    fc = load_fc(path)
    # หาก้อนที่ area_rai_calc ใกล้ CHALOEM_RATTANAKOSIN_AREA_RAI ที่สุด → ตั้งชื่อเฉพาะ
    small_piece = min(fc["features"], key=lambda f: abs(f["properties"].get("area_rai_calc", 0) - CHALOEM_RATTANAKOSIN_AREA_RAI))
    small_piece["properties"]["name"] = "อุทยานแห่งชาติเฉลิมรัตนโกสินทร์"
    small_piece["properties"]["name_key"] = "เฉลิมรัตนโกสินทร์"
    small_piece["properties"]["name_note"] = (
        "ระบุชื่อจากการเทียบพื้นที่ + ข้อมูลสัตว์ป่า/แหล่งอื่นที่สอดคล้องกัน "
        "(อาจคลาดเคลื่อนจากขอบเขตทางกฎหมายจริงบ้าง เพราะคนละแหล่งข้อมูล/ปีสำรวจ)"
    )
    bd = breakdown_json(totals, ["เฉลิมรัตนโกสินทร์"])
    if bd:
        small_piece["properties"]["forest_type_breakdown"] = json.dumps(bd, ensure_ascii=False)
        small_piece["properties"]["forest_type_year"] = SURVEY_YEAR

    # ก้อนใหญ่ (คลัสเตอร์) — แนบรายชื่อ+สัดส่วนชนิดป่าของอีก 7 อุทยาน เป็นข้อมูลเสริม (ไม่ผูกพิกัด)
    other_parks = [n for n in NATIONAL_PARK_NAMES if n != "เฉลิมรัตนโกสินทร์"]
    cluster_list = []
    for name in other_parks:
        bd_i = breakdown_json(totals, [name])
        if bd_i:
            cluster_list.append({"name": name, **bd_i})
    cluster_list.sort(key=lambda x: -x["total_rai"])
    for f in fc["features"]:
        if f is small_piece:
            continue
        f["properties"]["cluster_members"] = json.dumps(cluster_list, ensure_ascii=False)
        f["properties"]["forest_type_year"] = SURVEY_YEAR
    save_fc(fc, path)
    print(f"  ✅ {path}: ตั้งชื่อก้อนเล็ก='{small_piece['properties']['name']}', แนบ {len(cluster_list)} อุทยานในกลุ่มใหญ่")


def enrich_non_hunting(totals):
    path = "kanchanaburi_non_hunting_area.geojson"
    fc = load_fc(path)
    known_list = []
    for name in NON_HUNTING_NAMES:
        bd = breakdown_json(totals, [name])
        if bd:
            known_list.append({"name": name, **bd})
    known_list.sort(key=lambda x: -x["total_rai"])
    note = ("พื้นที่รวมจากฐานข้อมูล DNP ไม่ตรงกับขอบเขต GIS ก้อนใดก้อนหนึ่งเป็นพิเศษ "
            "(เขตห้ามล่าฯ บางแห่งอาจขึ้นทะเบียนคนละจังหวัดกับตำแหน่งจริง) จึงแสดงเป็นรายชื่อที่รู้จัก "
            "ในภาพรวม ไม่ได้ผูกกับก้อนพื้นที่เจาะจง")
    for f in fc["features"]:
        f["properties"]["known_areas_in_region"] = json.dumps(known_list, ensure_ascii=False)
        f["properties"]["known_areas_note"] = note
        f["properties"]["forest_type_year"] = SURVEY_YEAR
    save_fc(fc, path)
    print(f"  ✅ {path}: แนบรายชื่อที่รู้จัก {len(known_list)} เขต (ไม่ผูกก้อนเจาะจง)")


if __name__ == "__main__":
    totals = fetch_breakdown_by_area()
    enrich_sanctuaries(totals)
    enrich_national_parks(totals)
    enrich_non_hunting(totals)
    print("\n✅ เสร็จสิ้น — เปิด dashboard แล้วคลิกพื้นที่เพื่อดูชนิดป่าที่เติมใหม่")
