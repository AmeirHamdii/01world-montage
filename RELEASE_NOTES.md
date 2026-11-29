# v0.22.2

## English
- Added the MIT licence (code). Bundled sounds stay CC0 (Kenney), fonts stay SIL OFL. README updated. No code changes.

## العربية
- أضفنا رخصة MIT للكود. الأصوات المدمجة لسه CC0 (Kenney) والخطوط SIL OFL. تحديث الـREADME. مفيش تغيير في الكود.

---
# v0.22.1

## English
- `lyric --sfx` / `--sfx-dir`: sound effects for the lyric preset. Pop on each phrase, riser + whoosh + thump on scene changes, stinger on the outro, silent breather beat. Bundled CC0 set (54 Kenney sounds, `assets/sfx/`), built-in fallback, or your own folder. Off by default.
- Proven: with a silent song the output has sound only from the effects: a pop on every phrase beat, louder hits on scene changes, silence on the breather beat (test + measured RMS). Repo test fails if a non-CC0 sound is added.
- Fix: the output folder is now created if missing (was an ugly ffmpeg error).
- Limits (honest): the Kenney set has no real whoosh or riser (clicks, laser sweeps, doors, jingles), so the effect sound is simple. Better sounds go in `--sfx-dir` locally, never in the repo.

## العربية
- `lyric --sfx` و`--sfx-dir`: مؤثرات صوتية للبريسيت. بوب على كل عبارة، رايزر وووش وثمب عند تغيير المشهد، وستينجر في الختام، وبيت التنفس صامت. مجموعة CC0 مدمجة (54 صوت من Kenney)، أو أصوات مدمجة، أو فولدرك. مقفول افتراضيا.
- اتجرّب: مع أغنية صامتة الصوت الناتج من المؤثرات بس: بوب على كل بيت عبارة وضربات أعلى عند تغيير المشهد وصمت عند التنفس. اختبار بيفشل لو اتحط صوت مش CC0 في الريبو.
- إصلاح: فولدر الإخراج بيتعمل لو مش موجود.
- حدود: مجموعة Kenney مفيهاش ووش ورايزر حقيقيين، فالصوت بسيط. الأصوات الأحسن تتحط في `--sfx-dir` على جهازك بس، مش في الريبو.

---
# v0.22.0

## English
- New `lyric` command: lyric-edit preset (candy style). Beat grid from the song, one phrase per beat, scenes of 4 beats, palette sampled from each photo, hero text styles (plaque, hollow sticker, glow calligraphy), photo treatments (polaroid, circle, diamond, stamp), light streaks, one breather beat, signature outro. Lyrics come from a reviewed text file only, never speech-to-text; a glyph no font has stops the render. See docs/lyric-edit.md and .ar.md.
- Proven: real 7.4 s render from a generated test song and test photos, text stays inside the frame, `verify` passes (duration, size, fps, audio).
- Limits (honest): no person cutout outline, no emoji shower, no star overlay, no notification/wiki cards yet. Test photos were generated shapes, not real photos.
- Study notes (ideas only): a public candy-style edit analysis and Alight Motion tutorials.

## العربية
- أمر جديد `lyric`: بريسيت اللّيريك. شبكة إيقاع من الأغنية، عبارة لكل بيت، مشاهد 4 بيتات، ألوان من كل صورة، ستايلات نص (لوح، حروف مفرغة، خط مضيء)، معالجات صور، خطوط ضوء، بيت تنفس، توقيع في الآخر. الكلمات من ملف مراجَع بس، ومفيش تفريغ صوت، وأي حرف ناقص بيوقّف الرندر.
- اتجرّب: رندر حقيقي 7.4 ثانية من أغنية وصور اختبار مولّدة، النص جوه الإطار، و`verify` عدّى.
- حدود: مفيش قصّ للشخص، ولا مطر إيموجي، ولا نجوم، ولا كروت إشعار لسه. صور الاختبار كانت أشكال مولّدة مش صور حقيقية.

---
# v0.21.2

