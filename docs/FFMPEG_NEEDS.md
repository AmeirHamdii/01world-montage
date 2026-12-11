# What the editor asks ffmpeg for

Read out of the code on 11 Dec 2026, before considering a smaller ffmpeg build. Every line names where it is used.

## Encoders
- **libx264** — every video render and export (17 call sites: `timeline_render.build`, `api.reel`, `edl`, `join`, `beforeafter`, `stickman`, …).
- **aac** — every render that keeps sound (12 call sites), always at 48 kHz stereo.
- **libvpx-vp9** — one path (`stickman` WebM export).
- **gif / mp4 / mov / png stills** — `stickman`, `thumbnail`, `cards`, contact sheets.

## Filters
`scale`, `pad`, `setsar`, `fps`, `format`, `trim`, `setpts`, `zoompan`, `geq`, `lutrgb`, `colorchannelmixer`,
`huesaturation`, `eq`, `colorbalance`, `xfade`, `fade`, `overlay`, `amix`, `atempo`, `afade`, `adelay`,
`aformat`, `afftdn`, `loudnorm`, `ebur128`, `blackdetect`, `drawtext` (captions), `subtitles` (burned SRT),
`showwavespic`/`waveform` (audio views), `unsharp`, `gblur`, `crop`.

**Not used, checked in the code on 11 Dec 2026:** `drawtext` and `subtitles`. Captions are drawn with PIL and
overlaid, so a build without `drawtext` is fine for that.

## Muxers and demuxers
`mp4`, `mov`, `matroska` (WebM), `gif`, `image2` (PNG stills), `wav`, `null` (measurement runs).

## Reading
Every source is read with `ffmpeg -i` (no ffprobe): duration and size are parsed from the banner, so the build must
print `Duration:` and `Stream … Video:` lines as usual.

## What a smaller build must keep
libx264, aac, libvpx-vp9, gif, png, mp4/mov/webm muxers, and every filter above. Anything missing from that list is
acceptable to lose; anything on it is not.

## Tried a smaller ffmpeg: rejected

`ffmpeg 7.0.2` static from johnvansickle.com is 80 MB instead of 172 MB and has every encoder and filter above
(no `drawtext`, which the code does not use). It rendered a 3-second H.264 + AAC clip identically: same duration
(3.00 s), same 90 frames, same codecs, same size (2.72 MB), same loudness (−15.8 LUFS), and a pixel comparison of a
frame gave a mean difference of **0.0**.

But `scripts/check_audio_mixer.py` failed with it, twice: the delivery loudness came back unmeasured and the fader
check failed, while the same script passes with the bundled build. The loudness measurement is the −14 LUFS gate, so
this is not a cosmetic difference. **The smaller build was not adopted**; the app keeps the ffmpeg that imageio-ffmpeg
ships. `packaging/build.py --ffmpeg PATH` stays available for a future build that measures clean.
