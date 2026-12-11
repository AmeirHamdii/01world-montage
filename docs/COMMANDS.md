# Command reference (v0.62.3)

Generated from the program itself by `scripts/gen_commands.py`. Every command: `python -m o1montage <command> --help` (Windows: `.\01world-montage.cmd <command> --help`).

| Command | What it does |
|---|---|
| `making-of` | render an original procedural story plus studio visualisation from shot-list JSON |
| `ui-mograph` | beat-mapped zoom-through reel from fake-screen scenes (JSON) |
| `parallax` | turn still images into depth scenes (2.5D camera moves, one shared grade, sound bed) from a scenes JSON |
| `illustrate` | local concept graphics, not free-form image generation |
| `reel` | raw video -> finished reel |
| `story` | idea or script -> scenes with voiceover |
| `tts` | voiceover only |
| `transcribe` | speech to timed words |
| `library` | browse the text library: writing styles and text animations |
| `styles` | list caption styles |
| `preview-styles` | render one image with all caption styles |
| `stock` | find a free stock image/video |
| `qa` | quality checks + contact sheet |
| `thumbnail` | cover image |
| `edit` | cut, keep, reorder, speed, reverse or freeze parts of a finished video (captions stay as they are) |
| `verify` | check a finished render against what you expect (duration, size, fps, audio, loudness, file size); unreadable values fail as not_measured |
| `lyric` | lyric-edit preset: beat-grid lyric video from a reviewed lyric file, photos and a song (candy style) |
| `studio` | layered scene builder: 2-8 layers in depth, virtual camera moves, fog/light/grain, export presets, bumper and watermark |
| `join` | join several clips into one video with per-clip trim and transitions |
| `before-after` | wipe from one video to another (e.g. clay layout to finished render) |
| `blender` | 3D scenes with Blender (free, headless): 3D title with camera move, more templates coming |
| `accents` | keyword punch and hand-drawn draw-on strokes over a video, timed to spoken words (no zoom) |
| `rhythm` | propose cut points on phrase starts from word timings; warn about shots that run too long |
| `track-text` | text stuck to the scene: follows camera motion, optional behind the person, optional 3D title |
| `doctor` | check the installation |
| `batch` | run reel on every video in a folder |
| `mcp` | run the MCP server (Claude, ChatGPT, Gemini, Cursor, any MCP client) |
| `agent` | editing agent: idea or story in, finished reel out (LLM optional) |
| `params` | list every reel parameter with defaults and choices |
| `highlights` | find the best moments of a long video and cut each into a captioned reel |
| `analyze` | measure the editing style of a reference video |
| `stickman` | stickman animation from text commands: transparent WebM, GIF, MP4, or overlay on a video |
| `shortcut` | write a desktop shortcut that opens the editor from an icon (no terminal) |
| `ui` | open the local visual editor in your browser (Windows, Linux, macOS) |

## making-of

```
usage: 01world-montage making-of [-h] -o OUT spec

positional arguments:
  spec

options:
  -h, --help         show this help message and exit
  -o OUT, --out OUT
```

## ui-mograph

```
usage: 01world-montage ui-mograph [-h] -o OUT [--audio AUDIO] spec

positional arguments:
  spec

options:
  -h, --help         show this help message and exit
  -o OUT, --out OUT
  --audio AUDIO      optional own track; beats are estimated from it
```

## parallax

```
usage: 01world-montage parallax [-h] -o OUT [--size SIZE]
                                [--transition {pushthrough,dissolve,cut}]
                                [--no-color-match] [--audio AUDIO]
                                [--allow-unsourced-claims]
                                spec

positional arguments:
  spec                  JSON: {"scenes":[{"image","line","duration","claim","c
                        laim_source","asset":{"title","page","source_url","lic
                        ense"}}]}

options:
  -h, --help            show this help message and exit
  -o OUT, --out OUT
  --size SIZE
  --transition {pushthrough,dissolve,cut}
  --no-color-match      keep each image's own colours
  --audio AUDIO         your own audio file (default: an original wind bed
                        made in code); it is normalised to -14 LUFS, -1.5 dBFS
                        peak, 48 kHz
  --allow-unsourced-claims
                        warn instead of stopping when a caption marked
                        claim=true has no claim_source
```

## illustrate