## English
- `docs/COMMANDS.md`: stable command reference generated from the real parser by `scripts/gen_commands.py`. A test fails if it goes out of date, so the docs cannot drift from the program.
- Windows installer rewritten: finds Python 3.10+ (`python` or `py -3`), stops with a clear red message on any failed step (before, a failed pip step could pass silently), runs `doctor` at the end. Step-by-step guide `docs/windows.md` and `docs/windows.ar.md`.
- Limit (honest): the installer was not run on a real Windows machine (this box is Linux). Syntax and logic were reviewed only.

## العربية
- `docs/COMMANDS.md`: مرجع أوامر ثابت بيتولّد من البرنامج نفسه، وفيه اختبار بيفشل لو المرجع قدم، فالدوكس مبتبعدش عن البرنامج.
- installer ويندوز اتعاد كتابته: بيلاقي Python 3.10+ وبيقف برسالة حمرا واضحة لو خطوة فشلت (قبل كده خطوة pip الفاشلة ممكن تعدّي بصمت) وبيشغّل `doctor` في الآخر. دليل خطوة بخطوة `docs/windows.ar.md`.
- حدود (بصراحة): الـinstaller ما اتجرّبش على ويندوز حقيقي (الجهاز هنا Linux). اتراجع بس منطقيا.

---
# v0.21.1

## English
- `verify`: self-check of a finished render against what you promised: duration, size, fps, audio, loudness, file size. Each check shows property, expected, measured, delta, tolerance. A value that cannot be read fails as `not_measured`, it never passes silently. Exit code 2 on any failure. Also `api.verify(...)`.
- Borrowed ideas (ours own code, MIT public sources, ideas only): ffmpeg-skill "probe first, verify last" and the measured-vs-expected result shape. iArt caption-animation: word-level timing only, readable type and safe-area rules (we already had real word timing, sidecar SRT and safe-area guides; verified, nothing copied).
- Not added yet (candidates from iArt kinetic typography): character/word/line stagger presets, variable-font weight transition, text on a path.

## العربية
- `verify`: فحص ذاتي للفيديو الناتج: المدة والمقاس والـfps والصوت والصوت العالي وحجم الملف. كل فحص بيعرض المطلوب والمقاس والفرق والتسامح. القيمة اللي متقرأتش بتفشل `not_measured` ومبتعدّيش بصمت.
- أفكار مستعارة (كود مننا، مصادر MIT، أفكار بس): من ffmpeg-skill فكرة "قيس الأول وتحقق في الآخر"، ومن iArt قواعد توقيت الكلمة والقراءة والمنطقة الآمنة (عندنا بالفعل توقيت كلمة حقيقي وSRT جانبي ودلائل منطقة آمنة).
- لسه مش مضاف: ستاجر حرف/كلمة/سطر، تحول وزن الخط، نص على مسار.

---
# v0.21.0

## English
- Speed ramps: `python -m o1montage edit in.mp4 -o out.mp4 --seg "0-6@1>4"` eases the speed from 1x to 4x across the clip (smoothstep, 12 slices, audio follows). Plain speed, reverse and freeze are unchanged.
- Realistic human still mode for Blender (work in progress, not a CLI feature yet): SSS skin with pores, particle hair, cornea coat on eyes (fixed: it was never applied), `iris_color`, suit outfits, face-ratio tool `tools/face_ratios.py` (MediaPipe landmarks, local only).
- Limits (honest): the ramp is stepped in 12 slices, not a continuous curve, so a very long clip at an extreme ramp can show slight speed steps. The human still is not at final quality: face not matched yet, hair fade weak.

## العربية
- سرعة متدرجة: `--seg "0-6@1>4"` بتزوّد السرعة من 1x لـ4x بنعومة على طول المقطع، والصوت بيتبع نفس السرعات. السرعة العادية والعكس والتجميد زي ما هم.
- وضع صورة واقعية للشخصية في بلندر (تحت التطوير، لسه مش أمر في الـCLI): بشرة SSS بمسام، شعر، لمعة قرنية للعين (اتصلحت، كانت مش بتتطبّق)، `iris_color`، بدل رسمية، وأداة قياس نسب الوش `tools/face_ratios.py` محلي بس.
- حدود (بصراحة): الرامب على 12 شريحة مش منحنى متصل. الصورة الواقعية لسه مش بالجودة النهائية: الوش لسه مش مطابق والشعر ضعيف.

