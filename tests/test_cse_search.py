"""اختبارات بحث CSE الاكتشافي — offline بالكامل (نقطة النقل مُستبدلة).

العقود المفحوصة:
1. المفتاح: غيابه يفشل فوراً برسالة تسمّي متغير البيئة (بلا أي شبكة).
2. search(): بناء معاملات الطلب الصحيحة (key/cx/q/num/start) وتحويل
   items إلى CSEHit، وصفحات متعددة بترقيم start، والاستعلام الفارغ مرفوض.
3. candidate_handles(): استخراج من روابط t.me/s/<user> و@handles في
   المقتطفات، استبعاد مسارات غير القنوات والأرقام، وإزالة التكرار
   مع الحفاظ على الترتيب (بغير حساسية الحالة).
4. find_channel_candidates(): الخط كاملاً فوق نقطة نقل مُستبدلة.
"""
import urllib.parse

import pytest

from telegram_tools.discovery.cse_search import (
    DEFAULT_CX,
    CSEHit,
    CSESearch,
    DiscoveryError,
)

FAKE_KEY = "test-key-123"


def canned_response(query: str) -> dict:
    return {
        "items": [
            {
                "title": "قنوات كتب طبية",
                "link": "https://t.me/s/medbooks_ar",
                "snippet": "قناة كتب طب — تابعنا @medbooks_ar وتفضيلاتنا",
            },
            {
                "title": "دليل ترجمة",
                "link": "https://t.me/joinchat/AbCdEf123",
                "snippet": "رابط دعوة t.me/1234567890 وقناة share مسربة",
            },
            {
                "title": "قناة ثانية",
                "link": "https://telegram.me/MedBooks_AR",
                "snippet": "القناة نفسها بحالة أحرف مختلفة",
            },
        ]
    }


@pytest.fixture
def engine(monkeypatch):
    """CSESearch مع نقل مُستبدل يلتقط معاملات الطلب ويعيد استجابة معلبة."""
    eng = CSESearch(api_key=FAKE_KEY)
    captured = {}

    def fake_get(params: dict) -> dict:
        captured["params"] = dict(params)
        captured["urls"] = captured.get("urls", [])
        captured["urls"].append(eng.base_url + "?" + urllib.parse.urlencode(params))
        return canned_response(params["q"])

    monkeypatch.setattr(eng, "_get", fake_get)
    eng.captured = captured
    return eng


def test_missing_api_key_fails_fast_naming_env(monkeypatch):
    monkeypatch.delenv("GOOGLE_CSE_API_KEY", raising=False)
    with pytest.raises(DiscoveryError, match="GOOGLE_CSE_API_KEY"):
        CSESearch(api_key="")


def test_num_out_of_range_rejected():
    with pytest.raises(DiscoveryError, match="num"):
        CSESearch(api_key=FAKE_KEY, num=50)


def test_search_builds_correct_params_and_hits(engine):
    hits = engine.search("arabic medical books")
    p = engine.captured["params"]
    assert p["key"] == FAKE_KEY
    assert p["cx"] == DEFAULT_CX
    assert p["q"] == "arabic medical books"
    assert p["num"] == 10
    assert p["start"] == 1
    assert all(isinstance(h, CSEHit) for h in hits)
    assert hits[0].link == "https://t.me/s/medbooks_ar"
    assert hits[0].searchable_text().startswith("https://t.me/s/medbooks_ar")


def test_search_paginates_with_start_offset(engine):
    engine.search("books", num=5, pages=2)
    urls = engine.captured["urls"]
    assert len(urls) == 2
    assert "start=1" in urls[0] and "start=11" in urls[1]


def test_empty_query_rejected(engine):
    with pytest.raises(DiscoveryError, match="الاستعلام فارغ"):
        engine.search("   ")


def test_candidate_handles_from_links_and_snippets(engine):
    candidates = engine.candidate_handles(engine.search("x"))
    # من الرابط t.me/s/medbooks_ar ومن المقتطف @medbooks_ar ومن telegram.me
    # بالحالة المختلفة — كلها تتوحّد على أول ظهور
    assert candidates == ["medbooks_ar"]


def test_non_channel_paths_and_numeric_ids_excluded(engine):
    hits = [
        CSEHit("دعوة", "https://t.me/joinchat/AbCdEf123", ""),
        CSEHit("رقمي", "https://t.me/1234567890", ""),
        CSEHit("مسار", "https://t.me/share/whatever", ""),
        CSEHit("سليم", "https://t.me/real_channel", ""),
    ]
    assert engine.candidate_handles(hits) == ["real_channel"]


def test_snippet_only_handle_detected(engine):
    hits = [CSEHit("عنوان", "https://example.com/no-telegram", "تابعنا @pure_snippet_ch")]
    assert engine.candidate_handles(hits) == ["pure_snippet_ch"]


def test_find_channel_candidates_end_to_end(engine):
    assert engine.find_channel_candidates("medical arabic") == ["medbooks_ar"]