```
usage: 01world-montage illustrate [-h] [-o OUT] [--size SIZE]
                                  [--seconds SECONDS] [--animate]
                                  [--search SEARCH] [--category CATEGORY]
                                  [--three-d] [--transparent]
                                  [concept]

positional arguments:
  concept              icon ID or exact Arabic meaning; --search lists the
                       library

options:
  -h, --help           show this help message and exit
  -o OUT, --out OUT    SVG, PNG or MP4
  --size SIZE
  --seconds SECONDS
  --animate            animate bars/signals, no zoom; MP4 only
  --search SEARCH      search AR/EN catalogue, empty string lists all
  --category CATEGORY  catalogue category
  --three-d            local Blender PNG preview plus editable blend
  --transparent        transparent SVG/PNG
```

## reel

```
usage: 01world-montage reel [-h] [-o OUT] [--style STYLE] [--lang LANG]
                            [--music MUSIC] [--music-db MUSIC_DB]
                            [--hook HOOK] [--cta CTA] [--handle HANDLE]
                            [--lower-third LOWER_THIRD] [--broll {auto,off}]
                            [--no-sfx] [--keep-silence]
                            [--reframe {face,center}]
                            [--preset {tiktok,shorts,reels,square,landscape,preview}]
                            [--whisper WHISPER] [--confirm-captions]
                            [--transcript TRANSCRIPT]
                            [--align {auto,proportional}]
                            [--hook-style {pop,sweep,rise}]
                            [--hl-box {none,coral,yellow,mint,white}]
                            [--cap-x CAP_X] [--cap-y CAP_Y] [--cap-pos N=X,Y]
                            [--cap-motion {none,slide,pop,rise,drift}]
                            [--cap-motion-dur CAP_MOTION_DUR] [--cap-behind]
                            [--cap-guides] [--cap-tilt CAP_TILT]
                            [--cap-skew CAP_SKEW] [--cap-persp CAP_PERSP]
                            [--cap-tilt-motion {none,in,wobble,settle}]
                            [--cap-tilt-at N=DEG]
                            [--cap-preset {none,comic,swing,slant,tilt3d,poster}]
                            [--cap-anim {none,fade,typewriter,word_by_word,wipe,circle,slide_left,slide_right,slide_up,slide_down,bounce,drop,elastic,wave,shake,glitch,flip,split,pulse,spin_in,karaoke}]
                            [--cap-anim-dur CAP_ANIM_DUR] [--lut LUT]
                            [--lut-strength LUT_STRENGTH]
                            [--bg {none,remove,color,gradient,blur,image,video}]
                            [--bg-color BG_COLOR] [--bg-color2 BG_COLOR2]
                            [--bg-image BG_IMAGE] [--bg-blur BG_BLUR]
                            [--add-audio PATH[@START[@DB]]]
                            [--anime-look ANIME_LOOK]
                            [--anime-morph START[:DUR]]
                            [--anime-palette {neon,sunset,natural}]
                            [--anime-night] [--echo {none,emphasis,always}]
                            [--words-json WORDS_JSON]
                            [--emphasis [EMPHASIS ...]] [--no-progress-bar]
                            [--denoise] [--max-seconds MAX_SECONDS]
                            [--brand BRAND] [--seed SEED]
                            [--quality {draft,standard,high}]
                            [--config CONFIG] [--no-zoom]
                            [--no-zoom-ranges NO_ZOOM_RANGES]
                            [--pacing {relaxed,balanced,fast,hyper}]
                            [--zoom-style {contextual,creator,gentle,smooth,punchy,cinematic,dynamic,none}]
                            [--transitions {pro,mixed,smooth,energetic,clean,cut}]
                            [--auto-stickers] [--sticker WORD=ICON]
                            [--look {pro-clean,neon-creator}]
                            [--progress-color PROGRESS_COLOR]
                            [--progress-height PROGRESS_HEIGHT]
                            [--progress-pos {bottom,top,bottom-safe}]
                            [--reframe-mode {auto,fill,fit}]
                            video

positional arguments:
  video

options:
  -h, --help            show this help message and exit
  -o OUT, --out OUT
  --style STYLE
  --lang LANG
  --music MUSIC         auto | none | hype | chill | cinematic |
                        path/to/music.mp3
  --music-db MUSIC_DB
  --hook HOOK
  --cta CTA
  --handle HANDLE
  --lower-third LOWER_THIRD
                        "Name|Role"
  --broll {auto,off}
  --no-sfx
  --keep-silence
  --reframe {face,center}
  --preset {tiktok,shorts,reels,square,landscape,preview}
  --whisper WHISPER     auto (Arabic: medium if the RAM allows, else small) |
                        tiny | base | small | medium | large-v3
  --confirm-captions    accept machine-made Arabic captions without a review
                        step (default: stop and write <output>.review.srt
                        first)
  --transcript TRANSCRIPT
                        known text (file or string) instead of speech
                        recognition
  --align {auto,proportional}
                        how the transcript is timed (auto = on the speech-
                        recognition clock)
  --hook-style {pop,sweep,rise}
                        how the hook title appears (optional)
  --hl-box {none,coral,yellow,mint,white}
                        colour box behind the active caption word (optional,
                        off by default)
  --cap-x CAP_X         caption centre, 0..1 of width (optional; default =
                        style position)
  --cap-y CAP_Y         caption centre, 0..1 of height (optional; default =
                        style position)
  --cap-pos N=X,Y       position for caption block N (0-based), e.g. 3=0.5,0.3
                        (repeatable)
  --cap-motion {none,slide,pop,rise,drift}
                        entrance/idle motion for caption blocks (optional)
  --cap-motion-dur CAP_MOTION_DUR
                        seconds the entrance takes
  --cap-behind          put captions behind the person (needs the free person
                        matte; falls back to in front)
  --cap-guides          draw safe-area guides (preview only)
  --cap-tilt CAP_TILT   caption rotation in degrees (optional)
  --cap-skew CAP_SKEW   caption slant/italic shear, about -0.4..0.4 (optional)
  --cap-persp CAP_PERSP
                        3D-ish perspective tilt, -1..1 (optional)
  --cap-tilt-motion {none,in,wobble,settle}
                        animated tilt: in, wobble, settle
  --cap-tilt-at N=DEG   rotation for caption block N, e.g. 2=-8 (repeatable)
  --cap-preset {none,comic,swing,slant,tilt3d,poster}
                        bundle of tilt and motion defaults; explicit options
                        win
  --cap-anim {none,fade,typewriter,word_by_word,wipe,circle,slide_left,slide_right,slide_up,slide_down,bounce,drop,elastic,wave,shake,glitch,flip,split,pulse,spin_in,karaoke}
                        text animation from the library (optional; see
                        `library`)
  --cap-anim-dur CAP_ANIM_DUR
                        seconds the text animation takes
  --lut LUT             colour LUT: teal_orange | warm_film | cool_clean |
                        mono | punch | anime | fuji | path to a 3D .cube
                        (optional)
  --lut-strength LUT_STRENGTH
                        0..1 mix of the LUT
  --bg {none,remove,color,gradient,blur,image,video}
                        background behind the speaker (free person matte):
                        remove (solid colour), color, gradient, blur, image,
                        video
  --bg-color BG_COLOR
  --bg-color2 BG_COLOR2
                        second colour for gradient
  --bg-image BG_IMAGE   image or video file for --bg image|video
  --bg-blur BG_BLUR
  --add-audio PATH[@START[@DB]]
                        mix in your own sound (voiceover, sfx, music bed) at a
                        start time in seconds and gain in dB (repeatable)
  --anime-look ANIME_LOOK
                        0..1 anime look on the whole clip: flat colour,
                        outlines, glow (optional, off by default)
  --anime-morph START[:DUR]
                        live-action to anime morph starting at START seconds
                        over DUR seconds (default 1.1): ink wipe, speed lines,
                        shock rings; stays anime afterwards
  --anime-palette {neon,sunset,natural}
  --anime-night         with the anime look: person stays bright pink-violet,
                        the background goes to a dark night palette (uses the
                        free person matte)
  --echo {none,emphasis,always}
                        ghost trail on the subject (optional, off by default)
  --words-json WORDS_JSON
                        reviewed words file [{w,start,end}] (from
                        `transcribe`, corrected by hand)
  --emphasis [EMPHASIS ...]
  --no-progress-bar
  --denoise
  --max-seconds MAX_SECONDS
  --brand BRAND
  --seed SEED
  --quality {draft,standard,high}
                        output quality (default: brand.yaml or standard)
  --config CONFIG       project.yaml with any parameter (see `params`); flags
                        you pass win
  --no-zoom             no zoom at all (flat framing, no punch-ins)
  --no-zoom-ranges NO_ZOOM_RANGES
                        seconds where zoom is off, e.g. "3-6,10-12"
  --pacing {relaxed,balanced,fast,hyper}
                        cut pacing (default: brand.yaml or balanced)
  --zoom-style {contextual,creator,gentle,smooth,punchy,cinematic,dynamic,none}
                        zoom look (default none; contextual = only on
                        emphasis)
  --transitions {pro,mixed,smooth,energetic,clean,cut}
                        transition look (default pro: mostly hard cuts)
  --auto-stickers       icons on common keywords
  --sticker WORD=ICON   icon above a word, repeatable
  --look {pro-clean,neon-creator}
                        one-name look bundle
  --progress-color PROGRESS_COLOR
                        #RRGGBB
  --progress-height PROGRESS_HEIGHT
  --progress-pos {bottom,top,bottom-safe}
  --reframe-mode {auto,fill,fit}
                        fill crops, fit keeps the whole frame sharp on a
                        blurred backdrop
```