---
# v0.20.0

## English
- Custom characters: `blender --template character --base male|female --hair ... --outfit casual|suit|hoodie|sport [--outfit-colors "#top,#bottom,#shoes"]`.
- Clothes are built from the body itself: the covered area is copied, pushed out a little (looser on the torso for hoodie and suit), given thickness and a cloth material, and skinned with the same bone weights, so it moves with every animation, no new rig needed. Works on any base and any of the 46 animations.
- Pairs with `--hair`, `--env neon-street`, `--lighting duo`, `--shot closeup`, `--grade cine`.
- Limits (honest): clothes are shells, not tailored garments. No collar, buttons, folds or pockets, so a suit reads as a dark fitted top, not a jacket. Hems are slightly jagged. Faces are the stock stylised face (no custom face yet). Fingers move with the stock rig.

## العربية
- شخصيات مخصصة: `--base` مع `--hair` و`--outfit casual|suit|hoodie|sport` و`--outfit-colors`.
- الهدوم بتتعمل من الجسم نفسه: بنخد نسخة من المنطقة ونوسّعها شوية (أوسع في الجذع للهودي والبدلة) ونديها سُمك وخامة قماش وبنربطها بنفس أوزان العظام، فبتتحرك مع كل الأنيميشن من غير هيكل جديد.
- حدود (بصراحة): الهدوم قشرة مش تفصيل خياطة. مفيش ياقة ولا أزرار ولا ثنيات ولا جيوب، فالبدلة بتبان كتوب غامق مش جاكيت. الحواف مسننة شوية. الوش هو الوش الجاهز.

---
# v0.19.1

## English
- `blender --template character --env neon-street [--sign "01 WORLD|OPEN 24H"]`: procedural night street. Wet reflective road, lit-window buildings on both sides, neon signs (text drawn by our own engine, so Arabic signs are shaped correctly), neon tubes, coloured lights on the character, bloom. Duo lighting is on by default in this environment (`--lighting studio` turns it off).
- Works with `--base`, `--hair`, `--grade cine`, `--move`, `--shot closeup`.
- Limits: draft only so far (about 6 s per frame, 1 core). No volumetric fog (too slow on software GL). Buildings are boxes with lit windows, not detailed architecture. Skin looks overexposed near signs; tune lights in a later release.

## العربية
- `--env neon-street` و `--sign`: شارع ليلي بروسيجورال. أرض مبلولة عاكسة، عمارات بشبابيك منوّرة، لافتات نيون (النص من محركنا فالعربي بيتشكّل صح)، أنابيب نيون، إضاءة ملونة على الشخصية.
- بيشتغل مع `--base` و`--hair` و`--grade cine` و`--shot closeup`.
- حدود: جودة draft بس لحد دلوقتي، مفيش ضباب حجمي، العمارات صناديق بشبابيك مش معمار تفصيلي، البشرة بتطلع مضوّية زيادة جنب اللافتات.

---
# v0.19.0

## English
- Cinematic look for `blender --template character` (all optional, defaults unchanged):
  - `--style clay`: grey diffuse layout look with ambient occlusion.
  - `--lighting duo`: teal key from front-left, orange rim from behind-right, low fill.
  - `--shot closeup`: 70 mm, subject on the left third, shallow depth of field. `--foreground-prop model.glb` puts a blurred object near the lens.
  - `--grade cine`: filmic contrast, teal shadows, warm highlights, vignette (compositor, no LUT files).
  - `--before-after`: renders the clay version and the finished one, then wipes between them.
- New command `before-after A.mp4 B.mp4 -o out.mp4 [--hold --wipe --tail]` works on any two videos of the same shot.
- Idea from a public reference video (look and workflow only, no AI step).
- Limits: stylised low-poly humans, not photoreal. Duo key reads weaker than the rim on skin; tune later. Draft closeup renders about 4 s per frame on 1 core.

