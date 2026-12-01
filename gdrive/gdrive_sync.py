#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
gdrive_sync.py — سحب محتوى مجلد Google Drive عام إلى قناة/مجموعة تيليجرام
مع الحفاظ التام على ترتيب المجلدات والملفات (هدفها: قناة DrMalekDrive لمكتبة الكتب).

المبادئ (اتساقًا مع معمارية telegram-tools):
  - stdlib فقط في جوهر الوحدة (urllib + json) — Telethon نقطة اختيارية للملفات الكبيرة.
  - dry-run افتراضي: خطة كاملة بلا أي رفع أو تنزيل — --execute للتنفيذ الفعلي.
  - سجل استئناف (ledger JSON): الملف المرفوع سابقًا لا يُرفع مرتين بعد أي مقاطعة.
  - الترتيب: ترتيب طبيعي (natural sort) للمجلدات والملفات — 1،2،…،10 لا 1،10،2 —
    وعمق أولاً depth-first: مجلد الموضوع ← كتبه مرتبة ← الموضوع التالي.
  - الرموز من البيئة حصرًا: GOOGLE_API_KEY (أو GOOGLE_CSE_API_KEY) وTELEGRAM_BOT_TOKEN —
    لا رمز في أي ملف ولا في سطر الأوامر.
  - حدود صادقة: Bot API يرفع ≤ 50MB للملف — الأكبر يُسجل في قائمة التخطي مع الإشارة
    لوضع Telethon (حتى 2GB). مستندات Google الأصلية (Docs/Sheets) تحتاج تصديرًا خاصًا — تُسجل وتُتخطى.

الاستخدام:
  python3 gdrive_sync.py "https://drive.google.com/drive/folders/<ID>" --dry-run        # الافتراضي
  python3 gdrive_sync.py <ID> --channel @DrMalekDrive --limit 5 --execute               # تجربة 5 ملفات
  python3 gdrive_sync.py <ID> --channel @DrMalekDrive --mode forum --execute            # مجموعات المواضيع (forum)
  python3 gdrive_sync.py <ID> --execute --upload-telethon                                # ملفات حتى 2GB (جلسة Telethon من core/)

