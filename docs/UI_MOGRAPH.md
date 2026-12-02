# UI mograph / ui-mograph

`python -m o1montage ui-mograph spec.json -o reel.mp4 [--audio track.mp3]`

Fake screens drawn in code. The camera dives into a target of one scene and the dive becomes the next scene. No external assets.

- Kinds: desktop, search, files, code, headline, map, end. `beats` is the scene length.
- `bpm` and `offset` set the beat map. With `--audio` the beats are estimated from your own track.
- `fixed_grid: true` keeps the spec bpm/offset even when `--audio` is given (use it when you measured the phase yourself).
- `pulse` (0 to 0.08, default 0) is an explicit small push toward each beat, landing 60 ms before it.
- `land_on` makes the last key of a typed search land on that second.
- Arabic text must be reviewed text. Mixed Arabic/Latin labels and ASCII punctuation inside Arabic labels are rejected.
- Writes `reel.beats.json` next to the video.

Limits: procedural drawings, not live footage.

---

# UI mograph (عربي)

يرسم شاشات وهمية بالكود، والكاميرا بتنزل جوّه عنصر في المشهد وده بيبقى المشهد اللي بعده. من غير أي ملفات خارجية.
`pulse` الافتراضي صفر، ونبضة الإيقاع بتتفعل بس لو اخترتها. النص العربي لازم يكون مراجَع.
