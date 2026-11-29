# Gap analysis (Nov 29, 2026)

Compared: CapCut (desktop), Adobe Premiere Pro, DaVinci Resolve, OpenMontage (open-source, AGPL-3.0, agent-driven pipeline: https://github.com/OpenMontageInc/OpenMontage, ideas only, no code). From public feature knowledge of each product; this is a planning table, not a benchmark test.
Key: Y = has it, P = partly, N = no. Do we = 01world-montage today (v0.12.2). Priority: P0 build next, P1 soon, P2 later.

| Feature | Who has it | Do we | Priority |
|---|---|---|---|
| Timeline: split, delete, reorder, trim | CapCut, Premiere, DaVinci | P (split, delete, move by buttons and keys since v0.13.0; no drag-to-trim yet) | P0 |
| Undo / redo | all | Y (v0.13.0) | done |
| Multi-track (video overlays, extra audio tracks) | Premiere, DaVinci, CapCut | P (V1, T1, A1, FX rows, one video track) | P0 |
| Tool dock / media bin (assets, audio, text, effects tabs) | CapCut, Premiere | P (dock: Audio, Background, Colour, Text, Stickman; no media bin) | P0 |
| Media bin / project assets, import many clips | all | N | P0 |
| Speed change and speed ramps, freeze, reverse | all | P (per-shot speed 0.25-4x, freeze, reverse since v0.13.0; speed ramps A-B@1>3 since v0.21.0; no free-form curves) | P0 |
| Keyframes (position, scale, opacity, volume) | all | N | P1 |
| Transitions library | all | P (6 types) | P1 |
| Effects library (blur, glow, shake, glitch, etc.) | CapCut, Premiere, DaVinci | P (flash, blur, glitch, whip) | P1 |
| Stickers / overlays / shapes / emoji | CapCut | N | P1 |
| Auto captions | CapCut, Premiere, DaVinci | Y (reviewed-transcript workflow for Arabic, 29 styles) | done |
| Transcript-based editing (edit text = edit video) | Descript, Premiere, CapCut | N | P1 |
| Text animations, templates | CapCut | Y (20 animations, tilt, position, behind-person) | done |
| Colour: LUTs, grade | DaVinci, Premiere, CapCut | P (5 looks + .cube import; no curves, wheels, scopes) | P1 |
| Chroma key (green screen) | all | P (person matte; no colour key) | P1 |
| Background removal / replace | CapCut (paid), DaVinci Magic Mask | Y (free person matte, 7 modes) | done, improve edge quality |
| Audio: music, SFX, voice-over, ducking, loudness | all | Y/P (music, sfx, own sounds, auto ducking; no record button, no EQ, no fades control) | P1 |
| Audio waveform on timeline | all | Y | done |
| Noise removal / voice enhance | CapCut, Premiere, DaVinci | N | P1 |
| Beat sync / auto-cut to music | CapCut | P (music beats used for cuts) | P2 |
| Auto-reframe (9:16, 1:1, 16:9) | Premiere, CapCut | P (face reframe on) | P1 |
| Masks, blend modes, PiP | Premiere, DaVinci | N | P2 |
| Stabilisation | all | N | P2 |
| Templates / presets / brand kit | CapCut, Canva | P (brand.yaml, presets; no episode templates) | P1 |
| Stickman animation mode | nobody (Swiqa-type tools only) | Y (our edge) | highlight, make it a timeline track P1 |
| Arabic-first UI and RTL, reviewed Arabic captions | nobody | Y (our edge) | keep |
| AI agent builds the edit from an idea | OpenMontage (core idea), CapCut AI (partly) | P (agent command, MCP; not inside the editor) | P1 |
| Pre-render checks / QA | OpenMontage | Y (QA gate and retry) | done |
| Render queue, batch export | Premiere (Media Encoder), DaVinci | N | P1 |
| Export presets (TikTok, Reels, Shorts, YouTube) and quality | all | Y (presets, quality) | done |
| Project file (save/load whole edit) | all | P (project.yaml, no editor save) | P0 |
| Proxy / performance, GPU | Premiere, DaVinci | N | P2 |
| Cloud / collaboration | CapCut, Premiere, DaVinci | N (local on purpose) | skip |
| Installers, onboarding | all | P (docs, defaults, scripts) | P1 |
| Icons / UI polish | all | P (own icon set, dock icons) | P1 |

Build order from this table: P0 first (timeline editing + undo, project save, media bin, speed ramps, more tracks), then P1 in the order of the owner's priorities. P0 items are the reason the editor still feels like a viewer: they all touch the timeline, so they share one rebuild of the timeline (clip model with ids, selection, undo stack).
