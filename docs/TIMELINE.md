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
- Not done yet: UI, proxies, effects, colour. See the plan.

## العربية
`o1montage.timeline` مستند تايم لاين ببايثون عادي. اختياري: ولا أمر موجود بيستخدمه والافتراضي ما اتغيرش.
- التعديلات: add_clip (insert / overwrite / place)، split، delete (ripple)، move، trim (عادي / ripple)، roll، slip، slide، set_speed، add_marker، snap.
- كل تعديل بيتفحص، وغير الصالح بيتراجع. السجل بيحتفظ بـ200 خطوة.
- الملفات في `<work>/timelines/`: `NAME.o1t.json` وملف الحفظ التلقائي وحتى 10 نسخ. `recover()` بترجّع الحفظ التلقائي بس لو أحدث من الملف المحفوظ.
- لسه: الواجهة، Proxy، التأثيرات، اللون. شوف الخطة.
