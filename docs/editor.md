# Editor (web UI)

Start: `python -m o1montage ui`. Three workspace tabs on top: Reel, Story, Stickman (keys 1, 2, 3). Arabic/English switch at the top right, full RTL.

Layout: Project panel (source, look, motion, text) | Program monitor with transport | Inspector (per shot zoom and transition) | multi-track Timeline (V1 shots, T1 captions, FX transitions) with ruler, playhead, zoom and per-track visibility.

Resize: drag the thin gutters between panels. Double-click a gutter to reset. Sizes are remembered.

Shortcuts (press `?` in the editor): Space play/pause, Left/Right one frame, Shift+Left/Right previous/next shot, J/K/L back 2 s/pause/forward 2 s, Home/End, M mute, + / - timeline zoom, 1/2/3 tabs, Ctrl+Enter render.

Timeline: click a shot to inspect it, click or drag the ruler to scrub, Zoom slider or +/- to zoom in.

Stickman and zoom stay optional: the Stickman tab is separate, zoom is off by default.

Export format and estimate (optional): in Look, pick TikTok, Shorts, Reels, Square, Landscape or Preview. The editor reads the source size and tags the format that matches its shape with "Best match" (it only suggests; the default stays TikTok). A format shorter than your clip gets a warning mark. The line under the chips shows the render estimate, taken from your own last renders at the same quality on this computer; the first render shows no estimate. `GET /api/formats` and `/api/probe` give the same data to scripts, and `o1montage.formats` is plain Python.

Command palette: Ctrl+K (Cmd+K on Mac) opens a searchable list of editor commands (render, modes, library, projects, language, play, undo, split). Type in English or Arabic, Enter runs, Esc closes.
