# Lyric-edit preset (candy style)

A beat-grid lyric video from a reviewed lyric file, photos and a song.

```
python -m o1montage lyric song.mp3 --lyrics lyrics.txt --photos photos/ -o out.mp4 [--size 1080x1080] [--fps 30] [--bpm 112] [--handle @01worldagency] [--scene-beats 4] [--intro-beats 0] [--seed 3]
```

- `lyrics.txt`: one phrase per line, `#` lines are notes. Write and review it yourself. The tool never uses speech-to-text for lyrics. A character missing from the fonts stops the render with a clear error.
- Tempo is detected from the song, or set with `--bpm`. Phrase i lands on beat i. A scene is `--scene-beats` beats (default 4).
- Each scene gets: a palette sampled from its photo, a background (halftone, stripes or focus lines), one hero text style (plaque, hollow sticker, glow calligraphy), one photo treatment (polaroid card, circle, diamond, stamp edge), and light streaks on top.
- After the last phrase: one empty breather beat, then a signature outro on black with `--handle`.
- Max two fonts: Noto Kufi Arabic Black and Aref Ruqaa.
- The result prints bpm, beats used, duration. Check the file with `verify`.
- Limits (honest): v1 has no cutout outline (photos are masked shapes, not the person), no emoji shower, no star overlay, no notification or wiki cards. Beat detection is automatic and can be off on weak songs: pass `--bpm`. Songs you do not own are for private study only.