## العربية
- شكل سينمائي لقالب الشخصية (كله اختياري والافتراضي زي ما هو):
  - `--style clay`: شكل طين رمادي للتخطيط.
  - `--lighting duo`: إضاءة تركواز من الأمام والشمال وحافة برتقالي من ورا.
  - `--shot closeup`: عدسة 70 مم، الشخص في التلت الشمال، عمق مجال ضحل. `--foreground-prop model.glb` بيحط جسم مغبّش قدام العدسة.
  - `--grade cine`: كونتراست سينمائي، ظلال تركواز، إضاءات دافية، فينييت.
  - `--before-after`: بيرندر نسخة الطين والنسخة النهائية وبيعمل مسح بينهم.
- أمر جديد `before-after A.mp4 B.mp4 -o out.mp4` لأي فيديوهين لنفس اللقطة.
- حدود: شخصيات ستايلايزد مش واقعية. مفتاح التركواز أضعف من الحافة البرتقالي على البشرة.

---
# v0.18.2

## English
- `blender --template character --base male|female --hair Hair_SimpleParted,Hair_Beard --hair-color "#2A1A12"`: rigged hair, beard and buns that follow the animation. Names: Hair_SimpleParted, Hair_Buzzed, Hair_BuzzedFemale, Hair_Buns, Hair_Long, Hair_Beard (comma to combine). The colour also tints the eyebrows.
- Limits: clothes still not wired (base underwear only). Hair is the stock CC0 set.

## العربية
- `--hair` و `--hair-color`: شعر ودقن متوصلين بالهيكل وبيتحركوا مع الأنيميشن. الأسماء: Hair_SimpleParted, Hair_Buzzed, Hair_BuzzedFemale, Hair_Buns, Hair_Long, Hair_Beard (بفاصلة للدمج). اللون بيغيّر الحواجب كمان.
- حدود: الهدوم لسه مش متوصلة (لبس داخلي بس).

---
# v0.18.1

## English
- `blender --template character --base male|female`: a human body (free CC0 Quaternius base characters) with any of the 46 animations. Downloaded once on first use.
- Limits: underwear only, hair and clothes not wired yet. `--mocap` (CMU retarget) still to come.

## العربية
- `--base male|female`: جسم بشري (شخصيات Quaternius المجانية CC0) مع أي حركة من الـ46. بيتنزل مرة واحدة أول استخدام.
- حدود: لبس داخلي بس، الشعر والهدوم لسه مش متوصلة. `--mocap` جاي.

---
# v0.18.0

## English
- `blender --template character`: one rigged CC0 character with any of 46 animations, free studio HDRI light, auto-framed orbit/push/rise camera. `--no-hdri` for plain lights, `--model` for your own rigged glb.
- Limits: faceless mannequin. CMU mocap retarget is not in (arm twist unresolved).

## العربية
- `blender --template character`: شخصية CC0 بحركة من 46 حركة، إضاءة استوديو HDRI مجانية، وكاميرا بإطار تلقائي. `--no-hdri` لإضاءة بسيطة و`--model` لموديل بتاعك.
- حدود: مانيكان من غير وش. ربط موشن CMU لسه مش داخل.

---
# v0.17.1

## English
- `blender --template world --product-model model.glb`: put your own 3D model (glb, gltf, obj) in the scene, auto-scaled and centred on the podium. Character only with `--product none`.
- Limits: tested with one glb (stand-in); large textured models on 2 GB are untested.

## العربية
- `--product-model model.glb`: حط موديل 3D بتاعك (glb/gltf/obj) في المشهد بحجم مضبوط على المنصة. شخصية بس بـ`--product none`.
- حدود: اتجرب بموديل واحد، والموديلات التقيلة على جهاز 2GB لسه مش متجربة.

---
# v0.17.0

## English
- Imaginary world scene: `blender --template world`. Own environment (sky, moon, stars, dunes, mountains, rocks, stage), rigged CC0 character with real mocap animations, full 3D product (bottle, can, jar with true sides), 01 World title standing in the scene, camera dolly. Draft costs about 3 s per frame.
- Limits: faceless mannequin, stylised low-poly environment, one camera move.

