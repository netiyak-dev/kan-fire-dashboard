"""
build_forest_type_stats.py — สร้างไฟล์สถิติองค์ประกอบชนิดป่าระดับจังหวัด (กาญจนบุรี)
บันทึกเป็น kanchanaburi_forest_type_stats.geojson (1 feature = ขอบเขตจังหวัด + ตารางแนบ)

หลักการ: "ชนิดป่า" (ป่าดิบแล้ง/ป่าเบญจพรรณ/ป่าเต็งรัง ฯลฯ) ไม่มีไฟล์ GIS ให้ดาวน์โหลดที่ไหนเลย
  (catalog.dnp.go.th, data.forest.go.th มีแต่หน้ารายงาน — ลิงก์ shapefile จริงตายแล้ว/ล็อกอิน)
  แต่ตัวเลขจริงของกาญจนบุรีมีอยู่ในรายงานฉบับสมบูรณ์ของกรมป่าไม้ (final-report-2561.pdf)
  หน้า 126 "4.7.46 จังหวัดกาญจนบุรี" — คัดลอกมาที่นี่ (hand-transcribed, ตรวจแล้วจากไฟล์ PDF จริง)

  ข้อจำกัดสำคัญ: นี่คือสถิติ "ระดับจังหวัด" (พื้นที่รวมแต่ละชนิดป่าทั่วทั้งจังหวัด) ไม่ใช่ขอบเขต
  เชิงพื้นที่ย่อยว่าจุดไหนเป็นป่าชนิดใด (แผนที่จริงเป็นภาพ raster ฝังใน PDF หน้า 239 ดึงเป็น
  vector ไม่ได้) รายงานยังระบุด้วยว่าความแม่นยำการจำแนกชนิดป่าระดับประเทศอยู่ที่ 80.43% เท่านั้น

ติดตั้ง: pip install requests shapely
รัน:    python build_forest_type_stats.py
"""

import json
from shapely.geometry import mapping
from fetch_forest import get_kanchanaburi_boundary, save_geojson

SOURCE_PDF = "https://www.forest.go.th/land/wp-content/uploads/sites/29/2019/03/final-report-2561.pdf"
SOURCE_PAGE = 126
SURVEY_YEAR = "2560-2561"

# ตาราง "4.7.46 จังหวัดกาญจนบุรี §6 ข้อมูลชนิดป่าของจังหวัดกาญจนบุรี" หน้า 126 ของ PDF ต้นฉบับ
FOREST_TYPES = [
    {"name": "ป่าเบญจพรรณ",             "name_en": "Mixed Deciduous",        "area_rai": 5895635.30, "percent": 48.66},
    {"name": "ป่าดิบเขา",                "name_en": "Hill/Montane Evergreen", "area_rai": 1054411.78, "percent": 8.70},
    {"name": "ป่าฟื้นฟูตามธรรมชาติ",     "name_en": "Naturally Regenerating", "area_rai": 104691.97,  "percent": 0.86},
    {"name": "ป่าทุ่ง",                  "name_en": "Grassland",              "area_rai": 81051.81,   "percent": 0.67},
    {"name": "สวนป่าสัก",                "name_en": "Teak Plantation",        "area_rai": 67579.57,   "percent": 0.56},
    {"name": "ป่าดิบแล้ง",               "name_en": "Dry Evergreen",          "area_rai": 223336.42,  "percent": 1.84},
    {"name": "ป่าเต็งรัง",               "name_en": "Dry Dipterocarp",        "area_rai": 35848.77,   "percent": 0.30},
    {"name": "ป่าไผ่",                   "name_en": "Bamboo",                 "area_rai": 34445.18,   "percent": 0.28},
    {"name": "ป่าบึงน้ำจืด",             "name_en": "Freshwater Swamp",       "area_rai": 5920.37,    "percent": 0.05},
    {"name": "สวนป่าอื่นๆ",              "name_en": "Other Plantation",       "area_rai": 622.84,     "percent": 0.01},
    {"name": "สังคมพืชลานหิน",           "name_en": "Rock-platform Vegetation","area_rai": 987.78,    "percent": 0.01},
]
FOREST_TYPES.sort(key=lambda t: -t["area_rai"])

TOTAL_FOREST_RAI = sum(t["area_rai"] for t in FOREST_TYPES)
TOTAL_FOREST_PERCENT = round(sum(t["percent"] for t in FOREST_TYPES), 2)

# แนวโน้มพื้นที่ป่ารวม 5 ปี (ไร่) จากตารางเดียวกันในหน้า 126
TREND_5Y = [
    {"year": "2556-57", "area_rai": 7572995.53},
    {"year": "2557-58", "area_rai": 7558723.94},
    {"year": "2558-59", "area_rai": 7543182.05},
    {"year": "2559-60", "area_rai": 7530030.80},
    {"year": "2560-61", "area_rai": 7504531.79},
]

ACCURACY_CAVEAT = "ความแม่นยำการจำแนกชนิดป่าระดับประเทศ 80.43% (จากจุดสำรวจภาคสนาม 741 จุด) — ตัวเลขนี้เป็นค่าประมาณระดับจังหวัด ไม่ใช่ขอบเขตเชิงพื้นที่ย่อยรายตำบล/อำเภอ"
SPATIAL_NOTE = "แผนที่ชนิดป่าเชิงพื้นที่ของกาญจนบุรีมีอยู่จริง แต่เป็นภาพ raster ฝังในหน้า 239 ของรายงาน PDF ต้นฉบับ ไม่มีข้อมูล vector ให้ดึงมาแสดงเป็นขอบเขตย่อยบนแผนที่นี้ได้"


def build():
    print("🌲 กำลังสร้างสถิติองค์ประกอบชนิดป่า (กาญจนบุรี)…")
    boundary = get_kanchanaburi_boundary()
    # ใช้แค่แสดงขอบเขต+รับคลิก ไม่ต้องละเอียดเท่าขอบเขตพื้นที่คุ้มครอง — ลดขนาดไฟล์
    boundary = boundary.simplify(0.001, preserve_topology=True)

    feature = {
        "type": "Feature",
        "geometry": mapping(boundary),
        "properties": {
            "province": "กาญจนบุรี",
            "survey_year": SURVEY_YEAR,
            "source_pdf": SOURCE_PDF,
            "source_page": SOURCE_PAGE,
            "source_note": SPATIAL_NOTE,
            "accuracy_caveat": ACCURACY_CAVEAT,
            "total_forest_rai": round(TOTAL_FOREST_RAI, 2),
            "total_forest_percent": TOTAL_FOREST_PERCENT,
            "types_json": json.dumps(FOREST_TYPES, ensure_ascii=False),
            "trend_5y_json": json.dumps(TREND_5Y, ensure_ascii=False),
        },
    }
    save_geojson([feature], "kanchanaburi_forest_type_stats.geojson")
    print(f"  พื้นที่ป่ารวม {TOTAL_FOREST_RAI:,.0f} ไร่ ({TOTAL_FOREST_PERCENT}%) จาก {len(FOREST_TYPES)} ชนิดป่า")
    for t in FOREST_TYPES:
        print(f"    {t['name']:20s} {t['area_rai']:>12,.2f} ไร่  ({t['percent']}%)")


if __name__ == "__main__":
    build()