## story

```
usage: 01world-montage story [-h] [--idea IDEA] [-o OUT] [--style STYLE]
                             [--voice VOICE] [--rate RATE] [--music MUSIC]
                             [--music-db MUSIC_DB] [--no-outro] [--cta CTA]
                             [--no-sfx]
                             [--preset {tiktok,shorts,reels,square,landscape,preview}]
                             [--brand BRAND] [--seed SEED]
                             [--quality {draft,standard,high}]
                             [script]

positional arguments:
  script                text/yaml/json file or inline text, one scene per line

options:
  -h, --help            show this help message and exit
  --idea IDEA
  -o OUT, --out OUT
  --style STYLE
  --voice VOICE
  --rate RATE
  --music MUSIC
  --music-db MUSIC_DB
  --no-outro
  --cta CTA
  --no-sfx
  --preset {tiktok,shorts,reels,square,landscape,preview}
  --brand BRAND
  --seed SEED
  --quality {draft,standard,high}
                        output quality (default: brand.yaml or standard)
```

## tts

```
usage: 01world-montage tts [-h] [-o OUT] [--voice VOICE] [--rate RATE] text

positional arguments:
  text

options:
  -h, --help         show this help message and exit
  -o OUT, --out OUT
  --voice VOICE
  --rate RATE
```