## العربية
- مشهد عالم خيالي: `blender --template world`. بيئة كاملة، شخصية CC0 بحركات حقيقية، منتج 3D كامل بأجناب حقيقية، عنوان 01 World جوه المشهد، وحركة كاميرا. الـdraft حوالي 3 ثواني للفريم.
- حدود: مانيكان من غير وش، بيئة بسيطة الأشكال، حركة كاميرا واحدة.

---
# v0.16.0

## English
- Product hero shot: `blender --image product.png --text "..." --move orbit`. Thin card with soft floor reflection and a camera orbit, title above. Free cut-out for plain photos (GrabCut).
- Limits: flat 2.5D card, not a 3D model. Cut-out is weak on busy backgrounds.

## العربية
- لقطة منتج: `blender --image product.png --text "..." --move orbit`. كارت رفيع بانعكاس على الأرض وكاميرا بتلف والعنوان فوق. قص مجاني للصور العادية.
- حدود: كارت مسطح مش موديل 3D. القص ضعيف مع الخلفيات المزدحمة.

---
# v0.15.1

## English
- New `track-text`: a title that sticks to the scene (follows pan, zoom and roll measured with OpenCV), pops in, can sit behind the person (`--behind`), optional 3D title from Blender (`--3d`). Scene cuts end the title.
- Limits: similarity motion only, no full 3D perspective solve.

## العربية
- أمر جديد `track-text`: عنوان بيلزق في المشهد ويتحرك مع حركة الكاميرا، بيظهر بحركة، ممكن يبقى ورا الشخص (`--behind`)، وعنوان Blender ثلاثي الأبعاد اختياري (`--3d`). قطع المشهد بينهي العنوان.
- حدود: حركة بسيطة بس، مش منظور 3D كامل.

---
# v0.15.0

## English
- Blender module: `01world-montage blender --text "01 World|حلقة جديدة" -o title.mp4 --move orbit|push|rise|swing|still --preset draft|standard|final`. 3D title as real geometry with a real camera move. Arabic is shaped by our engine, so it is correct. Needs the free Blender (set `O1_BLENDER`), not bundled.
- Render cost on 1 core / 2 GB: draft about 0.3 s per frame, final (1080x1920) about 10 s per frame.
- Also: editable install fix (setuptools>=64, setup.py).
- Limits: one template so far (title3d). Product hero, character scene and tracked text are planned.

## العربية
- وحدة Blender: أمر `01world-montage blender` لعنوان ثلاثي الأبعاد حقيقي بكاميرا بتتحرك (orbit/push/rise/swing). العربي بيتشكّل بمحركنا فالحروف سليمة. محتاج Blender المجاني (`O1_BLENDER`) وهو مش مدمج.
- تكلفة التصيير (نواة واحدة): draft حوالي 0.3 ثانية للفريم، final حوالي 10 ثواني للفريم.
- كمان: إصلاح التثبيت editable.
- حدود: قالب واحد لسه. قوالب المنتج والشخصية والنص المتتبع جاية.

---
# v0.14.1

## English
- New command `01world-montage join -o out.mp4 --clip "a.mp4|0-3" --clip "b.mp4|2-6|wipe:0.5" --clip "c.mp4|flash"`: joins clips in order, per-clip trim (A-B seconds), transition into each clip (crossfade, slide, wipe, zoom (iris), glitch (pixelate), flash, whip, dip, cut) with its own length, audio crossfades, clips without sound get silence. `--size vertical|square|wide`, `--fit cover|contain`, `--fps`.
- Limits: transitions are ffmpeg ones; no captions here (run `reel` on the joined file, then `edit` to adjust).

## العربية
- أمر جديد `01world-montage join` لدمج كذا مقطع بالترتيب: قص لكل مقطع (A-B بالثواني)، انتقال لكل مقطع (crossfade, slide, wipe, zoom (iris), glitch (pixelate), flash, whip, dip, cut) بمدة مستقلة، دمج صوت سلس، والمقاطع من غير صوت بياخدوا صمت. `--size` و`--fit` و`--fps`.
- حدود: مفيش كابشن هنا (شغّل `reel` على الملف المدموج وبعدين `edit` للتعديل).

