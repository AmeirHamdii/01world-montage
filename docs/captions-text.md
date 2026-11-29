# Caption text control (optional)

Works with every caption style. Nothing is on by default.

| Option | What it does |
|---|---|
| `--cap-x`, `--cap-y` | Caption centre, 0..1 of width/height |
| `--cap-pos N=X,Y` | Position for caption block N (repeatable). project.yaml: `cap_positions: {3: [0.5, 0.3]}` |
| `--cap-motion slide\|pop\|rise\|drift` | Entrance motion; `--cap-motion-dur` sets seconds |
| `--cap-behind` | Text behind the person (free matte). Falls back to in front if unavailable |
| `--cap-guides` | Safe-area guides in the render (preview) |

In the editor: Text section, switch on "Move caption on the monitor" and drag the dashed handle.
Matte quality: small selfie model, edges can flicker on hair and fast hands. Check the preview before publishing.

## Tilt and styles (v0.8.0)

| Option | What it does |
|---|---|
| `--cap-tilt DEG` | Rotate the caption |
| `--cap-skew X` | Slant like italic, about -0.4..0.4 |
| `--cap-persp X` | 3D-ish perspective, -1..1 |
| `--cap-tilt-at N=DEG` | Rotation for block N. project.yaml: `cap_tilts` |
| `--cap-tilt-motion in\|wobble\|settle` | Animated tilt |
| `--cap-preset comic\|swing\|slant\|tilt3d\|poster` | Bundles. Explicit options win |

New styles: outline, sticker, retro, marker (`--style`). All mix with position, behind and motion.