## transcribe

```
usage: 01world-montage transcribe [-h] [--lang LANG] [--model MODEL] video

positional arguments:
  video

options:
  -h, --help     show this help message and exit
  --lang LANG
  --model MODEL
```

## library

```
usage: 01world-montage library [-h] [--kind {style,anim}] [--tag TAG]
                               [--search SEARCH] [--json] [--sheet PNG]
                               [--lang {ar,en}]

options:
  -h, --help           show this help message and exit
  --kind {style,anim}
  --tag TAG
  --search SEARCH
  --json
  --sheet PNG          write a contact sheet of the matching items
  --lang {ar,en}
```

## styles

```
usage: 01world-montage styles [-h]

options:
  -h, --help  show this help message and exit
```

## preview-styles

```
usage: 01world-montage preview-styles [-h] [-o OUT] [--text TEXT]

options:
  -h, --help         show this help message and exit
  -o OUT, --out OUT
  --text TEXT
```

## stock

```
usage: 01world-montage stock [-h] [--prefer PREFER] query

positional arguments:
  query

options:
  -h, --help       show this help message and exit
  --prefer PREFER
```

## qa

```
usage: 01world-montage qa [-h] [--max-seconds MAX_SECONDS]
                          [--transcript TRANSCRIPT]
                          video

positional arguments:
  video

options:
  -h, --help            show this help message and exit
  --max-seconds MAX_SECONDS
  --transcript TRANSCRIPT
```

## thumbnail

```
usage: 01world-montage thumbnail [-h] [-o OUT] [--title TITLE] [--at AT] video

positional arguments:
  video

options:
  -h, --help         show this help message and exit
  -o OUT, --out OUT
  --title TITLE
  --at AT
```

## edit

```
usage: 01world-montage edit [-h] -o OUT --seg A-B[@SPEED[>TO]][r]|fT:SEC video

positional arguments:
  video

options:
  -h, --help            show this help message and exit
  -o OUT, --out OUT
  --seg A-B[@SPEED[>TO]][r]|fT:SEC
                        keep seconds A to B (in this order), optional speed
                        0.25-4 (A-B@1>3 = smooth speed ramp from 1x to 3x), r
                        = reverse, fT:SEC = freeze frame at T for SEC seconds.
                        Repeat; the order is the result order
```