---
# v0.14.0

## English
- Anime look and live-action to anime morph: `--anime-look`, `--anime-morph START:DUR`, `--anime-palette`, `--anime-night`. Also in the editor Colour tab. Everything is off by default; default output is unchanged.
- Morph: smear, wavy ink wipe, white speed streaks, shock-ring swish, then flat-colour outlined anime look.
- Limits: filter-based cel look, not painted art. No map-to-city cut. Soft matte edges.

## العربية
- لوك أنمي وتحويل من فيديو حقيقي لأنمي: `--anime-look` و`--anime-morph START:DUR` و`--anime-palette` و`--anime-night`. موجودين في تاب الألوان. كله مقفول افتراضياً والنتيجة الافتراضية زي ما هي.
- التحويل: تمويه، مسحة حبر متموجة، خطوط سرعة بيضا، موجات صدمة، وبعدين لوك أنمي بخطوط وألوان مسطحة.
- حدود: فلتر كرتوني مش رسم يدوي. مفيش انتقال خريطة لمدينة. حواف القص ناعمة.

---
# v0.13.1

## English
- Two Japan looks as built-in LUTs: `--lut anime` (Shinkai-style: saturated, blue-violet shadows, bluer skies) and `--lut fuji` (film photo: lifted blacks, calm colour, cyan-green shadows). Also in the editor Colour tab. Use `--lut-strength` to dial them down.
- Limits: colour only. Glow and film grain are spatial effects and are not in a LUT.

## العربية
- لوكين يابانيين جاهزين كـLUT: `--lut anime` (على طريقة شينكاي: ألوان مشبعة، ظلال بنفسجي-أزرق، سما أزرق أكتر) و`--lut fuji` (تصوير فيلم ياباني: أسود مرفوع، ألوان هادية، ظلال سيان-أخضر). موجودين كمان في تاب الألوان. استخدم `--lut-strength` لتخفيفهم.
- حدود: ألوان بس. التوهج والحبيبات تأثيرات مكانية ومش بتتعمل في LUT.

---
# v0.13.0

## English
- Timeline editing (first P0 chunk): toolbar above the timeline with Undo/Redo, Split at playhead (S), Delete (Del), Move earlier/later (Alt+arrows), Slow x0.5, Speed x2, Reverse, Freeze 1 s. Words, waveform and shot list follow each edit. Edits cut the finished video, so captions stay as rendered.
- New command `01world-montage edit in.mp4 -o out.mp4 --seg A-B[@SPEED][r] ... --seg fT:SEC`.
- Limits: no drag-to-trim yet. "Apply edits & re-render" re-renders from the original and drops timeline edits. Cuts between edited shots are hard cuts.

## العربية
- مونتاج التايم لاين (أول جزء من P0): شريط أدوات فوق التايم لاين: تراجع/إعادة، تقسيم عند المؤشر (S)، حذف (Del)، تقديم/تأخير (Alt+أسهم)، إبطاء x0.5، تسريع x2، عكس، تجميد ثانية. الكلمات والموجة وقائمة اللقطات بتتبع كل تعديل. التعديل بيقص الفيديو الجاهز فالكابشن زي ما اتصيّر.
- أمر جديد `01world-montage edit in.mp4 -o out.mp4 --seg A-B[@SPEED][r] ... --seg fT:SEC`.
- حدود: لسه مفيش قص بسحب الحواف. زرار "Apply edits & re-render" بيعيد التصيير من الأصل وبيمسح تعديلات التايم لاين. القص بين اللقطات المعدلة مباشر.

---
# v0.12.2

## English
- Layout fix: panels keep the same positions in Arabic (Project left, preview centre, Inspector right, like CapCut/Premiere); only the text is right-to-left. Sections start collapsed so the whole list shows. Dock tabs are icon + label on one row, Stickman at the end. Drawer controls spread across the width.
- Gap analysis against CapCut, Premiere, DaVinci and OpenMontage: docs/GAPS.md, folded into the roadmap.

