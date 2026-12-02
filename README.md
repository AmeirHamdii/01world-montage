# 01world-montage

**English** · [العربية](README.ar.md)

Raw video in, publish-ready Arabic reel out, in one command. Also: idea or script in, finished video out.
Free tools only (ffmpeg, Python, Pillow, OpenCV, faster-whisper, edge-tts, MediaPipe, Wikimedia/Openverse stock). Made for Windows, Linux and macOS; tested on Linux only (see Status).

```
01world-montage reel raw.mp4 --style hormozi --transcript "النص الصحيح" --hook "عنوان" --cta "تابعنا"
01world-montage story --idea "ليه المشروع محتاج هوية؟"         # or: story script.txt
01world-montage qa out.mp4                                      # gate + contact sheet
01world-montage mcp                                             # MCP server (see docs/mcp.md)
```

## Status (read this first)
| Part | Status |
|---|---|
| Linux | Tested: 90+ automated tests pass, real renders checked by eye and by `verify`. |
| macOS | Not tested. Expected to work (same Python packages). |
| Windows | **Not tested on a real Windows machine yet.** The installer and the guide ([docs/windows.md](docs/windows.md)) were written and reviewed, not run. If a step fails, open an issue with the red `FAILED` line. |
| Blender 3D scenes (`blender`, `--template human`) | Optional and experimental. Needs Blender (free). The realistic human is work in progress. |
| Licence | MIT for the code ([LICENSE](LICENSE)). Bundled sounds are CC0 (Kenney), fonts are SIL OFL. |

Free tools only. Nothing is uploaded anywhere: everything runs on your machine.

## Install
- Linux/macOS: `./install.sh` then `./01world-montage doctor`
- Windows (step by step: [docs/windows.md](docs/windows.md), [AR](docs/windows.ar.md); all commands: [docs/COMMANDS.md](docs/COMMANDS.md)): `powershell -ExecutionPolicy Bypass -File install.ps1` then `.\01world-montage.cmd doctor`
- Needs Python 3.10+ (the Windows installer checks this and says what to do if it is missing). ffmpeg comes bundled (imageio-ffmpeg). Arabic letter joining needs Pillow with raqm (included in Windows/macOS wheels; on Linux `apt install libraqm0` if doctor complains).

## What it does
| Feature | How |
|---|---|
| Layered scenes (studio) | 2-8 flat layers in depth, 10 camera moves (dolly, orbit, push-through, rack focus, snap-assemble...), fog/light/grain, vertical/square/wide export, bumper and watermark. `01world-montage studio --demo -o demo.mp4`, see [docs/studio.md](docs/studio.md), [AR](docs/studio.ar.md) |
| Reel accents and rhythm | keyword punch on the spoken word, hand-drawn draw-on strokes, cut points on phrase starts with long-shot warnings. No zoom. `01world-montage accents reel.mp4 --words w.json --punch word -o out.mp4`, see [docs/accents.md](docs/accents.md), [AR](docs/accents.ar.md) |
| Cut on the beat | Silence removal, shots snapped to the beat grid of the music (synthesised, or estimated from your track), jump cuts kept at pauses |
| Varied zoom | Six zoom moves (push, punch, pull, wide, tight, drift), never the same twice in a row, plus a punch-in on numbers and emphasis words, face-aware reframe to 9:16 |
| Sound effects | Whoosh on cuts, pop on emphasis, impact on the hook, riser and ding before the end card. All synthesised, no downloads |
| 7 Arabic caption styles | `hormozi mrbeast behind podcast cinematic motion3d numbers`. Word-timed, RTL, HarfBuzz shaping, Latin/%/punctuation fallback font. `01world-montage preview-styles` renders all seven |
| Motion graphics + 3D | Kinetic text, counting numbers, bar charts, check lists, logo line draw, extruded 3D text, rotating cube/torus/octahedron, glitch/whip/zoom/wipe transitions |
| Stock library | Local `library/` first, then Wikimedia Commons and Openverse (free licences, credits written to `.credits.txt`). Arabic keyword table in `o1montage/stock.py`, extend in `library/keywords.yaml` |
| Voiceover | Egyptian, Saudi, Emirati and English neural voices (edge-tts, needs internet), polished with EQ and compression |
| Story mode | Idea or script to scenes: voice, visuals, captions, music, transitions, brand outro |
| Extras not asked for | QA gate with contact sheet (loudness, peak, black/frozen frames, glyph coverage), SRT export, thumbnail maker, platform presets, brand kit (`brand.yaml`), batch mode, music ducking under voice, -14 LUFS normalisation, denoise, doctor command, MCP server |

## Known limits (read before publishing)
- **Arabic speech recognition is the weak spot.** In a QA test, local Whisper `small` got about 60% of words wrong on clean Egyptian Arabic. So for Arabic: (1) `--whisper auto` (the default) uses the bigger `medium` model when the machine has about 2.5 GB of free RAM, otherwise `small` with a warning; (2) when you give no `--transcript` and no `--words-json`, the reel does **not** render. It writes `<output>.review.srt` and `<output>.review.words.json`, prints a warning and exits with code 3 (MCP: `status: needs_review`). Read the text, fix the words in the JSON (keep start/end), and run again with `--words-json <output>.review.words.json` (or pass `--transcript`). `--confirm-captions` skips the review and burns the machine text as is; use it only when you will read the result before publishing. Even `medium` is not proven accurate on dialect; never publish captions you have not read.
- `--idea` without an LLM writes a generic frame. Write the script yourself or set `O1M_LLM_URL/KEY/MODEL`.
- Stock from Wikimedia is free but not always pretty. Check the contact sheet; drop better files into `library/`.
- Voiceover uses Microsoft's free Edge voices through `edge-tts` (unofficial endpoint, internet needed). Swap the engine in `o1montage/tts.py` if that ever stops working.
- 1080x1920 renders at roughly 1 to 2x real time on one CPU core.
- Run `pytest` before changing things: `python -m pytest -q tests`.

