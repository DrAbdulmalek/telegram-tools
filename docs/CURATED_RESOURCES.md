# كتالوج الموارد المُنتقاة

كتالوج **صارم الانتقاء ومُتحقق حياً** من أدوات الويب المجانية ومنصات نماذج
الذكاء الاصطناعي ومشاريع GitHub المفتوحة المصدر التي اختارها المالك لفريقه —
البيانات الآلية في [`configs/curated_resources.json`](../configs/curated_resources.json)،
وهذا المستند يشرح المنهجية والأساس المنطقي.

## لماذا كتالوج ولا نكتفي بالقائمة الخام؟

القائمة الخام التي أرسلها المالك تجدد شهرياً وتضيع بين المحادثات، وأدوات
الفريق (البوتات، سكربتات الجرد، لوحات التحكم) تحتاج مصدراً بنيوياً قابلاً
للقراءة الآلية: JSON بمخطط ثابت يمر على اختبارات offline في CI، فأي رابط
مكسور أو مكرر يُكتشف قبل الاستخدام لا بعده. الكتالوج أيضاً يوثق **لماذا دخل
كل مورد ولماذا رُفض غيره**، فلا يعود الانتقاء قراراً ضائعاً في تاريخ محادثة.

## منهجية الانتقاء والتحقق (مطبَّقة في v1.5.0)

1. **مصدر القائمة:** رسالة المالك بتاريخ 2026-12-01 (قائمتان متداخلتان:
   «مواقع مجانية» و«مستودعات GitHub») — الروابط معلومات factual غير خاضعة
   للحقوق، وكل وصف عربي **نص أصلي** كُتب في هذا المستودع ولم يُنسخ.
2. **التحقق الحي:** كل رابط فُحص بطلب HTTP (HEAD مع إعادة GET عند الحاجة)
   بتاريخ `verified_at` المدوّن في JSON؛ القبول عند 200 أو إعادة توجيه أو
   403/429/503 (محددات معدل معروفة لمواقع مثل archive.org وgutenberg.org
   — المواقع نفسها حية ومعروفة).
3. **إخلاء الأسرار:** الرسالة الأصلية تضمنت مفتاح API مكتشف النشر؛ الكتالوج
   لا يكتب المفتاح ولا أي بسر في أي ملف — المنصة مسجلة برابطها فقط مع
   تعليمات المتغير البيئي، ويختبر الاختبار غياب أي نمط مفتاح في الملفات.
4. **معيار الدمج:** رابط واحد لكل أداة (الرابط الرسمي)، ودمج القائمتين
   المكررتين (n8n وCal.com وSupabase وPenpot وAppFlowy وردت مرتين)،
   واستبعاد ما ليس مورداً (منشورات فيسبوك، وثيقة خاصة، مجلد Drive تشغيلي).

## الموارد المعتمدة (59)

### أدوات ويب مجانية (29)

| الاسم | الرابط | لمَ |
|---|---|---|
| Cobalt | https://cobalt.tools | تنزيل فيديو من المنصات دون إعلانات |
| Photopea | https://photopea.com | بديل Photoshop في المتصفح بصيغة PSD |
| Temp Mail | https://temp-mail.org | بريد مؤقت للاشتراكات |
| TinyWow | https://tinywow.com | أكثر من 100 أداة PDF/صور/فيديو |
| Internet Archive | https://archive.org | أرشيف الويب والوسائط القديمة |
| Project Gutenberg | https://gutenberg.org | آلاف الكتب المجانية |
| AlternativeTo | https://alternativeto.net | بدائل أي برنامج مدفوع |
| WolframAlpha | https://wolframalpha.com | حل المسائل خطوة بخطوة |
| Remove.bg | https://remove.bg | إزالة خلفية الصور |
| Cleanup.pictures | https://cleanup.pictures | حذف عناصر من الصور |
| Unscreen | https://unscreen.com | إزالة خلفية الفيديو |
| Squoosh | https://squoosh.app | ضغط الصور محلياً |
| Excalidraw | https://excalidraw.com | مخططات بأسلوب يدوي |
| Flightradar24 | https://flightradar24.com | تتبع الطائرات حية |
| Have I Been Pwned | https://haveibeenpwned.com | فحص تسريب البيانات |
| VirusTotal | https://virustotal.com | فحص ملفات وروابط بمحركات متعددة |
| Radio Garden | https://radio.garden | إذاعات العالم على خريطة |
| Elicit | https://elicit.com | بحث علمي بالذكاء الاصطناعي |
| Consensus | https://consensus.app | الإجماع العلمي من الأوراق المحكمة |
| SciSpace | https://scispace.com | فهم الأوراق البحثية |
| Phind | https://phind.com | محرك بحث المبرمجين |
| ExplainShell | https://explainshell.com | شرح أوامر Terminal |
| tldraw | https://tldraw.com | سبورة رسم لا نهائية |
| Downdetector | https://downdetector.com | رصد تعطل الخدمات |
| TinEye | https://tineye.com | بحث عكسي عن الصور |
| Fast.com | https://fast.com | اختبار سرعة الإنترنت |
| Smallpdf | https://smallpdf.com | تعديل PDF |
| iLovePDF | https://ilovepdf.com | دمج وتقسيم PDF |
| 10 Minute Mail | https://10minutemail.com | بريد مؤقت 10 دقائق |

