# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.5.0] — 2026-12-01

### Added — كتالوج الموارد المُنتقاة من المالك

- **كتالوج موارد** (`configs/curated_resources.json` +
  `docs/CURATED_RESOURCES.md`): 59 مورداً مُتحققاً حياً في 3 فئات —
  29 أداة ويب مجانية، 3 منصات نماذج ذكاء اصطناعي، 27 مستودع GitHub
  مفتوح المصدر. كل وصف عربي أصلي، وكل رابط فُحص بـHTTP بتاريخ
  `verified_at`، والقائمتان المكررتان دُمجتا (5 مستودعات وردت مرتين).
- **أمان الأسرار:** الرسالة الأصلية تضمنت مفتاح API مكتشف النشر؛ الكتالوج
  لا يكتب أي مفتاح، واختبار مخصص يرفض أي نمط سر (`dahl_*`/`Bearer`/
  `api_key=`) في JSON أو الوثيقة.
- **اختبارات offline** (`tests/test_curated_resources.py`): البنية،
  تفرد الروابط وصيغة HTTPS، تطابق الجداول الوثائقية مع JSON، دمج
  التكرارات، وغياب الأسرار.
- إصلاح انجراف إضافي: `pyproject.toml` كان 1.2.1 بعد إصدار 1.4.0 —
  صار الإصداران متطابقين (1.5.0).

## [1.4.0] — 2026-11-30

### Added — بحث اكتشافي في القنوات العامة عبر CSE المملوك للمشروع

- **`tg-tools search`** (`src/telegram_tools/discovery/cse_search.py`):
  بحث في القنوات العامة عبر Google Programmable Search JSON API بمحرك
  المالك (`cx=006368593537057042503:efxu7xprihg`) — تبعيات صفرية
  (stdlib فقط، بلا Telethon)، والمفتاح من `GOOGLE_CSE_API_KEY` حصراً
  (لا يُكتب في الكود ولا الإعدادات).
- **استخراج المرشحين:** مقابد من روابط `t.me[/s/]<user>` و`@user` في
  المقتطفات، مع استبعاد مسارات غير القنوات والمعرفات الرقمية وإزالة
  التكرار مع الحفاظ على الترتيب.
- **بوابة أحادية الاتجاه:** مخرجات البحث «مرشحون» فقط — الكتالوج لا
  يقبلها إلا عبر التحقق الحي (`validate_sources.py --live`)؛ وُثّق
  المسار في docs/SOURCES_CATALOG.md وREADMEين.
- **10 اختبارات offline** (نقطة النقل مُستبدلة): المفتاح، معاملات
  الطلب، الترقيم، الفلاتر، الخط الكامل.
- إصلاح انجراف الإصدار: `__version__` كان 1.2.1 بعد إصدار 1.3.0.

## [1.3.0] — 2026-11-30

### Added — كتالوج مصادر الاستكشاف المُتحقق

- **كتالوج مصادر منتقى** (`configs/sources_catalog.json` +
  `docs/SOURCES_CATALOG.md`): 6 قنوات/مجموعات/بوتات مُتحققة حياً (HTTP 200
  مع معاينة t.me في 2026-11-30) تخدم مسارات الأداة: اكتشاف مدونات NLP
  (`@opendatascience`، `@kdnuggets`)، تطوير بوت الترجمة (`@bottalk`)،
  ومراجع ترجمة فورية (`@tgtranslatorbot`، `@am_translationbot`،
  `@ytranslatebot`).
- **مدقق الكتالوج** (`scripts/validate_sources.py`): فحص بنية offline
  (الحقول، صيغة المقابد، اتساق الروابط، التكرار) + تحقق حي اختياري `--live`
  ضد t.me بفاصل لطيف بين الطلبات.
- **اختبارات offline** (`tests/test_sources_catalog.py`): بنية الكتالوج،
  تفرّد المقابض، تزامن جدول الوثائق مع JSON، ورفض المدقق لكتالوج مكسور.
- **المنهجية:** المقابد منتقاة من فهرس TGrpg/awesome-telegram (معلومات
  فقط — الفهرس CC BY-NC-ND فلم تُنسخ أوصافه)؛ الأوصاف نصوص أصلية من
  معاينات t.me العامة؛ رُفض >99% من الفهرس لعدم الصلة بمسار EN↔AR الطبي.

## [1.2.1] — 2026-07-31