Fonts: Noto (SIL OFL), see fonts/LICENSE-OFL.txt. Stock credits are written next to every output.

## Edit looks and quality
Pick them per run (`--pacing`, `--zoom-style`, `--transitions`, `--quality`), in `brand.yaml`, or as MCP parameters.

| Option | Values |
|---|---|
| pacing (cut speed) | relaxed, balanced, fast, hyper |
| zoom-style | smooth, punchy, cinematic, dynamic, none |
| transitions | mixed, smooth (settle + soft blur), energetic (whip, glitch, flash), clean (gentle settle), cut |
| quality | draft (half resolution, fast), standard, high (CRF 15, slow encode) |

## Long video to reels, looks, stickers
- `01world-montage highlights long.mp4 --count 5 --look neon-creator` finds the best moments and cuts each into a reel. For Arabic pass a reviewed `--words-json`.
- `--look neon-creator` or `pro-clean` sets style, pacing and transitions in one flag. Zoom is off by default; `--zoom-style contextual` adds a small punch-in only on emphasis words and energy peaks.
- `--sticker word=icon` and `--auto-stickers` add vector icons above spoken keywords. `--reframe-mode fit|fill|auto` and the `--progress-*` flags control the layout and the progress bar.
- `01world-montage analyze video.mp4` measures a reference video (cut rate, motion, face size range, loudness). Every option is also an MCP argument (`make_reel`, `make_highlights`, `analyze_video`).
- Editing rules and measurements: docs/EDITING_RULES.md.

## Visual editor
`01world-montage ui` opens a local web editor (Windows, Linux, macOS; no extra install). Pick a video or type an idea, choose caption style, pacing, zoom, transitions and quality, render, then click any shot on the timeline to change its zoom (including "none") or its transition and re-render. `--no-zoom` and `--no-zoom-ranges "3-6,10-12"` do the same from the CLI; MCP has `no_zoom`, `no_zoom_ranges` and `overrides`.

## Editing agent
`01world-montage agent "your idea or story"` plans and builds the whole reel: script, scenes, voice, captions, cuts, QA. Add `--video raw.mp4` to edit your own footage with the planned looks. Set `O1M_LLM_URL`, `O1M_LLM_KEY`, `O1M_LLM_MODEL` for any OpenAI-compatible LLM (OpenAI, OpenRouter, Groq, Ollama, LM Studio, Gemini's OpenAI endpoint). With no LLM it falls back to local rules and a template script. Everything the model returns is validated and repaired before it reaches the engine, and every render goes through QA (one automatic retry). Expert skills live in `o1montage/agent/skills/*.md`: edit them to change how the agent writes and decides. Also available over MCP as `produce_reel`. See [docs/agent.md](docs/agent.md).

## Docs
Timeline editing (split, delete, reorder, speed, reverse, freeze, undo): [docs/timeline-editing.md](docs/timeline-editing.md), [AR](docs/timeline-editing.ar.md).

Audio and background (music file, your own sounds, remove/replace background): [docs/audio-background.md](docs/audio-background.md), [AR](docs/audio-background.ar.md).

Start here: [docs/getting-started.md](docs/getting-started.md). Every parameter: `01world-montage params`; project file example: `examples/project.yaml`. Roadmap and ideas borrowed: [docs/ROADMAP.md](docs/ROADMAP.md).

English: this file, [docs/mcp.md](docs/mcp.md), [docs/script-format.md](docs/script-format.md), [docs/agent.md](docs/agent.md). Arabic: [README.ar.md](README.ar.md), [docs/agent.ar.md](docs/agent.ar.md). The editor (`01world-montage ui`) has an Arabic/English switch.

Lyric-edit preset (candy style, beat grid): [docs/lyric-edit.md](docs/lyric-edit.md), [AR](docs/lyric-edit.ar.md).

Verify a finished render against what you expect (`verify` prints property, expected, measured, delta, tolerance; unreadable values fail as `not_measured`):
`python -m o1montage verify out.mp4 --duration 30 --size 1080x1920 --fps 30 --audio yes --lufs -14 --max-mb 50`

## Depth scenes from stills (`parallax`)
`01world-montage parallax scenes.json -o out.mp4` turns still images into 2.5D camera moves with one shared look. Each scene has `image`, `line` (caption, `\n` breaks lines), `duration`, and an `asset` block (`title`, `page`, `source_url`, `license`).
- Depth: Depth Anything V2 small (Apache-2.0, ONNX, CPU, checksum-pinned download). Without it you get a flat depth ramp and a warning.
- Look: `--transition pushthrough` (default) | `dissolve` | `cut`; per-scene colour matching to one grade (`--no-color-match` turns it off); dust, vignette and grain carried through every scene; sky, mid and foreground layers move at different speeds.
- Sound: your `--audio`, or an original wind bed made in code. Always normalised to -14 LUFS, -1.5 dBFS true peak, 48 kHz.
- Rules: an image with no license, or with a third-party origin (Unsplash, Flickr, Pexels, Pixabay and similar re-uploads), is flagged "verify origin before publish". A caption with a number or an absolute word gets a warning; a scene marked `claim: true` needs a `claim_source` or the render stops (`--allow-unsourced-claims` downgrades it). Use neutral wording when you have no source. `out.mp4.assets.json` records each image's source and license.
- Not done: no inpainting behind near layers (edges can stretch on large moves), no free-form image generation, the depth model is small (large scenes with thin objects can look rough), Arabic captions are fixed at the bottom third.
