"""
fetch_species.py — ข้อมูลสัตว์ป่าที่พบในพื้นที่อนุรักษ์ (กาญจนบุรี)
บันทึกเป็น kanchanaburi_species.json — object คีย์ด้วย name_key ตรงกับ
kanchanaburi_wildlife_sanctuary.geojson / kanchanaburi_national_park.geojson

รัน fetch_forest.py ก่อนเสมอ (ต้องมี name_key จากไฟล์ที่ fetch_forest.py สร้าง)

หลักการ: กรมอุทยานฯ (catalog.dnp.go.th) มีข้อมูลสัตว์ป่าอยู่หลายชุด รูปแบบต่างกัน:

  1. เขตรักษาพันธุ์สัตว์ป่า — มีรายงาน PDF แยกรายเขต (ชื่อไฟล์ตรงกับชื่อเขตพอดี ทั้ง 4 เขต
     ของกาญจนบุรี: สลักพระ, ห้วยขาแข้ง, ทุ่งใหญ่นเรศวร (ตะวันออก+ตะวันตก), อุ้มผาง)
     → ตรวจสอบด้วยตาจริงจากไฟล์ PDF ต้นฉบับแล้วคัดลอกตัวเลขสรุปมา (จำนวนชนิดสัตว์เลี้ยงลูกด้วยนม/
     นก/สัตว์เลื้อยคลาน/สัตว์สะเทินน้ำสะเทินบก) — ไม่ได้ auto-parse ตารางรายชนิดเต็ม เพราะ PDF
     เป็นตารางหลายคอลัมน์ ตัวแยกข้อความอัตโนมัติ (pypdf) เรียงลำดับข้อความผิดคอลัมน์บ่อย เสี่ยง
     จับคู่ชื่อสัตว์กับชื่อวิทยาศาสตร์ผิดตัว (ใช้เพื่อตอบสนองไฟป่า ความถูกต้องสำคัญกว่าความละเอียด)

  2. อุทยานแห่งชาติ — มีไฟล์ CSV โครงสร้างเรียบร้อย "ชนิดสัตว์ในพื้นที่อุทยานแห่งชาติ" แต่สำรวจ
     ครบแค่ 43 อุทยานทั่วประเทศ (ไม่ครบทุกอุทยาน) — ในกาญจนบุรีมีแค่ "อุทยานแห่งชาติเฉลิมรัตนโกสินทร์"
     ที่อยู่ในชุดนี้ (เอราวัณ/ไทรโยค/เขาแหลม/ทองผาภูมิ/ศรีนครินทร์/ลำคลองงู ไม่มีข้อมูลในชุดนี้)
     ⚠️ ข้อจำกัด: ขอบเขต GIS ของอุทยานฯ ในกาญจนบุรี (ดู fetch_forest.py Phase B) ไม่มีชื่อเฉพาะ
     รายอุทยาน (รวมเป็นก้อนเดียว/ระบุแค่ลำดับพื้นที่) จึงผูกข้อมูลสัตว์ชุดนี้เป็น "ข้อมูลระดับภาค"
     ไม่ผูกกับ polygon feature ใดเจาะจง — แสดงเป็นข้อมูลเสริมแยกต่างหาก

  3. เขตห้ามล่าสัตว์ป่า — มีรายงาน PDF แยกรายเขตเหมือนข้อ 1 แต่ไม่พบชื่อที่ตรงกับ 3 เขตในกาญจนบุรี
     (ขอบเขต GIS ก็ไม่มีชื่อเฉพาะเช่นกัน — ดู fetch_forest.py Phase C) จึงไม่มีข้อมูลสัตว์ป่าให้ผูก

ติดตั้ง: pip install requests
รัน:    python fetch_species.py
"""

import csv
import io
import json
import requests

HEADERS = {"User-Agent": "curl/8.7.1"}