### Fixed — Copy tab "❌ غير متصل" despite successful login

**Root cause**: `TelegramClientMixin.is_authorized()` returned `False`
whenever `self.client` was `None`. Only the forwarder called
`_ensure_client()` (via `send_code()`); the copier and extractor never
had their clients built, so their `is_authorized()` always returned
False — and the Copy tab rejected every request with "غير متصل".

**Fix**: `is_authorized()` now lazily calls `_ensure_client()` when
`self.client` is None or disconnected. Because all three tools share
the same `session_string` (or file session), the copier/extractor
become authorized automatically once the forwarder has logged in.

Also hardened `_ensure_client()` to reconnect an existing-but-disconnected
client instead of rebuilding it, preserving the auth_key.

### Fixed — Session String login flow

**Symptom**: pasting a valid `Session String` still required entering
the phone number, login code, and 2FA password.

**Root cause**: `do_send_code()` called `fwd.is_authorized()` *before*
the client was created, so it always returned False — same bug as above.

**Fix** (combined with the base fix above): when the user provides a
`Session String`, the app now:
1. Builds the client with that string
2. Checks `is_authorized()` — returns True for any valid string
3. Skips the phone/code/2FA flow entirely
4. Shows "✅ متصل تلقائياً عبر Session String"

If the string is invalid or expired, a clear warning is shown and the
user is redirected to the phone+code flow.

### Added — Local credential cache

`api_id` and `api_hash` are now persisted to
`~/.telegram_tools_creds.json` (chmod 600) after the first successful
login, so the user does not need to re-enter them on every launch.
The `Session String` is also persisted only when explicitly provided
in the UI field — never silently.

**Technical note**: Telethon's `StringSession` only contains DC info +
auth_key, not `api_id`/`api_hash`. These MUST be entered once — there
is no way to extract them from the session string itself.

### Fixed — Preview output mismatch

`do_copy_preview` was returning 3 values (`df, status, gr.update()`)
but the UI wiring only listed 2 outputs (`copy_preview_df, copy_status`).
Removed the unused third return value to match.

### UI improvements
- Login tab: Session String section is now **open by default** (was collapsed)
- API ID/Hash fields are **auto-populated** from the local cache on launch
- Phone field label updated to clarify it's optional when using Session String
- Login button renamed to "🔑 اتصال / إرسال كود" to reflect both flows
- Help text in the Session String section explains the api_id/hash limitation

---

## [1.2.0] — 2026-07-31

### Added — Copy tab: preview + dedup + selective copy

The **⚡ نسخ سريع** (Copy) tab now follows a 3-step workflow instead of firing
blindly. The previous behavior — clicking "start copy" sent every message
matching the filters — caused duplicates to pile up in destination channels
when the source channel was re-run. v1.2 fixes this and adds user control.

- **`TelegramCopier.preview_messages(config, limit)`** — new method that fetches
  a list of `CopyPreview` rows (id, date, snippet, media_type, media_size,
  content_hash, dup_status) **without sending anything**. Capped at 500 rows
  to keep the UI responsive.
- **`TelegramCopier.scan_dest_duplicates(dest, limit)`** — walks the destination
  channel once and caches a set of content hashes. Subsequent `preview_messages()`
  calls auto-tag each row with `dup_status='duplicate'` or `'unique'`.
- **`compute_message_hash(message)`** — deterministic SHA-256 (truncated to 16
  hex chars) of message content. For text-only messages: hash of normalized
  text (whitespace collapsed, lowercased). For media: hash of (file_size,
  file_name, mime_type, normalized caption). Two messages with identical
  content produce identical hashes regardless of where they live.
- **`TelegramCopier.clear_dest_cache()`** — forget all destination hashes so
  the next preview starts fresh.
- **`CopierConfig.skip_duplicates`** — new bool field. When True, `copy()`
  skips any message whose hash is already in `_dest_hashes`. New hashes
  are added to the cache as messages are sent, so duplicates within the
  same batch are also skipped.
- **`CopierConfig.selected_ids`** — new optional `list[int]`. When set, only
  those source message IDs are copied. This is how the UI honors the user's
  per-row checkbox selections.
- **`CopierResult.duplicates_skipped`** — new counter exposed in
  `to_dict()` and the UI status line.
- **`CopyPreview`** dataclass — new public type with `message_id`, `date`,
  `text_snippet`, `has_media`, `media_type`, `media_size_mb`, `media_name`,
  `content_hash`, `dup_status`, `selected`, and `to_dict()`.

