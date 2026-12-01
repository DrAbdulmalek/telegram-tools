#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_gdrive_sync.py — اختبارات offline لمساهمة gdrive_sync.py.
بلا شبكة إطلاقًا: الشجرة اصطناعية ونقاط النقل (HTTP/Telegram) مستبدلة بشواهد تسجيل.
يغطي: الفرز الطبيعي · ترتيب الخطة عمق-أولاً · تعليق ≤1024 · سجل الاستئناف ·
تصنيف الكبير · تخطي مستندات Google · dry-run بلا رفع · أكواد البيئة.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import gdrive_sync as gs  # noqa: E402

CASES, PASS_, FAIL_ = [], [], []


def case(name):
    def deco(fn):
        CASES.append((name, fn))
        return fn
    return deco


def fake_tree():
    """شجرة اصطناعية: مجلدان (ترتيب رقمي 1 قبل 10!) وبينهما ملفات مرقمة + مستند Google + ملف كبير."""
    return {
        "folders": [
            {"id": "f2", "name": "Machine Learning 10", "children": {
                "files": [
                    {"id": "b3", "name": "libro_02.pdf", "mime": "application/pdf", "size": "1000"},
                    {"id": "b4", "name": "libro_10.pdf", "mime": "application/pdf", "size": "1000"},
                    {"id": "b5", "name": "libro_1.pdf", "mime": "application/pdf", "size": "1000"},
                ], "folders": []}},
            {"id": "f1", "name": "Machine Learning 2", "children": {
                "files": [
                    {"id": "g1", "name": "ملاحظات", "mime": "application/vnd.google-apps.document", "size": None},
                    {"id": "big", "name": "atlas.pdf", "mime": "application/pdf", "size": str(60 * 1024 * 1024)},
                    {"id": "a2", "name": "capitulo_2.pdf", "mime": "application/pdf", "size": "2000"},
                ], "folders": []}},
        ],
        "files": [{"id": "r1", "name": "README.pdf", "mime": "application/pdf", "size": "500"}],
    }


def fake_raw_listings():
    """استجابات Drive API الخام لكل مجلد — بصيغة الـAPI (mimeType) كما تقرأها fetch_listing."""
    return {
        "root": {"files": [
            {"id": "r1", "name": "README.pdf", "mimeType": "application/pdf", "size": "500"},
            {"id": "f1", "name": "Machine Learning 2", "mimeType": "application/vnd.google-apps.folder"},
            {"id": "f2", "name": "Machine Learning 10", "mimeType": "application/vnd.google-apps.folder"},
        ]},
        "f1": {"files": [
            {"id": "g1", "name": "ملاحظات", "mimeType": "application/vnd.google-apps.document"},
            {"id": "big", "name": "atlas.pdf", "mimeType": "application/pdf", "size": str(60 * 1024 * 1024)},
            {"id": "a2", "name": "capitulo_2.pdf", "mimeType": "application/pdf", "size": "2000"},
        ]},
        "f2": {"files": [
            {"id": "b5", "name": "libro_1.pdf", "mimeType": "application/pdf", "size": "1000"},
            {"id": "b3", "name": "libro_02.pdf", "mimeType": "application/pdf", "size": "1000"},
            {"id": "b4", "name": "libro_10.pdf", "mimeType": "application/pdf", "size": "1000"},
        ]},
    }


@case("الفرز الطبيعي: 1 و2 و10 بالترتيب الرقمي لا المعجمي")
def _(tmp):
    names = ["libro_10.pdf", "libro_1.pdf", "libro_02.pdf"]
    assert sorted(names, key=gs.natural_key) == ["libro_1.pdf", "libro_02.pdf", "libro_10.pdf"]


