# البداية السريعة

[English](getting-started.md) · **العربية**

1. التثبيت. لينكس/ماك: `./install.sh`. ويندوز: `powershell -ExecutionPolicy Bypass -File install.ps1`. المطلوب Python 3.9 أو أحدث بس، وffmpeg بيتنزل لوحده.
2. الفحص: `01world-montage doctor` (العلامات الخضرا يعني جاهز، وأي حاجة حمرا بيقولك تصلحها إزاي).
3. أسهل بداية: `01world-montage ui` بيفتح المحرر في المتصفح. اختار فيديو واضغط ابدأ التصيير.
4. بأمر واحد: `01world-montage reel raw.mp4 --transcript "الكلام بالظبط" --hook "عنوان" --cta "تابعنا"`.
5. من فكرة لفيديو: `01world-montage agent "فكرتك"` (تقدر تضيف موديل بـ `O1M_LLM_URL` و`O1M_LLM_KEY` و`O1M_LLM_MODEL`، اختياري).
6. تحكم كامل: `01world-montage params` بيعرض كل الإعدادات. حط اللي تعوزه في ملف مشروع (`examples/project.yaml`) وشغّل `reel raw.mp4 --config project.yaml`. نفس الأسماء شغالة في `brand.yaml` والمحرر وMCP.
7. للاستخدام من Claude وChatGPT وGemini أو أي عميل MCP: شوف [mcp.md](mcp.md).

الإعدادات الافتراضية آمنة: جودة عادية، قطع متوازن، زوم قوي، انتقالات متنوعة، موسيقى وb-roll أوتوماتيك. نصيحة للعربي: التفريغ الصوتي المجاني بيغلط في اللهجة، فادّي `--transcript` بالنص الصحيح.