## verify

```
usage: 01world-montage verify [-h] [--duration DURATION] [--size WxH]
                              [--fps FPS] [--audio {yes,no}] [--lufs LUFS]
                              [--max-mb MAX_MB] [--tol-sec TOL_SEC]
                              video

positional arguments:
  video

options:
  -h, --help           show this help message and exit
  --duration DURATION
  --size WxH
  --fps FPS
  --audio {yes,no}
  --lufs LUFS
  --max-mb MAX_MB
  --tol-sec TOL_SEC
```

## lyric

```
usage: 01world-montage lyric [-h] --lyrics LYRICS --photos PHOTOS [PHOTOS ...]
                             -o OUT [--size WxH] [--fps FPS] [--bpm BPM]
                             [--handle HANDLE] [--sfx] [--sfx-dir SFX_DIR]
                             [--sfx-db SFX_DB]
                             [--photo-treatment {auto,cutout}]
                             [--scene-beats SCENE_BEATS]
                             [--intro-beats INTRO_BEATS] [--seed SEED]
                             audio

positional arguments:
  audio

options:
  -h, --help            show this help message and exit
  --lyrics LYRICS       text file, one phrase per line (reviewed text, never
                        raw Whisper)
  --photos PHOTOS [PHOTOS ...]
                        photo files or a folder
  -o OUT, --out OUT
  --size WxH
  --fps FPS
  --bpm BPM             set the tempo instead of detecting it
  --handle HANDLE
  --sfx                 add sound effects: pop on each phrase, riser + whoosh
                        + thump on scene changes, stinger on the outro
                        (bundled CC0 set, built-in sounds as fallback)
  --sfx-dir SFX_DIR     folder of your own sound effects (roles found from
                        file and folder names); implies --sfx
  --sfx-db SFX_DB
  --photo-treatment {auto,cutout}
                        cutout: use supplied transparent PNGs with a white
                        outline, no automatic segmentation
  --scene-beats SCENE_BEATS
  --intro-beats INTRO_BEATS
  --seed SEED
```

## studio

```
usage: 01world-montage studio [-h] [-o OUT] [--spec SPEC]
                              [--layers LAYERS [LAYERS ...]] [--demo] [--list]
                              [--camera CAMERA] [--strength STRENGTH]
                              [--size SIZE] [--duration DURATION] [--fps FPS]
                              [--seed SEED] [--snap-at SNAP_AT] [--fog FOG]
                              [--light LIGHT] [--grain GRAIN]
                              [--vignette VIGNETTE] [--watermark WATERMARK]
                              [--wm-pos {tl,tr,bl,br}]
                              [--wm-opacity WM_OPACITY] [--bumper BUMPER]
                              [--bumper-sec BUMPER_SEC] [--still STILL]

options:
  -h, --help            show this help message and exit
  -o OUT, --out OUT
  --spec SPEC           scene file (YAML or JSON)
  --layers LAYERS [LAYERS ...]
                        images: the first is the background, the rest go from
                        far to near
  --demo                use the built-in synthetic demo layers
  --list                list cameras and export presets
  --camera CAMERA       camera move (see --list)
  --strength STRENGTH   camera strength, default 1
  --size SIZE           vertical, square, wide, preview or WxH
  --duration DURATION
  --fps FPS
  --seed SEED
  --snap-at SNAP_AT     seconds: layers fly in scattered and snap into place
                        at this time
  --fog FOG
  --light LIGHT
  --grain GRAIN
  --vignette VIGNETTE
  --watermark WATERMARK
                        PNG with alpha
  --wm-pos {tl,tr,bl,br}
  --wm-opacity WM_OPACITY
  --bumper BUMPER       image or video appended at the end (the bumper slot)
  --bumper-sec BUMPER_SEC
  --still STILL         write one PNG of this second instead of a video
```

## join

