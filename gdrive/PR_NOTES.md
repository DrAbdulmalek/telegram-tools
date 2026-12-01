# PR جاهز للرفع إلى DrAbdulmalek/telegram-tools — «gdrive_sync: Drive عام → تيليجرام بترتيب المجلدات»

> **الهدف العملي:** سحب مكتبة «programacion» (≈50 مجلدًا موضوعيًا — جُردت حيًا 2026-11-30) إلى قناة **DrMalekDrive** مع حفظ ترتيب الكتب داخل كل موضوع.
> **الموضع في المستودع:** `core/` معتمد على Telethon — هذه الوحدة تُضاف كمجلد `gdrive/` مستقل (stdlib فقط في الجوهر) فلا تلمس تبعيات core، على نمط `discovery/` المدمج في PR #23.
> **ملفات المساهمة:** `gdrive_sync.py` (الوحدة + CLI) · `test_gdrive_sync.py` (**8/8 PASS** — offline، بلا شبكة، شواهد تسجيل).

## نص بند CHANGELOG (أضِف تحت إصدار جديد v1.4.0)

```markdown
## [1.4.0] — 2026-11-30
### مضاف
- `gdrive_sync.py`: سحب مجلد Google Drive عام إلى قناة/مجموعة مع ترتيب طبيعي كامل
  (عمق-أولاً، الملفات مرتبة رقميًا داخل كل مجلد) — dry-run افتراضي، سجل استئناف
  (ledger JSON) يمنع الرفع المزدوج، تعليقات مجلدة `📁 مجلد · #NNN · الاسم`، وضع
  `forum` لإنشاء موضوع لكل مجلد، وتخطي صادق لما يتجاوز حد Bot API (50MB) مع
  إشارة لوضع Telethon للملفات حتى 2GB. الرموز من البيئة حصرًا
  (GOOGLE_API_KEY / TELEGRAM_BOT_TOKEN). اختبارات offline: 8/8.
```

## نص قسم README المقترح

```markdown
### Drive → Telegram (gdrive_sync)
نسخ مكتبة Google Drive عامة إلى قناة مع الحفاظ على الترتيب:

```bash
python3 gdrive/gdrive_sync.py "https://drive.google.com/drive/folders/<ID>" --plan-out plan.json   # خطة بلا تنفيذ
python3 gdrive/gdrive_sync.py <ID> --channel @DrMalekDrive --limit 5 --execute                     # تجربة 5 ملفات
python3 gdrive/gdrive_sync.py <ID> --channel @DrMalekDrive --mode forum --execute                  # موضوع لكل مجلد
```
- الترتيب: طبيعي (1،2،10) وعمق أولاً — المجلد موضوعًا والكتب داخله مرتبة.
- الاستئناف: `gdrive_sync_ledger.json` — أعد الأمر بعد أي مقاطعة ولن يتكرر شيء.
- الحدود: Bot API ≤ 50MB/ملف — الأكبر: جلسة Telethon من `core/` (حتى 2GB).
```

## وصف الـPR (للحقل الجاهز)

**العنوان:** gdrive_sync: نسخ Drive عام → تيليجرام بترتيب المجلدات (dry-run افتراضي + سجل استئناف)
**الجسم:** وحدة stdlib-only مستقلة (لا تلمس core/Telethon) لبناء خطة عمق-أولاً من Drive API ثم تنزيل ورفع إلى قناة عبر Bot API بحد 50MB وتعليقات مجلدة، مع سجل استئناف ذري ونمط forum اختياري. القواعد نفسها المعمول بها: الرموز من البيئة حصرًا، dry-run افتراضي، اختبارات offline 8/8 تثبت الترتيب والاستئناف ورفض غياب المفاتيح قبل أي شبكة. حالة سوداء: الملفات >50MB تسجل في `big_skipped_bot_limit` مع التوجيه لوضع Telethon.

## أوامر الرفع من جهازك (الرموز من البيئة حصرًا)

```bash
export GH_TOKEN=ghp_رمز_جديد_مؤقت     # fine-grained، أذونات ضيقة، إبطال فوري بعد الدمج
cd /path/to/telegram-tools
git checkout -b feat/gdrive-sync
cp /path/to/gdrive_sync.py gdrive/gdrive_sync.py
cp /path/to/test_gdrive_sync.py tests/test_gdrive_sync.py   # أو موضع اختباراتك المعتمد
pip install -e ".[tm]" && python tests/test_gdrive_sync.py    # يجب 8/8 قبل الالتزام
git add gdrive/ tests/ && git commit -m "feat(gdrive): Drive→Telegram بترتيب المجلدات (dry-run افتراضي + ledger)"
git push -u origin feat/gdrive-sync
gh pr create --fill        # ثم راجع CI (pytest فقط وفق PRs #22/#23) وادمج
```

## ملاحظات تشغيل صادقة (تُقرأ قبل أول تشغيل حقيقي)

1. **حجم المكتبة:** لا نعرف الحجم الكلي حتى أول dry-run — ابدأ `--limit 5` ثم أرفع السقف تدريجيًا؛ حد تيليجرام العملي ~20 رسالة/دقيقة للمجموعة، والقنوات أكثر تسامحًا لكن خذ `--throttle 1.5` الافتراضي.
2. **الملفات الكبيرة (>50MB):** كتب PDF الطبية/الأطلس غالبًا أكبر من الحد — وضع `--upload-telethon` مخطط في الوحدة: فعّله بربطه بجلسة `core/` (API_ID/API_HASH في البيئة) قبل استخدامه — لا يرفع بشهادة Bot API.
3. **حقوق الكتب:** المكتبة منشورة علنًا — القناة خاصة بك (`DrMalekDrive`) لكن وثّق المصدر في وصف القناة، ولا تفتحها عامة أبدًا.
4. **مستندات Google الأصلية** (Docs/Sheets داخل المجلد إن وجدت) تُتخطى بتسجيل — تحتاج تصديرًا خاصًا خارج نطاق النسخ المباشر.
5. **المفتاح:** نفس مفتاح Google يخدم CSE (PR #23) وDrive API — فعّل «Google Drive API» في مشروع GCP نفسه (راجع CSE_SETUP.md) وقِيّد المفتاح على الواجهتين معًا.
