# Stickman animation

Make a stickman from plain text, then export it as a transparent overlay, a GIF, an MP4, or put it directly on your video.

## Quick start
```
python -m o1montage stickman 'walk 2, happy wave 1.5 say "Hello", jump, dance 2' -o hero.mp4
python -m o1montage stickman 'walk 3, celebrate 2' -o overlay.webm          # transparent
python -m o1montage stickman 'walk 3 right, wave 2 say "Hi!"' --video reel.mp4 -o reel-stk.mp4 --size 0.5 --x 0.15
python -m o1montage stickman --list                                           # all actions
```

## Commands
Separate with commas. Each command: `action [seconds] [left|right] [expression] [say "text"]`.
- Actions: walk, run, jump, wave, dance, punch, kick, celebrate, sit, bow, think, clap, point, shrug, fall. Arabic names work (يمشي، يجري، يقفز، يرقص...).
- Expressions: happy, sad, angry, surprised, neutral.
- `say "text"` shows a speech bubble. Arabic is shaped correctly.
- The figure turns around by itself at the edges of the frame.

## Options
`--style classic|bold|friendly|neon`, `--color #RRGGBB`, `--expression`, `--ratio vertical|square|wide`, `--scale`, `--fps`, `--bg #RRGGBB` (mp4/gif background), `--onion N` (ghost frames), `--sheet file.png` (contact sheet to check the motion), overlay: `--video`, `--x`, `--ground`, `--size`, `--start`, `--no-loop`.

## Where it lives
- Editor: the third tab, "Stickman" (Arabic and English).
- MCP tool: `make_stickman`.
- Editing agent: the plan may carry an optional `stickman` field; it is overlaid after the reel passes QA.

## Notes
Drawn in our own code, no assets, no licences. The idea of text commands, a joint rig, onion skin and speech bubbles comes from public tools of this kind (ideas only, no code copied). Keep prophets and religious figures off screen.

The stickman is never mandatory and is off by default everywhere: reels, the editor, the CLI `reel` command and the agent add nothing unless you ask for it.
