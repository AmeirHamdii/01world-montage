# Audio and background

Both are optional. Defaults are unchanged (no background change, music auto, effects on).

## Audio
- `--music auto|none|hype|chill|cinematic|PATH` picks the music bed. `--music-db` sets its level (default -17).
- Sound effects stay on unless you turn the switch off in the editor (`sfx: false` in project.yaml).
- `--add-audio PATH@START@DB` mixes in your own file (voice-over, effect, music). START is seconds (default 0), DB is gain (default -6). Repeat the flag for several sounds. Video files work too: their audio is used.

## Background (free person matte)
`--bg remove|color|gradient|blur|image|video`
- `remove`: the person on a flat colour (default green `--bg-color #00B140` is a good key colour). MP4 has no transparency.
- `color`, `gradient` (`--bg-color`, `--bg-color2`), `blur` (`--bg-blur`), `image` / `video` (`--bg-image FILE`, covers the frame).
- The cut-out runs on the source before framing, so the blurred fill follows the new background.
- Limits: small selfie model. It needs a person facing the camera. Fine hair and fast hands can flicker. Check the preview before publishing.
