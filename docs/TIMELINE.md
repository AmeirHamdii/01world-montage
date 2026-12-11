# Timeline engine (M0) / محرك التايم لاين

## English
`o1montage.timeline` is a plain-Python timeline document. It is optional: no existing command uses it and defaults are unchanged.

```python
from o1montage import timeline as T, timeline_render as R
s = T.Session()                                   # document + undo history
m = s.do(T.add_media, "clip.mp4", "video", 12.0)
c = s.do(T.add_clip, "V1", m, 0, 0, 6)            # track, media, start, in, out
s.do(T.split, c, 2.5)
s.undo(); s.redo()
T.save("my project", s.doc); T.autosave("my project", s.doc)
R.render(s.doc, "out.mp4")
```
- Edits: add_clip (insert / overwrite / place), split, delete (ripple), move, trim (normal / ripple), roll, slip, slide, set_speed, add_marker, snap.
- Every edit is checked; an invalid one is rolled back. History keeps 200 steps.
- Files live in `<work>/timelines/`: `NAME.o1t.json`, `NAME.autosave.o1t.json`, up to 10 `NAME.v<stamp>.o1t.json` versions. `recover()` returns the autosave only if it is newer than the saved file.
- Done in M1: the page (`/timeline`). Not done yet: proxies, effects, colour. See the plan.

## العربية
`o1montage.timeline` مستند تايم لاين ببايثون عادي. اختياري: ولا أمر موجود بيستخدمه والافتراضي ما اتغيرش.
- التعديلات: add_clip (insert / overwrite / place)، split، delete (ripple)، move، trim (عادي / ripple)، roll، slip، slide، set_speed، add_marker، snap.
- كل تعديل بيتفحص، وغير الصالح بيتراجع. السجل بيحتفظ بـ200 خطوة.
- الملفات في `<work>/timelines/`: `NAME.o1t.json` وملف الحفظ التلقائي وحتى 10 نسخ. `recover()` بترجّع الحفظ التلقائي بس لو أحدث من الملف المحفوظ.
- اتعمل في M1: الصفحة (`/timeline`). لسه: Proxy، التأثيرات، اللون. شوف الخطة.

## M1: the page / الصفحة
### English
Start the editor (`01world-montage ui`) and open `/timeline`, or press **Timeline** in the editor header.

- One timeline is open in the editor server at a time. Every edit the page can ask for is a named operation of `o1montage.timeline`, so an invalid edit is refused and the document is left as it was. The page cannot write the document directly.
- Editing: click a clip to select it, click the ruler to move the playhead, drag a clip to move it, drag its edges to trim, split at the playhead (`S`), delete (`Del`), ripple delete, markers, speed, undo (`Ctrl+Z`) and redo (`Ctrl+Shift+Z`). Drops snap to clip edges, markers and zero.
- Files: **Save** writes `<work>/timelines/NAME.o1t.json` and keeps the last 10 versions; edits autosave to a recovery copy, and opening a timeline with a newer autosave offers to open it. **Restore** brings back an older version.
- **Render** renders the open timeline with `timeline_render` and plays the result in the inspector.
- Media is read only from the project folder or the home folder.
- Clips show a filmstrip of their own frames (video, images) or their own waveform (audio tracks), cached on disk. Dragging a clip to another track works; the target track lights up.
- Checked with real input, not only by hand: `python scripts/check_timeline_page.py` drives Chrome through Playwright (mouse drag, drag to another track, S key, Ctrl+Z) and checks every step against the server's document.
- Not built yet: dragging from the media bin onto the timeline, rolling/slip/slide from the page, and the proxy preview.

### العربية
تشغّل المحرر (`01world-montage ui`) وتفتح `/timeline`، أو تدوس **Timeline** في هيدر المحرر.

