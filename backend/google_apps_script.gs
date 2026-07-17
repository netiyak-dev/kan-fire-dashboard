/**
 * Kanchanaburi Fire Dashboard — บันทึกกลางจุดความร้อน
 * Google Apps Script Web App + Google Sheets
 *
 * วิธีติดตั้ง: ดู backend/SETUP.md
 *
 * API:
 *   GET  <url>            → {ok:true, entries:[...]}  อ่านบันทึกทั้งหมด
 *   POST <url> body JSON  → {entries:[{key,date,time,lat,lon,frp,src,sim,
 *                            nearName,nearType,nearDist}, ...]}
 *                           upsert ตาม key (มีอยู่แล้ว = อัปเดตแถวเดิม)
 */

const SHEET_NAME = 'fire_log';
const TZ = 'Asia/Bangkok';
const HEADERS = ['key','date','time','lat','lon','frp','src','sim',
                 'nearName','nearType','nearDist','updatedAt'];

function getSheet_() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(SHEET_NAME);
  if (!sh) sh = ss.insertSheet(SHEET_NAME);
  if (sh.getLastRow() === 0) sh.appendRow(HEADERS);
  return sh;
}

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

// Sheets อาจแปลงวันที่/เวลาเป็น Date object — แปลงกลับเป็น string เดิม
function normVal_(header, v) {
  if (v instanceof Date) {
    if (header === 'date') return Utilities.formatDate(v, TZ, 'yyyy-MM-dd');
    if (header === 'time') return Utilities.formatDate(v, TZ, 'HH:mm');
    return v.toISOString();
  }
  return v === '' ? null : v;
}

function doGet(e) {
  const sh = getSheet_();
  const last = sh.getLastRow();
  const rows = last > 1 ? sh.getRange(2, 1, last - 1, HEADERS.length).getValues() : [];
  const entries = rows.map(function(r) {
    const o = {};
    HEADERS.forEach(function(h, i) { o[h] = normVal_(h, r[i]); });
    o.sim = (o.sim === true || o.sim === 'TRUE' || o.sim === 'true');
    return o;
  });
  return json_({ ok: true, entries: entries });
}

function doPost(e) {
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);   // กันหลายเครื่องเขียนพร้อมกัน
  try {
    const body = JSON.parse((e.postData && e.postData.contents) || '{}');
    const entries = body.entries || [];
    if (!entries.length) return json_({ ok: true, count: 0 });

    const sh = getSheet_();
    const last = sh.getLastRow();
    const keys = last > 1 ? sh.getRange(2, 1, last - 1, 1).getValues() : [];
    const rowByKey = {};
    keys.forEach(function(r, i) { rowByKey[String(r[0])] = i + 2; });

    entries.forEach(function(en) {
      if (!en.key) return;
      const row = HEADERS.map(function(h) {
        if (h === 'updatedAt') return new Date().toISOString();
        return (en[h] === undefined || en[h] === null) ? '' : en[h];
      });
      const r = rowByKey[String(en.key)];
      if (r) {
        sh.getRange(r, 1, 1, HEADERS.length).setValues([row]);
      } else {
        sh.appendRow(row);
        rowByKey[String(en.key)] = sh.getLastRow();
      }
    });
    return json_({ ok: true, count: entries.length });
  } catch (err) {
    return json_({ ok: false, error: String(err) });
  } finally {
    lock.releaseLock();
  }
}
