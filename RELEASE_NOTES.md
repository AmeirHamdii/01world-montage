# v0.25.0

## English
- Editor: Save and Open buttons. A project stores every setting, the source video path, mode and per-shot edits in one small JSON file under `~/01world-montage-projects/projects/` (set `O1M_WORK` to move it). Writes are atomic and the previous version is kept as `.json.bak`. Names can be Arabic, and a name can never point outside the folder. Media is not copied.
- Proven: tests for save, load, backup, listing, path safety and the HTTP routes. A real headless Chrome run saved a story project with an Arabic idea, changed everything, reopened it, and the mode, text, language chip and checkbox all came back.
- Limits: the file picker cannot be restored by the browser, so an uploaded music or background file must be chosen again (the video path is kept). Name entry uses a simple prompt for now.

## العربية
- المحرر: زرار حفظ وزرار فتح. المشروع بيخزن كل الإعدادات ومسار الفيديو والوضع وتعديلات كل لقطة في ملف JSON صغير في `~/01world-montage-projects/projects/` (غيّر `O1M_WORK` لتنقله). الكتابة آمنة (ملف مؤقت وبعدين استبدال) والنسخة السابقة بتفضل `.json.bak`. الاسم ممكن يكون عربي ومستحيل يشاور برة الفولدر. الميديا ما بتتنسخش.
- اتثبت: اختبارات للحفظ والفتح والنسخة الاحتياطية والقائمة وأمان المسار وطلبات HTTP. وتجربة حقيقية في Chrome حفظت مشروع قصة بفكرة عربي، غيّرت كل حاجة، وفتحته: الوضع والنص واللغة والـcheckbox رجعوا.
- حدود: المتصفح مش بيسمح بإرجاع ملفات الرفع، فملف الموسيقى أو الخلفية لازم يتختار تاني (مسار الفيديو بيتحفظ). اسم المشروع بيتكتب في نافذة بسيطة دلوقتي.

---

# v0.24.1

## English
- No zoom by default, everywhere. `studio` now starts with the `static` camera (it was `dolly-in`), and the story generator no longer picks the zoom transition. Camera moves and zoom styles stay available, but only when you ask for them.
- Proven: test checks the studio default camera, the story transition list and the render zoom default.

## العربية
- مفيش زوم افتراضي في أي حاجة. الـ`studio` بقى يبدأ بكاميرا `static` (كانت `dolly-in`)، ومولّد القصة ما بقاش يختار انتقال الزوم. حركات الكاميرا وأنماط الزوم لسه موجودة، بس لما تطلبها بنفسك.
- اتثبت: اختبار على كاميرا studio الافتراضية وقائمة انتقالات القصة وافتراضي الزوم في الريندر.

---

# v0.24.0

## English
- `studio`: text layers (Arabic words enter one after another, right to left, with a glyph check), enter animations (fade, rise, drop, pop, slide, zoom), show/hide times, per-layer keyframes (x, y, scale, rotation, opacity), fixed layers that ignore the camera. `--demo` now puts the demo layers behind the layers of a `--spec` file. Everything is optional, scenes without these keys render exactly as before.
- Proven: test covers word stagger and RTL order, invisible before the enter time, fixed vs moving text, fade-out, keyframes, refusal of missing glyphs and unknown presets. Limits: text is flat (no 3D extrusion in studio yet), no per-letter animation yet.

## العربية
- `studio`: طبقات نص (الكلمات العربي بتدخل واحدة ورا التانية من اليمين لليسار مع فحص الحروف)، وحركات دخول (fade وrise وdrop وpop وslide وzoom)، وأوقات ظهور واختفاء، وكيفريمز لكل طبقة (x وy وscale وrotation وopacity)، وطبقات ثابتة ما بتتأثرش بالكاميرا. `--demo` بيحط طبقات الديمو ورا طبقات ملف `--spec`. كله اختياري، والمشاهد من غير المفاتيح دي بتتريندر زي ما كانت.
- اتثبت: اختبار لتتابع الكلمات والترتيب RTL، وإنها مش ظاهرة قبل وقت الدخول، والثابت مقابل المتحرك، والتلاشي، والكيفريمز، ورفض الحروف الناقصة والـpreset الغلط. حدود: النص مسطح (مفيش بروز 3D في studio لسه) ومفيش حركة لكل حرف لسه.

---
