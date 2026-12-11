# v0.63.1

## English
- The first-run welcome is a modal over the editor now, not a block inside the side panel. It dims the editor, sits in the middle, and closes on the button, on Escape, or on a click outside it. It still appears once and never again.
- The check now proves the placement as well: `scripts/check_m8_first_run.py` 12 of 12, including that the welcome is fixed over the editor, that nothing named welcome is left inside the inspector, and that it does not come back on the next visit.
- What was wrong: the welcome had been put in the inspector's card list, so it took panel space, cut between the project settings and the translation section, and stayed in the middle of the panel while a project was open.

## العربية
- **الترحيب بقى modal فوق المحرر**، مش بلوك جوه اللوحة الجانبية. بيعتّم المحرر، وبيقف في النص، وبيتقفل بالزرار أو بـEscape أو بضغطة برّه. ولسه بيظهر مرة واحدة وبس.
- الفحص بقى يثبت المكان كمان: `scripts/check_m8_first_run.py` ١٢ من ١٢، وفيهم إن الترحيب fixed فوق المحرر، ومفيش أي عنصر باسم welcome سايب في اللوحة، وإنه مبيرجعش في الزيارة اللي بعدها.
- **اللي كان غلط:** الترحيب كان متحط كارت في قايمة اللوحة، فكان بياخد مساحة، وبيقطع بين إعدادات المشروع وقسم الترجمة، ويفضل معلّق في النص والمشروع مفتوح.

# v0.63.0

## English
- Warning for doubled sound: when the same media sits on a video track and an audio track at the same time, the editor now says so in the panel, names the range, and says the sound will come out about 3 dB louder. It is a warning, never a block, and it suggests the fix: the extra audio clip is the one to remove, because the picture clip already carries its own sound.
- The check that made it: `scripts/check_audio_double_warning.py` 7 of 7 with real clicks. One copy raises nothing, the same media on both tracks is flagged, the warning names the range, pressing the button removes the duplicate, the picture clip stays, and the warning disappears.
- `tests/test_timeline.py` gained two cases for the detection (same media, different media, non-overlapping times).
- Not changed: the render mixes exactly as before. A user who wants the second copy keeps it; they have just been told what it does.

## العربية
- **تحذير الصوت المتضاعف:** لما نفس الميديا تبقى على مسار فيديو ومسار صوت في نفس الوقت، المحرر بقى يقول كده في اللوحة، ويسمّي المدى، ويقول إن الصوت هيطلع أعلى بحوالي ٣ dB. تحذير مش منع، وبيقترح الحل: النسخة الصوتية هي اللي تتشال، لأن كليب الفيديو شايل صوته أصلاً.
- الفحص: `scripts/check_audio_double_warning.py` ٧ من ٧ بضغطات حقيقية. نسخة واحدة مش بتطلّع تحذير، ونفس الميديا على المسارين بتتعلّم، والتحذير بيسمّي المدى، والزرار بيشيل النسخة المكرّرة، وكليب الصورة بيفضل، والتحذير بيختفي.
- `tests/test_timeline.py` فيه تستين جداد للكشف (نفس الميديا، ميديا مختلفة، وأوقات مش متداخلة).
- اللي متغيّرش: الرندر بيخلط زي ما هو. اللي عايز النسخة التانية بيسيبها؛ بس بقى عارف هي بتعمل إيه.

# v0.62.3

## English
- Tried a smaller ffmpeg (80 MB instead of 172 MB) and **rejected it**. The render was identical: same 3.00 s, same 90 frames, same H.264 High and AAC LC streams, same 2.72 MB, same −15.8 LUFS, and the two frames compared pixel by pixel with a mean difference of 0.0.
- What stopped it: `scripts/check_audio_mixer.py` failed with the smaller build. The delivery loudness came back unmeasured and the fader check failed, while both pass with the bundled build. The loudness measurement is the −14 LUFS gate, so the app keeps the ffmpeg imageio-ffmpeg ships.
- `docs/FFMPEG_NEEDS.md` records what the code actually asks ffmpeg for, read out of the code, and corrects one thing I had written from memory: `drawtext` and `subtitles` are **not** used, captions are drawn with PIL and overlaid.
- `packaging/build.py --ffmpeg PATH` can bundle a different binary, and `o1montage/common.py` prefers an ffmpeg that sits next to the packaged app, so a future smaller build can be dropped in once it measures clean.

## العربية
- **جرّبت ffmpeg أصغر (٨٠ ميجا بدل ١٧٢) ورفضته.** الرندر طلع متطابق: نفس ٣.٠٠ ثانية، ونفس ٩٠ فريم، ونفس ستريمات H.264 High وAAC LC، ونفس ٢.٧٢ ميجا، ونفس −15.8 LUFS، ومقارنة الفريم بالبكسل طلعت فرق متوسط **٠.٠**.
- **اللي وقّفه:** `scripts/check_audio_mixer.py` فشل مع البيلد الأصغر — قياس الجهارة رجع غير مقروء وفحص الفيدر فشل، والاتنين بيعدّوا مع البيلد الحالي. وقياس الجهارة هو بوابة −14 LUFS، فالتطبيق فضل على ffmpeg اللي imageio-ffmpeg بتشيله.
- `docs/FFMPEG_NEEDS.md` فيه اللي الكود بيطلبه من ffmpeg فعلاً، مقروء من الكود، وصحّحت حاجة كنت كتبتها من الذاكرة: `drawtext` و`subtitles` **مش مستخدمين**، الكابشن بيتحط كصورة من PIL.
- `packaging/build.py --ffmpeg PATH` يقدر يشيل بيلد تاني، و`o1montage/common.py` بيفضّل ffmpeg اللي جنب التطبيق المغلّف، فأي بيلد أصغر مستقبلاً يتنزّل مكانه لو عدّى القياس.

# v0.62.2

## English
- The bundle is now 521 MB instead of 652 MB, and the whole smoke test still passes on it (answers in 257 ms, uploads, renders 1080x1920, the editor page draws with the render button).
- Where the 131 MB came from: this machine had the GUI OpenCV (`opencv-contrib-python`) next to the headless one the project declares. The GUI build links Qt and X11 straight into the binary, so those libraries cannot be pruned, and removing them breaks the app (it fails on `libQt5Widgets`). Building against `opencv-python-headless` removes them completely.
- `packaging/build.py` now checks this before building and stops with the exact commands to fix it, instead of quietly shipping a bundle 130 MB heavier.
- Windows readiness: the workflow file passes `actionlint` with no findings, the build script uses no fixed Linux paths (it takes the separator and the executable name from the platform), and the smoke test only uses Chrome when asked with `--ui`, so the Windows run does not depend on a browser at a fixed path.

## العربية
- **البيلد بقى ٥٢١ ميجا بدل ٦٥٢**، وفحص الدخان كامل لسه بيعدّي عليه (رد ٢٥٧ مللي، رفع، رندر 1080x1920، وصفحة المحرر بترسم وزرار الرندر موجود).
- **منين جه الـ١٣١ ميجا:** الجهاز ده كان فيه OpenCV بواجهة (`opencv-contrib-python`) جنب النسخة الـheadless اللي المشروع بيعتمد عليها. نسخة الواجهة بتربط Qt وX11 جوه الملف التنفيذي، فمفيش طريقة تنضّفهم، ولو شلتهم التطبيق بيقع على `libQt5Widgets`. البناء على `opencv-python-headless` بيشيلهم خالص.
- `packaging/build.py` بقى بيتأكد من ده قبل البناء وبيقف بأوامر الإصلاح بالظبط، بدل ما يطلّع بيلد أثقل بـ١٣٠ ميجا من غير ما حد يعرف.
- **جاهزية ويندوز:** ملف الـworkflow عدّى `actionlint` من غير أي ملاحظة، وسكربت البناء مفيهوش مسارات لينكس ثابتة (بياخد الفاصل واسم الملف التنفيذي من النظام)، وفحص الدخان بيستخدم Chrome بس لما يتطلب بـ`--ui`، فتشتغل على ويندوز من غير اعتماد على متصفح في مسار معين.

# v0.62.1

