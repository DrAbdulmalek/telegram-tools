#!/usr/bin/env python3
"""مدقق كتالوج مصادر تيليجرام (configs/sources_catalog.json).

الاستخدام:
    python scripts/validate_sources.py            # فحص البنية فقط (offline — آمن لCI)
    python scripts/validate_sources.py --live     # + التحقق الحي من t.me (يتطلب شبكة)

الفحص البنيوي: الحقول الإلزامية، صيغة المقابد (handle)، اتساق الروابط،
عدم التكرار، والفئات المعروفة. الفحص الحي: كل رابط يرجع HTTP 200 من
t.me مع معاينة og:title (دليل وجود الحساب وعموميته) — بفاصل لطيف بين
الطلبات تجنباً لمحدد المعدل.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_CATALOG = (
    Path(__file__).resolve().parent.parent / "configs" / "sources_catalog.json"
)

HANDLE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{3,31}$")
REQUIRED_FIELDS = (
    "handle",
    "url",
    "kind",
    "title",
    "lang",
    "category",
    "relevance",
    "note_ar",
    "verified_at",
)
KNOWN_KINDS = {"channel", "group", "bot"}
KNOWN_CATEGORIES = {"data-science", "bot-dev", "translation-bot"}
KNOWN_RELEVANCE = {"corpora-nlp", "bot-development", "instant-translation"}
USER_AGENT = "telegram-tools-catalog-validator/1.0"


def load_catalog(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_schema(catalog: dict) -> list[str]:
    """يرجع قائمة أخطاء البنية (فارغة = سليم)."""
    errors: list[str] = []
    sources = catalog.get("sources")
    if not isinstance(sources, list) or not sources:
        return ["sources يجب أن تكون قائمة غير فارغة"]
    seen: set[str] = set()
    for i, src in enumerate(sources):
        ref = f"sources[{i}]"
        for field in REQUIRED_FIELDS:
            if not str(src.get(field, "")).strip():
                errors.append(f"{ref}: حقل مفقود أو فارغ — {field}")
        handle = src.get("handle", "")
        if not HANDLE_RE.match(handle):
            errors.append(f"{ref}: مقبض غير صالح — {handle!r}")
        elif handle in seen:
            errors.append(f"{ref}: مقبض مكرر — {handle}")
        seen.add(handle)
        expected_url = f"https://t.me/{handle}"
        if src.get("url") != expected_url:
            errors.append(f"{ref}: الرابط غير متسق مع المقبض (المتوقع {expected_url})")
        if src.get("kind") not in KNOWN_KINDS:
            errors.append(f"{ref}: kind غير معروف — {src.get('kind')!r}")
        if src.get("category") not in KNOWN_CATEGORIES:
            errors.append(f"{ref}: category غير معروفة — {src.get('category')!r}")
        if src.get("relevance") not in KNOWN_RELEVANCE:
            errors.append(f"{ref}: relevance غير معروفة — {src.get('relevance')!r}")
    return errors


def check_live(source: dict, timeout: float = 15.0) -> str | None:
    """يرجع None عند نجاح التحقق الحي، أو رسالة الخطأ."""
    req = urllib.request.Request(source["url"], headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                return f"HTTP {resp.status}"
            body = resp.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError) as exc:
        return f"فشل الشبكة: {exc}"
    if 'property="og:title"' not in body:
        return "لا معاينة og:title — الحساب غير موجود أو غير عام"
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="مدقق كتالوج مصادر تيليجرام")
    parser.add_argument(
        "--catalog", type=Path, default=DEFAULT_CATALOG, help="مسار الكتالوج"
    )
    parser.add_argument("--live", action="store_true", help="تحقق حي من t.me (شبكة)")
    parser.add_argument(
        "--delay", type=float, default=1.5, help="فاصل ثوانٍ بين طلبات --live"
    )
    args = parser.parse_args(argv)

    try:
        catalog = load_catalog(args.catalog)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"✖ تعذر قراءة الكتالوج: {exc}")
        return 1

    errors = validate_schema(catalog)
    if errors:
        print(f"✖ أخطاء بنية ({len(errors)}):")
        for err in errors:
            print(f"  - {err}")
        return 1
    count = len(catalog["sources"])
    print(f"✓ البنية سليمة — {count} مصدراً في {args.catalog}")

    if args.live:
        failed = 0
        for i, src in enumerate(catalog["sources"]):
            if i:
                time.sleep(args.delay)
            err = check_live(src)
            status = "✓" if err is None else f"✖ {err}"
            failed += err is not None
            print(f"  {status} @{src['handle']} — {src['title']}")
        if failed:
            print(f"✖ فشل التحقق الحي لـ {failed} من {count}")
            return 1
        print(f"✓ التحقق الحي سليم — {count}/{count}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