```
usage: 01world-montage join [-h] -o OUT --clip PATH[|A-B][|TRANSITION[:SEC]]
                            [--transition TRANSITION]
                            [--transition-sec TRANSITION_SEC] [--size SIZE]
                            [--fit FIT] [--fps FPS]

options:
  -h, --help            show this help message and exit
  -o OUT, --out OUT
  --clip PATH[|A-B][|TRANSITION[:SEC]]
                        a clip, in order. Optional trim A-B seconds and the
                        transition into this clip. Repeat
  --transition TRANSITION
                        default transition: crossfade, slide, wipe, zoom,
                        glitch, flash, whip, dip, cut
  --transition-sec TRANSITION_SEC
  --size SIZE           vertical (1080x1920), square, wide
  --fit FIT             cover (fill and crop, default) or contain (black bars)
  --fps FPS
```

## before-after

```
usage: 01world-montage before-after [-h] -o OUT [--hold HOLD] [--wipe WIPE]
                                    [--tail TAIL]
                                    before after

positional arguments:
  before
  after

options:
  -h, --help         show this help message and exit
  -o OUT, --out OUT
  --hold HOLD
  --wipe WIPE
  --tail TAIL
```

## blender

```
usage: 01world-montage blender [-h] [--template TEMPLATE] [--image IMAGE]
                               [--no-reflect] [--text TEXT] -o OUT
                               [--theme THEME] [--product PRODUCT]
                               [--product-model PRODUCT_MODEL] [--model MODEL]
                               [--base BASE] [--hair HAIR]
                               [--hair-color HAIR_COLOR] [--style STYLE]
                               [--lighting LIGHTING] [--shot SHOT]
                               [--foreground-prop FOREGROUND_PROP]
                               [--grade GRADE] [--before-after] [--env ENV]
                               [--screen-image SCREEN_IMAGE] [--sign SIGN]
                               [--outfit OUTFIT]
                               [--outfit-colors OUTFIT_COLORS]
                               [--gender GENDER] [--skin SKIN]
                               [--clothes CLOTHES] [--samples SAMPLES]
                               [--list-assets] [--skin-tone SKIN_TONE]
                               [--no-hdri] [--no-character] [--anim ANIM]
                               [--move MOVE] [--seconds SECONDS]
                               [--preset PRESET] [--size SIZE]
                               [--engine ENGINE] [--front FRONT] [--side SIDE]
                               [--bg BG] [--bg2 BG2] [--depth DEPTH]
                               [--transparent]

options:
  -h, --help            show this help message and exit
  --template TEMPLATE   title3d (hero shot when --image is given) or world
                        (imaginary night scene with character, 3D product and
                        title)
  --image IMAGE         product photo (PNG with transparency, or any photo:
                        free cut-out is tried) for the hero shot
  --no-reflect
  --text TEXT           title text; use | for a new line, e.g. "01 World|حلقة
                        جديدة"
  -o OUT, --out OUT
  --theme THEME         world: night or desert
  --product PRODUCT     world: bottle, can, jar or none
  --product-model PRODUCT_MODEL
                        world: your own 3D model (.glb, .gltf, .obj) as the
                        product
  --model MODEL         character: your own rigged .glb/.gltf (default: free
                        Quaternius mannequin)
  --base BASE           character: free human base body (male or female,
                        Quaternius Universal Base Characters) instead of the
                        mannequin
  --hair HAIR           character with --base: Hair_SimpleParted, Hair_Buzzed,
                        Hair_Long, Hair_Buns, Hair_BuzzedFemale, Hair_Beard
                        (comma to combine)
  --hair-color HAIR_COLOR
                        hex, e.g. #2A1A12
  --style STYLE         character: clay (grey layout look) or final
  --lighting LIGHTING   character: duo (teal key + orange rim) or studio
  --shot SHOT           character: closeup (70mm, shallow depth of field, off-
                        centre) or full
  --foreground-prop FOREGROUND_PROP
                        character: .glb placed close to the lens, blurred
  --grade GRADE         character: cine (filmic curve, teal shadows, warm
                        highlights, vignette)
  --before-after        character: also render the clay version and write OUT
                        with a clay-to-final wipe
  --env ENV             character: neon-street (procedural night street) or
                        office (open plan, desks, monitors, chairs, glass
                        meeting room, plants)
  --screen-image SCREEN_IMAGE
                        office: image shown on the monitors (default:
                        generated dashboards)
  --sign SIGN           neon-street: sign texts, | between signs, e.g. "01
                        WORLD|OPEN 24H" (Arabic ok)
  --outfit OUTFIT       character with --base: casual, suit, hoodie or sport
                        (clothes fitted to the body and rigged with it)
  --outfit-colors OUTFIT_COLORS
                        hex list top,bottom,shoes e.g. #2F5D6B,#222B3A,#EDEDED
  --gender GENDER       human: male or female
  --skin SKIN           human: skin name, e.g. middleage_caucasian_male,
                        young_african_female
  --clothes CLOTHES     human: comma list of clothes, e.g.
                        toigo_male_suit_3,shoes03
  --samples SAMPLES     human: Cycles samples (overrides the preset)
  --list-assets         human: print installed hair, clothes, skins
  --skin-tone SKIN_TONE
                        human: hex multiply tint for skin, e.g. #F0B98A
  --no-hdri
  --no-character
  --anim ANIM           world: character animation (Idle_Loop, Walk_Loop,
                        Sitting_Talking_Loop, Dance_Loop, ...)
  --move MOVE           camera move: orbit, push, rise, swing, still
  --seconds SECONDS
  --preset PRESET       draft (fast preview), standard, final (slow, full
                        size)
  --size SIZE           vertical, square, wide
  --engine ENGINE       eevee (fast) or cycles (slow, real light)
  --front FRONT
  --side SIDE
  --bg BG
  --bg2 BG2
  --depth DEPTH         extrusion depth (title width = 6)
  --transparent         also keep PNG frames with alpha in OUT_frames/
```