### Added — Copy UI redesign (`app.py`)

- **Step 1 — Preview button**: "🔍 معاينة الرسائل" fetches source messages and
  populates an interactive DataFrame. Each row shows: checkbox, ID, date,
  text snippet, media type, size (MB), and duplicate status (🔁 مكرر / ✨ جديد / ؟).
  A status line above summarizes counts.
- **Step 2 — Selection controls**: three buttons above the DataFrame:
  - **☑️ اختيار الكل** — select all rows
  - **☐ إلغاء الكل** — deselect all rows
  - **✨ الجديد فقط** — select only rows marked unique (skips all duplicates)
- **Optional checkbox "🎯 فحص الوجهة لكشف المكرر قبل المعاينة"** — when checked,
  the preview button first scans the destination channel for existing content
  hashes. Each source message is then auto-tagged as duplicate or unique.
- **Optional checkbox "⏭️ تخطي المكرر أثناء النسخ"** — when checked, the copy
  loop skips any message whose hash is already in the destination cache
  (including hashes added during the same batch).
- **Step 3 — Copy button**: only the rows where the checkbox column is True
  are sent. The status line shows live progress including duplicates skipped.

### Tests
- `tests/test_copier.py` expanded from 6 → 23 tests covering: new config
  fields, new result fields, `_normalize_text`, `compute_message_hash`
  (deterministic, stable across whitespace/case differences, hex format),
  and `CopyPreview` defaults + `to_dict()`.

### CI
- ruff/flake8/bandit/pytest all pass (135 tests).

---

## [1.1.0] — 2026-07-31

### Added — Bilingual Medical Pipeline
- **`pipeline/bilingual_extractor.py`** — Hybrid (English ↔ Arabic) extractor with
  three strategies (structured / sequential / contextual) and a `hybrid` default
  that applies them in confidence order per paragraph. **Zero medical
  normalization**: diacritics, ta-marbuta, alef variants, and case are preserved
  verbatim — only structural `\t` / `\n` characters inside a field are replaced
  to keep the TSV columns intact.
- **`pipeline/aligner.py`** — `BilingualAligner` alias for backward compatibility
  with early drafts that used that name.
- **`pipeline/splitter.py`** — `DatasetSplitter` with deterministic seeded
  shuffle (`seed=42` default) to break the alphabetical bias inherent to
  dictionary corpora. Outputs both strict `English\tArabic` TSV and
  HuggingFace-style JSONL (`{"translation": {"en": ..., "ar": ...}}`).
- **`pipeline/pytorch_dataset.py`** — `MedicalBilingualDataset` for `Seq2SeqTrainer`
  with NLLB-200 / mBART-50 / MarianMT. Returns `input_ids`, `attention_mask`,
  `labels` (padding masked to -100), and preserves raw text for debugging.
- **`pipeline/ocr_dataset.py`** — `MedicalOCRDataset` for Vision-Encoder-Decoder
  training (TrOCR printed/handwritten, Donut). Pairs images downloaded by
  `TelegramExtractor` with their message captions as ground-truth.
- **`pipeline/hf_uploader.py`** — One-click uploader publishing an `ml_splits/`
  directory to HuggingFace Hub as a private or public dataset repo.
- **`core/client_manager.py`** — `TelegramClientManager` singleton owning a
  persistent background asyncio loop, for safe reuse across Gradio callbacks.
- **`core/telegram_bridge.py`** — `TelegramBridge` linking Telethon message
  fetching to `BilingualExtractor` with a Batch & Preview API (returns
  `(pairs, raw_text)` so the UI can show a preview before persisting).

### Added — Automation & Training
- **`automation/headless_sync.py`** — Full CLI pipeline:
  fetch → extract → split → save TSV/JSONL → optional HF upload. Designed
  for `cron` and GitHub Actions. Reads credentials from `TG_API_ID`,
  `TG_API_HASH`, `TG_SESSION_STRING`, `HF_TOKEN` env vars.
- **`automation/test_mock_pipeline.py`** — Smoke test with synthetic medical
  messages covering all three extraction strategies. No Telegram connection
  required.
- **`training/train_translation.py`** — End-to-end training script using
  `Seq2SeqTrainer` + `MedicalBilingualDataset` + SacreBLEU metric. Supports
  NLLB / mBART / MarianMT with `--model` flag. Optional `--push-to-hub`.
