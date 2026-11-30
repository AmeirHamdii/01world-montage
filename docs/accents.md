# Accents and cut rhythm

Three tools for explainer reels. All of them follow word timings, so what appears on screen arrives on the word that names it. None of them zooms, rotates or pulses the picture.

## Word timings
Where they come from: `edit`/`reel` already produce them (from your reviewed transcript aligned to the voice), and `tts` returns them for synthetic voice. For the tools below save them as JSON `[{"w": "...", "start": 0.0, "end": 0.4}]` or as lines `start end word`. Arabic captions never come from raw Whisper: use the reviewed transcript.

## accents: keyword punch and draw-on stroke
```
01world-montage accents reel.mp4 --words words.json --punch براند --punch الهوية -o out.mp4
01world-montage accents reel.mp4 --words words.json --spec examples/accents/accents.yaml -o out.mp4
01world-montage accents reel.mp4 --stroke "3.3:0.30,0.30,0.40,0.14:circle" -o out.mp4
```
- **punch**: one word, large, on a petrol plate in sand with a coral line. Appears on the spoken word (fade and a small rise, no scale), stays until the word ends (at least `min_dur` 0.7 s), fades out. Keys: `word` or `at`, `text` (different text from the spoken word), `nth`, `delay`, `hold`, `min_dur`, `size` (fraction of frame height, default 0.085), `pos` [x, y] fractions.
- **stroke**: a coral hand-drawn mark that draws on in `dur` seconds (default 1.0) around `box` [x, y, w, h] (fractions of the frame), then holds `hold` seconds and fades. `shape`: underline, circle, box, scribble. `dir`: rtl (default) or ltr. Also `color` (brand name or #hex), `width`, `seed`.
- Both stay inside the reel safe area (6% sides, 12% top, 20% bottom). A word that is not in the timings stops the run with a clear error.
- Audio is copied untouched.

## rhythm: where to cut
```
01world-montage rhythm --words words.json                       # proposed cut points
01world-montage rhythm --words words.json --check reel.mp4      # also warn about the existing cuts of a video
```
Cuts land every `--hook-every` s (default 1.5) for the first `--hook-seconds` (6), then every `--body-every` (3). Each cut moves to a phrase start within `--snap` s (0.6) of its target; if none, it lands on a word start and is marked `mid_phrase`. `--check` detects the cuts of a rendered video and warns about shots longer than `--max-shot` (4 s) and cuts far from any phrase start. It proposes; it never edits your video.

## Crowding check (calibrated on a real 720x1280 reel)
```
01world-montage accents reel.mp4 --words w.json --spec a.yaml --check          # report only, nothing rendered
01world-montage accents reel.mp4 --words w.json --spec a.yaml --auto-place -o out.mp4
```
Looks at what is already on screen during each item and reports: closer than 24 px (at 720 wide, scaled for other sizes) to existing content, or outside the 20% to 78% content band. With `--auto-place` a colliding punch word moves to a free spot inside the band when there is one; if none exists it stays put and is reported (`free_center_y: null`). Strokes are never moved: they are meant to touch what they mark. Real numbers: on a dense card reel a punch plate needs `size` 0.04 (about 107 px tall at 720x1280) to fit at all, and often there is no free slot, so put punch words where the layout leaves room or let them replace a caption.
`rhythm --check reel.mp4 --changes` counts new on-screen elements as new visuals, for reels built from animated elements instead of hard cuts.

## Replace the caption pill
```
01world-montage accents reel.mp4 --words w.json --spec a.yaml --replace-caption -o out.mp4
```
A punch word takes the place of the caption pill that is on screen at that word. The plate covers the whole pill from the word until the pill leaves, never goes onto a card or text, keeps 24 px (at 720 wide) from them and stays inside the 20% to 78% band. The word is made as large as the slot allows (up to `size`). If there is no legal place the run fails and renders nothing; with `--check` the exit code is 1. If the pill carries meaning (it is not just a label like "example"), add `keep_caption: true` to that item: the pill stays and the punch word is dropped. Detection is by shape (a wide, short, closed outline), so the tool cannot know whether a pill is a label: you say so with `keep_caption`.

## From an agent (MCP)
`add_accents` (video, items, optional words, check_only, auto_place, replace_caption) and `plan_cuts` (words, optional video to check, changes) expose the same tools. A punch word with no legal place returns an `error` with the report and renders nothing.

## Optional word suggestions
`--auto-punch 3` adds up to three punches from the reviewed word timings. Numbers rank first (including short Arabic-Indic numbers), then longer words. Picks start after 0.8 s and are at least 3 s apart. This is a length/number heuristic, not an understanding of meaning. Inspect the picks with `--check` before rendering; use explicit `--punch` or a spec for editorial choices and meaningful caption pills. Off by default (`0`), no zoom. Normal crowding and caption-replacement rules still apply.
Stroke colours accept a brand colour name or exactly `#RRGGBB`; invalid colours fail before rendering.
