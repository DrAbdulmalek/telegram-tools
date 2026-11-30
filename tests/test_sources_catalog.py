#!/usr/bin/env python3
"""اختبارات كتالوج مصادر تيليجرام — offline بالكامل (بلا شبكة) لCI حتمي.

تغطي: بنية configs/sources_catalog.json، اتساق المقابد والروابط،
تطابق جدول docs/SOURCES_CATALOG.md مع JSON، وسلامة مدقق البنية نفسه.
التحقق الحي (الشبكة) أداة يدوية: scripts/validate_sources.py --live.
"""

import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CATALOG_PATH = REPO / "configs" / "sources_catalog.json"
DOC_PATH = REPO / "docs" / "SOURCES_CATALOG.md"

HANDLE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{3,31}$")


def _catalog() -> dict:
    return json.loads(CATALOG_PATH.read_text(encoding="utf-8"))


def test_catalog_schema_is_valid():
    sys.path.insert(0, str(REPO / "scripts"))
    import validate_sources

    catalog = _catalog()
    assert validate_sources.validate_schema(catalog) == []
    assert catalog["schema_version"] >= 1
    assert catalog["updated"]
    # الإسناد والإخلاص المنهجي إلزاميان في هذا الكتالوج
    assert "awesome-telegram" in catalog["provenance"]
    assert "t.me" in catalog["description_method"]


def test_handles_valid_unique_and_urls_consistent():
    sources = _catalog()["sources"]
    handles = [s["handle"] for s in sources]
    assert len(handles) == len(set(handles))
    for src in sources:
        assert HANDLE_RE.match(src["handle"]), src["handle"]
        assert src["url"] == f"https://t.me/{src['handle']}"
        assert src["verified_at"] >= "2026-11-30"  # لا مدخل قديم دون إعادة تحقق
        assert len(src["note_ar"]) > 40  # وصف أصلي ذو معنى، لا نسخة


def test_docs_table_lists_every_source():
    doc = DOC_PATH.read_text(encoding="utf-8")
    for src in _catalog()["sources"]:
        assert f"`@{src['handle']}`" in doc, f"المقبض @{src['handle']} غائب عن الوثيقة"
    # كل فئة مدعومة في المدقق لها صف في الجدول الوثائقي
    assert doc.count("corpora-nlp") >= 2 and doc.count("instant-translation") >= 3


def test_validator_rejects_broken_catalog():
    sys.path.insert(0, str(REPO / "scripts"))
    import validate_sources

    broken = {"sources": [{"handle": "bad-handle!", "url": "https://example.com"}]}
    errors = validate_sources.validate_schema(broken)
    assert errors
    assert any("مقبض غير صالح" in e for e in errors)
    assert any("حقل مفقود" in e for e in errors)
