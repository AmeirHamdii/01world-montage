# Join clips (v0.14.1)

    01world-montage join -o reel.mp4 --clip "a.mp4|0-3" --clip "b.mp4|2-6|wipe:0.5" --clip "c.mp4|flash"

Each clip: `PATH[|A-B][|TRANSITION[:SEC]]`. A-B trims in seconds. The transition is the one INTO that clip. Default `--transition crossfade --transition-sec 0.4`. Transitions: crossfade, slide, wipe, zoom, glitch, flash, whip, dip, cut. `--size vertical|square|wide`, `--fit cover|contain`.
Then: `reel joined.mp4 --transcript words.txt --lang ar`, then `edit` to adjust.
