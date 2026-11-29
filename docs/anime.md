# Anime look and live-action to anime morph (v0.14.0)

All optional, off by default. Free tools only (OpenCV, numpy, the free person matte).

- `--anime-look 0.8` : anime look on the whole clip (flat colour, outlines, glow). 0 = off.
- `--anime-morph 2.4:1.2` : at 2.4 s the picture morphs to anime over 1.2 s (ink wipe, smear, white speed streaks, shock-ring swish).
- `--anime-palette neon|sunset|natural`
- `--anime-night` : background goes to a dark night palette, the person stays bright (uses the person matte).

Editor: dock, Colour tab.

Limits: a filter-based cel look, not a painted illustration. No redrawn backgrounds, no map-to-city cut. Matte edges are slightly soft. Cost about 100 ms per frame.
