"""
backup_elephant_log.py — ดึงจุดพบช้างจากบันทึกกลาง (Google Sheets) มาเก็บ snapshot
ไว้ใน git เป็นไฟล์ kanchanaburi_elephant_log_backup.json

ใช้เป็น backup/ประวัติ ไม่ใช่ระบบ sync หลัก — dashboard ยังคงอ่าน/เขียนบันทึกกลางผ่าน
Google Sheets โดยตรง (ดู backend/SETUP.md) ไฟล์นี้แค่ snapshot ทับทุกครั้งที่รัน แล้วให้
git commit history เป็นตัวเก็บ "ประวัติการเปลี่ยนแปลง" แทน (ดู diff ย้อนหลังได้ผ่าน git log)

รันอัตโนมัติผ่าน .github/workflows/backup_elephant_log.yml (ตามตารางเวลา + รันมือได้)
ไม่ต้องรันเองตามปกติ

ติดตั้ง: pip install requests
รัน:    SHEETS_URL="https://script.google.com/macros/s/XXXX/exec" python backup_elephant_log.py
"""

import json
import os
import sys
import requests

OUTPUT_FILE = "kanchanaburi_elephant_log_backup.json"


def main():
    sheets_url = os.environ.get("SHEETS_URL", "").strip()
    if not sheets_url:
        print("⚠️  ไม่พบ SHEETS_URL (ตั้งค่าผ่าน environment variable) — ข้ามการ backup")
        sys.exit(0)  # ไม่ error ทั้ง workflow ถ้ายังไม่ได้ตั้งค่า secret

    print("🐘 กำลังดึงจุดพบช้างจากบันทึกกลาง…")
    r = requests.get(sheets_url, params={"type": "elephant"}, timeout=30)
    r.raise_for_status()
    data = r.json()
    if not data.get("ok"):
        print(f"❌ backend ตอบกลับ error: {data.get('error')}")
        sys.exit(1)

    entries = sorted(data.get("entries", []), key=lambda e: (e.get("date") or "", e.get("time") or ""))
    snapshot = {
        "_meta": {
            "description": "Snapshot ของจุดพบช้างจากบันทึกกลาง (Google Sheets) — เก็บไว้เป็น backup/"
                            "ประวัติใน git เท่านั้น ไม่ใช่แหล่งข้อมูลจริงที่ dashboard ใช้งาน",
            "source": "Google Sheets (elephant_log) ผ่าน Apps Script",
            "count": len(entries),
        },
        "entries": entries,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=1)
        f.write("\n")

    print(f"✅ บันทึกแล้ว: {OUTPUT_FILE} ({len(entries)} จุด)")


if __name__ == "__main__":
    main()
