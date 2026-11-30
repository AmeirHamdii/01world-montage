# Studio: layered scenes with a virtual camera

Flat pictures (PNG with alpha, JPG) are placed in depth, a camera moves, near layers move more than far ones. CPU only (numpy + OpenCV), no 3D engine, no extra install. At rest the scene looks exactly as you laid it out.

```
01world-montage studio --demo --size preview --camera orbit -o demo.mp4
01world-montage studio --layers bg.jpg phone.png card.png sticker.png --camera dolly-in --duration 6 -o scene.mp4
01world-montage studio --spec scene.yaml -o scene.mp4
01world-montage studio --spec scene.yaml --still 2.5 -o frame.png     # one frame to check the look
01world-montage studio --list                                         # cameras and export presets
```

## Layers
`--layers`: the first image is the background (far, covers the frame), the others are spread from far to near. For full control use a scene file (YAML or JSON), see [examples/studio/scene.yaml](../examples/studio/scene.yaml) and the header of `o1montage/studio.py`. Per layer: `image`, `z` (0 near, 1 far), `x`/`y` (fraction of the frame from the centre), `width` (fraction of frame width), `fit: cover`, `rot`, `opacity`, `scale`, `cutout: true` (cuts the person out of a photo with MediaPipe, optional).

## Cameras (`--camera`, `--strength`)
`dolly-in`, `dolly-out`, `lateral-track`, `push-through` (passes through the near layers), `orbit`, `crane`, `handheld` (smooth shake), `rack-focus` (focus moves from near to far, layers out of focus blur), `snap-assemble`, `pull-back-reveal`, `static`.

## Snap-assemble hook
`--snap-at 2.2` (or `snap: {at, dur, flash}`): layers drift scattered and rotated, then snap into place with a small overshoot and a short flash. Works with any camera. Default is off.

## Atmosphere
`--fog` (far layers fade into the fog colour), `--light` (soft warm glow), `--grain`, `--vignette`, each 0 to 1. Default 0 (off).

## Export presets (`--size`)
`vertical` 1080x1920, `square` 1080x1080, `wide` 1920x1080, `preview` 540x960, or `WxH`. The same scene file renders in every size.

## Bumper and watermark
`--bumper file` (image or video) is appended at the end with a short cross-fade, `--bumper-sec` sets its length. `--watermark logo.png --wm-pos br --wm-opacity 0.85` puts a PNG in a corner for the whole video.

## Limits (honest)
- No audio is added: mix it afterwards (`reel`, `join`, or your editor).
- Layers are flat, so big camera moves show the flatness. Keep orbit and dolly strength moderate, or raise it on purpose.
- The demo layers are drawn by the tool (shapes). Bring your own layers for real work. A matted photo (`cutout`) needs the MediaPipe model (downloaded on first use).
- Render time grows with size and layer count: a 1080x1920 frame with 5 layers takes a fraction of a second on a normal CPU.

## Text layers (v0.24)
A layer with `text` instead of `image` becomes one small layer per word, so words enter one after the other (`stagger`). Arabic words are placed right to left (the first word is the rightmost). The text comes from the scene file: write the reviewed text there, never raw speech-to-text. Characters the font lacks are refused with the list of characters, nothing is drawn wrong.
```yaml
layers:
  - {text: "فكرتك تستاهل تبقى براند", y: -0.36, size: 0.085, color: "#F7F2E7", enter: {preset: rise, at: 0.4}, stagger: 0.12, fixed: true, until: 5.2}
```
Keys: `font` (default NotoKufiArabic-Black), `size` (fraction of frame width), `color`, `stroke`, `width` (line wrap, fraction of frame width), `x`/`y`, `z`.

## Timing, enter animations, keyframes, fixed layers (any layer)
- `enter`: `fade rise drop pop slide-left slide-right zoom` (or `{preset, at, dur}`). `at` = when the layer appears, `until` = when it fades out.
- `path`: keyframes `[{t: 0, x: -0.2}, {t: 2, x: 0.2, scale: 1.2, rot: 5, opacity: 1}]`. Values are smooth between keys, a field you leave out stays as it is.
- `fixed: true`: ignores the camera (a title that stays put while the scene moves).
- Example: [examples/studio/ad.yaml](../examples/studio/ad.yaml): `01world-montage studio --demo --spec examples/studio/ad.yaml -o ad.mp4`.
