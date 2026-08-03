/**
 * Kanchanaburi Fire Dashboard — บันทึกกลาง (จุดความร้อน + จุดพบช้าง + จุดเฝ้าระวัง)
 * Google Apps Script Web App + Google Sheets
 *
 * วิธีติดตั้ง: ดู backend/SETUP.md
 *
 * API:
 *   GET  <url>                  → {ok:true, type:'fire', entries:[...]}       (default = fire)
 *   GET  <url>?type=elephant    → {ok:true, type:'elephant', entries:[...]}
 *   GET  <url>?type=watch       → {ok:true, type:'watch', entries:[...]}
 *   POST <url> body JSON        → {entries:[...]}                     (ไม่ใส่ type = fire)
 *   POST <url> body JSON        → {type:'elephant', entries:[...]}
 *   POST <url> body JSON        → {type:'watch', entries:[...]}
 *                                  upsert ตาม key (มีอยู่แล้ว = อัปเดตแถวเดิม) แยกชีตตาม type
 */

const TZ = 'Asia/Bangkok';
const SHEET_CONFIGS = {
  fire: {
    name: 'fire_log',
    headers: ['key','date','time','lat','lon','frp','src','sim',
              'nearName','nearType','nearDist','updatedAt'],
  },
  elephant: {
    name: 'elephant_log',
    headers: ['key','date','time','lat','lon','count','status',
              'reporter','phone','updatedAt'],
  },
  watch: {
    name: 'watch_log',
    headers: ['key','date','time','lat','lon','name','supervisor',
              'phone','ntfyTopic','updatedAt'],
  },
};

function resolveType_(t) {
  return SHEET_CONFIGS.hasOwnProperty(t) ? t : 'fire';  // ไม่ระบุ/ไม่รู้จัก → fire (พฤติกรรมเดิม)
}

function getSheet_(cfg) {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(cfg.name);
  if (!sh) sh = ss.insertSheet(cfg.name);
  if (sh.getLastRow() === 0) sh.appendRow(cfg.headers);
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
  const type = resolveType_(e && e.parameter && e.parameter.type);
  const cfg = SHEET_CONFIGS[type];
  const sh = getSheet_(cfg);
  const last = sh.getLastRow();
  const rows = last > 1 ? sh.getRange(2, 1, last - 1, cfg.headers.length).getValues() : [];
  const entries = rows.map(function(r) {
    const o = {};
    cfg.headers.forEach(function(h, i) { o[h] = normVal_(h, r[i]); });
    if (cfg.headers.indexOf('sim') !== -1) {
      o.sim = (o.sim === true || o.sim === 'TRUE' || o.sim === 'true');
    }
    return o;
  });
  return json_({ ok: true, type: type, entries: entries });
}

function doPost(e) {
  const lock = LockService.getScriptLock();
  lock.waitLock(20000);   // กันหลายเครื่องเขียนพร้อมกัน
  try {
    const body = JSON.parse((e.postData && e.postData.contents) || '{}');
    const type = resolveType_(body.type);
    const cfg = SHEET_CONFIGS[type];
    const entries = body.entries || [];
    if (!entries.length) return json_({ ok: true, count: 0 });

    const sh = getSheet_(cfg);
    const last = sh.getLastRow();
    const keys = last > 1 ? sh.getRange(2, 1, last - 1, 1).getValues() : [];
    const rowByKey = {};
    keys.forEach(function(r, i) { rowByKey[String(r[0])] = i + 2; });

    entries.forEach(function(en) {
      if (!en.key) return;
      const row = cfg.headers.map(function(h) {
        if (h === 'updatedAt') return new Date().toISOString();
        return (en[h] === undefined || en[h] === null) ? '' : en[h];
      });
      const r = rowByKey[String(en.key)];
      if (r) {
        sh.getRange(r, 1, 1, cfg.headers.length).setValues([row]);
      } else {
        sh.appendRow(row);
        rowByKey[String(en.key)] = sh.getLastRow();
      }
    });
    return json_({ ok: true, count: entries.length, type: type });
  } catch (err) {
    return json_({ ok: false, error: String(err) });
  } finally {
    lock.releaseLock();
  }
}
