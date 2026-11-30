# Local concept graphics

`python -m o1montage illustrate نمو -o growth.svg`

`python -m o1montage illustrate growth -o growth.mp4 --animate --seconds 3`

`python -m o1montage illustrate website -o web.png --transparent`

Original prototype concepts: growth/نمو, website/موقع, marketing/تسويق, idea/فكرة. Unknown input fails, it is not silently turned into an unrelated picture. All shapes are original local code. No network, image service, model download, paid credits or external assets. Uses petrol, sand, coral and mint. SVG is editable geometry; PNG supports alpha. MP4 is silent and square, 24 fps, with fixed framing; animation is optional bar growth or signal reveal, not zoom. Defaults: 720 px, static, 3 seconds for video. SVG uses a fixed 512-unit viewBox and can scale in an editor.

MCP `illustrate`: concept, output, optional size, animate and transparent. The editor UI has not changed. Use PNG as a layer in the studio or lyric cutout, or SVG in a vector editor.

Limits: a small hand-authored concept library, not general text-to-image or semantic scene understanding. No realistic photography, faces, custom characters, automatic objects from arbitrary prompts, or generated Arabic text. Labels can be added separately from reviewed text. Brand colours are fixed for this prototype. Animation changes the meaning-bearing graphic only, no camera moves. Not a new default anywhere in the editor.


## Icon library v0.29.0
50 original icons across business/marketing, technology, communication, finance, editing, food, shapes and social. Not an exhaustive library. Search uses substring matching over AR/EN names, keywords and category labels, not semantic inference.

`python -m o1montage illustrate --search ''`

`python -m o1montage illustrate --search money --category finance`

`python -m o1montage illustrate camera -o camera.svg`

`python -m o1montage illustrate growth -o growth3d.png --three-d`

CLI search and MCP `search_icons` return IDs and meanings. Every ID supports SVG/PNG/silent animated MP4 through `illustrate`. Animation uses a simple draw-on reveal, not individual rigging. Flat exports need no extra dependencies. SVG remains vector geometry and PNG supports alpha. Defaults remain static.

3D is a separate experimental PNG render through an installed local Blender, with an editable .blend beside it. Real extruded geometry, bevels, area lights, soft shadows and a reflective backing plane. Fixed orthographic camera, no models or assets downloaded. Only the growth icon has been visually validated in 3D. Camera and light settings are shared. Flat SVG is not a 3D file. Reflection is restrained, not a mirror-floor hero effect. The flat version reads better at small overlay sizes; 3D is useful for larger standalone scenes with more render cost. No claim that all 20 are high-quality 3D. The first 50 flat icons were reviewed and revised before publication; editor UI unchanged.
