# 01world-montage

[English](README.md) · **العربية**

نسخة خاصة للتجربة. فيديو خام يدخل، وريل جاهز للنشر يخرج بأمر واحد. وكمان: فكرة أو قصة تدخل، وفيديو كامل يخرج. بأدوات مجانية بس.

## الحالة (اقرأها الأول)
- لينكس: متجرّب. اختبارات آلية كلها بتعدّي، ورندر حقيقي اتراجع بالعين وبأمر `verify`.
- ماك: مش متجرّب.
- **ويندوز: لسه ما اتجربش على جهاز ويندوز حقيقي.** الـinstaller والدليل ([docs/windows.ar.md](docs/windows.ar.md)) اتكتبوا واتراجعوا بس. لو خطوة فشلت ابعت سطر `FAILED` الأحمر.
- مشاهد Blender ثلاثية الأبعاد (`blender` و`--template human`): اختيارية وتجريبية، محتاجة Blender (مجاني).
- الترخيص: شوف ملف LICENSE لو موجود. لو مفيش، اسأل صاحب المشروع قبل إعادة استخدام الكود.

## التثبيت
- لينكس/ماك: `./install.sh` وبعدين `./01world-montage doctor`
- ويندوز: `powershell -ExecutionPolicy Bypass -File install.ps1` وبعدين `.\01world-montage.cmd doctor` (لسه ما اتجربش على ويندوز حقيقي)
- محتاج Python 3.9 أو أحدث. ffmpeg بيتنزل لوحده.

## الاستخدام
```
01world-montage reel raw.mp4 --style hormozi --transcript "النص الصحيح" --hook "عنوان" --cta "تابعنا"
01world-montage story --idea "ليه المشروع محتاج هوية؟"
01world-montage agent "فكرتك أو قصتك"        # الوكيل بيجهّز الريل كله
01world-montage ui                           # المحرر البصري على جهازك
01world-montage mcp                          # سيرفر MCP لـ Claude وChatGPT وGemini وغيرهم
```
مهم للعربي: التفريغ الصوتي المجاني بيغلط في اللهجة، فادّي الأمر النص الصحيح بـ `--transcript` أو ملف كلمات متراجع.

## اللي بيعمله
- قطع على الإيقاع وإزالة الصمت، زوم متنوع، مؤثرات صوتية.
- 7 أشكال كابشن عربي: hormozi وmrbeast وbehind (النص ورا الشخص) وpodcast وcinematic وmotion3d وnumbers.
- موشن جرافيك وعناصر ثلاثية الأبعاد، مكتبة صور وفيديو مجانية بتتحط أوتوماتيك، وتعليق صوتي بالمصري.
- مراجعة جودة (QA) بعد كل تصيير: فك الفيديو، الصوت، الحروف العربية في الكابشن.

## خيارات المونتاج
تتحدد بالأمر (`--pacing` و`--zoom-style` و`--transitions` و`--quality`) أو من `brand.yaml` أو من معاملات MCP.

| الخيار | القيم |
|---|---|
| سرعة القطع pacing | relaxed, balanced, fast, hyper |
| نوع الزوم zoom-style | smooth, punchy, cinematic, dynamic, none |
| الانتقالات transitions | mixed, smooth, energetic, clean, cut |
| الجودة quality | draft (نص الدقة وسريع), standard, high |

بدون زوم نهائياً: `--no-zoom`. وبدون زوم في أجزاء معينة: `--no-zoom-ranges "3-6,10-12"`.

## فيديو طويل لريلز، لوكات، ستيكرز
- `01world-montage highlights long.mp4 --count 5 --look neon-creator` بيلاقي أفضل اللحظات ويقطع كل واحدة ريل. للعربي مرّر `--words-json` مراجع.
- `--look neon-creator` أو `pro-clean` بيضبط الستايل والإيقاع والانتقالات بخيار واحد. الزوم مقفول افتراضيًا؛ `--zoom-style contextual` بيضيف ضغطة صغيرة على الكلمات المهمة وارتفاع الصوت بس.
- `--sticker كلمة=أيقونة` و`--auto-stickers` بيضيفوا أيقونات فوق الكلمات المنطوقة. `--reframe-mode fit|fill|auto` و`--progress-*` للتحكم في الكادر وشريط التقدم.
- `01world-montage analyze video.mp4` بيقيس فيديو مرجعي. كل الخيارات متاحة كمان عبر MCP (`make_reel` و`make_highlights` و`analyze_video`).
- قواعد المونتاج والقياسات: docs/EDITING_RULES.md.

## المحرر البصري
`01world-montage ui` بيفتح محرر في المتصفح (ويندوز ولينكس وماك). اختار الفيديو أو اكتب فكرة، حدّد الإعدادات، صيّر، وبعدين اضغط على أي لقطة في التايم لاين وغيّر الزوم (حتى "none") أو الانتقال وأعد التصيير. فيه زرار تبديل عربي/إنجليزي (يمين لشمال للعربي).

## الوكيل
`01world-montage agent "فكرتك"` بيكتب السيناريو ويختار المشاهد والصوت والكابشن والقطع ويعمل QA. اضبط `O1M_LLM_URL` و`O1M_LLM_KEY` و`O1M_LLM_MODEL` لأي موديل متوافق مع OpenAI (OpenAI وOpenRouter وGroq وOllama وLM Studio). من غير موديل بيشتغل بقواعد محلية وقالب جاهز. مهارات الوكيل ملفات نصية في `o1montage/agent/skills/` تقدر تعدّلها. التفاصيل في [docs/agent.ar.md](docs/agent.ar.md).

## البداية والتحكم الكامل
ابدأ من [docs/getting-started.ar.md](docs/getting-started.ar.md). كل الإعدادات: `01world-montage params`، ومثال ملف مشروع: `examples/project.yaml`. خريطة الطريق: [docs/ROADMAP.md](docs/ROADMAP.md).

## مشاكل معروفة
التفريغ الصوتي العربي المجاني مش دقيق. صور ويكيميديا ساعات بتبقى بعيدة عن الموضوع. بدون موديل، `--idea` بيكتب هيكل عام. السرعة قريبة من الوقت الحقيقي على نواة واحدة.

فحص ذاتي للفيديو الناتج: `python -m o1montage verify out.mp4 --duration 30 --size 1080x1920 --fps 30 --audio yes --lufs -14 --max-mb 50`. بيطبع المطلوب والمقاس والفرق والتسامح لكل خاصية. لو قيمة متقرأتش بتفشل كـ `not_measured` ومبتعدّيش بصمت.