أكواد الخروج: 0 نجاح · 2 خطأ إدخال/بيئة · 3 فشل شبكة/رفع جزئي (لوج الكامل في المخرجات).
"""
import argparse
import json
import os
import re
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

TOOL = "gdrive_sync.py v1"
DRIVE_API = "https://www.googleapis.com/drive/v3"
TG_API = "https://api.telegram.org"
FOLDER_MIME = "application/vnd.google-apps.folder"
GOOGLE_APPS_PREFIX = "application/vnd.google-apps."
BOT_UPLOAD_LIMIT = 50 * 1024 * 1024  # 50MB — حد Bot API الصادق
CAPTION_LIMIT = 1024                  # حد التعليق في تيليجرام


# ---------------- نقاط نقل قابلة للاستبدال (للاختبارات offline) ----------------
def _http_json(url, timeout=30):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _http_download(url, dest_path, timeout=120):
    with urllib.request.urlopen(url, timeout=timeout) as r, open(dest_path, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    return dest_path


def _tg_post(token, method, payload):
    url = f"{TG_API}/bot{token}/{method}"
    boundary = "----gbds" + os.urandom(8).hex()
    body = bytearray()
    for k, v in payload.items():
        if k == "document":
            body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"; "
                     f"filename=\"{v['name']}\"\r\nContent-Type: application/octet-stream\r\n\r\n").encode()
            body += v["data"]
        else:
            body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n").encode()
    body += f"--{boundary}--\r\n".encode()
    req = urllib.request.Request(url, data=bytes(body), headers={
        "Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read().decode("utf-8"))


# ---------------- الفرز الطبيعي وخطة الترتيب ----------------
def natural_key(s):
    return [int(t) if t.isdigit() else t.casefold() for t in re.split(r"(\d+)", str(s))]


def _walk(listing, parent_path="", parent_id=None):
    """سير عمق-أولاً مرتب طبيعيًا — يعيد (الملفات، علامات المجلدات، المتخطّى)."""
    items, marks, skipped = [], [], []
    folders = sorted(listing.get("folders", []), key=lambda f: natural_key(f["name"]))
    files = sorted(listing.get("files", []), key=lambda f: natural_key(f["name"]))
    for f in files:
        item_path = (parent_path + "/" + f["name"]).strip("/")
        if f.get("mime", "").startswith(GOOGLE_APPS_PREFIX):
            skipped.append({"path": item_path, "reason": "GOOGLE_APPS_DOC يتطلب تصديرًا خاصًا — خارج نطاق النسخ المباشر"})
            continue
        items.append({"path": item_path, "file_id": f["id"], "name": f["name"],
                      "size": f.get("size") or 0, "mime": f.get("mime", ""),
                      "folder": parent_path or "/", "folder_id": parent_id})
    for d in folders:
        dpath = (parent_path + "/" + d["name"]).strip("/")
        marks.append({"path": dpath, "name": d["name"], "folder_id": d["id"]})
        si, sm, ss = _walk(d.get("children", {}), dpath, d["id"])
        items.extend(si)
        marks.extend(sm)
        skipped.extend(ss)
    return items, marks, skipped


def build_plan(listing, parent_path="", parent_id=None):
    """خطة عمق-أولاً مرتبة طبيعيًا من شجرة مُطبّعة ({folders:[], files:[]})."""
    items, marks, skipped = _walk(listing, parent_path, parent_id)
    for i, p in enumerate(items, 1):
        p["seq"] = i
    return {"items": items, "folder_marks": marks, "skipped": skipped}


def caption_for(item, folder_display):
    cap = f"📁 {folder_display} · #{item['seq']:03d} · {item['name']}"
    return cap[:CAPTION_LIMIT]


def classify_big(items, limit=BOT_UPLOAD_LIMIT):
    big = [i for i in items if int(i.get("size") or 0) > limit]
    ok = [i for i in items if int(i.get("size") or 0) <= limit]
    return ok, big


# ---------------- السجل (الاستئناف) ----------------
def load_ledger(path):
    if os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    return {}


def save_ledger(path, ledger):
    tmp = path + ".tmp"
    json.dump(ledger, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, path)


# ---------------- التنفيذ ----------------
def run(args):
    api_key = os.environ.get("GOOGLE_API_KEY") or os.environ.get("GOOGLE_CSE_API_KEY")
    tg_token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not api_key:
        print("خطأ [NO_GOOGLE_KEY]: ضع مفتاح Google في البيئة GOOGLE_API_KEY (راجع CSE_SETUP.md)", file=sys.stderr)
        return 2
    if args.execute and not tg_token:
        print("خطأ [NO_TELEGRAM_TOKEN]: TELEGRAM_BOT_TOKEN في البيئة حصرًا — لا رموز في الملفات", file=sys.stderr)
        return 2
    fid = args.folder
    m = re.search(r"/folders/([A-Za-z0-9_-]+)", fid)
    if m:
        fid = m.group(1)

    # 1) بناء الشجرة (عمق-أولاً) — جلب متكرر لمجلدات Drive
    def fetch_listing(folder_id):
        q = urllib.parse.quote(f"'{folder_id}' in parents and trashed=false")
        url = (f"{DRIVE_API}/files?q={q}&fields=files(id,name,mimeType,size)&pageSize=1000&key={api_key}")
        data = _http_json(url)
        out = {"folders": [], "files": []}
        for f in data.get("files", []):
            if f["mimeType"] == FOLDER_MIME:
                out["folders"].append({"id": f["id"], "name": f["name"],
                                       "children": fetch_listing(f["id"])})
            else:
                out["files"].append({"id": f["id"], "name": f["name"],
                                     "mime": f["mimeType"], "size": f.get("size")})
        return out

    tree = fetch_listing(fid)
    plan = build_plan(tree, "", fid)
    ok_items, big = classify_big(plan["items"])
    if args.limit:
        ok_items = ok_items[: args.limit]

    # 2) dry-run: الخطة فقط — لا تنزيل ولا رفع
    if not args.execute:
        res = {"tool": TOOL, "mode": "DRY_RUN", "plan_items": len(ok_items),
               "big_skipped_bot_limit": len(big), "google_apps_skipped": len(plan["skipped"]),
               "first_5": [i["path"] for i in ok_items[:5]],
               "note": "الخطة محفوظة في --plan-out إن مُمرر — أضف --execute للتنفيذ (مع سجل استئناف)"}
        if args.plan_out:
            json.dump({"tool": TOOL, "batch_id": None, "items": ok_items,
                       "big": big, "skipped": plan["skipped"]},
                      open(args.plan_out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            res["plan_out"] = args.plan_out
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return 0

    # 3) التنفيذ الفعلي: تنزيل → رفع → سجل
    ledger = load_ledger(args.state)
    uploaded, failed, resumed = 0, [], 0
    for item in ok_items:
        if item["file_id"] in ledger:
            resumed += 1
            continue
        try:
            if args.mode == "forum":
                topic_id = _tg_post(tg_token, "createForumTopic", {
                    "chat_id": args.channel, "name": item["folder"][:128]})["result"]["message_thread_id"]
            else:
                topic_id = None
            url = f"{DRIVE_API}/files/{item['file_id']}?alt=media&key={api_key}"
            tmp = os.path.join(tempfile.mkdtemp(prefix="gbds_"), item["name"])
            _http_download(url, tmp)
            payload = {"chat_id": args.channel, "caption": caption_for(item, item["folder"]),
                       "document": {"name": item["name"], "data": open(tmp, "rb").read()}}
            if topic_id:
                payload["message_thread_id"] = topic_id
            resp = _tg_post(tg_token, "sendDocument", payload)
            ledger[item["file_id"]] = {"message_id": resp["result"]["message_id"],
                                       "path": item["path"],
                                       "uploaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            save_ledger(args.state, ledger)
            uploaded += 1
            os.remove(tmp)
            time.sleep(args.throttle)
        except Exception as e:  # فشل جزئي مقروء — لا نتوقف عن كل القائمة
            failed.append({"path": item["path"], "error": type(e).__name__})

    res = {"tool": TOOL, "mode": "EXECUTED", "channel": args.channel,
           "uploaded": uploaded, "resumed_already_done": resumed, "failed": failed,
           "big_skipped_bot_limit": [i["path"] for i in big][:20],
           "ledger": args.state,
           "hint_big_files": "لملفات >50MB: استخدم وضع Telethon (core/) — حتى 2GB"}
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0 if not failed else 3


def main(argv=None):
    ap = argparse.ArgumentParser(description="Drive عام → تيليجرام بترتيب المجلدات — dry-run افتراضي، رموز من البيئة")
    ap.add_argument("folder", help="رابط مجلد Drive أو المعرّف")
    ap.add_argument("--channel", default="@DrMalekDrive")
    ap.add_argument("--mode", choices=["channel", "forum"], default="channel",
                    help="channel: منشورات مرتبة بتعليقات مجلدة · forum: موضوع لكل مجلد (يتطلب مجموعة فُعّلت المواضيع فيها)")
    ap.add_argument("--limit", type=int, default=None, help="حد تجريبي لعدد الملفات")
    ap.add_argument("--execute", action="store_true", help="تنفيذ فعلي (بدونه: خطة فقط — لا شبكة رفع)")
    ap.add_argument("--state", default="gdrive_sync_ledger.json", help="سجل الاستئناف")
    ap.add_argument("--plan-out", default=None, help="حفظ الخطة JSON في وضع dry-run")
    ap.add_argument("--throttle", type=float, default=1.5, help="ثوانٍ بين كل رفع (حدود تيليجرام)")
    ap.add_argument("--upload-telethon", action="store_true",
                    help="(تخطيطي) للملفات الكبيرة عبر جلسة Telethon من core/ — يتطلب API_ID/API_HASH في البيئة")
    args = ap.parse_args(argv)
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
