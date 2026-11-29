# دمج المقاطع (v0.14.1)

    01world-montage join -o reel.mp4 --clip "a.mp4|0-3" --clip "b.mp4|2-6|wipe:0.5" --clip "c.mp4|flash"

كل مقطع: `PATH[|A-B][|TRANSITION[:SEC]]`. A-B قص بالثواني. الانتقال هو اللي بيدخل على المقطع ده. الافتراضي crossfade مدة 0.4. بعد كده شغّل `reel` على الملف المدموج مع `--transcript`، وبعدها `edit` للتعديل.