## العربية
- تظبيط التقسيم: اللوحات في نفس الأماكن بالعربي (المشروع شمال، المعاينة في النص، المفتش يمين، زي كاب كات وبريمير) والنص بس هو اللي من اليمين لليسار. الأقسام بتبدأ مقفولة علشان القائمة كلها تظهر. تابات الشريط أيقونة واسم في سطر واحد والستيكمان في الآخر. أدوات الدرج بتتوزع على العرض.
- مقارنة النواقص مع كاب كات وبريمير ودافنشي وOpenMontage: docs/GAPS.md ومتضافة للـROADMAP.

---
# v0.12.1

## English
- Tool dock under the preview (CapCut/Premiere style): tabs Audio, Background, Colour, Text and a highlighted Stickman tab. Click a tab to open its controls in a wide drawer, click again to close. Same controls and defaults as before, just moved.
- Roadmap now sets the plan for a full editing platform (see docs/ROADMAP.md).

## العربية
- شريط أدوات تحت المعاينة (زي كاب كات وبريمير): تابات الصوت، الخلفية، الألوان، النص، وتاب الستيكمان مميز. تضغط على التاب يفتح الأدوات في درج عريض وتضغط تاني يقفل. نفس الأدوات والإعدادات الافتراضية، اتنقلت بس.
- الـROADMAP فيها دلوقتي خطة منصة مونتاج كاملة (docs/ROADMAP.md).

---
# v0.12.0

## English
- Editor sections: Source, Look, Motion, Audio, Background, Text, each in its own collapsible block (AR/EN, RTL).
- Audio section: music mode or your own music file, music level, sound effects on/off, and `--add-audio PATH@START@DB` to mix in your own voice-over or sound (repeatable).
- Background: `--bg remove|color|gradient|blur|image|video` with a free person matte. `--bg-color`, `--bg-color2`, `--bg-image` (image or video), `--bg-blur`. The cut-out is applied to the source before framing, so the blurred fill follows too. Off by default.
- Limit: small selfie model; fine hair and fast hands can flicker. Needs a person facing the camera.

## العربية
- أقسام المحرر: المصدر، اللوك، الحركة، الصوت، الخلفية، النص، كل قسم في صندوق يتفتح ويتقفل (عربي/إنجليزي وRTL).
- قسم الصوت: نوع الموسيقى أو ملف موسيقى بتاعك، مستوى الموسيقى، تشغيل/إيقاف المؤثرات، و`--add-audio PATH@START@DB` علشان تضيف تعليق صوتي أو صوت بتاعك (ينفع أكتر من واحد).
- الخلفية: `--bg remove|color|gradient|blur|image|video` بقص مجاني للشخص. مع `--bg-color` و`--bg-color2` و`--bg-image` (صورة أو فيديو) و`--bg-blur`. القص بيتعمل على المصدر قبل الإطار فالبلور اللي حوالين الفيديو بيتبع الخلفية الجديدة. مقفول افتراضيًا.
- حد: موديل قص صغير، الشعر الناعم وحركة الإيد السريعة ممكن ترعش. محتاج شخص ووشه للكاميرا.

---
# v0.11.0

## English
- Colour LUTs: `--lut teal_orange|warm_film|cool_clean|mono|punch` or `--lut path/to/look.cube` (3D .cube from DaVinci, Premiere, free packs), `--lut-strength 0..1`. Also `lut` in project.yaml, MCP and an editor chip row. Optional, off by default.
- 1D LUTs and broken files give a clear error.

## العربية
- LUT للألوان: `--lut teal_orange|warm_film|cool_clean|mono|punch` أو `--lut path/to/look.cube` (ملف 3D .cube من دافنشي أو بريمير أو باكات مجانية)، و`--lut-strength` من 0 لـ1. وكمان `lut` في project.yaml وMCP وصف أزرار في المحرر. اختياري ومقفول افتراضيًا.
- ملفات 1D أو المعطوبة بتدي رسالة خطأ واضحة.

