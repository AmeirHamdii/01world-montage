# Roadmap and ideas borrowed

Ideas only, no code copied. OpenMontage is AGPL-3.0, so its code stays out of this repo.

| Source | Idea | Status here |
|---|---|---|
| CapCut | Auto captions with word highlight, styles, templates | done (7 Arabic styles) |
| CapCut | Beat sync, speed and zoom presets, transitions pack | done (pacing, zoom, transitions presets) |
| CapCut | Timeline with per-clip edits | v1 in the editor (per-shot zoom and transition) |
| CapCut | Keyframes, speed ramp, chroma key, auto-reframe (sticker layer: done in v0.3.3) | planned |
| OpenMontage | Agent reads instructions and skills, then drives the tools | done (editing agent + skills) |
| OpenMontage | Explicit edit decisions saved as data, reviewable | partly (plan.json, script.yaml, overrides); full edit-decision file planned |
| OpenMontage | Several production pipelines (explainer, product, documentary) | planned as agent skills |
| OpenMontage | Reviewing a finished piece against a checklist | partly (QA); visual review pass planned |
| DaVinci / Premiere | Colour grading looks (LUTs), audio ducking and loudness | grading + loudness + LUT import (.cube) + 5 built-in looks done v0.11.0 |
| Descript | Edit by editing the transcript (delete a word, cut the video) | planned (transcript editor in the UI) |
| Kdenlive / Shotcut | Project files, proxies, render queue | planned (project.yaml done; queue planned) |
| Swiqa stickman animator (public tool) | Text command to keyframes, joint rig, onion skin, speech bubbles, GIF/WebM export | done v0.4.0 (own code, ideas only) |
| FilmCraft / Premiere-style editors (public video review, ideas only) | Source/Program/Inspector panels, track headers with visibility, ruler + playhead, resizable docking, tool shortcuts (JKL) | done v0.5.0 (own layout and code) |
| Arabic motion-graphics reel (public, ideas only) | Blur-sweep kinetic type, tilted floating cards, echo trails | done v0.6.0 (own code) |

## Platform plan (set Nov 29, owner request: "something big, not a small program")
Goal: a full editing platform for Arabic-first short video. CapCut's tool dock and ease, Premiere's panels and timeline, OpenMontage's idea of an agent-driven pipeline (ideas only, AGPL, no code). Edge nobody else has: stickman mode, reviewed Arabic captions, 29-style text library, free person matte, all local and private.

Layout (v0.12.1): Project panel left, Program preview centre, Inspector right, **tool dock under the preview** (Audio, Background, Colour, Text, Stickman with "01 World" badge), multi-track timeline below.

Build order:
1. Dock tabs for every tool, one place each (v0.12.1 Audio, Background, Colour, Text, Stickman) then Effects, Transitions, Stickers/Overlays, Export.
2. Timeline editing: drag-to-trim, split, reorder, ripple delete, multi-select, undo/redo.
3. More tracks: B-roll/overlay track, music track with fades, voice-over record, keyframes.
4. Speed ramps, freeze frame, reverse, auto-reframe, templates (episode templates for 01 World).
5. Transcript editor (edit text = edit video), reviewed Arabic caption workflow.
6. Stickman scenes on the timeline as a first-class track.
7. Render queue, project files (edit-decision file), batch export, desktop installers.
8. Agent mode in the editor: describe the edit, it builds the timeline (ideas from OpenMontage's pipeline).

### Editor UI/UX slice (planned, own branch)
Goal: a timeline that feels professional. Order: (1) drag handles to trim and reorder on the timeline, snapping to cuts, beats and the playhead; (2) timeline zoom and scroll, fit-to-window; (3) real multi-track: overlay, music and voice tracks, track lock/mute, thumbnails and waveform on clips; (4) project save/open (done in v0.25.0, branch project-save) and a media bin; (5) polish: loading states, empty states, consistent spacing, small-screen layout, RTL pass, keyboard map; (6) a screenshot test per panel (Chrome headless) so layout bugs are caught before a push.

Gap table with who has each feature, whether we do and priority: [docs/GAPS.md](GAPS.md). P0 now: timeline editing with undo, project save, media bin, speed ramps, more tracks.
