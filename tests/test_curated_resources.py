#!/usr/bin/env python3
"""اختبارات كتالوج الموارد المُنتقاة — offline بالكامل (بلا شبكة) لCI حتمي.

تغطي: بنية configs/curated_resources.json، تفرد الروابط وصيغتها،
اتساق جدول docs/CURATED_RESOURCES.md مع JSON، وغياب أي أسرار/مفاتيح
عن نص القصة الأصلية. التحقق الحي من الروابط أداة يدوية خارج CI.
"""

import json
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CATALOG_PATH = REPO / "configs" / "curated_resources.json"
DOC_PATH = REPO / "docs" / "CURATED_RESOURCES.md"

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
URL_RE = re.compile(r"^https://[\w.-]+[\w/$?=&.%~-]*$")
# أنماط أسرار محتملة — الكتالوج لا يحتوي مفاتيح مهما كانت الأسباب
SECRET_RE = re.compile(
    r"dahl_[A-Za-z0-9]{8,}|Bearer\s+\w{8,}|api[_-]?key\s*[:=]\s*['\"]?\w{8,}",
    re.IGNORECASE,
)


def _catalog() -> dict:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def _items():
    cat = _catalog()
    return [it for c in cat["categories"] for it in c["items"]]


def test_catalog_schema_is_valid():
    cat = _catalog()
    assert cat["schema_version"] >= 1
    assert DATE_RE.match(cat["updated"]), cat["updated"]
    # المنهجية والإخلاء إلزاميان في هذا الكتالوج
    assert "2026-12-01" in cat["provenance"]
    assert "مفتاح" in cat["excluded_summary"]  # توثيق رفض المفتاح المسرّب
    assert len(cat["categories"]) == 3
    assert {c["id"] for c in cat["categories"]} == {
        "web-tools", "ai-platforms", "oss-alternatives",
    }


def test_items_valid_unique_and_described():
    cat = _catalog()
    items = [it for c in cat["categories"] for it in c["items"]]
    urls = [it["url"] for it in items]
    assert len(items) >= 55, len(items)
    assert len(urls) == len(set(urls)), "روابط مكررة في الكتالوج"
    for it in items:
        assert URL_RE.match(it["url"]), it["url"]
        assert not it["url"].rstrip("/").endswith("inference.dahl.global/v1"), \
            "لا نقاط نهاية API بمفاتيحها — الرابط الجذر فقط"
        assert DATE_RE.match(it["verified_at"]), it["verified_at"]
        assert len(it["note_ar"]) > 15  # وصف أصلي ذو معنى، لا عنوان مكرر
        assert it["name"].strip() == it["name"] and it["name"]


def test_docs_table_lists_every_url():
    doc = DOC_PATH.read_text(encoding="utf-8")
    missing = [it["url"] for it in _items() if it["url"] not in doc]
    assert not missing, f"روابط غائبة عن الوثيقة: {missing[:5]}"
    # الفئات الثلاث مقسمة بعناوين في الوثيقة
    for c in _catalog()["categories"]:
        assert c["title_ar"] in doc, f"فئة غائبة: {c['title_ar']}"


def test_no_secrets_in_catalog_or_docs():
    for path in (CATALOG_PATH, DOC_PATH):
        text = path.read_text(encoding="utf-8")
        assert not SECRET_RE.search(text), f"نمط سر محتمل في {path.name}"


def test_dedup_applied_from_owner_lists():
    """الأدوات الواردة مرتين في قائمة المالك دُمجت إلى مدخل واحد."""
    urls = [it["url"] for it in _items()]
    for dup in ("https://github.com/n8n-io/n8n",
                "https://github.com/calcom/cal.com",
                "https://github.com/supabase/supabase",
                "https://github.com/penpot/penpot",
                "https://github.com/AppFlowy-IO/AppFlowy"):
        assert urls.count(dup) == 1, f"لم يُدمج التكرار: {dup}"