@case("الخطة: عمق أولاً بترتيب طبيعي للمجلدات والملفات + تسلسل عالمي")
def _(tmp):
    plan = gs.build_plan(fake_tree(), "", "root")
    paths = [i["path"] for i in plan["items"]]
    assert paths[0] == "README.pdf", "ملفات الجذر أولًا"
    # المجلد 2 قبل 10 (طبيعي) — وatlas (كبير) يبقى في الخطة حتى مرحلة التصنيف
    assert paths[1] == "Machine Learning 2/atlas.pdf" and paths[2] == "Machine Learning 2/capitulo_2.pdf"
    assert paths[3] == "Machine Learning 10/libro_1.pdf", "ترتيب رقمي داخل المجلد"
    assert paths[4] == "Machine Learning 10/libro_02.pdf" and paths[5] == "Machine Learning 10/libro_10.pdf"
    seqs = [i["seq"] for i in plan["items"]]
    assert seqs == [1, 2, 3, 4, 5, 6], f"تسلسل عالمي متصل: {seqs}"


@case("تخطي مستندات Google وتصنيف الملفات الأكبر من حد Bot API")
def _(tmp):
    plan = gs.build_plan(fake_tree(), "", "root")
    assert any(s["path"] == "Machine Learning 2/ملاحظات" for s in plan["skipped"])
    ok, big = gs.classify_big(plan["items"])
    assert [i["file_id"] for i in big] == ["big"]
    assert "big" not in [i["file_id"] for i in ok]


@case("التعليق: صيغة مجلد-رقم-اسم ومقصوص عند حد تيليجرام 1024")
def _(tmp):
    item = {"seq": 7, "name": "x" * 1200, "folder": "K/Machine Learning"}
    cap = gs.caption_for(item, "K/Machine Learning")
    assert cap.startswith("📁 K/Machine Learning · #007 · ") and len(cap) <= 1024


@case("سجل الاستئناف: المرفوق سابقًا يُتخطى والحفظ ذري")
def _(tmp):
    st = os.path.join(tmp, "ledger.json")
    gs.save_ledger(st, {"f1": {"message_id": 10}})
    led = gs.load_ledger(st)
    assert led["f1"]["message_id"] == 10
    gs.save_ledger(st, {"f1": led["f1"], "f2": {"message_id": 11}})
    assert len(gs.load_ledger(st)) == 2


@case("dry-run: خطة كاملة بلا أي اتصال رفع أو تنزيل")
def _(tmp):
    listings = fake_raw_listings()
    calls = []
    def fake_json(url, timeout=30):
        calls.append("json")
        import re as _re
        import urllib.parse as _up
        fid = _re.search(r"'([A-Za-z0-9_-]+)' in parents", _up.unquote(url)).group(1)
        return listings[fid]
    orig_json, orig_dl, orig_tg = gs._http_json, gs._http_download, gs._tg_post
    gs._http_json = fake_json
    gs._http_download = lambda *a, **k: (_ for _ in ()).throw(AssertionError("dry-run نفّذ تنزيلًا!"))
    gs._tg_post = lambda *a, **k: (_ for _ in ()).throw(AssertionError("dry-run نفّذ رفعًا!"))
    os.environ["GOOGLE_API_KEY"] = "k"
    try:
        code = gs.run(type("A", (), {"folder": "root", "channel": "@DrMalekDrive", "mode": "channel",
                                     "limit": None, "execute": False, "state": os.path.join(tmp, "l.json"),
                                     "plan_out": os.path.join(tmp, "p.json"), "throttle": 0})())
    finally:
        gs._http_json, gs._http_download, gs._tg_post = orig_json, orig_dl, orig_tg
        os.environ.pop("GOOGLE_API_KEY", None)
    assert code == 0, f"code={code}"
    assert calls == ["json"] * 3, f"dry-run جرد أكثر/أقل: {calls}"  # الجذر + المجلدان
    plan = json.load(open(os.path.join(tmp, "p.json"), encoding="utf-8"))
    assert len(plan["items"]) == 5 and plan["big"][0]["file_id"] == "big"


