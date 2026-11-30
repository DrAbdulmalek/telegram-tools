"""بحث في القنوات العامة عبر Google Programmable Search (CSE) المملوك للمشروع.

الغرض: خط الإنتاج «بحث → مرشحون → تحقق → كتالوج»:
  1. `CSESearch.search()`          استعلام CSE JSON API → نتائج (عنوان/رابط/مقتطف)
  2. `CSESearch.candidate_handles()` استخراج مقابد القنوات المرشحة من الروابط والمقتطفات
  3. `CSESearch.find_channel_candidates()` الاثنان معاً في نداء واحد
  ثم يمرّ المرشحون على `scripts/validate_sources.py --live` قبل أي إضافة
  إلى `configs/sources_catalog.json` — البحث يقترح، والتحقق يُجيز.

المفاتيح (الأسرار لا تُكتب في الكود ولا في الإعدادات):
  - GOOGLE_CSE_API_KEY : مفتاح Google Cloud (Custom Search API) — إلزامي
  - GOOGLE_CSE_CX      : معرف المحرك — الافتراضي محرك المالك أدناه (cx
    معرف عام يظهر في روابط البحث، ليس سراً)

تبعيات صفرية: stdlib فقط (urllib/json/re) — لا Telethon ولا requests.
"""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

#: محرك البحث المملوك للمشروع (من رابط CSE المقدم من المالك) — معرف عام
DEFAULT_CX = "006368593537057042503:efxu7xprihg"

#: اسم متغير البيئة للمفتاح — المفتاح نفسه لا يُكتب في أي ملف
API_KEY_ENV = "GOOGLE_CSE_API_KEY"

#: مقابض مسارات t.me التي ليست قنوات عامة (حماية من الضجيج)
NON_CHANNEL_PATHS = frozenset(
    {
        "share", "joinchat", "s", "c", "addstickers", "addtheme",
        "login", "contact", "proxy", "socks", "hashtag", "blog",
        "faq", "tos", "privacy", "apps", "boost", "giftcode",
    }
)

_HANDLE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{4,31}$")
_LINK_HANDLE_RE = re.compile(
    r"(?:t(?:elegram)?\.me/(?:s/)?)@?([A-Za-z][A-Za-z0-9_]{4,31})"
)
_SNIPPET_HANDLE_RE = re.compile(r"@([A-Za-z][A-Za-z0-9_]{4,31})")


class DiscoveryError(Exception):
    """خطأ في البحث/الاكتشاف — رسالة مقروءة للمستخدم."""


@dataclass
class CSEHit:
    """نتيجة بحث واحدة من CSE."""

    title: str
    link: str
    snippet: str = ""

    def searchable_text(self) -> str:
        """الرابط والمقتطف معاً — مصدر استخراج المقابد."""
        return f"{self.link}\n{self.snippet}"


@dataclass
class CSESearch:
    """عميل Google Programmable Search JSON API — بتبعيات صفرية.

    api_key يُقرأ من المعامل أو من GOOGLE_CSE_API_KEY؛ غيابه يفشل فوراً
    برسالة تشرح مكان الحصول على المفتاح. النقل كله في `_get` — نقطة
    واحدة تُستبدل (monkeypatch) في الاختبارات offline.
    """

    api_key: str | None = None
    cx: str = DEFAULT_CX
    num: int = 10
    base_url: str = "https://www.googleapis.com/customsearch/v1"
    timeout: float = 20.0
    _calls: list = field(default_factory=list, repr=False, compare=False)

    def __post_init__(self):
        if not 1 <= int(self.num) <= 10:
            raise DiscoveryError("num يجب أن يكون بين 1 و 10 (حد CSE لكل طلب)")
        if not self.api_key:
            self.api_key = os.environ.get(API_KEY_ENV, "").strip() or None
        if not self.api_key:
            raise DiscoveryError(
                f"مفتاح CSE مفقود — فعّل Custom Search API في Google Cloud "
                f"وضع المفتاح في متغير البيئة {API_KEY_ENV} "
                "(لا تُكتب المفاتيح في الكود أو الإعدادات)"
            )

    # ── النقل ────────────────────────────────────────────────────

    def _get(self, params: dict) -> dict:
        """نداء GET وحيد — نقطة الاستبدال في الاختبارات offline."""
        url = self.base_url + "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={"User-Agent": "telegram-tools-discovery/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                if resp.status != 200:
                    raise DiscoveryError(f"CSE رجع HTTP {resp.status}")
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = exc.read().decode("utf-8", "replace")[:300]
            except OSError:
                pass
            raise DiscoveryError(
                f"CSE رفض الطلب (HTTP {exc.code}) — تحقق من صلاحية "
                f"{API_KEY_ENV} وحصة الاستخدام. {detail}"
            ) from exc
        except (urllib.error.URLError, OSError) as exc:
            raise DiscoveryError(f"فشل الاتصال بـ CSE: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise DiscoveryError(f"استجابة CSE ليست JSON سليماً: {exc}") from exc

    # ── البحث ────────────────────────────────────────────────────

    def _params(self, query: str, num: int, start: int) -> dict:
        return {
            "key": self.api_key,
            "cx": self.cx,
            "q": query,
            "num": max(1, min(10, int(num))),
            "start": max(1, int(start)),
        }

    def search(self, query: str, num: int | None = None, pages: int = 1) -> list[CSEHit]:
        """استعلام واحد أو عدة صفحات → نتائج CSEHit (فارغة إن لا نتائج)."""
        query = (query or "").strip()
        if not query:
            raise DiscoveryError("الاستعلام فارغ")
        num = self.num if num is None else num
        hits: list[CSEHit] = []
        for page in range(max(1, min(3, int(pages)))):
            data = self._get(self._params(query, num, 1 + page * 10))
            for item in data.get("items") or []:
                hits.append(
                    CSEHit(
                        title=item.get("title", ""),
                        link=item.get("link", ""),
                        snippet=item.get("snippet", ""),
                    )
                )
        return hits

    # ── استخراج المرشحين ─────────────────────────────────────────

    @staticmethod
    def _is_channel_path(handle: str) -> bool:
        return (
            bool(_HANDLE_RE.match(handle))
            and handle.lower() not in NON_CHANNEL_PATHS
            and not handle.isdigit()
        )

    def candidate_handles(self, hits: list[CSEHit]) -> list[str]:
        """استخراج مقابد القنوات المرشحة — مُنقّى وفريد مع الحفاظ على الترتيب."""
        seen: set[str] = set()
        ordered: list[str] = []
        for hit in hits:
            text = hit.searchable_text()
            matches = _LINK_HANDLE_RE.findall(text) + _SNIPPET_HANDLE_RE.findall(text)
            for handle in matches:
                if not self._is_channel_path(handle):
                    continue
                key = handle.lower()
                if key in seen:
                    continue
                seen.add(key)
                ordered.append(handle)
        return ordered

    def find_channel_candidates(self, query: str, num: int | None = None) -> list[str]:
        """خط الإنتاج كاملاً: بحث → مقابد مرشحة (قبل التحقق الحي)."""
        return self.candidate_handles(self.search(query, num=num))
