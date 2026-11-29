# أنيميشن الستيكمان

اعمل ستيكمان من نص عادي، وصدّره شفاف (overlay) أو GIF أو MP4، أو ركّبه مباشرة على الفيديو بتاعك.

## بداية سريعة
```
python -m o1montage stickman 'walk 2, happy wave 1.5 say "أهلاً", jump, dance 2' -o hero.mp4
python -m o1montage stickman 'يمشي 3, يحتفل 2' -o overlay.webm          # شفاف
python -m o1montage stickman 'walk 3 right, wave 2 say "Hi!"' --video reel.mp4 -o reel-stk.mp4 --size 0.5 --x 0.15
python -m o1montage stickman --list                                       # كل الحركات
```

## الأوامر
افصل بينها بفاصلة. كل أمر: `حركة [ثواني] [left|right] [تعبير] [say "نص"]`.
- الحركات: walk, run, jump, wave, dance, punch, kick, celebrate, sit, bow, think, clap, point, shrug, fall. وبالعربي (يمشي، يجري، يقفز، يرقص...).
- التعبيرات: happy, sad, angry, surprised, neutral.
- `say "نص"` بيظهر فقاعة كلام. العربي بيتشكّل صح.
- الشكل بيلف لوحده عند حدود الكادر.

## الخيارات
`--style classic|bold|friendly|neon` و`--color` و`--expression` و`--ratio vertical|square|wide` و`--scale` و`--fps` و`--bg` و`--onion N` (ظلال الإطارات) و`--sheet file.png` (لوحة صور عشان تراجع الحركة)، وللتركيب على فيديو: `--video` و`--x` و`--ground` و`--size` و`--start` و`--no-loop`.

## مكانه
- المحرر: التاب التالت "ستيكمان" (عربي وإنجليزي).
- أداة MCP: `make_stickman`.
- الـ agent: الخطة ممكن تحمل حقل اختياري `stickman` بيتركّب بعد ما الريل يعدّي QA.

## ملاحظات
مرسوم بالكود بتاعنا، من غير ملفات جاهزة أو تراخيص. الفكرة (أوامر نصية وهيكل مفاصل وonion skin وفقاعات كلام) مأخوذة من أدوات عامة مشابهة (أفكار بس من غير نسخ كود). الأنبياء والرموز الدينية ممنوع تظهر.

الستيكمان مش إجباري أبدًا ومقفول افتراضيًا في كل مكان: الريلز والمحرر وأمر `reel` والـ agent مش بيضيفوا حاجة إلا لو انت طلبت.