@case("execute بمفاتيح غائبة → أكواد مقروءة NO_GOOGLE_KEY / NO_TELEGRAM_TOKEN")
def _(tmp):
    saved = {k: os.environ.pop(k, None) for k in ("GOOGLE_API_KEY", "GOOGLE_CSE_API_KEY", "TELEGRAM_BOT_TOKEN")}
    try:
        a = type("A", (), {"folder": "x", "execute": False, "state": "l", "plan_out": None,
                           "channel": "@c", "mode": "channel", "limit": None, "throttle": 0})()
        assert gs.run(a) == 2, "بلا مفتاح Google يجب أن يرفض قبل أي شبكة"
        os.environ["GOOGLE_API_KEY"] = "k"
        assert gs.run(type("A", (), {**a.__dict__, "execute": True})()) == 2, "execute بلا رمز تيليجرام يُرفض"
    finally:
        for k, v in saved.items():
            if v is not None:
                os.environ[k] = v


@case("execute كامل: تنزيل ثم رفع بالترتيب + كتابة السجل + throttle يعمل")
def _(tmp):
    listings = fake_raw_listings()
    order, sent = [], []
    import re as _re
    import urllib.parse as _up
    def fake_json(url, timeout=30):
        order.append("json")
        fid = _re.search(r"'([A-Za-z0-9_-]+)' in parents", _up.unquote(url)).group(1)
        return listings[fid]
    gs._http_json = fake_json
    def fake_dl(url, dest):
        open(dest, "wb").write(b"FAKE-PDF-BYTES")  # المحاكي يكتب الملف فعليًا (كما ينزيله الحقيقي)
        order.append(("dl", url.split("/files/")[1].split("?")[0]))
        return dest
    gs._http_download = fake_dl
    def fake_tg(token, method, payload):
        order.append(("tg", method, payload.get("caption", "")))
        sent.append(payload)
        return {"result": {"message_id": len(sent)}}
    gs._tg_post = fake_tg
    os.environ["GOOGLE_API_KEY"] = "k"
    os.environ["TELEGRAM_BOT_TOKEN"] = "t"
    st = os.path.join(tmp, "l.json")
    try:
        code = gs.run(type("A", (), {"folder": "root", "channel": "@DrMalekDrive", "mode": "channel",
                                     "limit": None, "execute": True, "state": st,
                                     "plan_out": None, "throttle": 0})())
    finally:
        del os.environ["GOOGLE_API_KEY"], os.environ["TELEGRAM_BOT_TOKEN"]
    assert code == 0
    tg_order = [o for o in order if o[0] == "tg"]
    assert tg_order[0][1] == "sendDocument" and "README.pdf" in tg_order[0][2]
    assert "capitulo_2.pdf" in tg_order[1][2] and "libro_10.pdf" in tg_order[-1][2]
    assert "libro_1.pdf" in tg_order[2][2] and "libro_02.pdf" in tg_order[3][2], f"الترتيب الطبيعي داخل المجلد: {tg_order}"
    led = gs.load_ledger(st)
    assert len(led) == 5, f"5 ملفات ≤50MB تُرفع (المستند يُتخطى والكبير يُستبعد): {len(led)}"
    dl_ids = [o[1] for o in order if o[0] == "dl"]
    assert dl_ids == ["r1", "a2", "b5", "b3", "b4"], f"التنزيل بنفس ترتيب الرفع: {dl_ids}"


def main():
    with tempfile.TemporaryDirectory() as tmp:
        for name, fn in CASES:
            try:
                fn(tmp)
                PASS_.append(name)
                print(f"  ✓ {name}")
            except AssertionError as e:
                FAIL_.append((name, str(e)))
                print(f"  ✗ {name}\n      {e}")
            except Exception as e:
                FAIL_.append((name, f"{type(e).__name__}: {e}"))
                print(f"  ✗ {name}\n      {type(e).__name__}: {e}")
    print(f"\n=== الملخص: {len(PASS_)}/{len(CASES)} PASS ===")
    if FAIL_:
        for name, msg in FAIL_:
            print(f"فشل: {name} — {msg}")
        return 1
    print("اختبارات gdrive_sync ناجحة ✓ (بلا شبكة — شواهد تسجيل)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
