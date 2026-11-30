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
- Limits (honest): automatic person cutout is not included (transparent cutouts can be supplied), no emoji shower, no star overlay, no notification or wiki cards. Beat detection is automatic and can be off on weak songs: pass `--bpm`. Songs you do not own are for private study only.

## Sound effects (optional)
`--sfx` adds: a pop on every phrase, then on each scene change a riser that ends on the change, a whoosh just before it and a thump on it, and a stinger on the outro. The breather beat stays silent. Off by default.
- Default set: 54 CC0 sounds from Kenney, bundled in `assets/sfx/` (free for any use). Built-in procedural sounds fill any role with no file.
- Your own library: `--sfx-dir folder/`. Roles come from file and folder names (`whoosh`, `swoosh`, `click`, `pop`, `thump`, `impact`, `riser`, `jingle`, `stinger`). `--sfx-db` sets the level (default -3).
- Licence rule: only CC0 sounds belong in this repo. Sounds that allow use inside finished videos only (for example Mixkit) must stay on your machine and be passed with `--sfx-dir`. Never commit them.

## Static framing (v0.26.6)
No automatic photo drift or rotation, no text scale pop and no outro zoom. Photos and text use fixed size and position while on screen; the signature only fades in. Phrase and scene changes remain cuts. This fixes the earlier preset to follow the no-zoom rule.

## Supplied cutout outline (optional)
`--photo-treatment cutout` uses transparent RGBA PNGs instead of the rotating masked-photo treatments. It trims transparent padding, fits the subject and adds a white outline. No person detector, model download or background-removal guess. Every photo must contain visible pixels and transparency; opaque photos fail. Default `auto` stays unchanged. `make_lyric` exposes this through MCP with audio, lyrics, photos, output, optional bpm and photo_treatment. The editor UI has not changed.
