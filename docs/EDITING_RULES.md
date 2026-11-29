# Editing rules (EN) / قواعد المونتاج (AR below)

These rules drive the defaults of `01world-montage` and the editing agent. They come from
(1) measuring professionally edited Arabic explainers and creator reels (timing, scale and colour numbers only), and
(2) well-known editing practice. Measurements are ours; nothing is copied from anyone's footage.

## Measured: a pro Arabic explainer (28.7 min, 720p, scene detection on the first 400 s)
- 63 hard cuts in 400 s, about one cut per 6.3 s overall.
- Median shot 2.2 s, fastest 10% under 1.0 s, slowest 10% over 17 s: talking head runs long, archive/b-roll runs fast.
- Nearly every change is a hard cut. Zooms are slow and small, and the layout is stable.

## Rules the tool follows
1. **Cut on meaning.** Cut at phrase ends, never mid-word. Beat-snapping is secondary to speech.
2. **Vary shot length.** Mix 1 to 2 s b-roll with longer holds. Do not cut at a metronome rate (pacing `balanced`, or `relaxed` for explainers).
3. **Hard cuts by default.** Transitions `pro`: hard cuts, with a tiny settle on one in four. Whips, glitches and flashes are accents for hype content, not a default.
4. **Zoom is opt-in, never automatic.** Default `none` in every look. Decide per video from the person and how they speak: use `contextual` when there are clear emphasis moments (numbers, key phrases, a louder delivery). It adds no camera moves, only a small punch-in (about 4%, decaying over 0.9 s) on those words, at most one every 3 s. `gentle`, `smooth`, `creator` and the rest exist only for when the user asks for camera motion. Face zoom is not a style by default.
5. **Never upscale a small source hard.** A 720p frame cropped to 9:16 is a 2.7x upscale and looks soft. `reframe_mode auto` keeps the whole frame at full width (sharp, only downscaled) on a soft backdrop when the source is small, and fills the screen only when the source is big enough (under 1.3x upscale).
6. **J and L cuts.** Let the next shot's audio start slightly before the picture (J) or the last shot's audio run over the cut (L). The voice track is continuous and we cut picture over it, so speech never breaks at a visual cut.
7. **Cutaways are 1 to 3 s** and start on a noun in the sentence they illustrate. Cut back to the speaker before the thought ends.
8. **Captions.** 2 to 4 words at a time, on screen at least 0.35 s, in sync with speech within 80 ms, in the safe zone (not under the platform UI). No unreviewed Arabic.
9. **Audio.** Voice first: -14 LUFS output, music 17 dB under the voice and ducked while speaking, true peak under -1 dB, silences over 0.35 s trimmed, 6 ms fades at every cut to avoid clicks.
10. **Progress bar** is a full-width rectangle that fills from first to last frame. Optional.

## Measured: Arabic creator reels (7 public reels)
Tool: `01world-montage analyze video.mp4`. Talking-head reels, vertical, 18 to 37 s.
- Shot length on talking-head reels: median about 2.7 to 3.4 s between hard cuts. Motion-graphic parts cut much faster (0.2 to 0.5 s), which is why the whole-reel average looks like a cut every 1 to 1.4 s.
- Zoom: the face grows by 1.35x to 2x inside a take. Typical move is an eased push-in of about 30% over 1.5 s, a hold of 2 to 3 s, then a hard cut that resets the scale. Not a constant crawl.
- Captions: 1 to 3 words at a time, about 3 words per second, big glowing neon words (white core, purple and magenta glow, one active word in hot magenta), mid-lower third, with emoji or icon stickers on key nouns.
- Look: dark purple stage with a blurred background, bright subject, red and white accents, simple label bars.
- Audio: -13 to -15 LUFS on edited versions (some raw exports sit at -19). Peaks at about 0 dBFS, which risks clipping, so we keep -1 dB.
- Property ad (map explainer): continuous camera moves instead of cuts, labels that draw in, numbers that pop large, a row of icons at the end, a teal tint grade.
- Showcase reels (before and after) use a side-by-side or phone-frame layout on a neon stage.

Note: the measured creator reels do use push-ins, but the decision is to keep zoom optional. Turned into the selectable look `neon-creator` (`--look neon-creator`): fast pacing (about 2.5 s shots), no zoom by default (zoom is opt-in, see rule 4), hard cuts, `neon` captions. `pro-clean` is the calm alternative.
Not copied from anyone: stickers, branded stages and logos. Only measured timing, scale and colour ideas.

## قواعد المونتاج (عربي)
1. القطع عند نهاية الجملة، مش في نص الكلمة.
2. نوّع طول اللقطات: لقطات مساعدة قصيرة (1 إلى 2 ثانية) مع لقطات أطول للمتكلم.
3. القطع المباشر هو الأساس. المؤثرات (whip, glitch, flash) للمحتوى السريع بس.
4. الزوم اختياري ومش تلقائي: الافتراضي `none` في كل اللوكات. بنقرر لكل فيديو حسب الشخص وطريقة كلامه، و`contextual` بيضيف ضغطة صغيرة (حوالي 4%) على الكلمات المهمة وارتفاع الطاقة بس، من غير حركة كاميرا.
5. ما نكبّرش مصدر صغير بقوة. لو الفيديو 720p نعرض الكادر كله بعرض كامل وحاد على خلفية ضبابية (`reframe_mode fit`).
6. قطع J وL: الصوت متصل والصورة بتتغير فوقه.
7. اللقطات المساعدة من 1 إلى 3 ثواني وتبدأ على الاسم اللي بتشرحه.
8. الكابشن 2 إلى 4 كلمات، متزامن مع الصوت، في المنطقة الآمنة، وبعد مراجعة النص العربي.
9. الصوت: -14 LUFS، الموسيقى تحت الصوت بـ 17 dB وبتنزل وقت الكلام، وإزالة الصمت الطويل.
10. شريط التقدم مستطيل بعرض الشاشة كلها، بيملى من أول فريم لآخر فريم، واختياري.

11. لوك `neon-creator` (من دراسة 7 فيديوهات مرجعية): لقطات حوالي 2.5 ثانية، زوم تدريجي لحد 1.3 مرة ثم ثبات ثم قطع مباشر، كابشن نيون متوهج 1 إلى 3 كلمات، -14 LUFS. الأمر `01world-montage analyze` بيقيس أي فيديو مرجعي.
