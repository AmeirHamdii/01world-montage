# v0.24.0

## English
- `studio`: text layers (Arabic words enter one after another, right to left, with a glyph check), enter animations (fade, rise, drop, pop, slide, zoom), show/hide times, per-layer keyframes (x, y, scale, rotation, opacity), fixed layers that ignore the camera. `--demo` now puts the demo layers behind the layers of a `--spec` file. Everything is optional, scenes without these keys render exactly as before.
- Proven: test covers word stagger and RTL order, invisible before the enter time, fixed vs moving text, fade-out, keyframes, refusal of missing glyphs and unknown presets. Limits: text is flat (no 3D extrusion in studio yet), no per-letter animation yet.

## العربية
- `studio`: طبقات نص (الكلمات العربي بتدخل واحدة ورا التانية من اليمين لليسار مع فحص الحروف)، وحركات دخول (fade وrise وdrop وpop وslide وzoom)، وأوقات ظهور واختفاء، وكيفريمز لكل طبقة (x وy وscale وrotation وopacity)، وطبقات ثابتة ما بتتأثرش بالكاميرا. `--demo` بيحط طبقات الديمو ورا طبقات ملف `--spec`. كله اختياري، والمشاهد من غير المفاتيح دي بتتريندر زي ما كانت.
- اتثبت: اختبار لتتابع الكلمات والترتيب RTL، وإنها مش ظاهرة قبل وقت الدخول، والثابت مقابل المتحرك، والتلاشي، والكيفريمز، ورفض الحروف الناقصة والـpreset الغلط. حدود: النص مسطح (مفيش بروز 3D في studio لسه) ومفيش حركة لكل حرف لسه.

---
