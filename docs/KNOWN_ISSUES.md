# Known issues

## 1. ~~The push-in renders softer than the source~~ — fixed in v0.59.0
The animated path now draws at the export size before `zoompan`. Measured with `scripts/check_zoom_quality.py`:
+239% detail at project size, no regression at 4K. Kept here for the record.

### The original note
The zoom/keyframe path in `o1montage/timeline_render.py` draws the frame at half size (`scale=w/2:h/2`) and then
enlarges it with `zoompan`, which costs quality on every clip that uses a scale keyframe: the motion presets from M4
and the ad variants from M6. On a 4K export the difference is visible next to a plain clip.

Wanted: draw at full size before `zoompan` (or replace the path with a scale+crop chain), then measure it against a
plain clip of the same frame — the pushed-in picture should match an 18% enlargement of the plain one without the
extra softness.

Reported by Amir through main on 11 Dec 2026, to be done first after M7.