## accents

```
usage: 01world-montage accents [-h] [-o OUT] [--words WORDS] [--spec SPEC]
                               [--punch PUNCH] [--stroke STROKE]
                               [--auto-punch N] [--check] [--auto-place]
                               [--replace-caption]
                               video

positional arguments:
  video

options:
  -h, --help         show this help message and exit
  -o OUT, --out OUT
  --words WORDS      word timings: JSON [{w,start,end}] or lines 'start end
                     word'
  --spec SPEC        YAML/JSON file with items: [{type: punch|stroke, word|at,
                     ...}]
  --punch PUNCH      word to show large when spoken (repeat). Needs --words
  --stroke STROKE    SECONDS:X,Y,W,H[:shape] hand-drawn stroke, box as
                     fractions, shape underline|circle|box|scribble (repeat)
  --auto-punch N     also punch up to N words picked from the word timings
                     (numbers first, then long words, 3 s apart)
  --check            do not render: report items that crowd existing content
                     (24px gap at 720 wide) or leave the 20-78% band
  --auto-place       move colliding punch words to a free spot inside the
                     content band when one exists
  --replace-caption  a punch word takes the place of the caption pill on
                     screen at that word (covers it for its whole time). Fails
                     if there is no legal place. Add keep_caption: true to an
                     item when its pill carries meaning: the punch word is
                     dropped instead
```

## rhythm

```
usage: 01world-montage rhythm [-h] --words WORDS [--total TOTAL]
                              [--hook-seconds HOOK_SECONDS]
                              [--hook-every HOOK_EVERY]
                              [--body-every BODY_EVERY] [--max-shot MAX_SHOT]
                              [--min-shot MIN_SHOT] [--changes] [--snap SNAP]
                              [--check CHECK]

options:
  -h, --help            show this help message and exit
  --words WORDS
  --total TOTAL         video length in seconds (default: end of last word)
  --hook-seconds HOOK_SECONDS
  --hook-every HOOK_EVERY
  --body-every BODY_EVERY
  --max-shot MAX_SHOT   warn when a shot is longer than this (seconds)
  --min-shot MIN_SHOT
  --changes             with --check: also count new on-screen elements (no
                        hard cut) as new visuals; for animated-element reels
  --snap SNAP           how far (s) a cut may move to land on a phrase start
  --check CHECK         existing video to check: detects its cuts and warns
                        about long shots and cuts off phrase starts
```

## track-text

```
usage: 01world-montage track-text [-h] --text TEXT -o OUT [--at AT]
                                  [--start START] [--end END] [--size SIZE]
                                  [--follow FOLLOW] [--behind] [--3d]
                                  [--preset PRESET]
                                  video

positional arguments:
  video

options:
  -h, --help         show this help message and exit
  --text TEXT        title; | = new line
  -o OUT, --out OUT
  --at AT            anchor X,Y as fractions of the frame, in the frame at
                     --start
  --start START
  --end END
  --size SIZE        title width as a fraction of the frame width
  --follow FOLLOW    1 = stuck to the scene, 0 = fixed on screen
  --behind           the person stays in front of the text (person matte)
  --3d               3D title rendered by Blender (needs Blender)
  --preset PRESET    Blender preset for --3d: draft, standard, final
```