### منصات نماذج الذكاء الاصطناعي (3)

| الاسم | الرابط | لمَ |
|---|---|---|
| ZenMux | https://zenmux.ai | وصول موحد لنماذج متقدمة بكوتا تجريبية |
| Dahl Inference | https://inference.dahl.global | واجهة متوافقة مع OpenAI API لنماذج GLM وDeepSeek وMiniMax |
| EduMails Navigation | https://nav.edumails.cn | عروض البريد الجامعي (.edu) في فهرس واحد |

### بدائل مفتوحة المصدر على GitHub (27)

| الاسم | الرابط | لمَ |
|---|---|---|
| Cal.com | https://github.com/calcom/cal.com | بديل Calendly للحجوزات |
| Plausible Analytics | https://github.com/plausible/analytics | تحليلات تركز على الخصوصية |
| Ghost | https://github.com/TryGhost/Ghost | نشر ونشرات بديل Substack |
| n8n | https://github.com/n8n-io/n8n | أتمتة بديل Zapier |
| Supabase | https://github.com/supabase/supabase | بديل Firebase |
| Medusa | https://github.com/medusajs/medusa | تجارة إلكترونية بديل Shopify |
| AppFlowy | https://github.com/AppFlowy-IO/AppFlowy | بديل Notion محلي الخصوصية |
| Coolify | https://github.com/coollabsio/coolify | استضافة بديل Vercel/Heroku |
| Listmonk | https://github.com/knadh/listmonk | نشرات بديل Mailchimp |
| Penpot | https://github.com/penpot/penpot | تصميم بديل Figma |
| LibreChat | https://github.com/danny-avila/LibreChat | واجهة موحدة لعدة نماذج |
| Open Generative AI | https://github.com/Anil-matcha/Open-Generative-AI | 200+ نموذج توليد وسائط |
| Open-LLM-VTuber | https://github.com/Open-LLM-VTuber/Open-LLM-VTuber | شخصيات صوتية Live2D |
| Context Mode | https://github.com/mksglu/context-mode | خفض تكلفة سياق الوكلاء |
| Vibe Trading | https://github.com/HKUDS/Vibe-Trading | وكيل تداول آلي |
| FinceptTerminal | https://github.com/Fincept-Corporation/FinceptTerminal | محطة تحليل مالي مفتوحة |
| Toprank | https://github.com/nowork-studio/toprank | SEO/SEM داخل Claude Code |
| Claude Ads | https://github.com/AgriciDaniel/claude-ads | تحسين الحملات الإعلانية |
| Hyperframes | https://github.com/heygen-com/hyperframes | HTML إلى فيديو |
| Agentic Inbox | https://github.com/cloudflare/agentic-inbox | بريد بوكلاء AI بلا تكلفة ثابتة |
| Fooocus | https://github.com/lllyasviel/Fooocus | توليد صور بديل Midjourney |
| ComfyUI | https://github.com/comfyanonymous/ComfyUI | توليد صور بعقد مرئية |
| Ollama | https://github.com/ollama/ollama | نماذج محلية دون API |
| OpenVoice | https://github.com/myshell-ai/OpenVoice | استنساخ صوتي تجاري |
| Cline | https://github.com/cline/cline | وكيل برمجة في VS Code |
| WinApps | https://github.com/winapps-org/winapps | برامج Windows على لينكس |
| Scrapy | https://github.com/scrapy/scrapy | استخراج بيانات الويب |

## كيف تُجدَّد القائمة؟

أضف المدخل إلى `configs/curated_resources.json` تحت فئته مع وصف عربي أصلي
و`verified_at` بتاريخ الفحص، ثم حدّث جدول هذه الوثيقة وشغّل الاختبارات —
الاختبار يرفض أي رابط غير مدرج في الجدول أو مكرر أو بلا وصف.
