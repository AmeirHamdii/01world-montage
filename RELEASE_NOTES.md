# v0.23.0

## English
- New `studio` command (layered scenes): 2-8 flat layers placed in depth, moved by a virtual camera (parallax). 10 camera moves: dolly-in/out, lateral-track, push-through, orbit, crane, handheld, rack-focus, snap-assemble, pull-back-reveal. Optional fog, light, grain, vignette. Snap-assemble hook (layers fly in scattered, then snap into place). Export presets vertical/square/wide/preview or WxH. Bumper slot (image or video) and PNG watermark. Spec file (YAML/JSON), `--layers` quick mode, `--demo`, `--still`. Optional person cutout via MediaPipe.
- Everything is off by default and nothing existing changed. Docs: docs/studio.md, docs/studio.ar.md.
- Proven: test covers every camera (moves, deterministic, first frame equals the authored layout for dolly/push), parallax, snap, presets, bumper, watermark, MP4 verify. Limits: no audio, flat layers, demo drawn by the tool; own code (no third-party style files).

## العربية
- أمر جديد `studio` (مشاهد من طبقات): من 2 لـ8 طبقات مسطحة على أعماق مختلفة وكاميرا افتراضية (باراليكس). 10 حركات كاميرا: dolly-in/out وlateral-track وpush-through وorbit وcrane وhandheld وrack-focus وsnap-assemble وpull-back-reveal. ضباب وإضاءة وجرين وفينييت اختياريين. هوك التجميع (الطبقات تيجي متبعثرة وبعدين تنزل مكانها). مقاسات تصدير vertical/square/wide/preview أو WxH. مكان للبامبر (صورة أو فيديو) وعلامة مائية PNG. ملف مشهد (YAML/JSON) ووضع سريع `--layers` و`--demo` و`--still`. قص شخص اختياري بـMediaPipe.
- كله مقفول افتراضيا ومفيش حاجة قديمة اتغيرت. الشرح: docs/studio.md وdocs/studio.ar.md.
- اتثبت: اختبار لكل الكاميرات (بتتحرك، ثابتة النتيجة، وأول فريم زي التصميم في dolly/push)، والباراليكس، والتجميع، والمقاسات، والبامبر، والعلامة، وفحص الـMP4. حدود: مفيش صوت، والطبقات مسطحة، والديمو مرسوم بالأداة؛ كود مكتوب من الصفر (من غير ملفات ستايل لحد).

---