## doctor

```
usage: 01world-montage doctor [-h]

options:
  -h, --help  show this help message and exit
```

## batch

```
usage: 01world-montage batch [-h] [--style STYLE] [--out-dir OUT_DIR]
                             [--lang LANG]
                             folder

positional arguments:
  folder

options:
  -h, --help         show this help message and exit
  --style STYLE
  --out-dir OUT_DIR
  --lang LANG
```

## mcp

```
usage: 01world-montage mcp [-h] [--http PORT] [--host HOST]

options:
  -h, --help   show this help message and exit
  --http PORT  serve over HTTP instead of stdio
  --host HOST
```

## agent

```
usage: 01world-montage agent [-h] [-o OUT] [--video VIDEO] [--scenes SCENES]
                             [--lang LANG] [--quality {draft,standard,high}]
                             [--preset {tiktok,shorts,reels,square,landscape,preview}]
                             [--transcript TRANSCRIPT] [--plan-only]
                             [--no-llm]
                             idea

positional arguments:
  idea

options:
  -h, --help            show this help message and exit
  -o OUT, --out OUT
  --video VIDEO         edit this footage instead of building a story
  --scenes SCENES
  --lang LANG
  --quality {draft,standard,high}
  --preset {tiktok,shorts,reels,square,landscape,preview}
  --transcript TRANSCRIPT
  --plan-only           print the plan, render nothing
  --no-llm
```

## params

```
usage: 01world-montage params [-h] [--json]

options:
  -h, --help  show this help message and exit
  --json
```

## highlights

```
usage: 01world-montage highlights [-h] [--out-dir OUT_DIR] [--count COUNT]
                                  [--min MIN] [--max MAX] [--lang LANG]
                                  [--words-json WORDS_JSON] [--find-only]
                                  [--style STYLE]
                                  [--quality {draft,standard,high}]
                                  [--preset PRESET]
                                  video

positional arguments:
  video

options:
  -h, --help            show this help message and exit
  --out-dir OUT_DIR
  --count COUNT
  --min MIN
  --max MAX
  --lang LANG
  --words-json WORDS_JSON
                        reviewed words file [{w,start,end}] for the whole
                        video
  --find-only
  --style STYLE
  --quality {draft,standard,high}
  --preset PRESET
```

## analyze

```
usage: 01world-montage analyze [-h] video [video ...]

positional arguments:
  video

options:
  -h, --help  show this help message and exit
```

## stickman

```
usage: 01world-montage stickman [-h] [-o OUT] [--video VIDEO] [--list]
                                [--style {classic,bold,friendly,neon}]
                                [--color COLOR]
                                [--expression {happy,sad,angry,surprised,neutral}]
                                [--ratio {vertical,square,wide}]
                                [--scale SCALE] [--fps FPS] [--bg BG]
                                [--onion ONION] [--x X] [--ground GROUND]
                                [--size SIZE] [--start START] [--no-loop]
                                [--sheet SHEET]
                                [commands]

positional arguments:
  commands              e.g. "walk 2, wave 1.5 say "Hi", jump, يرقص 3"

options:
  -h, --help            show this help message and exit
  -o OUT, --out OUT
  --video VIDEO         overlay on this video instead of a standalone file
  --list                list actions
  --style {classic,bold,friendly,neon}
  --color COLOR
  --expression {happy,sad,angry,surprised,neutral}
  --ratio {vertical,square,wide}
  --scale SCALE         output size multiplier (1 = 1080 px wide)
  --fps FPS
  --bg BG               #RRGGBB background (mp4 defaults to petrol)
  --onion ONION         ghost frames (onion skin)
  --x X                 overlay: start x, 0 to 1
  --ground GROUND       overlay: floor line, 0 to 1
  --size SIZE           overlay: figure height as a fraction of the video
  --start START         overlay: start second
  --no-loop
  --sheet SHEET         also write a contact sheet PNG
```

## shortcut

```
usage: 01world-montage shortcut [-h] [--folder FOLDER]

options:
  -h, --help       show this help message and exit
  --folder FOLDER  where to put it (default: your Desktop)
```

## ui

```
usage: 01world-montage ui [-h] [--port PORT] [--host HOST] [--no-open]

options:
  -h, --help   show this help message and exit
  --port PORT
  --host HOST
  --no-open
```
