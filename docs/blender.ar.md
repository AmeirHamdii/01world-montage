# وحدة Blender (v0.15.0)

Blender برنامج مجاني خارجي. نزّل النسخة المحمولة 3.6+ من https://download.blender.org/release/ واضبط `O1_BLENDER=/path/to/blender` (أو فكّه في `~/blender/`). مش مدمج في الأداة.

    01world-montage blender --text "01 World|حلقة جديدة" -o title.mp4 --move orbit --seconds 3 --preset draft

قالب `title3d`: العنوان مجسم حقيقي بعمق وكاميرا بتتحرك (`orbit` و`push` و`rise` و`swing` و`still`). العربي بيتشكّل بمحركنا مش بـBlender فالحروف سليمة. `|` سطر جديد.

سرعة التصيير على جهاز نواة واحدة: draft سريع (حوالي 0.2-0.3 ثانية للفريم)، final بحجم كامل حوالي 10 ثواني للفريم (عنوان 3 ثواني حوالي 15 دقيقة).
قوالب جاية: منتج بدوران كاميرا، مشهد شخصية (Quaternius CC0)، نص متتبع على فيديو.

## لقطة المنتج (v0.16.0)

    01world-montage blender --image product.png --text "01 World|منتج جديد" -o hero.mp4 --move orbit --preset draft

صورة المنتج بتقف ككارت رفيع بانعكاس ناعم على الأرض والكاميرا بتلف حواليه والعنوان فوقه. الأفضل PNG بخلفية شفافة، ولو صورة عادية بنجرب قص مجاني (بيشتغل مع الخلفيات النضيفة بس). حدود: المنتج كارت مسطح مش موديل 3D حقيقي.

## عالم خيالي (v0.17.0)

    01world-montage blender --template world --text "01 World|عالم جديد" -o world.mp4 --seconds 2 --preset draft

مشهد كامل: سما وقمر ونجوم وكثبان وجبال وصخور ومسرح، شخصية بهيكل حقيقي (مانيكان Quaternius مجاني CC0 بـ46 حركة)، منتج ثلاثي الأبعاد كامل (إزازة/علبة/برطمان بأجناب حقيقية)، عنوان 01 World واقف جوه المشهد، وكاميرا بتتحرك فيه. التكلفة (draft): حوالي 3 ثواني للفريم، يعني 2 ثانية فيديو حوالي 90 ثانية. حدود: المانيكان من غير وش وهدوم، والبيئة بسيطة الأشكال، واستيراد موديل منتج حقيقي لسه جاي.

### موديل 3D بتاعك (v0.17.1)
`--product-model model.glb` (أو .gltf/.obj) بيحط الموديل على المنصة بحجم مناسب في النص ومعاه خاماته. موديلات مجانية CC0: Quaternius وKenney وPoly Pizza (راجع الرخصة). شخصية بس: `--product none`.

## لقطة شخصية (v0.18.0)

    01world-montage blender --template character -o char.mp4 --anim Dance_Loop --move orbit --seconds 3 --preset draft

شخصية بهيكل حقيقي بحركة واحدة، إضاءة استوديو HDRI مجانية CC0، وكاميرا بتلف حواليها بإطار تلقائي. التكلفة (draft): حوالي 2.3 ثانية للفريم. حدود: مانيكان من غير وش وهدوم.


### الشعر (مع `--base` بس)
`--hair Hair_SimpleParted,Hair_Beard --hair-color "#2A1A12"`. الخيارات: Hair_SimpleParted, Hair_Buzzed, Hair_BuzzedFemale, Hair_Buns, Hair_Long, Hair_Beard. الشعر بيتحرك مع الجسم.


### الشكل السينمائي (قالب الشخصية)
`--style clay` و `--lighting duo` و `--shot closeup` و `--foreground-prop model.glb` و `--grade cine` و `--before-after` (بيرندر الطين ثم النهائي وبيعمل مسح بينهم). مستقل: `python -m o1montage before-after A.mp4 B.mp4 -o out.mp4`.


### شارع النيون
`--env neon-street --sign "01 WORLD|OPEN 24H"` (لحد 4 لافتات، العربي شغال). إضاءة duo افتراضياً.


### الهدوم
`--base male --outfit casual|suit|hoodie|sport --outfit-colors "#2F5D6B,#222B3A,#EDEDED"` (التوب، البنطلون، الجزمة). قشرة مربوطة بالجسم وبتتحرك مع الأنيميشن.
