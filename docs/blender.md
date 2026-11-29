# Blender module (v0.15.0)

Blender is a free external program (GPL). Install the portable 3.6+ from https://download.blender.org/release/ and set `O1_BLENDER=/path/to/blender` (or unpack it into `~/blender/`). Not bundled.

    01world-montage blender --text "01 World|حلقة جديدة" -o title.mp4 --move orbit --seconds 3 --preset draft

Template `title3d`: the title is real geometry (the text mask stacked in depth) with a real camera move: `orbit`, `push`, `rise`, `swing`, `still`. Arabic is shaped by our own HarfBuzz engine, never by Blender, so letters are correct. `|` starts a new line. Colours: `--front --side --bg --bg2`, depth `--depth`, `--transparent` keeps alpha PNG frames in `OUT_frames/`.

Presets on a 1-core / 2 GB machine (Eevee): draft = 1/3 size, 15 fps, about 0.2-0.3 s per frame. standard = 2/3 size, 24 fps. final = full size, 30 fps, about 10 s per frame (a 3 s title is about 15 min). `--engine cycles` gives real light and is much slower.

Then edit/colour/caption with `join`, `reel`, `edit`.
Planned templates: product/object hero with orbit, character scene (CC0 Quaternius rig and animations), text tracked on footage.

## Hero shot (v0.16.0)

    01world-montage blender --image product.png --text "01 World|منتج جديد" -o hero.mp4 --move orbit --preset draft

The product photo stands as a thin card with a soft floor reflection while the camera orbits; the title sits above it. PNG with transparency is best. For a plain photo a free GrabCut cut-out is tried (works on clean backgrounds, poor on busy ones). `--no-reflect` turns the reflection off.
Limits: the product is a flat 2.5D card, not a true 3D model. A real 3D model (glTF/OBJ) import is planned.

## Imaginary world (v0.17.0)

    01world-montage blender --template world --text "01 World|عالم جديد" -o world.mp4 --seconds 2 --preset draft [--theme night|desert] [--product bottle|can|jar|none] [--no-character] [--anim Idle_Talking_Loop]

A fully built scene: sky gradient, moon, stars, dunes, mountains, rocks, a stage, a rigged character (free CC0 Quaternius mannequin with 46 real mocap animations, downloaded once to ~/.o1montage/assets), a full 3D product (bottle, can or jar made by revolving a profile, so the camera orbit shows true sides), the 01 World title standing in the scene, and a camera dolly through it. Because the title lives in the same 3D space as the camera, it is tracked perfectly by construction.
Render cost (1 core, 2 GB, draft 356x632, 15 fps): about 3 s per frame, so a 2 s clip is about 90 s. Final quality is much slower.
Limits: the mannequin has no face or clothes; the environment is low-poly stylised; one camera move; no real product import yet (glTF/OBJ import of your own model is next).

### Your own 3D model (v0.17.1)
`--product-model model.glb` (also .gltf, .obj) puts your model on the podium, auto-scaled to about 1.7 units tall and centred, keeping its own materials. Free CC0 models: Quaternius, Kenney, Poly Pizza (check each licence). Character only: `--product none` (add `--no-character` to drop the character). Tested with a glb import (the Quaternius mannequin as stand-in). Not tested: textured product models from other sources, very large files on the 2 GB machine.

## Character shot (v0.18.0)

    01world-montage blender --template character -o char.mp4 --anim Dance_Loop --move orbit --seconds 3 --preset draft [--no-hdri] [--model my_rig.glb]

One rigged character playing one animation, lit by a free CC0 studio HDRI (Poly Haven studio_small_09, downloaded once to ~/.o1montage/assets; the camera sees a plain colour, the HDRI only lights), auto-framed with an orbit/push/rise camera. `--no-hdri` gives plain lights. Animations (Quaternius CC0): Idle_Loop, Idle_Talking_Loop, Walk_Loop, Jog_Fwd_Loop, Sprint_Loop, Dance_Loop, Sitting_Talking_Loop, PickUp_Table, Interact, Punch_*, and more. `--model` takes your own rigged glb/gltf with its own animations.
Cost (1 core, 2 GB, draft 1/3 size): about 2.3 s per frame. Limits: faceless mannequin, no clothes. Retargeting CMU mocap onto the rig is not included yet (test script showed stretched arms).

### Human base body (v0.18.1)
`--base male|female` swaps the mannequin for the free Quaternius Universal Base Characters body (CC0, same rig, so every animation works). First use downloads the pack (about 120 MB, public itch.io free download, no account) to ~/.o1montage/assets. Cost is the same as the mannequin (about 2.7 s per frame at draft). Limits: underwear only (clothes/hair add-ons from the pack are not wired yet), stylised face.


### Hair (`--base` only)
`--hair Hair_SimpleParted,Hair_Beard --hair-color "#2A1A12"`. Options: Hair_SimpleParted, Hair_Buzzed, Hair_BuzzedFemale, Hair_Buns, Hair_Long, Hair_Beard. Hair follows the body animation.


### Cinematic look (character template)
`--style clay`, `--lighting duo`, `--shot closeup`, `--foreground-prop model.glb`, `--grade cine`, `--before-after` (renders clay then final and wipes between). Standalone: `python -m o1montage before-after A.mp4 B.mp4 -o out.mp4 --hold 0.8 --wipe 1.6 --tail 1`.


### Neon street
`--env neon-street --sign "01 WORLD|OPEN 24H"` (up to 4 signs, Arabic ok). Duo lighting by default.


### Outfits
`--base male --outfit casual|suit|hoodie|sport --outfit-colors "#2F5D6B,#222B3A,#EDEDED"` (top, bottom, shoes). Clothes are skinned shells built from the body; they follow every animation.