# ═══════════════════════════════════════════════════════
#  เขตรักษาพันธุ์สัตว์ป่า — สรุปจากรายงาน PDF รายเขตของ DNP (ตรวจสอบด้วยตาจากต้นฉบับ)
#  ที่มา: catalog.dnp.go.th dataset "ชนิดสัตว์ในพื้นที่เขตรักษาพันธุ์สัตว์ป่า" (dnp09_data12_01)
# ═══════════════════════════════════════════════════════
SANCTUARY_SPECIES_SUMMARY = {
    "สลักพระ": {
        "source_pdf": "https://catalog.dnp.go.th/dataset/ae030213-bc63-49e6-8661-e961afb4b887/resource/ab021bb8-e51d-48b6-93db-6957a73f3e0f/download/8.-.pdf",
        "mammals": 63, "birds": 191, "reptiles": 39, "amphibians": 18,
        "note": "ข้อมูลจากแผนแม่บทเขตรักษาพันธุ์สัตว์ป่าสลักพระ (สถาบันวิจัยวิทยาศาสตร์และเทคโนโลยีแห่งประเทศไทย, 2543)",
    },
    "ห้วยขาแข้ง": {
        "source_pdf": "https://catalog.dnp.go.th/dataset/ae030213-bc63-49e6-8661-e961afb4b887/resource/1df35a72-e47a-4acb-bc75-e388aad61385/download/6.-.pdf",
        "mammals": 85, "birds": 472, "reptiles": 104, "amphibians": 49,
        "note": "มรดกโลกทางธรรมชาติ (ร่วมกับทุ่งใหญ่นเรศวร) — ความหลากหลายทางชีวภาพสูงที่สุดแห่งหนึ่งในเอเชียตะวันออกเฉียงใต้",
    },
    "ทุ่งใหญ่นเรศวร": {
        "source_pdf_east": "https://catalog.dnp.go.th/dataset/ae030213-bc63-49e6-8661-e961afb4b887/resource/3092e9f8-6984-44b9-91cf-63dae6d91dd0/download/9.-.pdf",
        "source_pdf_west": "https://catalog.dnp.go.th/dataset/ae030213-bc63-49e6-8661-e961afb4b887/resource/16d45a89-2133-4d4f-8ae5-37c26915f092/download/10.-.pdf",
        "east": {"mammals": 82, "birds": 314, "reptiles": 74, "amphibians": 45},
        "west": {"mammals": 69, "birds": 308, "reptiles": 49, "amphibians": 15},
        "note": "มรดกโลกทางธรรมชาติ — แบ่งเป็นด้านตะวันออก/ตะวันตก คนละหน่วยจัดการ ตัวเลขจึงแยกกัน (ไม่รวมเพราะสัตว์ซ้ำกันได้)",
    },
    "อุ้มผาง": {
        "source_pdf": "https://catalog.dnp.go.th/dataset/ae030213-bc63-49e6-8661-e961afb4b887/resource/f992a1a7-4caa-4b20-9a2d-05d92e481178/download/12.-.pdf",
        "mammals": 56, "birds": 339, "reptiles": 78, "amphibians": 56,
        "note": "ข้อมูลจากการสำรวจรวม 4 กลุ่มสัตว์มีกระดูกสันหลัง",
    },
}

# ═══════════════════════════════════════════════════════
#  อุทยานแห่งชาติ — CSV โครงสร้างจริงจาก DNP (dataset "animalnationalpark")
#  ครอบคลุมแค่ 43 อุทยานทั่วประเทศ — ในกาญจนบุรีมีแค่เฉลิมรัตนโกสินทร์
# ═══════════════════════════════════════════════════════
NATIONAL_PARK_ANIMAL_CSV = "https://catalog.dnp.go.th/dataset/e17f48f5-6270-45f8-bb55-69732e566363/resource/a536495c-3e3f-428e-bca7-fa1a5c9847a0/download/animalnp01-1.csv"
NATIONAL_PARK_NAME_FILTER = "เฉลิมรัตนโกสินทร์"


def fetch_chaloem_rattanakosin_species():
    print("🦌 กำลังดึงรายชื่อสัตว์ป่า อุทยานแห่งชาติเฉลิมรัตนโกสินทร์ (จาก DNP CSV)…")
    try:
        r = requests.get(NATIONAL_PARK_ANIMAL_CSV, headers=HEADERS, timeout=60)
        r.raise_for_status()
        text = r.content.decode("utf-8-sig", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        species = []
        for row in reader:
            if NATIONAL_PARK_NAME_FILTER not in (row.get("PTA_NAM_T") or ""):
                continue
            common = (row.get("COM_NAME_T") or "").strip()
            sci = (row.get("SCI_N_E") or "").strip()
            if not common:
                continue
            species.append({
                "common_th": common,
                "sci": sci,
                "family": (row.get("FAM_N_E") or "").strip(),
                "iucn": (row.get("IUCN2004") or "").strip(),
                "cites": (row.get("CITES") or "").strip(),
            })
        print(f"  ✅ พบ {len(species)} ชนิด")
        return species
    except Exception as e:
        print(f"  ⚠️ ดึงไม่สำเร็จ: {e} — จะข้ามส่วนนี้ไป")
        return []


def build():
    chaloem_species = fetch_chaloem_rattanakosin_species()

    result = {
        "_meta": {
            "description": "ข้อมูลสัตว์ป่าที่พบในพื้นที่อนุรักษ์ กาญจนบุรี — คีย์หลักตรงกับ name_key ของ "
                            "kanchanaburi_wildlife_sanctuary.geojson (ผูกตรงตามชื่อ)",
            "source": "catalog.dnp.go.th (กรมอุทยานแห่งชาติ สัตว์ป่า และพันธุ์พืช)",
        },
        "sanctuaries": SANCTUARY_SPECIES_SUMMARY,
        "national_park_supplementary": {
            "name": "อุทยานแห่งชาติเฉลิมรัตนโกสินทร์",
            "note": "ข้อมูลนี้เป็นข้อมูลเสริมระดับอุทยาน ไม่ได้ผูกกับ polygon feature เจาะจงใน "
                    "kanchanaburi_national_park.geojson เพราะไฟล์ GIS ต้นทางไม่มีชื่อเฉพาะรายอุทยาน "
                    "(ดูหมายเหตุใน fetch_forest.py Phase B)",
            "species_count": len(chaloem_species),
            "species": chaloem_species,
        },
    }

    with open("kanchanaburi_species.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(f"\n✅ บันทึกแล้ว: kanchanaburi_species.json")
    print(f"   เขตรักษาพันธุ์ฯ: {len(SANCTUARY_SPECIES_SUMMARY)} เขต (ข้อมูลสรุป)")
    print(f"   อุทยานฯ เสริม: {NATIONAL_PARK_NAME_FILTER} ({len(chaloem_species)} ชนิด)")


if __name__ == "__main__":
    build()