## English
- One build command on any platform: `python packaging/build.py`. It runs PyInstaller with the right flags, leaves out packages the editor never imports (onnxruntime, tokenizers, hf_xet, aiohttp, huggingface_hub, tkinter, plus the engine and dev packages), then prunes what PyInstaller copies but nothing uses (cv2's Qt plugins and data, test folders, caches, metadata).
- The packaged build is now 652 MB on this machine, down from 714 MB, and it still passes the whole smoke test: it answers in 255 ms, uploads a clip, renders 1080x1920, and the editor page draws the timeline with the render button on it.
- The smoke test can now also check the editor page itself (`--ui`), not only the API, so a packaged build that opens but cannot draw would fail.
- The Windows workflow now calls the same build script, so the two platforms build the same way.

## العربية
- **أمر بناء واحد على أي نظام:** `python packaging/build.py`. بيشغّل PyInstaller بالإعدادات الصح، ويسيب برّه باكدجات المحرر مش بيستوردها (onnxruntime وtokenizers وhf_xet وaiohttp وhuggingface_hub وtkinter، وكمان المحرّك وباكدجات التطوير)، وبعدها ينضّف اللي PyInstaller بينسخه ومحدش بيستخدمه (بلجنز وبيانات cv2 Qt، ومجلدات التستات، والكاش، والميتاداتا).
- **البيلد بقى ٦٥٢ ميجا** على الجهاز ده بدل ٧١٤، ولسه بيعدّي فحص الدخان كامل: بيرد في ٢٥٥ مللي، بيرفع مقطع، بيرندر 1080x1920، وصفحة المحرر بترسم التايم لاين وزرار الرندر موجود.
- فحص الدخان بقى يقدر يفحص صفحة المحرر نفسها (`--ui`) مش الـAPI بس، فأي بيلد بيفتح ومش بيرسم هيفشل.
- الـworkflow بتاع ويندوز بقى بينادي نفس سكربت البناء، فالنظامين بيتبنوا بنفس الطريقة.

# v0.62.0

## English
- Packaging: `packaging/entry.py` and a PyInstaller recipe build the editor into one folder that opens with no terminal and no Python on the machine. ffmpeg is inside the build through the `imageio-ffmpeg` dependency, so nothing is assumed about what is installed: the app carries its own.
- `packaging/smoke.py` starts the packaged app, uploads a clip, puts it on the timeline, renders it, and checks the file that came out is real and the right size. It ran here against the Linux build and passed: answers in 256 ms, uploads, renders 1080x1920.
- `packaging/windows-ci.yml` is the Windows workflow: full test suite on `windows-latest`, builds the `.exe`, runs the same smoke test against it, prints the bundle size and uploads the build as an artifact. It sits in `packaging/` because the push token here has no `workflow` scope and GitHub refuses workflow files without it; it has to be copied to `.github/workflows/windows.yml` to run.
- Size measured on the Linux build: 714 MB unpacked, of which OpenCV is 305 MB and the bundled ffmpeg is 165 MB. Windows builds of both are smaller, so the Windows folder is expected around 300 to 400 MB; the workflow prints the exact number when it runs. Not compressed, not measured on Windows yet.

## العربية
- **التغليف:** `packaging/entry.py` ووصفة PyInstaller بيبنوا المحرر في مجلد بيفتح من غير تيرمنال ومن غير Python على الجهاز. وffmpeg جوه البيلد عن طريق مكتبة `imageio-ffmpeg`، فمفيش افتراض إنه متسطّب: التطبيق شايله معاه.
- `packaging/smoke.py` بيشغّل التطبيق المغلّف، يرفع مقطع، يحطه على التايم لاين، يرندره، ويتأكد إن الملف طلع حقيقي وبالمقاس الصح. اشتغل هنا على بيلد لينكس وعدّى: بيرد في ٢٥٦ مللي، بيرفع، بيرندر 1080x1920.
- `packaging/windows-ci.yml` هو الـworkflow بتاع ويندوز: كل التستات على `windows-latest`، وبناء `.exe`، ونفس فحص الدخان عليه، وطبع حجم البيلد، ورفع البيلد كـartifact. مكانه في `packaging/` لأن توكن الدفع هنا مفيهوش صلاحية `workflow` وGitHub بيرفض ملفات الـworkflow من غيره؛ لازم يتنقل لـ`.github/workflows/windows.yml` عشان يشتغل.
- **الحجم المقاس على بيلد لينكس:** ٧١٤ ميجا مفكوك، منهم OpenCV ٣٠٥ ميجا وffmpeg ١٦٥ ميجا. بيلدات ويندوز للاتنين أصغر، فالمتوقع لمجلد ويندوز حوالي ٣٠٠–٤٠٠ ميجا؛ والـworkflow بيطبع الرقم بالظبط لما يشتغل. مش مضغوط، ولسه ما اتقاسش على ويندوز.

# v0.61.0

## English
- Desktop shortcut (M8): `01world-montage shortcut` writes a shortcut that opens the editor from an icon with no terminal: a `.desktop` file on Linux, a `.cmd` on Windows, a `.command` on macOS. It goes to the Desktop by default, nothing is installed system-wide, and deleting the file undoes it.
- First run: the editor shows a short welcome the first time with the three steps (import, arrange, render), then never again. The flag lives next to the projects.
- Measured on this machine with `scripts/check_m8_first_run.py`: the editor answers 208 ms after launch, a 60-clip project saves in 1 ms and reopens in 0 ms, and ten seconds of 1080x1920 render in 8.2 s, faster than real time.
- Not verified: Windows and macOS were not run. The shortcuts for those two are written and tested as files, but only the Linux one has been executed here, and there is no Windows or Mac machine in this environment. Packaging into a real `.exe`/`.app` bundle is still open.

## العربية
- **اختصار سطح المكتب (M8):** `01world-montage shortcut` بيكتب اختصار بيفتح المحرر من أيقونة من غير تيرمنال: ملف `.desktop` على لينكس، و`.cmd` على ويندوز، و`.command` على ماك. بيروح على سطح المكتب افتراضيًا، ومفيش أي تثبيت على النظام، ومسح الملف بيلغي كل حاجة.
- **أول تشغيل:** المحرر بيعرض ترحيب قصير أول مرة فيه التلات خطوات (ارفع، رتّب، رندر)، وبعدها مبيظهرش تاني. العلامة بتتخزن جنب المشاريع.
- **القياس على الجهاز ده** بـ`scripts/check_m8_first_run.py`: المحرر بيرد بعد ٢٠٨ مللي ثانية من التشغيل، ومشروع ٦٠ مقطع بيتحفظ في ١ مللي وبيتفتح في ٠ مللي، وعشر ثواني 1080x1920 بتترندر في ٨.٢ ثانية — أسرع من الوقت الحقيقي.
- **لسه ما اتأكدش:** ويندوز وماك مش اشتغلوا. اختصاراتهم بتتكتب وبتتفحص كملفات، بس اللي اتنفّذ هنا لينكس بس، ومفيش جهاز ويندوز أو ماك في البيئة دي. والتغليف في `.exe`/`.app` حقيقي لسه مفتوح.

# v0.60.1

## English
- The translation size shown in the panel is now the real one, and the engine changed because the first one was far too heavy. argostranslate pulls PyTorch and the CUDA libraries with it: a measured `pip download` of it came to **3.1 GB** of wheels. That is not something to ask anyone to install for a subtitle helper.
- The engine is now CTranslate2 plus sentencepiece, which are small and run offline, and the model is the same free Argos Arabic-to-English model. Real numbers read live: the model is 81,869,670 bytes (82 MB) and the engine wheel this machine takes is about 30 MB, so the panel shows **112 MB** in total, once.
- The stanza tokenizer inside the model package is not used: captions are already short lines, so the model is called line by line.
- The check no longer shows a made-up size. `scripts/check_translation.py` 8 of 8, `tests/test_translate.py` 7 of 7, including a test that the engine size is the one wheel this machine would take and not every build on PyPI.
- Honest about quality: this free model is rough on Egyptian Arabic ("إزيك يا أمير" comes out as "Ezeki, Prince"). It is a helper for a first pass, not a replacement for a human pass.

## العربية
- **الحجم اللي في البانل بقى هو الحجم الحقيقي، والمحرّك اتغيّر لأن الأول كان تقيل جدًا.** argostranslate بينزّل معاه PyTorch ومكتبات CUDA: قياس `pip download` طلع **٣.١ جيجا** ويلز. ده مش حاجة تطلبها من حد عشان مساعدة في الترجمة.
- المحرّك بقى CTranslate2 + sentencepiece (صغيرين وبيشتغلوا أوفلاين)، والموديل هو نفسه موديل Argos المجاني عربي→إنجليزي. الأرقام الحقيقية المقروءة: الموديل 81,869,670 بايت (٨٢ ميجا) وويل المحرّك اللي الجهاز بياخده حوالي ٣٠ ميجا، فالبانل بيعرض **١١٢ ميجا** مرة واحدة.
- توكنيزر stanza اللي جوه الباكدج مش مستخدم: الكابشن أصلاً سطور قصيرة، فالموديل بيتنادى سطر سطر.
- الفحص مبقاش يعرض رقم من عندي. `scripts/check_translation.py` ٨ من ٨، و`tests/test_translate.py` ٧ من ٧، وفيهم تست إن حجم المحرّك هو الويل اللي الجهاز بياخده مش كل البيلدات على PyPI.
- **بصراحة عن الجودة:** الموديل المجاني ده ضعيف في العامية المصرية («إزيك يا أمير» بتطلع "Ezeki, Prince"). هو مساعد لنسخة أولى، مش بديل عن مراجعة بشرية.

# v0.60.0

## English
- Optional translation (M7, last piece): a panel in the editor. Nothing is installed or downloaded until the user asks, and the size is shown before anything starts: the real numbers read live today are 82 MB for the Arabic-to-English model plus 80 KB for the engine.
- Pressing "عايز أترجم" only shows the size and asks. The download starts after a yes, runs in the background while the editor stays usable, and afterwards it works offline with no network.
- Nothing large is in the repo: no models, no engine. The engine is argostranslate (free, Apache-2.0); the size is read from the model file's own headers without downloading the body.
- `tests/test_translate.py` 6 of 6. `scripts/check_translation.py` 8 of 8 with real clicks: the panel shows 210 MB in the stub run, opening the question starts nothing, the yes starts the download and it ends ready offline, and translation returns one line per line.
- Not verified yet: a real download of the actual model through this panel (the check uses a stubbed engine so it does not pull 82 MB on every run), and translation of a full reviewed transcript.

## العربية
- **ترجمة اختيارية (M7، آخر جزء):** بانل في الواجهة. مفيش أي تثبيت أو تحميل غير لما المستخدم يطلب، والحجم بيظهر قبل أي حاجة تبدأ: الأرقام الحقيقية المقروءة النهاردة ٨٢ ميجا لموديل عربي→إنجليزي و٨٠ كيلو للمحرّك.
- «عايز أترجم» بتعرض الحجم وتسأل بس. التحميل بيبدأ بعد الموافقة، وبيشتغل في الخلفية والبرنامج شغال، وبعدها بيشتغل أوفلاين من غير نت.
- مفيش حاجة كبيرة في الريبو: لا موديلات ولا محرّك. المحرّك argostranslate (مجاني، Apache-2.0)، والحجم بيتقرا من هيدرز ملف الموديل نفسه من غير تحميل الجسم.
- `tests/test_translate.py` ٦ من ٦. `scripts/check_translation.py` ٨ من ٨ بضغطات حقيقية: البانل بيعرض الحجم، وفتح السؤال مش بيبدأ أي تحميل، والموافقة بتبدأ التحميل وينتهي جاهز أوفلاين، والترجمة بترجّع سطر لكل سطر.
- لسه ما اتأكدش: تحميل حقيقي للموديل من البانل ده (الفحص بيستخدم محرّك بديل عشان ميسحبش ٨٢ ميجا كل تشغيل)، وترجمة ترانسكريبت كامل.

# v0.59.1

## English
- Fixed a flaky check: `scripts/check_transfer.py` sampled a frame at the very end of a one-second clip, so it sometimes read a stale picture from an earlier run and reported a false failure. It now samples at 0.4s, deletes the old frame first, and fails loudly if no frame came out. Three runs in a row pass.
- `docs/TRANSLATION.md` records the rules for the optional translation: nothing large in the repo, models download on the first request only, the size is shown and agreed before the download, the download runs in the background, and it works offline afterwards.

## العربية
- **اتصلح فحص متذبذب:** `scripts/check_transfer.py` كان بياخد فريم في آخر كليب مدته ثانية، فساعات كان بيقرا صورة قديمة من تشغيل سابق ويقول فشل مش حقيقي. دلوقتي بياخد الفريم عند ٠.٤ ثانية، وبيمسح الصورة القديمة الأول، وبيفشل بوضوح لو مفيش فريم طلع. تلات تشغيلات ورا بعض عدّوا.
- `docs/TRANSLATION.md` فيه قواعد الترجمة الاختيارية: مفيش حاجة كبيرة في الريبو، والموديلات بتتحمّل أول مرة بس، والحجم بيظهر ويتوافق عليه قبل التحميل، والتحميل في الخلفية، وبيشتغل أوفلاين بعدها.

# v0.59.0

## English
- Fixed the push-in (zoompan) softening. The animated path used to draw the frame at half the export size and enlarge it, so every clip with a scale keyframe (the motion presets and the ad variants) came out softer than a plain clip. It now draws at the export size and zooms from there.
- Measured with `scripts/check_zoom_quality.py` on a detailed test frame: at project size (540x960) the fixed path keeps 89.6 of detail against 26.4 for the old path, +239%, and 0.59 of the ideal (the plain frame cropped and enlarged with a good resampler). The push-in still lands on exactly 18%.
- At a 4K export from a 1080 source both paths enlarge, so they measure within noise of each other (31.2 vs 35.1 against an ideal of 24.5); no regression, and the earlier note that 4K was the worst case was wrong: the loss was worst when the export matched the project size.
- The picture beside the numbers shows the old path, the fixed path and the ideal side by side on the busiest part of the frame.

## العربية
- **اتصلح تنعيم التكبير (zoompan).** المسار المتحرك كان بيرسم الفريم بنص مقاس التصدير وبعدين يكبّره، فكل كليب فيه كي فريم للتكبير (بريسِتات الحركة ونسخ الإعلان) كان بيطلع أنعم من الكليب العادي. دلوقتي بيرسم بمقاس التصدير ويكبّر من هناك.
- **القياس** بـ`scripts/check_zoom_quality.py` على فريم فيه تفاصيل: على مقاس المشروع (540x960) المسار المتصلح حافظ على ٨٩.٦ من التفاصيل مقابل ٢٦.٤ للقديم (+٢٣٩٪)، و٠.٥٩ من المثالي (الفريم العادي مقصوص ومكبّر بمُعيد تشكيل كويس). والتكبير لسه بينزل ١٨٪ بالظبط.
- على تصدير 4K من مادة 1080 الاتنين بيكبّروا، فالفرق بينهم في حدود الضوضاء (31.2 مقابل 35.1 والمثالي 24.5) — مفيش تراجع، وكلامي القديم إن 4K هو أسوأ حالة كان غلط: الخسارة كانت أكبر لما التصدير بمقاس المشروع.
- الصورة المرفقة بتحط القديم والمتصلح والمثالي جنب بعض على أكتر جزء فيه تفاصيل في الفريم.

# v0.58.1

## English
- Ask the agent can now be given files by name: "اعمل ريل ٦ ثواني من b.mp4 بس" uses only that file, and naming two files uses them in the order the request mentions them. A request that names nothing still uses the whole project.
- `tests/test_agent_build.py` 9 of 9, `scripts/check_agent_build.py` 9 of 9 with real clicks: the second request in the same session leaves one clip of 6.0 seconds.

## العربية
- «اسأل الوكيل» بقى يفهم أسماء الملفات: «اعمل ريل ٦ ثواني من b.mp4 بس» بياخد الملف ده لوحده، ولو سمّيت ملفين بياخدهم بترتيب ذكرهم. ولو مسمّيتش حاجة بياخد المشروع كله.
- `tests/test_agent_build.py` ٩ من ٩، و`scripts/check_agent_build.py` ٩ من ٩ بضغطات حقيقية: الطلب التاني في نفس الجلسة ساب مقطع واحد ٦.٠ ثانية.

# v0.58.0

## English
- Plugins (M7): a panel lists every plugin file in the project's `plugins` folder with the name and description the file itself gives. Pressing run applies it to the open timeline as one undoable step.
- A plugin is a small `.py` file with `NAME`, `DESCRIPTION` and `def apply(doc)`. It works on a copy, so a plugin that fails, or that produces a timeline that does not pass the checks, leaves the project exactly as it was. A broken file is listed with its error instead of disappearing.
- `tests/test_plugins.py` 5 of 5. `scripts/check_plugins.py` 5 of 5 with real clicks: the file on disk is listed with its own Arabic name, the run puts markers at 5, 10 and 15 seconds, and the run is undoable.
- Not done yet in M7: the optional translation, and asking the agent for a specific set of files.

## العربية
- **الإضافات (M7):** بانل بيعرض كل ملف إضافة في مجلد `plugins` بالاسم والوصف اللي الملف نفسه بيقولهم. و«شغّل» بيطبّقها على التايم لاين كخطوة تراجع واحدة.
- الإضافة ملف `.py` صغير فيه `NAME` و`DESCRIPTION` ودالة `apply(doc)`. بتشتغل على نسخة، فلو الإضافة وقعت أو طلّعت تايم لاين مش سليم، المشروع بيفضل زي ما هو. والملف المكسور بيظهر بخطئه بدل ما يختفي.
- `tests/test_plugins.py` ٥ من ٥. `scripts/check_plugins.py` ٥ من ٥ بضغطات حقيقية: الملف اللي على الديسك ظهر باسمه العربي، والتشغيل حط علامات على ٥ و١٠ و١٥ ثانية، والتشغيل خطوة تراجع.
- لسه في M7: الترجمة الاختيارية، وطلب الوكيل بملفات معيّنة.

# v0.57.0

## English
- Ask the agent (M7, first piece): a panel takes a request in plain Arabic and builds an editable timeline from the media already in the project. The result is a timeline the user can cut, retime and re-grade, not a rendered video, and it arrives as one undoable step.
- The request is read for the length ("٣٠ ثانية", "45 sec", "دقيقة"), the shape (reel vertical by default, or landscape for YouTube), the order (by file name, or random), and whether the cuts dissolve or hard cut.
- The panel then lists what it built: each source file with the range it was given, the total length and the frame size.
- `tests/test_agent_build.py` 6 of 6. `scripts/check_agent_build.py` 7 of 7 with real clicks: a typed request gives two clips, in order, a 1080x1920 frame, 9.7 seconds against the ten asked for, a dissolve joining them, and an undo step.
- Not done yet in M7: the plugins surface, the optional translation, and reading a request that names files rather than the whole project.

## العربية
- **اسأل الوكيل (M7، أول جزء):** بانل بياخد طلب بالعربي وبيبني تايم لاين قابل للتعديل من الميديا اللي في المشروع. الناتج تايم لاين تقدر تقصّه وتغيّر توقيته وتصحّح لونه، مش فيديو مرندر، وبييجي كخطوة واحدة تقدر ترجع عنها.
- الطلب بيتقري فيه: المدة («٣٠ ثانية»، «45 sec»، «دقيقة»)، والشكل (ريل رأسي افتراضي، أو عرضي ليوتيوب)، والترتيب (باسم الملف أو عشوائي)، وهل القطع بانتقال ولا قطع مباشر.
- البانل بعدها بيعرض اللي اتعمل: كل ملف والمدى اللي خده، والمدة الكلية، ومقاس الفريم.
- `tests/test_agent_build.py` ٦ من ٦. `scripts/check_agent_build.py` ٧ من ٧ بضغطات حقيقية: طلب مكتوب طلّع مقطعين بالترتيب، ومقاس 1080x1920، و٩.٧ ثانية مقابل العشرة المطلوبة، وانتقال بينهم، وخطوة تراجع.
- لسه في M7: واجهة الإضافات (Plugins)، والترجمة الاختيارية، وقراءة طلب بيسمّي ملفات بدل المشروع كله.

# v0.56.1

## English
- The ten ad variants are now rendered in full and measured from the files themselves: `scripts/check_ad_variants_full.py`. It renders all ten, reads each file back and checks the length, the size, the push-in, the colour direction and black frames, then writes a table and one picture of all ten frames.
- Measured: every file is 540x960, every length is the promised one (largest gap 0.00s), no black stretch anywhere, no dark frame (mean brightness 125 to 127), the push-in matches exactly 18% in all three length groups, and colour runs warm (-5.3) above balanced (-8.9) above cold (-11.3) on the same source frame.
- Known and not fixed: the push-in variants render through the existing zoompan path, which draws the frame at half size and enlarges it, so they are slightly softer than the plain ones. Same behaviour as the motion presets.

## العربية
- النسخ العشر بقت بتترندر كاملة وبتتقاس من الملفات نفسها: `scripts/check_ad_variants_full.py`. بيرندر العشر، ويقرا كل ملف، ويتأكد من المدة والمقاس والتكبير واتجاه اللون والفريمات السودة، وبعدين بيكتب جدول وصورة واحدة فيها عشر فريمات.
- المقاسات: كل ملف 540x960، وكل مدة زي المطلوب (أكبر فرق 0.00 ثانية)، ومفيش أي مقطع أسود، ومفيش فريم غامق (السطوع ١٢٥ لـ١٢٧)، والتكبير طلع ١٨٪ بالظبط في التلات مجموعات، واللون دافئ (−5.3) أعلى من متوازن (−8.9) أعلى من بارد (−11.3) على نفس الفريم.
- معروف ومش متصلح: نسخ التكبير بتترندر من مسار zoompan الموجود، اللي بيرسم الفريم بنص المقاس وبعدين يكبّره، فبتطلع أنعم شوية من العادية. نفس سلوك بريسِتات الحركة.

# v0.56.0

## English
- Ad-variants lab (M6, last piece): one button turns the open timeline into ten named ad cuts. Each one keeps a different amount of the head (5, 8, 12 or 15 seconds), pushes the picture in by 0%, 10% or 18%, and warms or cools the grade.
- Every variant is written out as its own project file so it can be opened, checked and rendered alone, and a comparison chart lists the ten side by side with name, length, push-in and colour.
- The original timeline is never touched, and nothing is rendered until the user asks.
- `tests/test_ad_variants.py` 5 of 5. `scripts/check_ad_variants.py` 6 of 6 with real clicks and a real render: ten rows in the panel, ten project files on disk, four different lengths, the chart loads at 900px, and the shortest variant renders 5.0 seconds at 540x960.
- M6 is complete on the plan's terms: export queue, K4 export, brand kit and templates, ad variants, safe areas. Exit criterion of ten ad cuts from one video with names and a comparison chart is met; the K4 export was proven separately at 2160x3840.
- Not verified yet: the ten variants rendered all the way through and watched by eye; only the shortest was rendered here. Also not done: caption text driven by the brand kit.

## العربية
- **معمل نسخ الإعلان (M6، آخر جزء):** زرار واحد بيحوّل التايم لاين المفتوح لعشر نسخ إعلان باسم كل واحدة. كل نسخة بتاخد جزء مختلف من أول الفيديو (٥ أو ٨ أو ١٢ أو ١٥ ثانية)، وتكبّر الصورة ٠٪ أو ١٠٪ أو ١٨٪، وتدفّي أو تبرّد اللون.
- كل نسخة بتتكتب كملف مشروع لوحدها، فتقدر تفتحها وتتأكد منها وتصدّرها لوحدها، ومخطط مقارنة بيحط العشر جنب بعض بالاسم والمدة والتكبير واللون.
- التايم لاين الأصلي مش بيتغيّر، ومفيش رندر بيحصل غير لما تطلب.
- `tests/test_ad_variants.py` ٥ من ٥. `scripts/check_ad_variants.py` ٦ من ٦ بضغطات حقيقية ورندر حقيقي: عشر صفوف في البانل، وعشر ملفات مشاريع على الديسك، وأربع مدد مختلفة، والمخطط بيحمّل بعرض ٩٠٠، وأقصر نسخة بتترندر ٥.٠ ثانية بمقاس 540x960.
- M6 خلص بشروط الخطة: طابور تصدير، تصدير K4، هوية وقوالب، نسخ إعلان، مناطق آمنة. ومعيار الخروج (١٠ نسخ من فيديو واحد بأسماء ومخطط مقارنة) اتحقق، وتصدير K4 اتأكد لوحده على 2160x3840.
- لسه ما اتأكدش: العشر نسخ مرندرين كاملين ومتشافين بالعين — اللي اترندر هنا أقصر نسخة بس. وكمان ناقص: نصوص الكابشن مربوطة بالهوية.

# v0.55.0

## English
- Brand kit (M6): a panel holds the brand's colours and handle. The 01 World kit is built in with petrol, sand, coral and mint and the handle @01worldagency, and the swatches are drawn in the panel.
- Look templates: save the colour work of the selected clip (grade, wheels, curve, log transfer, secondary, chroma, mask) as a named template in the kit, then put it on any other clip with one button. Timing is never part of a template, so applying one never moves a clip.
- Templates are stored on disk, so they survive a restart, and a saved template is a copy: changing the clip afterwards does not change the template. Nothing is applied unless the button is pressed, and projects that never use it behave as before.
- `tests/test_brand_kit.py` 6 of 6. `scripts/check_brand_kit.py` 5 of 5 with real clicks: the four colours are drawn, a look saved from clip 1 carries its grade and transfer, and applying it to clip 2 gives the same grade while clip 2 keeps its place on the timeline.
- Not verified yet: a template applied across a whole track at once, and a look that uses a mask or a secondary read back by eye on real footage.

## العربية
- **هوية العلامة (M6):** بانل فيه ألوان البراند والهاندل. هوية «01 World» موجودة جاهزة (petrol وsand وcoral وmint و@01worldagency)، والألوان بتظهر كسواتش في البانل.
- **قوالب الشكل:** بتحفظ شغل اللون بتاع الكليب المختار (تصحيح لون، عجلات، منحنى، لقطة Log، تصحيح ثانوي، كروما، قناع) كقالب باسم في الهوية، وبتطبّقه على أي كليب تاني بزرار واحد. التوقيت مش جزء من القالب، فالتطبيق عمره ما بيحرّك كليب.
- القوالب محفوظة على الديسك فبتفضل بعد إعادة التشغيل، والقالب نسخة مش ربط: تعديل الكليب بعد الحفظ مش بيغيّر القالب. مفيش حاجة بتتطبّق غير لما تدوس، والمشاريع اللي مش بتستخدمه زي ما هي.
- `tests/test_brand_kit.py` ٦ من ٦. `scripts/check_brand_kit.py` ٥ من ٥ بضغطات حقيقية: الأربع ألوان مرسومة، وقالب محفوظ من الكليب الأول شايل التصحيح والـtransfer، وتطبيقه على الكليب التاني بيدّي نفس التصحيح والكليب بيفضل في مكانه.
- لسه ما اتأكدش: تطبيق قالب على مسار كامل مرة واحدة، وقالب فيه قناع أو تصحيح ثانوي بالعين على مادة حقيقية.

# v0.54.0

## English
- K4 export (M6): a preset in the export queue renders the same timeline at 4K UHD, 3840x2160 for landscape projects and 2160x3840 for vertical ones, chosen to match the project's shape. The project itself keeps its own canvas size and is never resized.
- The export also reports when the footage is smaller than the target, so a 4K file made from 1080 sources is labelled an enlargement instead of being presented as more detail.
- Frame rate and quality (CRF) can be set per export; the default preset "as the project" renders exactly what it rendered before.
- `tests/test_export_settings.py` 4 of 4. `scripts/check_k4_export.py` 8 of 8 with real renders: the plain export measures 1080x1920, the K4 export measures 2160x3840, a frame pulled from the K4 file is a real picture (mean 127, 684 colours), and a job queued as K4 carries those numbers.
- Not verified yet: a K4 export of real 4K footage with a heavy grade, and how long a full-length reel takes at K4 (the check renders 1.2 seconds in about 3 seconds).

## العربية
- **تصدير K4 (M6):** بريسِت في طابور التصدير بيصدّر نفس التايم لاين بدقة 4K UHD — 3840x2160 للمشاريع العرضية و2160x3840 للرأسية، حسب شكل المشروع. المشروع نفسه بيفضل بمقاسه ومبيتغيّرش.
- التصدير بيقول كمان لو المادة أصغر من المقاس المطلوب، فملف 4K من مادة 1080 بيتسمّى «تكبير» بدل ما يتقدّم كأنه تفاصيل أكتر.
- الـFPS والجودة (CRF) بيتظبطوا لكل تصدير، والبريسِت الافتراضي «زي المشروع» بيصدّر بالظبط زي الأول.
- `tests/test_export_settings.py` ٤ من ٤. `scripts/check_k4_export.py` ٨ من ٨ برندر حقيقي: التصدير العادي مقاسه 1080x1920، والـK4 مقاسه 2160x3840، وفريم مسحوب من ملف K4 صورة حقيقية (متوسط 127 و684 لون)، والتصدير المتضاف كـK4 شايل الأرقام دي.
- لسه ما اتأكدش: تصدير K4 لمادة 4K حقيقية بتصحيح لون تقيل، ووقت ريل كامل على K4 (الفحص بيصدّر ١.٢ ثانية في حوالي ٣ ثواني).

# v0.53.0

## English
- Export queue (M6): a panel in the inspector queues several exports of the same timeline, each with its own name, run one after another with a status per job (waiting, rendering, done, error) and the output file shown under each one.
- Every queued job keeps a copy of the timeline as it was when it was added, so editing afterwards does not change what that job renders. One failing job does not stop the rest.
- Off by default: nothing is queued and nothing runs until the button is pressed, and the plain render button works exactly as before.
- `tests/test_export_queue.py` 4 of 4 (order, snapshots, a failing job not stopping the next, empty queue). `scripts/check_export_queue.py` 5 of 5 with real clicks in Chrome.
- Not verified yet: a full queue run through the UI against real footage. The check drives adding and clearing; the render path is covered by the tests with a stub renderer.

## العربية
- **طابور التصدير (M6):** بانل في اللوحة بتضيف فيه أكتر من تصدير لنفس التايم لاين، كل واحد باسمه، وبيتنفذوا ورا بعض بحالة لكل واحد (في الانتظار، بيرندر، خلص، خطأ) واسم ملف الناتج تحت كل واحد.
- كل تصدير بياخد نسخة من التايم لاين وقت ما اتضاف، فأي تعديل بعده مش بيغيّر اللي هيتصدّر. ولو واحد فشل الباقي بيكمّل.
- مطفّي افتراضيًا: مفيش حاجة بتتصدّر غير لما تدوس الزرار، وزرار الرندر القديم زي ما هو.
- `tests/test_export_queue.py` ٤ من ٤ (الترتيب، النسخ، فشل واحد مش بيوقف الباقي، طابور فاضي). `scripts/check_export_queue.py` ٥ من ٥ بضغطات حقيقية في Chrome.
- لسه ما اتأكدش: تشغيل طابور كامل من الواجهة على مادة حقيقية. الفحص بيغطي الإضافة والمسح، ومسار الرندر متغطي في التستات بمرندر بديل.

# v0.52.0

## English
- Safe areas (M6, first slice): a button beside the preview draws three guides over the frame, the frame edge, the platform's safe area and the strip the platform covers with its own caption and buttons. The platform selector switches between reels/TikTok 9:16, feed 4:5 and YouTube 16:9.
- The guides are drawn on top of the picture and change nothing in the timeline or the render, and they start hidden.
- `scripts/check_safe_areas.py` is 5 of 5 with real clicks in Chrome: the guides start hidden, the button draws three boxes, the reels inset measures 10% top and 6% at the side, YouTube measures 5% all round, and a second press hides them again.
- Not verified yet: a subject measured against the guides on a real reel, and the 4:5 and 16:9 insets by eye (the numbers are checked, the look is not).

## العربية
- **المناطق الآمنة (M6، أول جزء):** زرار جنب المعاينة بيرسم تلات إرشادات على الفريم: حد الفريم، ومنطقة الأمان بتاعة المنصة، والشريط اللي المنصة بتغطيه بكابشن وأزرارها. اختيار المنصة بيبدّل بين ريلز/تيك توك 9:16 وفيد 4:5 ويوتيوب 16:9.
- الإرشادات بتترسم فوق الصورة ومش بتغيّر حاجة في التايم لاين ولا في الرندر، وبتظهر مطفية في الأول.
- `scripts/check_safe_areas.py` ٥ من ٥ بضغطات حقيقية في Chrome: الإرشادات مطفية، والزرار بيرسم تلات صناديق، وهوامش الريلز مقاسة 10% فوق و6% على الجنب، ويوتيوب 5% من كل ناحية، وضغطة تانية بتخفيها.
- لسه ما اتأكدش: جسم حقيقي بيتقاس على الإرشادات في ريل، وهوامش 4:5 و16:9 بالعين (الأرقام متأكد منها، الشكل لأ).

# v0.51.0

## English
- Waveform (M5, finishing the scopes): a second button beside "Scopes" draws ffmpeg's own luma waveform of the selected clip as a picture in the panel, so a ramp, a clipped highlight or a crushed shadow can be seen rather than guessed at.
- The numbers and the waveform come from the same file and the same pass, and the check confirms the image really loads at 320x256 rather than only that a URL was built.
- `scripts/check_scopes.py` is now 6 of 6 with real clicks in Chrome.
- Not verified yet: a waveform of the finished timeline (this measures the clip's source), and separate red/green/blue waveforms.

## العربية
- **الـWaveform (M5، تكميل الـScopes):** زرار تاني جنب "Scopes" بيرسم waveform السطوع بتاع ffmpeg نفسه للكليب المختار كصورة في اللوحة، فالتدرّج أو الإضاءة المحروقة أو الظل المتخنق بيتشافوا مش بيتخمّنوا.
- الأرقام والـwaveform من نفس الملف ونفس المرور، والفحص بيتأكد إن الصورة اتحمّلت فعلاً بمقاس 320×256 مش بس إن اللينك اتبنى.
- `scripts/check_scopes.py` بقى ٦ من ٦ بضغطات حقيقية في Chrome.
- لسه ما اتأكدش: waveform للتايم لاين النهائي (ده بيقيس مصدر الكليب)، وwaveform منفصل للأحمر والأخضر والأزرق.

# v0.50.0

## English
- Log to Rec.709 (M5): pick "S-Log3 → Rec.709" on a clip and the render converts it, using the documented S-Log3 inverse followed by the BT.709 curve, per channel. It is off by default, so nothing changes for a clip that was not shot in log.
- There is no zscale in this ffmpeg build, so the conversion is a lutrgb computed from the formula rather than a colour-managed transform. The test does not compare the app with itself: it works out what S-Log3 code 104 (18% grey) should become from the published equation and checks the render lands there (within 8 of 255).
- The order on the clip is now: transfer, grade, wheels, secondary, luma curve, then the key or the mask.
- `scripts/check_transfer.py` is 4 of 4 with real clicks in Chrome: a flat log ramp that arrives at 58..104 in the shadows renders with the shadows still at 58 and the highlights at 194, so the shot opens up without crushing.
- `tests/test_timeline_transfer.py` covers the validation, the formula check above, and that a clip with no transfer renders untouched.
- Not verified yet: real S-Log3 footage from a camera, V-Log and C-Log (only S-Log3 is defined), and a shot that needs the exposure lifted after the conversion.

## العربية
- **من Log لـRec.709 (M5):** اختار "S-Log3 → Rec.709" على الكليب والرندر بيحوّله بمعكوس معادلة S-Log3 المنشورة وبعدها منحنى BT.709، لكل قناة. مطفية افتراضياً، فالكليب اللي مش متصوّر log زي ما هو.
- مفيش zscale في بناء ffmpeg اللي عندنا، فالتحويل lutrgb محسوب من المعادلة مش تحويل بإدارة لون. والتست مش بيقارن البرنامج بنفسه: بيحسب قيمة كود 104 (الرمادي 18%) من المعادلة المنشورة ويتأكد إن الرندر واقف هناك (فرق أقل من 8 من 255).
- الترتيب على الكليب بقى: التحويل، التصحيح، العجلات، الثانوي، منحنى السطوع، وبعدين المفتاح أو القناع.
- `scripts/check_transfer.py` ٤ من ٤ بضغطات حقيقية في Chrome: تدرّج log مسطّح بيوصل 58..104 في الظلال، طلع الظلال لسه 58 والإضاءة 194، يعني اللقطة اتفتحت من غير ما الظل يتخنق.
- `tests/test_timeline_transfer.py` بيغطي التحقق، وفحص المعادلة اللي فوق، والكليب اللي من غير تحويل بيتصدر زي ما هو.
- لسه ما اتأكدش: لقطة S-Log3 حقيقية من كاميرا، وV-Log وC-Log (المعرّف S-Log3 بس)، ولقطة محتاجة رفع تعريض بعد التحويل.

# v0.49.0

## English
- Secondary correction (M5): pick a colour band (reds, yellows, greens, cyans, blues, magentas or all) and shift its hue, its saturation or its brightness, and only that band moves. The blue clip in the check turns grey while the red clip next to it is untouched.
- The band is corrected with ffmpeg's huesaturation at full strength (its default of 1 means one percent, which is why the first attempt looked like it did nothing).
- Order on the clip: grade, wheels, secondary, luma curve, then the key or the mask. Defaults clear it, so a clip with no secondary renders as before.
- `scripts/check_secondary.py` is 4 of 4 with real clicks in Chrome: the inspector writes band blues with saturation -1, the blue clip renders at 104/104/104 and the red one at 168/50/49.
- `tests/test_timeline_secondary.py` covers the validation, an empty correction clearing itself, the chosen band changing while the other clip stays put, and a hue shift moving the band.
- Not verified yet: a band picked from a real shot (these are flat colours), a soft-edged selection that follows a subject, and a log shot converted to Rec.709.

## العربية
- **التصحيح الثانوي (M5):** اختار نطاق لون (أحمر، أصفر، أخضر، سماوي، أزرق، موف، أو الكل) وحرّك درجته أو تشبّعه أو سطوعه، والنطاق ده بس هو اللي بيتحرك. الكليب الأزرق في الفحص بقى رمادي والكليب الأحمر اللي جنبه ما اتغيرش.
- النطاق بيتصلّح بـhuesaturation بتاع ffmpeg على أقصى قوة (القيمة الافتراضية 1 معناها 1%، وده اللي خلّى أول محاولة تبان كأنها مش شغالة).
- الترتيب على الكليب: تصحيح، عجلات، ثانوي، منحنى سطوع، وبعدين المفتاح أو القناع. القيم الفاضية بتشيله، فالكليب من غير ثانوي بيتصدر زي الأول.
- `scripts/check_secondary.py` ٤ من ٤ بضغطات حقيقية في Chrome: الخصائص بتكتب نطاق أزرق بتشبّع ‎-1‎، والكليب الأزرق بيطلع 104/104/104 والأحمر 168/50/49.
- `tests/test_timeline_secondary.py` بيغطي التحقق، والتصحيح الفاضي بيشيل نفسه، والنطاق المختار بيتغير والتاني ثابت، وإزاحة الدرجة بتحرّك النطاق.
- لسه ما اتأكدش: نطاق متختار من لقطة حقيقية (دول ألوان ثابتة)، وتحديد بحافة ناعمة يتبع جسم، ولقطة Log بتتحول لـRec.709.

# v0.48.0

## English
- Colour wheels (M5): lift, gain and gamma for the red, green and blue channels separately, so a cast can be taken out of the shadows and put back into the highlights without touching the midtones. Nine fields, one button, and "reset" by putting them back to 0 / 1 / 1.
- All three are one per-channel lutrgb: out = 255 * (lift + (gain - lift) * (v/255) ** (1/gamma)). With the defaults the expression is the identity, so a clip with no wheels renders exactly as before.
- Order on the clip: grade, then wheels, then the luma curve, then the key or the mask.
- `scripts/check_wheels.py` is 7 of 7 with real clicks in Chrome: the inspector writes a red lift of 0.12, a blue gain of 0.8 and a green gamma of 1.5, and the mid grey renders at 139/158/99, each channel moved the way its wheel says.
- `tests/test_timeline_wheels.py` covers the validation, refusing an audio clip, and each channel moving on its own in a real render.
- Not verified yet: a wheel that is dragged on a circular control (these are number fields), secondary correction with an HSL mask, and a log shot converted to Rec.709.

## العربية
- **عجلات اللون (M5):** ظلال وإضاءة وجاما لكل قناة (أحمر وأخضر وأزرق) لوحدها، فتقدر تشيل صبغة من الظلال وترجّعها في الإضاءة من غير ما تلمس النص. تسع خانات وزرار واحد، والرجوع بتخليهم 0 / 1 / 1.
- التلاتة بيتنفذوا في lutrgb واحد لكل قناة: 255 × (lift + (gain − lift) × (v/255)^(1/gamma)). بالقيم الأصلية المعادلة هوية، فالكليب اللي من غير عجلات بيتصدر زي الأول بالظبط.
- الترتيب على الكليب: التصحيح، بعده العجلات، بعده منحنى السطوع، بعده المفتاح أو القناع.
- `scripts/check_wheels.py` ٧ من ٧ بضغطات حقيقية في Chrome: الخصائص بتكتب ظل أحمر 0.12 وإضاءة زرقاء 0.8 وجاما خضراء 1.5، والرمادي المتوسط بيطلع 139/158/99، كل قناة اتحركت زي عجلتها.
- `tests/test_timeline_wheels.py` بيغطي التحقق، ورفض كليب صوت، وكل قناة بتتحرك لوحدها في رندر حقيقي.
- لسه ما اتأكدش: عجلة بتتسحب على دايرة (دول خانات أرقام)، والتصحيح الثانوي بقناع HSL، ولقطة Log بتتحول لـRec.709.

# v0.47.0

## English
- Luma curve (M5): three handles on the clip, for shadows, midtones and highlights, applied with ffmpeg's curves filter between the fixed black and white ends. Defaults are the straight line, which means no curve is written at all.
- A curve and a grade sit on the same clip in that order: the four grade controls first, then the curve, then the key or the mask, so a shot can be balanced and then shaped.
- `scripts/check_curve.py` is 4 of 4 with real clicks in Chrome: the inspector writes 0.2 / 0.68 / 0.8 to the server document, and the mid grey that started at 128 renders at 172 and stays neutral.
- `tests/test_timeline_curve.py` covers the validation, refusing an audio clip, and a real render that lifts the midtones with mid at 0.7 and drops them with mid at 0.3.
- Not verified yet: separate red/green/blue curves, a curve editor with a drawn line (these are three number fields), and a curve combined with a mask on a real shot.

## العربية
- **منحنى السطوع (M5):** ثلاث مقابض على الكليب: ظلال ونص وإضاءة، بيتطبقوا بفلتر curves بتاع ffmpeg بين الطرفين الثابتين الأسود والأبيض. القيم الأصلية خط مستقيم، يعني مفيش منحنى بيتكتب أصلاً.
- المنحنى والتصحيح بيقعدوا على نفس الكليب بالترتيب ده: الأربع خانات الأول، بعده المنحنى، بعده المفتاح أو القناع، فاللقطة تتوازن وبعدين تتشكّل.
- `scripts/check_curve.py` ٤ من ٤ بضغطات حقيقية في Chrome: الخصائص بتكتب 0.2 / 0.68 / 0.8 على مستند السيرفر، والرمادي المتوسط اللي بدأ 128 بيطلع 172 ويفضل محايد.
- `tests/test_timeline_curve.py` بيغطي التحقق، ورفض كليب صوت، ورندر حقيقي بيرفع النص عند 0.7 وينزّله عند 0.3.
- لسه ما اتأكدش: منحنيات منفصلة للأحمر والأخضر والأزرق، ومحرر منحنى بخط مرسوم (دول ثلاث خانات أرقام)، ومنحنى مع قناع على لقطة حقيقية.

# v0.46.0

## English
- Scopes (M5): select a clip and press "Scopes". The panel shows the luma range and average, the saturation average, and a 16-bin luma histogram of that clip, measured on the source over its first two seconds.
- The numbers come from ffmpeg's own signalstats, so they match a measurement taken by hand: the check compares the panel's figures with an independent ffmpeg run on the same file and they agree to the second decimal (29.0/201.47/209.0 against 29.0/201.466/209.0).
- The histogram bars are scaled to the tallest bin, so a flat shot and a wide gradient both read at a glance.
- `scripts/check_scopes.py` is 4 of 4 with real clicks in Chrome: the button draws 16 bars, the text is readable, and its numbers are ffmpeg's numbers.
- `tests/test_timeline_scopes.py` covers black, mid grey and white landing on the right values and bins, the comparison against a direct ffmpeg measurement, and refusing an audio clip.
- Not verified yet: scopes on the rendered timeline rather than the clip's source, a waveform view, and the curves and wheels that will sit beside it.

## العربية
- **Scopes (M5):** اختار كليب واضغط "Scopes". اللوحة بتوري مدى السطوع ومتوسطه، ومتوسط التشبّع، وهستوجرام سطوع بـ16 خانة للكليب ده، مقاس على المصدر في أول ثانيتين.
- الأرقام جاية من signalstats بتاع ffmpeg نفسه، فبتطابق أي قياس تتعمله بالإيد: الفحص بيقارن أرقام اللوحة بقياس ffmpeg مستقل على نفس الملف وبيتفقوا للرقم العشري التاني (29.0/201.47/209.0 مقابل 29.0/201.466/209.0).
- أعمدة الهستوجرام متقاسة على أطول خانة، فاللقطة المسطحة والتدرّج الواسع بيبانوا بسرعة.
- `scripts/check_scopes.py` ٤ من ٤ بضغطات حقيقية في Chrome: الزرار بيرسم 16 عمود، والنص مقروء، وأرقامه هي أرقام ffmpeg.
- `tests/test_timeline_scopes.py` بيغطي الأسود والرمادي والأبيض في قيمهم وخاناتهم الصح، والمقارنة بقياس ffmpeg مباشر، ورفض كليب صوت.
- لسه ما اتأكدش: scopes على التايم لاين المرندر مش على مصدر الكليب، وشكل الـwaveform، والعجلات والمنحنيات اللي هتقعد جنبه.

# v0.45.0

## English
- Colour, first slice (M5): select a picture clip and set brightness, contrast, saturation and warmth, or press "reset" to take it back to the original. The render applies them before anything else on the clip, so a grade and a mask or a key can sit on the same shot.
- The four controls are validated and a clip with all four at their defaults carries no grade at all, so existing timelines render exactly as they did.
- Warmth is a red/blue channel mix rather than ffmpeg's colorbalance: colorbalance cancels itself out on a neutral midtone (measured 128/128/128 with a +0.15 shift), while the channel mix actually moves it.
- `scripts/check_grade.py` is 4 of 4 with real clicks in Chrome: the inspector writes all four values to the server document, and a mid grey renders at 204/200/190, brighter and warmer than the 128/128/128 it started from.
- `tests/test_timeline_grade.py` covers the validation, refusing an audio clip, a render that really brightens, and saturation set to zero taking the colour out.
- Not verified yet: colour wheels, curves and a real scopes readout (the next slice), a log shot converted to Rec.709, and secondary correction with an HSL mask.

## العربية
- **اللون، أول جزء (M5):** اختار كليب صورة وحدد السطوع والتباين والتشبّع والحرارة، أو اضغط "رجّع" يرجع الأصل. الرندر بيطبّقهم قبل أي حاجة تانية على الكليب، فالتصحيح يقدر يقعد مع قناع أو مفتاح على نفس اللقطة.
- الأربع خانات متحققة، والكليب اللي كلهم على القيم الأصلية مبيبقاش عليه تصحيح أصلاً، فالتايم لاينات القديمة بتتصدر زي ما هي بالظبط.
- الحرارة بتتعمل بمزج قناتي الأحمر والأزرق مش بـcolorbalance بتاع ffmpeg: الـcolorbalance بيلغي نفسه على الرمادي المتوسط (مقاس 128/128/128 مع إزاحة +0.15)، والمزج فعلاً بيحرّكه.
- `scripts/check_grade.py` ٤ من ٤ بضغطات حقيقية في Chrome: الخصائص بتكتب الأربع قيم على مستند السيرفر، والرمادي المتوسط بيطلع 204/200/190، أفتح وأدفأ من 128/128/128 اللي بدأ منها.
- `tests/test_timeline_grade.py` بيغطي التحقق، ورفض كليب صوت، ورندر بيbrighten فعلاً، والتشبّع على صفر بيشيل اللون.
- لسه ما اتأكدش: عجلات اللون والمنحنيات وقراءة Scopes حقيقية (الجزء الجاي)، ولقطة Log بتتحول لـRec.709، والتصحيح الثانوي بقناع HSL.

# v0.44.0

## English
- Masks (M4): select a picture clip, choose a shape (circle, capsule or rounded), a soft edge and whether to invert it, press apply. The picture is cut to that shape and the track below shows around it.
- Every mask is drawn by the app itself with ffmpeg's geq, so no asset comes into the repo and there is nothing to licence: the shapes are generated at the project's size and cached under `masks/` next to the render.
- Nothing is masked unless a shape is chosen, so every existing timeline renders as it did. A mask replaces the clip's alpha, which means a mask and a chroma key on the same clip do not combine yet.
- `scripts/check_masks.py` is 4 of 4 with real clicks in Chrome: the inspector writes the circle to the server document, the render keeps the clip in the middle (measured 253/0/0) and shows the blue track below beside it (0/0/254).
- `tests/test_timeline_masks.py` covers the validation, refusing an audio clip, the circle render, and the inverted circle.
- Not verified yet: a mask over real footage with a subject at the edge (the test source is a flat colour), two masks on stacked clips, and mask plus keyframes in one graph.

## العربية
- **الأقنعة (M4):** اختار كليب صورة، اختار الشكل (دائرة، كبسولة، مستدير)، نعومة الحافة، ولو عايز تقلبه، واضغط طبّق. الصورة بتتقص على الشكل ده والمسار اللي تحته بيبان حواليها.
- كل قناع بيتولد جوه البرنامج نفسه بـgeq من ffmpeg، فمفيش أي ملف بره الريبو ومفيش تراخيص: الأشكال بتتولد بمقاس المشروع وبتتخزن في فولدر `masks/` جنب الرندر.
- مفيش قناع غير لما تختار شكل، فأي تايم لاين موجود بيتصدر زي ما كان. القناع بيستبدل شفافية الكليب، يعني قناع + chroma key على نفس الكليب مش بيتجمعوا لسه.
- `scripts/check_masks.py` ٤ من ٤ بضغطات حقيقية في Chrome: الخصائص بتكتب الدائرة على مستند السيرفر، والرندر بيسيب الكليب في النص (مقاس 253/0/0) وبيوري المسار الأزرق اللي تحته حواليها (0/0/254).
- `tests/test_timeline_masks.py` بيغطي التحقق، ورفض كليب صوت، ورندر الدائرة، والدائرة المقلوبة.
- لسه ما اتأكدش: قناع على لقطة حقيقية فيها جسم عند الحافة (المصدر لون ثابت)، وقناعين على كليبين متراكبين، وقناع مع كيفريمات في نفس الشبكة.

# v0.43.0

## English
- Motion presets (M4): pick a clip, choose "slow push in", "push out", "slide right" or "slide up", press apply. The preset writes two keyframes, at the head and the tail of the clip, and nothing else: they show up in the keyframe fields and can be moved, replaced or cleared like any point the user typed.
- Nothing moves unless the user presses the button. A clip with no preset and no keyframes takes the plain render path, so every existing timeline renders as it did.
- `scripts/check_motion.py` is now 6 of 6: after clearing the hand-placed points, the preset leaves scale 1.0 at 0.0 s and 1.12 at 3.95 s on the server document, and the render's frames at 0.2 s and 3.4 s differ.
- `tests/test_timeline_presets.py` covers the two points a preset writes, removing them again, refusing an unknown name and an audio clip, and a real render whose two frames differ.
- Not verified yet: a preset on a clip that also carries a transition (both touch the same picture chain), and presets that combine scale with position in one press.

## العربية
- **حركات جاهزة (M4):** اختار كليب، اختار "زوم داخلي هادي" أو "زوم خارجي" أو "انزلاق لليمين" أو "انزلاق لفوق"، واضغط طبّق. الحركة بتكتب كيفريمين، عند أول الكليب وآخره، ومش أكتر: بيظهروا في خانات الكيفريمات وتقدر تحرّكهم أو تبدّلهم أو تمسحهم زي أي نقطة كتبتها بإيدك.
- مفيش حركة غير لما المستخدم يدوس الزرار. الكليب اللي من غير حركة ولا كيفريمات بيمشي في مسار الرندر العادي، فأي تايم لاين موجود بيتصدر زي ما كان.
- `scripts/check_motion.py` بقى ٦ من ٦: بعد مسح النقط اللي بالإيد، الحركة الجاهزة بتسيب تكبير 1.0 عند 0.0 ثانية و1.12 عند 3.95 ثانية على مستند السيرفر، وفريمات الرندر عند 0.2 و3.4 ثانية مختلفة.
- `tests/test_timeline_presets.py` بيغطي النقطتين اللي الحركة بتكتبهم، ومسحهم تاني، ورفض اسم مش معروف وكليب صوت، ورندر حقيقي فريماته مختلفة.
- لسه ما اتأكدش: حركة جاهزة على كليب عليه انتقال كمان (الاتنين بيلمسوا نفس سلسلة الصورة)، وحركات بتجمع التكبير مع الإزاحة بضغطة واحدة.

# v0.42.0

## English
- Chroma key (M4): select a picture clip, tick the key, pick green or blue and a sensitivity, press apply. The flat colour becomes transparent and the track below shows through, so a green-screen shot sits over a background clip.
- Sensitivity is how far from the exact colour counts as that colour (0.01 to 0.6), and the softness edge is fixed at 0.05. Nothing is keyed unless the box is ticked, so every existing timeline renders as it did.
- The overlay that stacks tracks now honours the alpha channel (`format=auto`), which is what lets the key through; opaque clips are unchanged, and the keyframe and transition checks were re-run after the change.
- `scripts/check_chroma.py` is 5 of 5 with real clicks in Chrome: the inspector writes the key to the server document, and in the render the green is gone, the pattern of the track below shows (measured 254/0/253 at the bars) and the red block of the keyed clip is still there (250/0/0).
- `tests/test_timeline_chroma.py` covers the validation (unknown colour, sensitivity and softness out of range), refusing an audio clip, and a real render that is green without the key and blue through it.
- Not verified yet: real green-screen footage (the test source is a flat colour), spill around the edges of a subject, and a key on an animated clip.

## العربية
- **Chroma key (M4):** اختار كليب صورة، علّم على المفتاح، اختار أخضر أو أزرق وحساسية، واضغط طبّق. اللون الثابت بيبقى شفاف والمسار اللي تحته بيبان، فاللقطة الخضراء بتقعد فوق كليب خلفية.
- الحساسية هي قد إيه قريب من اللون بالظبط يتحسب نفس اللون (0.01 لـ0.6)، ونعومة الحافة ثابتة على 0.05. مفيش مفتاح غير لما العلبة تتعلّم، فأي تايم لاين موجود بيتصدر زي ما كان.
- الأوفرلي اللي بيكدّس المسارات بقى بيحترم قناة الشفافية (`format=auto`)، وده اللي بيخلي المفتاح يبان؛ الكليبات المعتمة زي ما هي، وفحوص الكيفريمات والانتقالات اتعادت بعد التغيير.
- `scripts/check_chroma.py` بقى ٥ من ٥ بضغطات حقيقية في Chrome: الخصائص بتكتب المفتاح على مستند السيرفر، وفي الرندر الأخضر اختفى، وباترن المسار اللي تحت بان (مقاس 254/0/253 عند الشرايط) والمربع الأحمر بتاع الكليب المفتوح لسه موجود (250/0/0).
- `tests/test_timeline_chroma.py` بيغطي التحقق (لون مش معروف، حساسية أو نعومة برّه المدى)، ورفض كليب صوت، ورندر حقيقي أخضر من غير المفتاح وأزرق معاه.
- لسه ما اتأكدش: لقطات شاشة خضراء حقيقية (المصدر في التست لون ثابت)، والـspill حوالين حدود الجسم، ومفتاح على كليب متحرك.

# v0.41.0

## English
- Transitions (M4): select a clip, pick "dissolve" and a length, press apply. The clip dissolves into the one that starts exactly where it ends on the same track, and the inspector clears it again with "none".
- The dissolve borrows the extra frames from the outgoing clip's own source: the picture keeps running past the cut for the length of the transition while the incoming clip fades up from transparent, so the two are mixed rather than faded through black.
- It refuses what it cannot do: no clip right after it, a length over half the shorter clip, an unknown kind, or a source with no frames left to cover the overlap. A transition whose neighbour has moved away is ignored by the render instead of breaking the timeline.
- `scripts/check_transitions.py` is 6 of 6 with real clicks in Chrome: the inspector writes the dissolve to the server document, and the render is red before the cut, mixed in the middle (measured 119/0/135 between red and blue) and blue after it.
- `tests/test_timeline_transitions.py` covers the neighbour rule, the length limit, the missing-frames refusal, and a real render whose middle frame is a mix of both clips.
- Not verified yet: a transition on an animated clip (keyframes plus dissolve in one graph), audio across a transition (the sound still cuts at the clip boundary), and any kind other than the dissolve.

## العربية
- **الانتقالات (M4):** اختار كليب، اختار "تلاشي متبادل" والمدة، واضغط طبّق. الكليب بيتلاشى في اللي بيبدأ بالظبط عند نهايته على نفس المسار، و"بدون" بتشيله.
- التلاشي بياخد الفريمات الزيادة من مصدر الكليب الخارج نفسه: الصورة بتكمل بعد نقطة القص بمقدار مدة الانتقال والكليب الجاي بيظهر من شفاف، فالاتنين بيتخلطوا مش بيتلاشوا على أسود.
- بيرفض اللي مش قادر عليه: مفيش كليب بعده، مدة أكبر من نص أقصر كليب، نوع مش معروف، أو مصدر مبقى فيه فريمات تغطي التداخل. والانتقال اللي جاره اتشال بيتجاهله الرندر بدل ما يوقّع التايم لاين.
- `scripts/check_transitions.py` بقى ٦ من ٦ بضغطات حقيقية في Chrome: الخصائص بتكتب التلاشي على مستند السيرفر، والرندر أحمر قبل القص، مخلوط في النص (مقاس 119/0/135 بين الأحمر والأزرق)، وأزرق بعده.
- `tests/test_timeline_transitions.py` بيغطي شرط الجار، وحد المدة، ورفض الفريمات الناقصة، ورندر حقيقي فريمه اللي في النص خليط من الكليبين.
- لسه ما اتأكدش: انتقال على كليب متحرك (كيفريمات + تلاشي في نفس الشبكة)، والصوت عبر الانتقال (الصوت لسه بيقطع عند حدود الكليب)، وأي نوع غير التلاشي المتبادل.

# v0.40.0

## English
- Keyframes (M4): select a clip, put the playhead where you want the change, type a scale / horizontal / vertical value and press "add keyframe". The inspector keeps the points per clip and shows how many are on the scale curve. "Clear motion" removes all of them.
- The render joins the points in a straight line and holds the first and the last value outside them, so a clip with two points grows or drifts across exactly the span the user marked. Scale is 0.1 to 8 and zooms around the centre; horizontal and vertical are pixel offsets.
- Nothing moves on its own: a clip with no points takes the same render path as before, so every existing timeline renders as it did.
- A clip that only carries a horizontal or vertical curve also goes through the animated path, because the overlay position has to be driven frame by frame.
- `scripts/check_motion.py` is 5 of 5 with real clicks in Chrome: a click selects the clip, two clicks on the ruler move the playhead, two presses of "add keyframe" leave scale 1.0 at 0.0 s and 2.0 at 3.5 s on the server document, and the render's frames at 0.2 s and 3.4 s are different pictures.
- `tests/test_timeline_motion.py` covers the point list, validation (outside the clip, an unknown property, an out of range scale), the generated expression, and a real render whose two frames differ.
- Not verified yet: keyframes on a clip that sits over another track (the x/y overlay path was checked by command line, not by eye), easing curves (straight lines only), and rotation, which is not animatable.

## العربية
- **الكيفريمات (M4):** اختار كليب، حرّك المؤشر للمكان اللي عايز التغيير عنده، اكتب قيمة التكبير أو الإزاحة الأفقية أو الرأسية، واضغط "أضف كيفريم". الخصائص بتحتفظ بالنقط لكل كليب وبتقولك عندك كام نقطة على منحنى التكبير. "امسح الحركة" بتشيلهم كلهم.
- الرندر بيوصل بين النقط بخط مستقيم وبيثبّت أول وآخر قيمة برّه النقط، فالكليب اللي فيه نقطتين بيكبر أو يتحرك على المدى اللي المستخدم حدده بالظبط. التكبير من 0.1 لـ8 وحوالين المركز، والإزاحة الأفقية والرأسية بالبكسل.
- مفيش حاجة بتتحرك لوحدها: الكليب اللي مفيش عليه نقط بيمشي في نفس مسار الرندر القديم، فأي تايم لاين موجود بيتصدر زي ما كان.
- الكليب اللي عليه منحنى إزاحة بس بيمشي برضه في المسار المتحرك، لأن موضع الأوفرلي بيتحكم فيه فريم فريم.
- `scripts/check_motion.py` بقى ٥ من ٥ بضغطات حقيقية في Chrome: ضغطة بتختار الكليب، وضغطتين على المسطرة بيحركوا المؤشر، وضغطتين على "أضف كيفريم" بيسيبوا تكبير 1.0 عند 0.0 ثانية و2.0 عند 3.5 ثانية على مستند السيرفر، وفريمات الرندر عند 0.2 و3.4 ثانية صور مختلفة.
- `tests/test_timeline_motion.py` بيغطي قائمة النقط، والتحقق (برّه الكليب، خاصية مش متحركة، تكبير برّه المدى)، والتعبير اللي بيتولد، ورندر حقيقي فريماته مختلفة.
- لسه ما اتأكدش: كيفريمات على كليب فوق مسار تاني (مسار الإزاحة اتنفذ وتاتأكد بالأمر مش بالعين)، ومنحنيات نعومة (خطوط مستقيمة بس)، والدوران مش متحرك.

# v0.39.0

## English
- Ducking: mark a track as voice and another as music, set how far the music gives way (-6, -12 or -18 dB), and the render keys a compressor on the voice track, so the music drops under speech and comes back after it. With no voice track, or with the setting at zero, the graph has no compressor at all.
- Delivery gate: a check button renders the timeline, measures it, and lands the result inside -15..-13 LUFS. If the mix is outside, the file is normalised once with loudnorm and measured again; the panel shows the final figure, whether it was fixed, and the original figure.
- The audio graph now mixes per track, so the track level and the ducking act on the whole track rather than per clip.
- `scripts/check_audio_mixer.py` is now 6 of 6 with real input: clip level and fades, EQ and the noise reducer, the track fader, the voice/music roles with ducking, the delivery figure, and the before/after listen.
- Measured: the same mix renders 1.3 dB quieter with the music ducked 12 dB, and a -41.8 LUFS render came out at -14.0 after the gate.
- Not verified yet: ducking against real speech (the test signal is a tone), and a mix that is already loud enough to clip before the gate sees it.

## العربية
- Ducking: علّم مسار "كلام" ومسار تاني "مزيكا"، وحدد المزيكا تنزل قد إيه (-6 أو -12 أو -18 dB)، والرندر بيضغط المزيكا بمفتاح من مسار الكلام، فبتبطأ تحت الكلام وترجع بعده. لو مفيش مسار كلام أو القيمة صفر، مفيش ضاغط في الشبكة أصلاً.
- بوابة التسليم: زرار فحص بيرندر التايم لاين ويقيسه ويرجّعه جوه -15..-13 LUFS. لو المكس برّه المدى، الملف بيتظبط مرة واحدة بـloudnorm وبيتقاس تاني؛ واللوحة بتوريك الرقم النهائي وهل اتظبط ولا لأ والرقم الأصلي.
- شبكة الصوت بقت بتتجمّع لكل مسار، فمستوى المسار والـducking بيأثروا على المسار كله مش على كليب كليب.
- `scripts/check_audio_mixer.py` بقى ٦ من ٦ بمدخلات حقيقية: مستوى الكليب والتلاشي، EQ ومزيل الضوضاء، فيدر المسار، أدوار الكلام/المزيكا مع ducking، رقم التسليم، وقبل/بعد.
- مقاس: نفس المكس بيطلع أهدى ١.٣ dB لما المزيكا تنزل ١٢ dB، ورندر كان -41.8 LUFS طلع -14.0 بعد البوابة.
- لسه ما اتأكدش: الـducking على كلام حقيقي (الإشارة في التست نغمة)، ومكس عالي أصلاً قبل ما البوابة تشوفه.

# v0.38.0

## English
- Tone control per clip: low shelf (120 Hz), a mid bell (1 kHz) and a high shelf (6 kHz), each -24 to +24 dB, plus a noise reducer switch. Flat bands cost nothing: the filter is skipped when the band is at zero.
- A mixer strip on the page: one fader and a mute button per track, and the fader writes the track level the render uses.
- Before/after listen: one button renders the same few seconds of the selected clip twice, raw and processed, and plays them one after the other, so the EQ and the noise reducer are judged by ear instead of by numbers.
- `scripts/check_audio_mixer.py`: 3 of 3 with real input (inspector fader writes the clip, the mixer fader writes the track, before/after renders and plays).
- Measured: a 12 dB low-shelf boost lifts a 100 Hz tone by more than 6 LUFS and moves a 440 Hz tone by less than 3, so the bands do what they say.
- Not built yet from M3: ducking (music under voice), and the plan's -15 to -13 LUFS delivery check as a hard gate.
- Not verified yet: several audio tracks with EQ at once, and how the noise reducer behaves on real room noise (the test signal is synthetic pink noise).

## العربية
- تحكم في النغمة لكل كليب: بيس منخفض (120 Hz)، ووسط (1 kHz)، وتريبل (6 kHz)، كل واحد من -24 لـ+24 dB، ومعاه سويتش إزالة ضوضاء. الباند على صفر مش بيتفلتر أصلاً.
- شريط مكسر في الصفحة: فيدر وزرار كتم لكل مسار، والفيدر بيكتب مستوى المسار اللي الرندر بيستخدمه.
- قبل/بعد: زرار واحد بيرندر نفس الثواني من الكليب المختار مرتين، خام ومتظبط، وبيشغلهم ورا بعض، فالتقييم بالسمع مش بالأرقام.
- `scripts/check_audio_mixer.py`: ٣ من ٣ بمدخلات حقيقية (فيدر الخصائص بيكتب على الكليب، فيدر المكسر بيكتب على المسار، وقبل/بعد بيرندر وبيشغّل).
- مقاس: رفع البيس 12 dB بيرفع نغمة 100 Hz أكتر من 6 LUFS، وبتحرك نغمة 440 Hz أقل من 3، يعني الباندات بتعمل اللي بتقوله.
- لسه ما اتبناش من M3: ducking (المزيكا تحت الكلام)، وفحص التسليم -15 لـ-13 LUFS كبوابة إلزامية.
- لسه ما اتأكدش: مسارات صوت كتير بـEQ مع بعض، وسلوك مزيل الضوضاء على ضوضاء غرفة حقيقية (الإشارة في التست صناعية).

# v0.37.0

## English
- Audio levels (M3, first slice): every clip has a level in dB and an in/out fade, and every track has its own level. The render applies all three, so what the mixer says is what the file gets.
- The render now reports the integrated loudness of what it produced, measured with ffmpeg's EBU R128 meter, so a mix can be checked against the -14 LUFS target instead of guessed.
- Measured, not assumed: the same 2 s tone renders at -21.8 LUFS at 0 dB and -33.8 LUFS at -12 dB, and a 1.2 s fade out lowers the integrated loudness as expected (tests in `tests/test_timeline_audio.py`).
- Not built yet from M3: EQ, noise reduction, ducking, a mixer strip per track in the UI, and the before/after listen.
- Not verified yet: many audio tracks at once, and how the meter reads a file that is already loud.

## العربية
- مستويات الصوت (M3، أول جزء): كل كليب بقى له مستوى بالـdB وتلاشي دخول وخروج، وكل مسار له مستوى. الرندر بيطبّق التلاتة، فاللي المكسر بيقوله هو اللي الملف بياخده.
- الرندر بقى بيقول الجهارة الكلية (LUFS) للناتج، مقاسة بمقياس EBU R128 بتاع ffmpeg، فالمكس يتحقق على هدف -14 LUFS بدل التخمين.
- مقاس مش مفترض: نفس نغمة الثانيتين بتطلع -21.8 LUFS عند 0 dB و-33.8 عند -12 dB، والتلاشي 1.2 ثانية بيقلل الجهارة زي المتوقع (تستات في `tests/test_timeline_audio.py`).
- لسه ما اتبناش من M3: EQ، إزالة ضوضاء، ducking، شريط مكسر لكل مسار في الواجهة، والسماع قبل/بعد.
- لسه ما اتأكدش: مسارات صوت كتير مع بعض، وإزاي المقياس بيقرا ملف عالي أصلاً.

# v0.36.0

## English
- Playback quality in the preview: full, 1/2 or 1/4. The lower settings read a smaller proxy (270 or 135 px on the short side) at the same timecode, so heavy files scrub smoothly. The final render always uses the original file.
- `scripts/check_m1_leftovers.py` now also checks that the 1/2 setting really plays the 270 px proxy: 9 of 9 pass with real input.

## العربية
- جودة المعاينة: كامل / 1/2 / 1/4. الاختيارين الأخيرين بيقروا بروكسي أصغر (270 أو 135 بكسل للضلع القصير) وبنفس التوقيت، فالملفات التقيلة بتتحرك بسلاسة. الرندر النهائي دايماً من الملف الأصلي.
- `scripts/check_m1_leftovers.py` بقى بيتحقق كمان إن اختيار 1/2 بيشغّل بروكسي 270 فعلاً: ٩ من ٩ نجحوا بمدخلات حقيقية.

# v0.35.0

## English
- Copy and paste on the timeline page: Ctrl+C / Ctrl+V puts a copy at the playhead, Ctrl+X cuts. A copied picture takes its linked sound with it, and the pasted pair is linked too.
- Picture and sound can be linked (Ctrl+L, Ctrl+Shift+L to break it). A linked clip moves, splits and deletes together with its partner; the link is stored in the document, so it survives saving and reopening.
- Roll, slip and slide from the page with the mouse: Alt+drag the body slips the source, Shift+Alt+drag slides the clip between its neighbours, Alt+drag a cut rolls it.
- A preview player above the inspector shows the frame under the playhead, with a proxy switch that reads the light proxy copy instead of the original at the same timecode.
- New `scripts/check_m1_leftovers.py`: 8 of 8 pass with real mouse and keyboard in Chrome, each checked against the server's document.
- Not verified yet: very long sequences (the page draws every clip), and linking clips whose media differ in length.

## العربية
- نسخ ولصق على صفحة التايم لاين: Ctrl+C وCtrl+V بينزلوا نسخة عند المؤشر، وCtrl+X بيقص. الكليب المنسوخ بياخد صوته المربوط معاه، والنسخة بتنزل مترابطة.
- الصورة والصوت بقوا ينفع يتربطوا (Ctrl+L، وCtrl+Shift+L بيفك). الكليب المربوط بيتحرك ويتقسم ويتشال هو وشريكه مع بعض، والربط متخزن في المستند فبيفضل بعد الحفظ والفتح.
- roll وslip وslide من الصفحة بالماوس: Alt+سحب الجسم = slip، Shift+Alt+سحب = slide، Alt+سحب نقطة القص = roll.
- مشغّل معاينة فوق الخصائص بيعرض الفريم اللي تحت المؤشر، وفيه سويتش بروكسي بيقرا من نسخة البروكسي الخفيفة بدل الأصل وبنفس التوقيت.
- سكربت جديد `scripts/check_m1_leftovers.py`: ٨ من ٨ نجحوا بماوس وكيبورد حقيقيين في Chrome، وكل خطوة متحقق منها على مستند السيرفر.
- لسه ما اتأكدش: تسلسلات طويلة جداً (الصفحة بترسم كل الكليبات)، وربط كليبين ميديا مدتها مختلفة.

# v0.34.0

## English
- Edit from the words (M2). A transcript panel on `/timeline` lists the words of a clip with their time; clicking a word removes it from the cut, clicking again puts it back. Words the recogniser was unsure about are marked, so they get read before they reach the screen.
- "Apply to timeline" rebuilds the open document from the words that are left: the kept stretches become clips on V1 with their audio linked on A1, and the removed words take their time with them. A tick box has to be on for the text to count as reviewed.
- Find/replace over the words, before anything is cut.
- A reviewed subtitle file is written next to the media (`clip.reviewed.srt`) only when the review box is ticked; nothing is exported from an unreviewed transcript.
- The transcript logic is its own module (`o1montage/transcript.py`) and works on plain words JSON (`w`/`word`, `start`, `end`, `conf`/`confidence`), so any recogniser's output can feed it.
- New `scripts/check_transcript_page.py`: 6 of 6 pass with real clicks in Chrome, and the timeline's duration is checked against the words that were kept (2.12 s against 2.62 s before the cut).
- Not verified yet: a long transcript (hundreds of words) on a small screen, and words files with gaps longer than the join threshold.

## العربية
- مونتاج من النص (M2). لوحة نص على `/timeline` بتعرض كلمات الكليب ووقتها؛ الضغط على كلمة بيشيلها من القص، والضغط تاني بيرجّعها. الكلمات اللي المفرّغ مش متأكد منها متعلّمة، عشان تتقرا قبل ما توصل للشاشة.
- "طبّق على التايم لاين" بيبني المستند المفتوح من الكلمات اللي فضلت: المدى اللي فضل بيبقى كليبات على V1 وصوته مربوط على A1، والكلمات المشالة بتاخد وقتها معاها. لازم تعلّم على "أكّدت المراجعة" عشان النص يتحسب مراجَع.
- دوّر وبدّل على الكلمات، قبل أي قص.
- ملف ترجمة مراجَع بيتكتب جنب الميديا (`clip.reviewed.srt`) بس لما المراجعة تتعلّم؛ مفيش تصدير من نص غير مراجَع.
- منطق النص في موديول لوحده (`o1montage/transcript.py`) وبيشتغل على JSON كلمات عادي (`w`/`word`, `start`, `end`, `conf`/`confidence`)، فأي مفرّغ يقدر يغذّيه.
- سكربت جديد `scripts/check_transcript_page.py`: ٦ من ٦ نجحوا بضغطات حقيقية في Chrome، ومدة التايم لاين اتقارنت بالكلمات اللي فضلت (٢.١٢ ثانية مقابل ٢.٦٢ قبل القص).
- لسه ما اتأكدش: نص طويل (مئات الكلمات) على شاشة صغيرة، وملفات كلمات فيها فراغات أطول من حد الوصل.

# v0.33.1

## English
- Timeline page: clips now carry a filmstrip of their own frames (video and images) or their own waveform (audio tracks), drawn from the file with ffmpeg and cached by file time and range, so zooming does not decode anything twice.
- Dragging a clip down to another video track works on the page; the target track lights up while you drag, and a refused move leaves the clip where it was.
- The page fits the timeline to the window when it opens (it used to fit against a width measured before layout).
- New `scripts/check_timeline_page.py`: starts the editor on a spare port, drives Chrome through Playwright with real mouse and keyboard events, and checks each step against the server's document. 6 of 6 pass: the clip is drawn, it carries a filmstrip, a 120 px drag moves it 0.55 s, a drag to the second video track lands on V2, the S key splits, Ctrl+Z undoes.
- Not verified yet: very long timelines, and a slow disk where many strips are built at once.

## العربية
- صفحة التايم لاين: الكليبات بقى عليها شريط صور من الفريمات بتاعتها (فيديو وصور) أو الموجة الصوتية بتاعتها (مسارات الصوت)، مرسومين من الملف نفسه بـffmpeg ومتخزنين حسب تاريخ الملف والمدى، فالزوم مش بيفك تشفير حاجة مرتين.
- سحب كليب لمسار فيديو تاني بقى شغال من الصفحة؛ المسار اللي تحتك بيضيء وانت بتسحب، والسحب المرفوض بيسيب الكليب مكانه.
- الصفحة بقت بتلائم التايم لاين على عرض النافذة لما تفتح (قبل كده كانت بتلائم على عرض اتقاس قبل الترتيب).
- سكربت جديد `scripts/check_timeline_page.py`: بيشغّل المحرر على بورت فاضي، ويدير Chrome بـPlaywright بماوس وكيبورد حقيقيين، وبيتحقق من كل خطوة على مستند السيرفر. ٦ من ٦ نجحوا: الكليب اترسم، وعليه شريط صور، وسحب ١٢٠ بكسل حركه ٠.٥٥ ثانية، والسحب للمسار التاني وصل V2، وزرار S قص، وCtrl+Z رجّع.
- لسه ما اتأكدش: التايم لاينات الطويلة جدًا، والقرص البطيء لو اتعمل شرايط كتير في نفس الوقت.

# v0.33.0

## English
- M1 of the editor plan: the M0 timeline engine is connected to a real page. New `o1montage.timeline_ui` holds the open timeline, its undo history and its files, and the page may only ask for named engine operations. New page at `/timeline`, linked from the editor header: tracks, clips, ruler, playhead, markers, snapping, undo / redo, save with versions, autosave recovery, and a Render button that renders the open timeline with `timeline_render`.
- The page is a separate page; the reel editor itself is unchanged and every default stays the same.
- Checked by eye in a headless Chrome run: two clips, split to three, undo back to two, redo to three, ripple delete, undo the delete, a marker, and every clip drawn on the page (8 of 8). A real 3 s render (1080x1920, 24 fps) gave picture, a black gap and picture at the expected times, with sound.
- Not verified yet: dragging clips with the mouse (the code path exists, the pointer maths was not tested by eye), long timelines, proxies in the preview.
- Media the page may read: files inside the project folder or the home folder only; anything else is refused.

## العربية
- المرحلة M1 من خطة المحرر: محرك التايم لاين بقى موصول بصفحة حقيقية. وحدة جديدة `o1montage.timeline_ui` شايلة التايم لاين المفتوح وسجل التراجع وملفاته، والصفحة مالهاش غير عمليات المحرك بالاسم. صفحة جديدة على `/timeline` متوصلة من هيدر المحرر: مسارات وكليبات ومسطرة ومؤشر وعلامات وSnapping وتراجع/إعادة، وحفظ بنسخ، واسترجاع من الحفظ التلقائي، وزرار رندر بيرندر التايم لاين المفتوح بـ`timeline_render`.
- الصفحة صفحة منفصلة؛ محرر الريل ما اتغيرش وكل الافتراضيات زي ما هي.
- اتأكدت بعيني على Chrome headless: كليبين، قص لتلاتة، تراجع لاتنين، إعادة لتلاتة، حذف مع السحب، تراجع عن الحذف، علامة، وكل كليب اترسم على الصفحة (٨ من ٨). ورندر حقيقي ٣ ثواني (1080×1920، 24 إطار/ث) طلع صورة وفجوة سودا وصورة في الأوقات المتوقعة، ومعاه صوت.
- لسه ما اتأكدش: سحب الكليبات بالماوس (الكود موجود بس حساب حركة الماوس ما اتجربش بالعين)، والتايم لاينات الطويلة، والـProxy في المعاينة.
- الميديا اللي الصفحة تقراها: ملفات جوه فولدر المشروع أو فولدر المستخدم بس؛ أي حاجة تانية بترفض.

# v0.32.1

## English
- M1 start: new optional `o1montage.proxy`. Makes a small H.264 proxy (540 px short side, keyframe every 0.5 s, same duration and frame rate) cached under a name built from the file path, size and modification time, so a changed file never reuses an old proxy. `swap()` points a timeline at the proxies and back exactly. Nothing calls it yet; no UI or default change.
- Measured on a 1-core sandbox (not a user machine): a 60 s 1080p file made a proxy in 7 s (86 MB to 21 MB). Long-video (30 min) and preview-in-browser speed are NOT measured yet.

## العربية
- بداية M1: وحدة `o1montage.proxy` اختيارية. بتعمل Proxy صغير H.264 (الضلع القصير 540، مفتاح كل نص ثانية، نفس المدة والفريمات) متخزن باسم مبني على المسار والحجم وتاريخ التعديل، فملف اتغير ما بيستخدمش Proxy قديم. `swap()` بيوجّه التايم لاين للـProxy وبيرجعه بدقة. لسه ماحدش بيستدعيها، ولا تغيير في الواجهة أو الافتراضي.
- اتقاس على جهاز اختبار بنواة واحدة (مش جهاز مستخدم): ملف 60 ثانية 1080p عمل Proxy في 7 ثواني (86 ميجا إلى 21). فيديو طويل (30 دقيقة) وسرعة المعاينة في المتصفح لسه ما اتقاسوش.

# v0.32.0

## English
- M0 of the editor plan, engine only (no UI change, defaults unchanged): new `o1montage.timeline`, a multi-track timeline document with insert / overwrite / place edits, split, delete and ripple delete, ripple and normal trim, roll, slip, slide, speed, markers, snapping points and locked tracks.
- Undo / redo with 200 steps. A failed or invalid edit rolls back and leaves nothing behind.
- Save with versions (last 10 kept), autosave to a separate recovery file, crash recovery that only offers an autosave newer than the saved file, and a validity check on every load and save.
- New `o1montage.timeline_render` renders a timeline with one ffmpeg call (stacked video tracks, black gaps, speed with matching audio, mixed audio). Checked with a real render: picture and sound at the expected times.
- Not connected to the UI yet; that is M1. Research and plan are in docs/PLAN.

## العربية
- المرحلة M0 من خطة المحرر، المحرك فقط (من غير تغيير في الواجهة والافتراضي زي ما هو): وحدة `o1montage.timeline` جديدة لمستند تايم لاين متعدد المسارات: Insert وOverwrite وPlace، قص وحذف وحذف مع سحب (Ripple)، Trim عادي وRipple، وRoll وSlip وSlide، سرعة، Markers، نقاط Snapping، ومسارات مقفولة.
- Undo / Redo بـ200 خطوة. أي تعديل فاشل أو غير صالح بيتراجع ومابيسيبش أثر.
- حفظ بنسخ (آخر 10)، حفظ تلقائي في ملف استرجاع منفصل، واسترجاع بعد الانهيار بيعرض بس نسخة أحدث من الملف المحفوظ، وفحص صلاحية عند كل فتح وحفظ.
- `o1montage.timeline_render` جديدة بترندر التايم لاين بنداء ffmpeg واحد (مسارات فيديو متراكبة، فجوات سودا، سرعة مع صوت مناسب، مزج الصوت). اتجرّبت برندر حقيقي: الصورة والصوت في الأوقات المتوقعة.
- لسه مش موصولة بالواجهة، ده M1.

# v0.31.0

## English
- Editor: optional export Format chips (TikTok, Shorts, Reels, Square, Landscape, Preview) with a "Best match" tag from the source shape, a too-long warning, and a render estimate learned from your own previous renders. The default format does not change.
- Editor: Ctrl/Cmd+K command palette (English and Arabic search).
- New plain-Python `o1montage.formats` and `/api/formats`, `/api/probe`. Ideas only from a user test of another editor; no code copied.

## العربية
- المحرر: أزرار فورمات التصدير الاختيارية (TikTok وShorts وReels وSquare وLandscape وPreview) مع علامة "الأنسب" حسب شكل المصدر، وتحذير لو الكليب أطول من الفورمات، وتقدير وقت رندر متعلم من رندراتك السابقة. الفورمات الافتراضي ما اتغيرش.
- المحرر: قائمة أوامر Ctrl/Cmd+K بالبحث بالعربي والإنجليزي.
- وحدة بايثون جديدة `o1montage.formats` و`/api/formats` و`/api/probe`. أفكار بس من تجربة محرر تاني، ومفيش كود منقول.

# v0.30.0

## English
- Arabic captions from speech recognition are no longer burned in unreviewed. Without `--transcript` or `--words-json` the reel stops (exit code 3) and writes `<output>.review.srt` and `.review.words.json`; fix the words and rerun, or pass `--confirm-captions`. MCP returns `needs_review`. In QA, Whisper small got about 60% of colloquial Arabic words wrong; the model choice (`--whisper auto`: medium for Arabic when about 2.5 GB RAM is free, else small) is not proven to fix that, so the review step is the safeguard.
- Caption words that fall in removed silence now give a warning instead of vanishing silently; a word starting up to 0.35 s before a kept span is kept.
- New optional `parallax` command: still images become depth scenes (Depth Anything V2 small, Apache-2.0, checksum-pinned), push-through or dissolve transitions, one shared grade, original sound bed, loudness -14 LUFS / -1.5 dBFS peak / 48 kHz. Captions with facts need a source; images without a license or from a third-party origin are flagged. No inpainting yet.
- Also: optional extras for speech recognition and matting, pinned matte model checksum, ffprobe through one helper, logged fallbacks, Blender tests skip when Blender is missing, making-of, ui-mograph and icon batch 3 modules. No UI changes; defaults unchanged.

## العربية
- كابشن العربي من التعرف على الكلام ما بقاش يتحرق من غير مراجعة. من غير `--transcript` أو `--words-json` الريل بيقف (كود 3) ويكتب `<output>.review.srt` و`.review.words.json`؛ صحح الكلمات وشغّل تاني، أو استخدم `--confirm-captions`. الـ MCP بيرجع `needs_review`. في اختبار QA حوالي 60% من كلمات العامية طلعت غلط مع Whisper small، واختيار النموذج (`--whisper auto`: medium للعربي لو فاضل حوالي 2.5GB رام، وإلا small) مش مثبت إنه بيحل المشكلة، فخطوة المراجعة هي الضمان.
- كلمة كابشن بتقع في صمت محذوف بقى فيه تحذير بدل ما تختفي، والكلمة اللي بتبدأ قبل الجزء المحفوظ بأقل من 0.35 ث بتتحفظ.
- أمر اختياري جديد `parallax`: صور ثابتة تبقى مشاهد عمق (Depth Anything V2 small بترخيص Apache-2.0 ومثبت بـchecksum)، انتقال push-through أو dissolve، تلوين واحد، صوت ريح أصلي، ولاود -14 LUFS و-1.5 dBFS و48kHz. الكابشن اللي فيه معلومة محتاج مصدر، والصور بدون ترخيص أو من أصل طرف تالت بتتعلّم. مفيش inpainting لسه.
- كمان: إضافات اختيارية للتعرف على الكلام والـmatting، checksum لموديل الـmatte، ffprobe من مكان واحد، تسجيل البدائل الصامتة، اختبارات Blender بتتخطى لو Blender مش موجود، وموديولات making-of وui-mograph وأيقونات الدفعة 3. من غير تغيير في الواجهة والافتراضيات.

# v0.29.0

## English
- First 50-icon AR/EN searchable catalogue, nine categories. Original geometry; SVG, alpha PNG and optional silent draw-on MP4.
- Experimental local Blender 3D PNG plus editable blend, real depth, bevels, soft lighting and shadows. Only growth preview visually validated, not 20 finished 3D icons. Flat remains clearer at small sizes.
- First 50 flat icons reviewed and revised. No UI changes or default animation.

## العربية
- أول فهرس قابل للبحث عربي وإنجليزي، 50 أيقونة في 9 أقسام. هندسة أصلية وتصدير SVG وPNG شفافة وMP4 صامت بتحريك ظهور اختياري.
- تجربة 3D محلية بـBlender: PNG وملف blend، عمق وحواف وإضاءة وظلال ناعمة. المراجعة البصرية للنمو بس، مش 20 أيقونة 3D نهائية. المسطح أوضح بالحجم الصغير.
- تمت مراجعة وتعديل أول 50 أيقونة مسطحة، من غير تغيير واجهة أو تحريك افتراضي.

---

# v0.28.0

## English
- New optional `illustrate` CLI/MCP prototype: four local concept illustrations, growth, website, marketing and idea. Original code, editable SVG, transparent PNG and silent MP4. Optional bar/signal animation, fixed framing. No external service or models.
- Explicit concept dictionary, not arbitrary prompt-to-image. Unsupported concepts fail. No editor UI changes or new defaults.

## العربية
- نموذج اختياري جديد `illustrate` عبر CLI وMCP: أربع رسومات مفاهيم محلية، نمو وموقع وتسويق وفكرة. كود أصلي وتصدير SVG قابل للتعديل وPNG شفافة وMP4 صامت. تحريك أعمدة أو إشارات اختياري وكادر ثابت. من غير خدمة خارجية أو موديلات.
- قاموس مفاهيم محدد، مش تحويل أي برومبت لصورة. المفهوم غير المدعوم بيترفض. مفيش تغيير للواجهة أو الافتراضيات.

---

# v0.27.0

## English
- Optional lyric cutout outline from supplied RGBA images: crop transparent padding, fit and outline the visible subject. Fails on opaque/empty images, no automatic segmentation. Default photo treatments unchanged. Static framing.
- `make_lyric` MCP entry with the same option. CLI and Python API, no editor UI changes.

## العربية
- حدود بيضاء اختيارية للصورة المقصوصة في الليريك من صور RGBA مورّدة: قص الحواف الشفافة وظبط الحجم وإضافة الحد. رفض الصور المعتمة أو الفاضية؛ مفيش قص تلقائي للشخص. المعالجات الافتراضية زي ما هي والكادر ثابت.
- مدخل `make_lyric` عبر MCP بنفس الاختيار، بجانب CLI وPython. مفيش تغيير لواجهة المحرر.

---

# v0.26.6

## English
- Fix an older lyric-preset violation of the no-zoom rule: remove automatic photo drift/rotation, text scale pops and outro scaling. Static placements, hard phrase changes and signature fade only.
- Regression test checks every layer placement in a real encode for fixed position, scale 1 and rotation 0.

## العربية
- إصلاح مخالفة قديمة لقاعدة منع الزوم في بريسيت الليريك: اتشالت حركة الصور ولفها التلقائي ونبض تكبير النص وتكبير التوقيع. مكان ثابت وتبديل عبارات بقطع، والتوقيع بتلاشي بس.
- اختبار بيراجع كل مواضع العناصر في ريندر حقيقي: مكان ثابت، ومقياس 1، ودوران صفر.

---

# v0.26.5

## English
- Preserve the complete copied audio in accents renders, including encoder padding or a tail beyond the final video frame. Removed the shortest-stream truncation. Regression test compares all decoded audio samples, including a deliberately longer audio track.

## العربية
- الاحتفاظ بالصوت المنسوخ كاملاً في ريندر التأكيدات، حتى لو آخره أو حشو الترميز بعد آخر فريم فيديو. اتشال القص على أقصر مسار. اختبار بيقارن كل عينات الصوت، بصوت أطول عمداً من الصورة.

---

# v0.26.4

## English
- Optional `accents --auto-punch N`: suggest numbers first, then longer words, at least 3 seconds apart. Uses reviewed timings, not raw transcription. Off by default, no zoom. Suggestions need editorial review, not semantic keyword detection.
- Validate stroke colours before rendering. Package metadata now matches the release version.
- Proven: 107 tests; a 12.4 s Arabic voice fixture rendered with three suggested punches, visual frames inspected. Dense real-reel checks correctly refuse the suggestions when there is no room.

## العربية
- `accents --auto-punch N` اختياري: بيقترح الأرقام الأول وبعدها الكلمات الأطول، بفاصل 3 ثواني على الأقل. من توقيت نص مراجع، مش تفريغ خام. مقفول افتراضياً، من غير زوم. الاقتراحات محتاجة مراجعة تحريرية؛ مش كشف دلالي للكلمات المهمة.
- فحص لون الخط قبل الريندر. رقم إصدار الحزمة بقى مطابق لرقم الإصدار الحالي.
- اتثبت: 107 اختبارات؛ ريندر 12.4 ثانية بصوت عربي و3 كلمات مقترحة، والفريمات اتراجعت بالعين. فحص الريل الحقيقي المزدحم رفض الاقتراحات صح لما مفيش مكان.

---

# v0.26.3

## English
- MCP tools `add_accents` and `plan_cuts`, same behaviour as the commands (check-only, auto-place, replace-caption, failure with a report when no legal place). The CLI now uses the same code path.
- Proven: test through the MCP entry (check, refused render with no file, real render, cut warnings).

## العربية
- أداتا MCP: `add_accents` و`plan_cuts` بنفس سلوك الأوامر (فحص فقط، وضع تلقائي، استبدال الكابشن، وفشل مع تقرير لو مفيش مكان قانوني). والـCLI بقى يمشي على نفس الكود.
- اتثبت: اختبار عن طريق مدخل MCP (فحص، رفض ريندر من غير ملف، ريندر حقيقي، تحذيرات القطع).

---

# v0.26.2

## English
- `accents --replace-caption`: a punch word takes the place of the caption pill on screen at that word, covers it until it leaves, never touches a card or text (24 px gap at 720 wide, 20-78% band). No legal place: the run fails and renders nothing; `--check` exits 1. `keep_caption: true` keeps a meaningful pill and drops the punch word. The 24 px rule now ignores soft glows and counts outlines and text.
- Proven: tests for covering the whole pill, the no-room failure, no pill at all, keep_caption, exit codes, and a refused render. Real run on the 22.8 s reel: one of two punch words fit; the other failed correctly because its pill sits closer than 24 px to a card.

## العربية
- `accents --replace-caption`: الكلمة الكبيرة بتاخد مكان الـpill اللي على الشاشة وقت الكلمة وتغطيه لحد ما يمشي، وما بتلمسش كارت ولا نص (24 بكسل على عرض 720، ونطاق 20-78%). لو مفيش مكان قانوني الأمر بيفشل ومابيرندرش، و`--check` كود الخروج 1. و`keep_caption: true` بيسيب الـpill اللي له معنى ويشيل الكلمة الكبيرة. قاعدة الـ24 بكسل بقت تتجاهل الإضاءة الناعمة وتحسب الحدود والنص.
- اتثبت: اختبارات لتغطية الـpill كله وفشل عدم وجود مكان وغياب الـpill وkeep_caption وأكواد الخروج ورفض الريندر. وتجربة حقيقية على الريل 22.8 ثانية: كلمة من اتنين دخلت، والتانية فشلت صح لأن الـpill بتاعها أقرب من 24 بكسل لكارت.

---

# v0.26.1

## English
- `accents --check` and `--auto-place`: report items closer than 24 px (at 720 wide) to existing content or outside the 20-78% band; colliding punch words can move to a free spot. `rhythm --check --changes` counts new on-screen elements as new visuals. Punch plate now hugs the word (it was too tall) and strips trailing punctuation from the spoken word. Calibrated on a real 22.8 s Arabic reel.

## العربية
- `accents --check` و`--auto-place`: بيبلّغ عن أي عنصر أقرب من 24 بكسل (على عرض 720) لمحتوى موجود أو برة نطاق 20-78%، وكلمة الـpunch المتصادمة ممكن تتنقل لمكان فاضي. و`rhythm --check --changes` بيحسب العنصر الجديد على الشاشة مشهد جديد. لوحة الكلمة بقت تلزق في الكلمة (كانت طويلة) وبتشيل علامات الترقيم من الكلمة. اتظبط على ريل عربي حقيقي 22.8 ثانية.

---

# v0.26.0

## English
- New `accents` command: keyword punch (one big word on a petrol plate, sand text, coral line, on the spoken word) and hand-drawn draw-on strokes (underline, circle, box, scribble, about one second) timed from word timings. New `rhythm` command: proposes cut points on phrase starts (fast in the hook, slower after) and warns about shots longer than a maximum. No zoom, no rotation, no scale pulse. Both are new commands, nothing existing changed.
- Proven: tests for word-file reading, matching Arabic words, item errors, nothing drawn outside the windows, safe area, the stroke drawing on over time, identical frames for the same time, audio kept, and the rhythm rules. Real run on a 12 s Arabic voice (edge-tts words) with two punches and two strokes, frames checked by eye.
- Limits: positions are given by you (no object detection yet, so a stroke does not follow a moving element). Punch is one style. Not yet in the editor UI or MCP.

## العربية
- أمر جديد `accents`: كلمة كبيرة على لوحة بترولي بنص رملي وخط مرجاني لحظة نطقها، وخطوط مرسومة بإيد حرة (underline وcircle وbox وscribble، حوالي ثانية) بتوقيت الكلمات. وأمر `rhythm`: بيقترح نقط القطع على بدايات الجمل (سريع في الهوك وأبطأ بعده) وينبه على اللقطات الأطول من حد أقصى. مفيش زوم ولا دوران ولا نبض. الأمرين جداد ومفيش حاجة قديمة اتغيرت.
- اتثبت: اختبارات لقراءة ملف الكلمات ومطابقة الكلمات العربي وأخطاء العناصر وإن مفيش رسم برة وقت العنصر والمنطقة الآمنة وإن الخط بيترسم مع الوقت وإن نفس الوقت يدّي نفس الفريم وإن الصوت بيتحفظ وقواعد الإيقاع. وتجربة حقيقية على صوت عربي 12 ثانية (كلمات edge-tts) بكلمتين كبار وخطين، والفريمات اتشافت بالعين.
- حدود: المكان بتحدده أنت (مفيش كشف عناصر لسه، فالخط ما بيتبعش عنصر بيتحرك). شكل واحد للكلمة الكبيرة. لسه مش في واجهة المحرر ولا الـMCP.

---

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
