# ستوديو: مشاهد من طبقات وكاميرا افتراضية

صور مسطحة (PNG بشفافية أو JPG) بتتحط على أعماق مختلفة وكاميرا بتتحرك، فالطبقات القريبة بتتحرك أكتر من البعيدة (باراليكس). على المعالج بس (numpy + OpenCV)، من غير محرك 3D ومن غير تسطيب إضافي. وهي ثابتة المشهد بيطلع زي ما رتبته بالظبط.

```
01world-montage studio --demo --size preview --camera orbit -o demo.mp4
01world-montage studio --layers bg.jpg phone.png card.png sticker.png --camera dolly-in --duration 6 -o scene.mp4
01world-montage studio --spec scene.yaml -o scene.mp4
01world-montage studio --spec scene.yaml --still 2.5 -o frame.png     # فريم واحد تشوف بيه الشكل
01world-montage studio --list                                         # الكاميرات والمقاسات
```

## الطبقات
`--layers`: أول صورة هي الخلفية (بعيدة وبتملا الكادر) والباقي بيتوزع من البعيد للقريب. للتحكم الكامل استخدم ملف مشهد (YAML أو JSON)، شوف [examples/studio/scene.yaml](../examples/studio/scene.yaml) وأول ملف `o1montage/studio.py`. لكل طبقة: `image`، `z` (0 قريب و1 بعيد)، `x`/`y` (نسبة من الكادر من المنتصف)، `width` (نسبة من عرض الكادر)، `fit: cover`، `rot`، `opacity`، `scale`، `cutout: true` (بيقص الشخص من الصورة بـMediaPipe، اختياري).

## الكاميرات (`--camera` و`--strength`)
`dolly-in`، `dolly-out`، `lateral-track`، `push-through` (بتعدي من الطبقات القريبة)، `orbit`، `crane`، `handheld` (اهتزاز ناعم)، `rack-focus` (الفوكس بيتنقل من القريب للبعيد والطبقات الخارج فوكس بتتغبّش)، `snap-assemble`، `pull-back-reveal`، `static`.

## هوك التجميع (snap-assemble)
`--snap-at 2.2` (أو `snap: {at, dur, flash}`): الطبقات بتطفو متبعثرة ومايلة وبعدين تنزل مكانها بارتداد صغير وومضة قصيرة. بيشتغل مع أي كاميرا. مقفول افتراضيا.

## الجو العام
`--fog` (الطبقات البعيدة بتدوب في لون الضباب)، `--light` (وهج دافي ناعم)، `--grain`، `--vignette`، كلهم من 0 لـ1. الافتراضي 0 (مقفول).

## مقاسات التصدير (`--size`)
`vertical` 1080x1920، `square` 1080x1080، `wide` 1920x1080، `preview` 540x960، أو `WxH`. نفس ملف المشهد بيتصدّر بكل المقاسات.

## البامبر والعلامة المائية
`--bumper ملف` (صورة أو فيديو) بيتضاف في الآخر بتلاشي قصير، و`--bumper-sec` للمدة. `--watermark logo.png --wm-pos br --wm-opacity 0.85` بيحط PNG في ركن طول الفيديو.

## حدود (بصراحة)
- مفيش صوت بيتضاف: ركّبه بعدين (`reel` أو `join` أو المحرر).
- الطبقات مسطحة، فالحركات الكبيرة بتبين التسطيح. خلي قوة orbit وdolly معتدلة أو ارفعها قصدا.
- طبقات الديمو مرسومة بالأداة (أشكال). استخدم طبقاتك للشغل الحقيقي. القص (`cutout`) محتاج موديل MediaPipe (بينزل أول مرة).
- زمن الريندر بيزيد مع المقاس وعدد الطبقات.

## طبقات النص (v0.24)
الطبقة اللي فيها `text` بدل `image` بتتحول لطبقة صغيرة لكل كلمة، فالكلمات بتدخل واحدة ورا التانية (`stagger`). الكلمات العربي بتترتب من اليمين لليسار (أول كلمة هي الأيمن). النص بيجي من ملف المشهد: اكتب فيه النص المراجع، مش من التفريغ الصوتي الخام أبدا. أي حرف الخط ماعندوش بيترفض مع قايمة الحروف، ومفيش حاجة بتترسم غلط.
```yaml
layers:
  - {text: "فكرتك تستاهل تبقى براند", y: -0.36, size: 0.085, color: "#F7F2E7", enter: {preset: rise, at: 0.4}, stagger: 0.12, fixed: true, until: 5.2}
```
المفاتيح: `font` (الافتراضي NotoKufiArabic-Black) و`size` (نسبة من عرض الكادر) و`color` و`stroke` و`width` (التفاف السطر) و`x`/`y` و`z`.

## توقيت وحركات دخول وكيفريمز وطبقات ثابتة (أي طبقة)
- `enter`: `fade rise drop pop slide-left slide-right zoom` (أو `{preset, at, dur}`). `at` = وقت الظهور و`until` = وقت التلاشي.
- `path`: كيفريمز `[{t: 0, x: -0.2}, {t: 2, x: 0.2, scale: 1.2, rot: 5, opacity: 1}]`. القيم بتتحرك بنعومة بين المفاتيح، وأي حقل مش مكتوب بيفضل زي ما هو.
- `fixed: true`: ما بتتأثرش بالكاميرا (عنوان ثابت والمشهد بيتحرك).
- مثال: [examples/studio/ad.yaml](../examples/studio/ad.yaml): `01world-montage studio --demo --spec examples/studio/ad.yaml -o ad.mp4`.