- تايم لاين واحد مفتوح في سيرفر المحرر في المرة. كل تعديل الصفحة تقدر تطلبه هو عملية من `o1montage.timeline` بالاسم، فأي تعديل غير صالح بيترفض والمستند بيفضل زي ما هو. الصفحة ما بتكتبش المستند مباشرة.
- التعديل: دوس على كليب تختاره، دوس على المسطرة تحرك المؤشر، اسحب الكليب تحركه، اسحب طرفه تقصه، قص عند المؤشر (`S`)، حذف (`Del`)، حذف مع السحب، علامات، سرعة، تراجع (`Ctrl+Z`) وإعادة (`Ctrl+Shift+Z`). السحب بيتثبت على حدود الكليبات والعلامات والصفر.
- الملفات: **حفظ** بيكتب `<work>/timelines/NAME.o1t.json` ويحتفظ بآخر ١٠ نسخ؛ التعديلات بتتحفظ تلقائي في نسخة استرجاع، وفتح تايم لاين عنده حفظ تلقائي أحدث بيعرض تفتحه. **رجّع** بيرجع نسخة قديمة.
- **رندر** بيرندر التايم لاين المفتوح بـ`timeline_render` ويشغّل الناتج في الخصائص.
- الميديا بتتقرا من فولدر المشروع أو فولدر المستخدم بس.
- الكليبات عليها شريط صور من فريماتها (فيديو وصور) أو موجتها الصوتية (مسارات الصوت)، متخزنة على القرص. وسحب الكليب لمسار تاني شغال، والمسار الهدف بيضيء.
- متأكد منه بمدخلات حقيقية مش بالإيد بس: `python scripts/check_timeline_page.py` بيدير Chrome بـPlaywright (سحب بالماوس، سحب لمسار تاني، زرار S، Ctrl+Z) وبيتحقق من كل خطوة على مستند السيرفر.
- لسه ما اتبناش: السحب من مكتبة الميديا على التايم لاين، وroll/slip/slide من الصفحة، ومعاينة الـProxy.
- **المونتاج من النص:** زر النص في الهيدر بيفتح لوحة الكلمات. حمّل ملف كلمات JSON (أو خد المسار المقترح جنب أول كليب)، الكلمات بتظهر بوقتها؛ اضغط على كلمة تشيلها من القص، واضغط تاني ترجّعها. الكلمات قليلة الثقة متعلّمة بلون الكورال. "استبدال" بيدوّر ويبدّل على الكلمات. علّم على "أكّدت المراجعة" وبعدها "طبّق على التايم لاين" — المستند بيتبني من الكلمات اللي فضلت: V1 كليبات وA1 صوت مربوط، وملف `<media>.reviewed.srt` بيتكتب جنب الميديا. مفيش تصدير نص من غير المراجعة دي.
- الفحص: `python scripts/check_transcript_page.py` — ٦ فحوص بضغطات حقيقية في Chrome، وبيتحقق من مدة التايم لاين بعد القص.
- **نسخ ولصق:** اختار كليب واضغط Ctrl+C، حرّك المؤشر وCtrl+V — النسخة بتنزل عند المؤشر، ولو الكليب مربوط بصوته بينزل الصوت معاه ومترابطين. Ctrl+X بيقص.
- **ربط الصوت بالصورة:** Ctrl+L بيربط الكليب المختار بالكليب المقابل له في النوع والتوقيت، وCtrl+Shift+L بيفك الربط. الكليب المربوط بيتحرك ويتقسم ويتشال هو وشريكه مع بعض.
- **roll / slip / slide من الصفحة:** Alt+سحب جسم الكليب = slip (بيغيّر الجزء الظاهر من الملف من غير ما يتحرك). Shift+Alt+سحب = slide (الكليب بيتحرك وجيرانه بيسيبوا/ياخدوا مسافة). Alt+سحب طرف الكليب عند نقطة قص بين كليبين = roll (نقطة القص بتتحرك والطول الكلي ثابت).
- **المعاينة:** فوق الخصائص فيه مشغّل بيعرض الفريم اللي تحت المؤشر، ومكتوب تحته original أو proxy. علّم على "بروكسي" فيبقى بيقرا من نسخة البروكسي الخفيفة (`/api/timeline/proxy`) بدل الملف الأصلي، ونفس التوقيت بالظبط.
- الفحص: `python scripts/check_m1_leftovers.py` — ٨ فحوص بماوس وكيبورد حقيقيين: نسخ ولصق، الربط بيسحب الصوت مع الصورة، slip، roll، slide، والمعاينة بتبدّل للبروكسي.
- **جودة المعاينة:** جنب سويتش البروكسي فيه اختيار كامل / 1/2 / 1/4. 1/2 و1/4 بيستخدموا نسخة بروكسي أصغر (270 و135 بكسل للضلع القصير) عشان الملفات التقيلة تشتغل بسلاسة، ونفس التوقيت بالظبط. الرندر النهائي دايماً من الملف الأصلي.
- **الصوت:** في الخصائص لكل كليب مستوى dB وتلاشي دخول/خروج، ولكل مسار مستوى. الرندر بيطبّقهم، وبيقول الجهارة الكلية (LUFS) للناتج. الهدف -14 LUFS للمخرج النهائي.
- **EQ ومزيل ضوضاء:** لكل كليب باندات 120 Hz و1 kHz و6 kHz (-24..+24 dB) وسويتش إزالة ضوضاء. **المكسر:** فيدر وكتم لكل مسار. **قبل/بعد:** بيرندر نفس الثواني مرتين (خام ومتظبط) ويشغلهم ورا بعض. الفحص: `python scripts/check_audio_mixer.py`.
- **Ducking:** لكل مسار دور (كلام/مزيكا) ومقدار نزول المزيكا (-6/-12/-18 dB)؛ الرندر بيضغط مسار المزيكا بمفتاح من مسار الكلام. **بوابة التسليم:** زرار "فحص التسليم" بيرندر ويقيس ويظبط الملف ليكون جوه -15..-13 LUFS، وبيوري الرقم النهائي والأصلي.
- **الكيفريمات (حركة بإيدك):** اختار كليب، حرّك المؤشر، اكتب التكبير/الإزاحة الأفقية/الرأسية في الخصائص واضغط "أضف كيفريم"؛ النقط بتتحفظ على الكليب والرندر بيوصل بينها بخط مستقيم ويثبّت الطرفين. "امسح الحركة" بتشيل النقط كلها. مفيش حركة تلقائية: الكليب من غير نقط بيتصدر زي الأول. الفحص: `python scripts/check_motion.py`.
- **الانتقالات:** اختار الكليب اللي قبل القص، من الخصائص اختار "تلاشي متبادل" وحدد المدة (أقصاها نص أقصر كليب) واضغط "طبّق الانتقال"، و"بدون" بتشيله. الكليب الجاي لازم يبدأ بالظبط عند نهاية اللي قبله على نفس المسار، والفريمات الزيادة بتيجي من مصدر الكليب الخارج. الصوت لسه بيقطع عند القص. الفحص: `python scripts/check_transitions.py`.
- **Chroma key:** اختار كليب صورة، علّم على المفتاح في الخصائص، اختار اللون (أخضر/أزرق) والحساسية، واضغط "طبّق المفتاح". اللون الثابت بيتشال والمسار اللي تحته بيبان. الفحص: `python scripts/check_chroma.py`.
- **حركات جاهزة:** في الخصائص اختار حركة من القائمة (زوم داخلي/خارجي، انزلاق يمين/فوق) واضغط "طبّق الحركة" — بتتكتب كيفريمين على أول الكليب وآخره وتقدر تعدّلهم أو تمسحهم. مفيش حركة من غير ضغطة. الفحص: `python scripts/check_motion.py`.
- **الأقنعة:** اختار كليب صورة، من الخصائص اختار القناع (دائرة/كبسولة/مستدير) ونعومة الحافة، وعلّم "اقلب القناع" لو عايز العكس، واضغط "طبّق القناع". الأشكال بتتولد جوه البرنامج (مفيش أصول برّه الريبو). الفحص: `python scripts/check_masks.py`.
- **تصحيح اللون (أول جزء):** لكل كليب صورة سطوع وتباين وتشبّع وحرارة، وزرار "رجّع" بيرجع الأصل. الرندر بيطبّقهم قبل القناع والمفتاح. الفحص: `python scripts/check_grade.py`.
- **Scopes:** لكل كليب صورة زرار "Scopes" بيوري مدى السطوع ومتوسطه والتشبّع وهستوجرام 16 خانة، من signalstats بتاع ffmpeg (أرقامه هي أرقام ffmpeg بالظبط). الفحص: `python scripts/check_scopes.py`.
- **منحنى السطوع:** لكل كليب صورة ثلاث مقابض (ظلال/نص/إضاءة) بتتطبق بفلتر curves بين الأسود والأبيض، والقيم الأصلية = خط مستقيم (مفيش منحنى). بيشتغل بعد التصحيح وقبل القناع/المفتاح. الفحص: `python scripts/check_curve.py`.
- **عجلات اللون:** ظلال/إضاءة/جاما لكل قناة (R وG وB) بتتطبق في lutrgb واحد لكل قناة، بعد التصحيح وقبل المنحنى والقناع. القيم الأصلية 0/1/1 = هوية. الفحص: `python scripts/check_wheels.py`.
- **التصحيح الثانوي:** اختار نطاق لون من الخصائص (أحمر/أصفر/أخضر/سماوي/أزرق/موف/الكل) وحدد إزاحة الدرجة والتشبّع والسطوع، والنطاق ده بس بيتغير (بـhuesaturation على قوة 100). بيشتغل بعد العجلات وقبل المنحنى. الفحص: `python scripts/check_secondary.py`.
- **لقطة Log:** من الخصائص اختار "S-Log3 → Rec.709" واضغط "طبّق التحويل" — معكوس معادلة S-Log3 بعديه منحنى BT.709 لكل قناة (مفيش zscale في البناء، فالحساب lutrgb من المعادلة). مطفية افتراضياً. الفحص: `python scripts/check_transfer.py`.
- **Waveform:** زرار جنب Scopes بيرسم waveform السطوع (فلتر waveform بتاع ffmpeg) للكليب المختار كصورة في اللوحة. الفحص: `python scripts/check_scopes.py`.
- **المناطق الآمنة:** زرار "المناطق الآمنة" جنب المعاينة بيرسم حد الفريم ومنطقة الأمان والشريط اللي المنصة بتغطيه، واختيار المنصة (ريلز 9:16 / فيد 4:5 / يوتيوب 16:9) بيغيّر الهوامش. مفيش تأثير على التايم لاين أو الرندر. الفحص: `python scripts/check_safe_areas.py`.
- **طابور التصدير:** بانل «طابور التصدير» بيضيف تصديرات باسم كل واحد، بياخد نسخة من التايم لاين وقت الإضافة، وبيشتغل ورا بعض بحالة لكل واحد واسم الناتج. مفيش أي تصدير بيحصل من غير ما تدوس «نفّذ الطابور». الفحص: `python scripts/check_export_queue.py`.
- **تصدير K4:** اختيار «K4» في طابور التصدير بيصدّر بنفس شكل المشروع بدقة 3840x2160 أو 2160x3840 من غير ما يغيّر مقاس المشروع، وبيقول لو المادة أصغر من المقاس (تكبير). الـFPS والجودة بيتظبطوا لكل تصدير. الفحص: `python scripts/check_k4_export.py`.
- **هوية العلامة والقوالب:** بانل «هوية العلامة» فيه ألوان البراند (01 World جاهزة) وقالب الشكل: «احفظ شكل الكليب» بيخزّن شغل اللون بتاع الكليب المختار باسم، و«طبّق» بيحطه على كليب تاني من غير ما يحرّكه. القوالب بتتحفظ في `brand.json` جنب المشاريع. الفحص: `python scripts/check_brand_kit.py`.
- **معمل نسخ الإعلان:** زرار «اعمل ١٠ نسخ» بيولّد عشر نسخ من التايم لاين (مدة مختلفة، تكبير ٠/١٠/١٨٪، لون متوازن/دافئ/بارد) كملفات مشاريع في `variants/`، ومعاها مخطط مقارنة PNG. التايم لاين الأصلي مش بيتغيّر. الفحص: `python scripts/check_ad_variants.py`.
- **فحص النسخ كاملة:** `python scripts/check_ad_variants_full.py` بيرندر العشر نسخ ويقيس من الملفات: المدة والمقاس والتكبير (مطابقة ١٨٪) واتجاه اللون والفريمات السودة، وبيطلع جدول + صورة فيها عشر فريمات.
- **اسأل الوكيل:** بانل بتكتب فيه طلب («اعمل ريل ٣٠ ثانية…») وبيتبني تايم لاين قابل للتعديل من ميديا المشروع: بيقرا المدة والشكل والترتيب، وبيحط انتقال بين القطع، وبيتعمل كخطوة تراجع واحدة. مفيش رندر. الفحص: `python scripts/check_agent_build.py`.
- **مشاكل معروفة:** `docs/KNOWN_ISSUES.md`.
- **الإضافات:** بانل «الإضافات» بيقرا ملفات `.py` من مجلد `plugins` في مساحة العمل (NAME وDESCRIPTION و`apply(doc)`)، و«شغّل» بيطبّقها كخطوة تراجع. إضافة بتوقع أو بتطلّع تايم لاين غلط مش بتغيّر حاجة. الفحص: `python scripts/check_plugins.py`.
- **أسماء الملفات في طلب الوكيل:** لو الطلب سمّى ملف أو أكتر، الوكيل بياخد الملفات دي بس وبترتيب ذكرها؛ من غير أسماء بياخد المشروع كله.
- **جودة التكبير:** مسار الكي فريم بيرسم بمقاس التصدير قبل zoompan (كان نص المقاس، فكان بينعّم). الفحص: `python scripts/check_zoom_quality.py` — بيقارن القديم والمتصلح والمثالي ويحفظ صورة مقارنة.
- **الترجمة الاختيارية:** بانل «الترجمة» بيعرض الحجم قبل أي تحميل، و«عايز أترجم» بيسأل الأول، وبعد الموافقة بيحمّل في الخلفية (محرّك argostranslate + موديل عربي→إنجليزي، ٨٢ ميجا) وبيشتغل أوفلاين بعدها. مفيش موديلات في الريبو. الفحص: `python scripts/check_translation.py` (بمحرّك بديل).
- **اختصار وأول تشغيل (M8):** `01world-montage shortcut` بيكتب اختصار سطح مكتب (desktop/cmd/command) بيفتح المحرر من غير تيرمنال، وأول تشغيل بيظهر ترحيب بتلات خطوات مرة واحدة. القياس: `python scripts/check_m8_first_run.py`.
- **تحذير الصوت المتضاعف:** لو نفس الميديا على مسار فيديو ومسار صوت في نفس الوقت، اللوحة بتظهر تحذير بالمدى وزر «شيل النسخة الصوتية». تحذير مش منع، والرندر زي ما هو. الفحص: `python scripts/check_audio_double_warning.py`.