- **`training/train_ocr.py`** — End-to-end OCR training with `VisionEncoderDecoderModel`
  + `MedicalOCRDataset` + CER metric. Supports TrOCR printed/handwritten.

### Added — CI/CD
- **`.github/workflows/weekly_sync.yml`** — Scheduled weekly GitHub Action
  (every Sunday 03:00 UTC) that runs the headless sync pipeline and uploads
  the result to HuggingFace Hub. Also supports `workflow_dispatch` with
  `channel` and `limit` inputs.

### Added — Tests
- **`tests/test_bilingual_pipeline.py`** — 19 tests covering all extraction
  strategies, dedup, verbatim preservation, TSV round-trip, internal
  tab/newline replacement, stats, and the full splitter lifecycle (ratios,
  shuffle determinism, TSV + JSONL output).
- **`tests/test_client_manager.py`** — 8 tests for the singleton mechanics,
  loop initialization, and `TelegramBridge.extract` shortcut.

### Added — Dependencies
- **`requirements-ml.txt`** — Optional ML dependencies (torch, transformers,
  accelerate, evaluate, sacrebleu, Pillow, huggingface_hub) split out so
  the core package stays installable without PyTorch.

### Documentation
- **`README.md`** — Added "ML Pipeline (v1.1.0)" section with architecture
  diagram, CLI quick start, and extraction-modes reference table. Updated
  features table, highlights, project structure, and environment variables.
- **`README.ar.md`** — Arabic equivalent (updated separately).

## [1.0.0] — 2026-07-31

### Added
- **Unified codebase** merging three previously-separate projects:
  - `telegram-channel-copier` (v1.0.0) — fast bulk copy
  - `telegram-forwarder` (v2.1) — Download-Upload bypass
  - `telegram-pipeline` (v1.0.0) — corpus extraction + Arabic preprocessing
- **TelegramClientMixin** — shared persistent event loop, session management, entity cache
- **Adaptive RateLimiter** — exponential backoff on FloodWait, relaxation on success streaks
- **StringSession support** — export once, reuse forever (HF Secrets friendly)
- **Resume support** — copy/extract operations save progress every 10 messages
- **Album/MediaGroup awareness** — grouped media forwarded as albums
- **Unified Gradio UI** with 6 tabs: Login, Channels, Copy, Forward, Extract, Help
- **Unified CLI** (`tg-tools`) with subcommands: `login`, `copy`, `forward`, `extract`, `process`
- **Docker support** — `Dockerfile` + `docker-compose.yml` ready for HF Spaces
- **Comprehensive test suite** — 60+ unit tests covering all data structures, normalizer,
  quality filter, deduplicator, segmenter, CLI parser, and auth helpers
- **CI/CD pipeline** — ruff + flake8 linting, pytest on Python 3.10/3.11/3.12,
  bandit security scan, Docker build check
- **Bilingual README** — English (README.md) + Arabic (README.ar.md)
- **Issue templates** — bug report, feature request, security contact
- **Dependabot** — weekly pip + monthly GitHub Actions updates
- **Pre-commit hooks** — flake8, bandit, ruff, pyupgrade, trailing whitespace

### Security
- `.gitignore` excludes `*.session`, `*.session-journal`, `.env`, `copier_progress.json`
- Pre-commit `detect-private-key` hook
- Bandit security scan in CI
- No credentials hardcoded anywhere in the codebase

### Documentation
- `README.md` — English quick start, installation, architecture overview
- `README.ar.md` — Arabic equivalent
- `docs/ARCHITECTURE.md` — full design notes, data flow diagrams
- `CONTRIBUTING.md` — development setup, commit convention, testing guide
- `SECURITY.md` — security policy and vulnerability reporting
- `CHANGELOG.md` — this file

## Pre-merge History

This project consolidates:

### telegram-channel-copier (archived)
- v1.0.0 (2026-06-28) — Initial release with CLI + HF Space + Colab notebook

### telegram-forwarder (active)
- v2.1 — Album support, statistics tab, Docker
- v2.0 — Generator-based progress, SESSION_STRING, persistent event loop
- v1.0 — Initial Download-Upload implementation

### telegram-pipeline (archived)
- v1.0.0 (2026-06-28) — Extract + preprocess pipeline for Arabic NLP/OCR
