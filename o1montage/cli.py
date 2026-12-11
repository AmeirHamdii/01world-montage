"""Command line: 01world-montage <command>."""
from __future__ import annotations
import argparse, sys, json, sys
from pathlib import Path
from . import __version__


def _p(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2, default=str))


def _ranges(txt):
    out = []
    for part in (txt or "").split(","):
        if "-" in part:
            a, b = part.split("-", 1)
            out.append((float(a), float(b)))
    return out


def main(argv=None):
    from .asr import CaptionReviewRequired
    try:
        return _main(argv)
    except CaptionReviewRequired as e:
        print(str(e), file=sys.stderr)
        raise SystemExit(3)


def _main(argv=None):
    ap = argparse.ArgumentParser(prog="01world-montage", description="Raw video or an idea in, a publish-ready Arabic reel out.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    mo = sub.add_parser("making-of", help="render an original procedural story plus studio visualisation from shot-list JSON")
    mo.add_argument("spec");mo.add_argument("-o","--out",required=True)
    ui = sub.add_parser("ui-mograph", help="beat-mapped zoom-through reel from fake-screen scenes (JSON)")
    ui.add_argument("spec");ui.add_argument("-o","--out",required=True);ui.add_argument("--audio",help="optional own track; beats are estimated from it")
    pa = sub.add_parser("parallax", help="turn still images into depth scenes (2.5D camera moves, one shared grade, sound bed) from a scenes JSON")
    pa.add_argument("spec", help='JSON: {"scenes":[{"image","line","duration","claim","claim_source","asset":{"title","page","source_url","license"}}]}')
    pa.add_argument("-o", "--out", required=True)
    pa.add_argument("--size", default="720x1280")
    pa.add_argument("--transition", default="pushthrough", choices=["pushthrough", "dissolve", "cut"])
    pa.add_argument("--no-color-match", action="store_true", help="keep each image's own colours")
    pa.add_argument("--audio", help="your own audio file (default: an original wind bed made in code); it is normalised to -14 LUFS, -1.5 dBFS peak, 48 kHz")
    pa.add_argument("--allow-unsourced-claims", action="store_true", help="warn instead of stopping when a caption marked claim=true has no claim_source")

    il = sub.add_parser("illustrate", help="local concept graphics, not free-form image generation")
    il.add_argument("concept", nargs="?", default="", help="icon ID or exact Arabic meaning; --search lists the library")
    il.add_argument("-o", "--out", help="SVG, PNG or MP4")
    il.add_argument("--size", type=int, default=720); il.add_argument("--seconds", type=float, default=3)
    il.add_argument("--animate", action="store_true", help="animate bars/signals, no zoom; MP4 only")
    il.add_argument("--search", default=None, help="search AR/EN catalogue, empty string lists all")
    il.add_argument("--category", help="catalogue category")
    il.add_argument("--three-d", action="store_true", help="local Blender PNG preview plus editable blend")
    il.add_argument("--transparent", action="store_true", help="transparent SVG/PNG")
    r = sub.add_parser("reel", help="raw video -> finished reel")
    r.add_argument("video"); r.add_argument("-o", "--out")
    r.add_argument("--style", default="hormozi"); r.add_argument("--lang", default="ar")
    r.add_argument("--music", default="auto", help="auto | none | hype | chill | cinematic | path/to/music.mp3")
    r.add_argument("--music-db", type=float, default=-17)
    r.add_argument("--hook"); r.add_argument("--cta"); r.add_argument("--handle")
    r.add_argument("--lower-third", help='"Name|Role"')
    r.add_argument("--broll", default="auto", choices=["auto", "off"]); r.add_argument("--no-sfx", action="store_true")
    r.add_argument("--keep-silence", action="store_true"); r.add_argument("--reframe", default="face", choices=["face", "center"])
    r.add_argument("--preset", default="tiktok", choices=["tiktok", "shorts", "reels", "square", "landscape", "preview"])
    r.add_argument("--whisper", default="auto", help="auto (Arabic: medium if the RAM allows, else small) | tiny | base | small | medium | large-v3")
    r.add_argument("--confirm-captions", action="store_true", help="accept machine-made Arabic captions without a review step (default: stop and write <output>.review.srt first)")
    r.add_argument("--transcript", help="known text (file or string) instead of speech recognition")
    r.add_argument("--align", choices=["auto", "proportional"], default="auto", help="how the transcript is timed (auto = on the speech-recognition clock)")
    r.add_argument("--hook-style", choices=["pop", "sweep", "rise"], default="pop", help="how the hook title appears (optional)")
    r.add_argument("--hl-box", default="none", choices=["none", "coral", "yellow", "mint", "white"], help="colour box behind the active caption word (optional, off by default)")
    r.add_argument("--cap-x", type=float, default=None, help="caption centre, 0..1 of width (optional; default = style position)")
    r.add_argument("--cap-y", type=float, default=None, help="caption centre, 0..1 of height (optional; default = style position)")
    r.add_argument("--cap-pos", action="append", metavar="N=X,Y", help="position for caption block N (0-based), e.g. 3=0.5,0.3 (repeatable)")
    r.add_argument("--cap-motion", choices=["none", "slide", "pop", "rise", "drift"], default="none", help="entrance/idle motion for caption blocks (optional)")
    r.add_argument("--cap-motion-dur", type=float, default=0.25, help="seconds the entrance takes")
    r.add_argument("--cap-behind", action="store_true", help="put captions behind the person (needs the free person matte; falls back to in front)")
    r.add_argument("--cap-guides", action="store_true", help="draw safe-area guides (preview only)")
    r.add_argument("--cap-tilt", type=float, default=None, help="caption rotation in degrees (optional)")
    r.add_argument("--cap-skew", type=float, default=None, help="caption slant/italic shear, about -0.4..0.4 (optional)")
    r.add_argument("--cap-persp", type=float, default=None, help="3D-ish perspective tilt, -1..1 (optional)")
    r.add_argument("--cap-tilt-motion", choices=["none", "in", "wobble", "settle"], default=None, help="animated tilt: in, wobble, settle")
    r.add_argument("--cap-tilt-at", action="append", metavar="N=DEG", help="rotation for caption block N, e.g. 2=-8 (repeatable)")
    r.add_argument("--cap-preset", choices=["none", "comic", "swing", "slant", "tilt3d", "poster"], default="none", help="bundle of tilt and motion defaults; explicit options win")
    from . import textlib as _tl
    r.add_argument("--cap-anim", choices=["none"] + list(_tl.ANIMS), default="none", help="text animation from the library (optional; see `library`)")
    r.add_argument("--cap-anim-dur", type=float, default=0.3, help="seconds the text animation takes")
    r.add_argument("--lut", default=None, help="colour LUT: teal_orange | warm_film | cool_clean | mono | punch | anime | fuji | path to a 3D .cube (optional)")
    r.add_argument("--lut-strength", type=float, default=1.0, help="0..1 mix of the LUT")
    r.add_argument("--bg", dest="bg_mode", default="none", choices=["none", "remove", "color", "gradient", "blur", "image", "video"], help="background behind the speaker (free person matte): remove (solid colour), color, gradient, blur, image, video")
    r.add_argument("--bg-color", default="#0B4F5C"); r.add_argument("--bg-color2", default="#071C22", help="second colour for gradient")
    r.add_argument("--bg-image", default=None, help="image or video file for --bg image|video"); r.add_argument("--bg-blur", type=int, default=28)
    r.add_argument("--add-audio", action="append", metavar="PATH[@START[@DB]]", help="mix in your own sound (voiceover, sfx, music bed) at a start time in seconds and gain in dB (repeatable)")
    r.add_argument("--anime-look", type=float, default=0.0, help="0..1 anime look on the whole clip: flat colour, outlines, glow (optional, off by default)")
    r.add_argument("--anime-morph", default=None, metavar="START[:DUR]", help="live-action to anime morph starting at START seconds over DUR seconds (default 1.1): ink wipe, speed lines, shock rings; stays anime afterwards")
    r.add_argument("--anime-palette", default="neon", choices=["neon", "sunset", "natural"])
    r.add_argument("--anime-night", action="store_true", help="with the anime look: person stays bright pink-violet, the background goes to a dark night palette (uses the free person matte)")
    r.add_argument("--echo", choices=["none", "emphasis", "always"], default="none", help="ghost trail on the subject (optional, off by default)")
    r.add_argument("--words-json", help="reviewed words file [{w,start,end}] (from `transcribe`, corrected by hand)")
    r.add_argument("--emphasis", nargs="*", default=[]); r.add_argument("--no-progress-bar", action="store_true")
    r.add_argument("--denoise", action="store_true"); r.add_argument("--max-seconds", type=float)
    r.add_argument("--brand"); r.add_argument("--seed", type=int, default=3)
    r.add_argument("--quality", choices=["draft", "standard", "high"], help="output quality (default: brand.yaml or standard)")
    r.add_argument("--config", help="project.yaml with any parameter (see `params`); flags you pass win")
    r.add_argument("--no-zoom", action="store_true", help="no zoom at all (flat framing, no punch-ins)")
    r.add_argument("--no-zoom-ranges", help='seconds where zoom is off, e.g. "3-6,10-12"')
    r.add_argument("--pacing", choices=["relaxed", "balanced", "fast", "hyper"], help="cut pacing (default: brand.yaml or balanced)")
    r.add_argument("--zoom-style", choices=["contextual", "creator", "gentle", "smooth", "punchy", "cinematic", "dynamic", "none"], help="zoom look (default none; contextual = only on emphasis)")
    r.add_argument("--transitions", choices=["pro", "mixed", "smooth", "energetic", "clean", "cut"], help="transition look (default pro: mostly hard cuts)")
    r.add_argument("--auto-stickers", action="store_true", help="icons on common keywords"); r.add_argument("--sticker", action="append", metavar="WORD=ICON", help="icon above a word, repeatable"); r.add_argument("--look", choices=["pro-clean", "neon-creator"], help="one-name look bundle"); r.add_argument("--progress-color", help="#RRGGBB"); r.add_argument("--progress-height", type=int); r.add_argument("--progress-pos", choices=["bottom", "top", "bottom-safe"], default="bottom"); r.add_argument("--reframe-mode", choices=["auto", "fill", "fit"], default="auto", help="fill crops, fit keeps the whole frame sharp on a blurred backdrop")

    s = sub.add_parser("story", help="idea or script -> scenes with voiceover")
    s.add_argument("script", nargs="?", help="text/yaml/json file or inline text, one scene per line")
    s.add_argument("--idea"); s.add_argument("-o", "--out")
    s.add_argument("--style", default="hormozi"); s.add_argument("--voice", default="egypt-male")
    s.add_argument("--rate", default="+0%"); s.add_argument("--music", default="auto"); s.add_argument("--music-db", type=float, default=-17)
    s.add_argument("--no-outro", action="store_true"); s.add_argument("--cta"); s.add_argument("--no-sfx", action="store_true")
    s.add_argument("--preset", default="tiktok", choices=["tiktok", "shorts", "reels", "square", "landscape", "preview"])
    s.add_argument("--brand"); s.add_argument("--seed", type=int, default=3)
    s.add_argument("--quality", choices=["draft", "standard", "high"], help="output quality (default: brand.yaml or standard)")


    t = sub.add_parser("tts", help="voiceover only"); t.add_argument("text"); t.add_argument("-o", "--out"); t.add_argument("--voice", default="egypt-male"); t.add_argument("--rate", default="+0%")
    tr = sub.add_parser("transcribe", help="speech to timed words"); tr.add_argument("video"); tr.add_argument("--lang", default="ar"); tr.add_argument("--model", default="auto")
    lb = sub.add_parser("library", help="browse the text library: writing styles and text animations")
    lb.add_argument("--kind", choices=["style", "anim"]); lb.add_argument("--tag"); lb.add_argument("--search"); lb.add_argument("--json", action="store_true")
    lb.add_argument("--sheet", metavar="PNG", help="write a contact sheet of the matching items"); lb.add_argument("--lang", default="ar", choices=["ar", "en"])
    sub.add_parser("styles", help="list caption styles")
    pv = sub.add_parser("preview-styles", help="render one image with all caption styles"); pv.add_argument("-o", "--out"); pv.add_argument("--text", default="أهلاً بيكم في ٠١ وورلد")
    st = sub.add_parser("stock", help="find a free stock image/video"); st.add_argument("query"); st.add_argument("--prefer", default="image")
    q = sub.add_parser("qa", help="quality checks + contact sheet"); q.add_argument("video"); q.add_argument("--max-seconds", type=float, default=90); q.add_argument("--transcript")
    th = sub.add_parser("thumbnail", help="cover image"); th.add_argument("video"); th.add_argument("-o", "--out"); th.add_argument("--title"); th.add_argument("--at", type=float)
    ed = sub.add_parser("edit", help="cut, keep, reorder, speed, reverse or freeze parts of a finished video (captions stay as they are)")
    ed.add_argument("video"); ed.add_argument("-o", "--out", required=True)
    ed.add_argument("--seg", action="append", required=True, metavar="A-B[@SPEED[>TO]][r]|fT:SEC", help="keep seconds A to B (in this order), optional speed 0.25-4 (A-B@1>3 = smooth speed ramp from 1x to 3x), r = reverse, fT:SEC = freeze frame at T for SEC seconds. Repeat; the order is the result order")
    vf = sub.add_parser("verify", help="check a finished render against what you expect (duration, size, fps, audio, loudness, file size); unreadable values fail as not_measured")
    vf.add_argument("video"); vf.add_argument("--duration", type=float); vf.add_argument("--size", metavar="WxH"); vf.add_argument("--fps", type=float)
    vf.add_argument("--audio", choices=["yes", "no"]); vf.add_argument("--lufs", type=float); vf.add_argument("--max-mb", type=float); vf.add_argument("--tol-sec", type=float, default=0.3)
    ly = sub.add_parser("lyric", help="lyric-edit preset: beat-grid lyric video from a reviewed lyric file, photos and a song (candy style)")
    ly.add_argument("audio"); ly.add_argument("--lyrics", required=True, help="text file, one phrase per line (reviewed text, never raw Whisper)")
    ly.add_argument("--photos", required=True, nargs="+", help="photo files or a folder"); ly.add_argument("-o", "--out", required=True)
    ly.add_argument("--size", default="720x720", metavar="WxH"); ly.add_argument("--fps", type=int, default=24)
    ly.add_argument("--bpm", type=float, help="set the tempo instead of detecting it"); ly.add_argument("--handle", default="@01worldagency")
    ly.add_argument("--sfx", action="store_true", help="add sound effects: pop on each phrase, riser + whoosh + thump on scene changes, stinger on the outro (bundled CC0 set, built-in sounds as fallback)"); ly.add_argument("--sfx-dir", help="folder of your own sound effects (roles found from file and folder names); implies --sfx"); ly.add_argument("--sfx-db", type=float, default=-3.0)
    ly.add_argument("--photo-treatment", choices=["auto", "cutout"], default="auto", help="cutout: use supplied transparent PNGs with a white outline, no automatic segmentation")
    ly.add_argument("--scene-beats", type=int, default=4); ly.add_argument("--intro-beats", type=int, default=0); ly.add_argument("--seed", type=int, default=3)
    st = sub.add_parser("studio", help="layered scene builder: 2-8 layers in depth, virtual camera moves, fog/light/grain, export presets, bumper and watermark")
    st.add_argument("-o", "--out"); st.add_argument("--spec", help="scene file (YAML or JSON)"); st.add_argument("--layers", nargs="+", help="images: the first is the background, the rest go from far to near")
    st.add_argument("--demo", action="store_true", help="use the built-in synthetic demo layers"); st.add_argument("--list", action="store_true", help="list cameras and export presets")
    st.add_argument("--camera", help="camera move (see --list)"); st.add_argument("--strength", type=float, help="camera strength, default 1"); st.add_argument("--size", help="vertical, square, wide, preview or WxH")
    st.add_argument("--duration", type=float); st.add_argument("--fps", type=int); st.add_argument("--seed", type=int)
    st.add_argument("--snap-at", type=float, help="seconds: layers fly in scattered and snap into place at this time")
    st.add_argument("--fog", type=float); st.add_argument("--light", type=float); st.add_argument("--grain", type=float); st.add_argument("--vignette", type=float)
    st.add_argument("--watermark", help="PNG with alpha"); st.add_argument("--wm-pos", default="br", choices=["tl", "tr", "bl", "br"]); st.add_argument("--wm-opacity", type=float, default=0.85)
    st.add_argument("--bumper", help="image or video appended at the end (the bumper slot)"); st.add_argument("--bumper-sec", type=float, default=1.5)
    st.add_argument("--still", type=float, help="write one PNG of this second instead of a video")
    jn = sub.add_parser("join", help="join several clips into one video with per-clip trim and transitions")
    jn.add_argument("-o", "--out", required=True)
    jn.add_argument("--clip", action="append", required=True, metavar="PATH[|A-B][|TRANSITION[:SEC]]", help="a clip, in order. Optional trim A-B seconds and the transition into this clip. Repeat")
    jn.add_argument("--transition", default="crossfade", help="default transition: crossfade, slide, wipe, zoom, glitch, flash, whip, dip, cut")
    jn.add_argument("--transition-sec", type=float, default=0.4)
    jn.add_argument("--size", default="vertical", help="vertical (1080x1920), square, wide")
    jn.add_argument("--fit", default="cover", help="cover (fill and crop, default) or contain (black bars)")
    jn.add_argument("--fps", type=int, default=30)
    ba = sub.add_parser("before-after", help="wipe from one video to another (e.g. clay layout to finished render)")
    ba.add_argument("before"); ba.add_argument("after"); ba.add_argument("-o", "--out", required=True)
    ba.add_argument("--hold", type=float, default=0.8); ba.add_argument("--wipe", type=float, default=1.6); ba.add_argument("--tail", type=float, default=1.0)
    bl = sub.add_parser("blender", help="3D scenes with Blender (free, headless): 3D title with camera move, more templates coming")
    bl.add_argument("--template", default="title3d", help="title3d (hero shot when --image is given) or world (imaginary night scene with character, 3D product and title)")
    bl.add_argument("--image", help="product photo (PNG with transparency, or any photo: free cut-out is tried) for the hero shot"); bl.add_argument("--no-reflect", action="store_true")
    bl.add_argument("--text", help='title text; use | for a new line, e.g. "01 World|حلقة جديدة"')
    bl.add_argument("-o", "--out", required=True)
    bl.add_argument("--theme", default="night", help="world: night or desert"); bl.add_argument("--product", default="bottle", help="world: bottle, can, jar or none"); bl.add_argument("--product-model", help="world: your own 3D model (.glb, .gltf, .obj) as the product"); bl.add_argument("--model", help="character: your own rigged .glb/.gltf (default: free Quaternius mannequin)"); bl.add_argument("--base", help="character: free human base body (male or female, Quaternius Universal Base Characters) instead of the mannequin"); bl.add_argument("--hair", help="character with --base: Hair_SimpleParted, Hair_Buzzed, Hair_Long, Hair_Buns, Hair_BuzzedFemale, Hair_Beard (comma to combine)"); bl.add_argument("--hair-color", help="hex, e.g. #2A1A12"); bl.add_argument("--style", help="character: clay (grey layout look) or final"); bl.add_argument("--lighting", help="character: duo (teal key + orange rim) or studio"); bl.add_argument("--shot", help="character: closeup (70mm, shallow depth of field, off-centre) or full"); bl.add_argument("--foreground-prop", help="character: .glb placed close to the lens, blurred"); bl.add_argument("--grade", help="character: cine (filmic curve, teal shadows, warm highlights, vignette)"); bl.add_argument("--before-after", action="store_true", help="character: also render the clay version and write OUT with a clay-to-final wipe"); bl.add_argument("--env", help="character: neon-street (procedural night street) or office (open plan, desks, monitors, chairs, glass meeting room, plants)"); bl.add_argument("--screen-image", help="office: image shown on the monitors (default: generated dashboards)"); bl.add_argument("--sign", help="neon-street: sign texts, | between signs, e.g. \"01 WORLD|OPEN 24H\" (Arabic ok)"); bl.add_argument("--outfit", help="character with --base: casual, suit, hoodie or sport (clothes fitted to the body and rigged with it)"); bl.add_argument("--outfit-colors", help="hex list top,bottom,shoes e.g. #2F5D6B,#222B3A,#EDEDED"); bl.add_argument("--gender", default="male", help="human: male or female"); bl.add_argument("--skin", help="human: skin name, e.g. middleage_caucasian_male, young_african_female"); bl.add_argument("--clothes", help="human: comma list of clothes, e.g. toigo_male_suit_3,shoes03"); bl.add_argument("--samples", type=int, help="human: Cycles samples (overrides the preset)"); bl.add_argument("--list-assets", action="store_true", help="human: print installed hair, clothes, skins"); bl.add_argument("--skin-tone", default=None, help="human: hex multiply tint for skin, e.g. #F0B98A"); bl.add_argument("--no-hdri", action="store_true"); bl.add_argument("--no-character", action="store_true"); bl.add_argument("--anim", default="Idle_Talking_Loop", help="world: character animation (Idle_Loop, Walk_Loop, Sitting_Talking_Loop, Dance_Loop, ...)")
    bl.add_argument("--move", default="orbit", help="camera move: orbit, push, rise, swing, still")
    bl.add_argument("--seconds", type=float, default=3.0)
    bl.add_argument("--preset", default="draft", help="draft (fast preview), standard, final (slow, full size)")
    bl.add_argument("--size", default="vertical", help="vertical, square, wide")
    bl.add_argument("--engine", default="eevee", help="eevee (fast) or cycles (slow, real light)")
    bl.add_argument("--front", default="#F7F2E7"); bl.add_argument("--side", default="#FF8A70")
    bl.add_argument("--bg", default="#1B6272"); bl.add_argument("--bg2", default="#071F26")
    bl.add_argument("--depth", type=float, default=1.3, help="extrusion depth (title width = 6)")
    bl.add_argument("--transparent", action="store_true", help="also keep PNG frames with alpha in OUT_frames/")
    ac = sub.add_parser("accents", help="keyword punch and hand-drawn draw-on strokes over a video, timed to spoken words (no zoom)")
    ac.add_argument("video"); ac.add_argument("-o", "--out"); ac.add_argument("--words", help="word timings: JSON [{w,start,end}] or lines 'start end word'")
    ac.add_argument("--spec", help="YAML/JSON file with items: [{type: punch|stroke, word|at, ...}]")
    ac.add_argument("--punch", action="append", default=[], help="word to show large when spoken (repeat). Needs --words")
    ac.add_argument("--stroke", action="append", default=[], help="SECONDS:X,Y,W,H[:shape] hand-drawn stroke, box as fractions, shape underline|circle|box|scribble (repeat)")
    ac.add_argument("--auto-punch", type=int, default=0, metavar="N", help="also punch up to N words picked from the word timings (numbers first, then long words, 3 s apart)")
    ac.add_argument("--check", action="store_true", help="do not render: report items that crowd existing content (24px gap at 720 wide) or leave the 20-78%% band")
    ac.add_argument("--auto-place", action="store_true", help="move colliding punch words to a free spot inside the content band when one exists")
    ac.add_argument("--replace-caption", action="store_true", help="a punch word takes the place of the caption pill on screen at that word (covers it for its whole time). Fails if there is no legal place. Add keep_caption: true to an item when its pill carries meaning: the punch word is dropped instead")
    rh = sub.add_parser("rhythm", help="propose cut points on phrase starts from word timings; warn about shots that run too long")
    rh.add_argument("--words", required=True); rh.add_argument("--total", type=float, help="video length in seconds (default: end of last word)")
    rh.add_argument("--hook-seconds", type=float, default=6.0); rh.add_argument("--hook-every", type=float, default=1.5); rh.add_argument("--body-every", type=float, default=3.0)
    rh.add_argument("--max-shot", type=float, default=4.0, help="warn when a shot is longer than this (seconds)"); rh.add_argument("--min-shot", type=float, default=0.9)
    rh.add_argument("--changes", action="store_true", help="with --check: also count new on-screen elements (no hard cut) as new visuals; for animated-element reels")
    rh.add_argument("--snap", type=float, default=0.6, help="how far (s) a cut may move to land on a phrase start"); rh.add_argument("--check", help="existing video to check: detects its cuts and warns about long shots and cuts off phrase starts")
    tt = sub.add_parser("track-text", help="text stuck to the scene: follows camera motion, optional behind the person, optional 3D title")
    tt.add_argument("video"); tt.add_argument("--text", required=True, help="title; | = new line"); tt.add_argument("-o", "--out", required=True)
    tt.add_argument("--at", default="0.5,0.4", help="anchor X,Y as fractions of the frame, in the frame at --start")
    tt.add_argument("--start", type=float, default=0.5); tt.add_argument("--end", type=float)
    tt.add_argument("--size", type=float, default=0.7, help="title width as a fraction of the frame width")
    tt.add_argument("--follow", type=float, default=1.0, help="1 = stuck to the scene, 0 = fixed on screen")
    tt.add_argument("--behind", action="store_true", help="the person stays in front of the text (person matte)")
    tt.add_argument("--3d", dest="three_d", action="store_true", help="3D title rendered by Blender (needs Blender)")
    tt.add_argument("--preset", default="draft", help="Blender preset for --3d: draft, standard, final")
    sub.add_parser("doctor", help="check the installation")
    b = sub.add_parser("batch", help="run reel on every video in a folder"); b.add_argument("folder"); b.add_argument("--style", default="hormozi"); b.add_argument("--out-dir"); b.add_argument("--lang", default="ar")
    m = sub.add_parser("mcp", help="run the MCP server (Claude, ChatGPT, Gemini, Cursor, any MCP client)")
    m.add_argument("--http", type=int, metavar="PORT", help="serve over HTTP instead of stdio"); m.add_argument("--host", default="127.0.0.1")

    g = sub.add_parser("agent", help="editing agent: idea or story in, finished reel out (LLM optional)")
    g.add_argument("idea"); g.add_argument("-o", "--out"); g.add_argument("--video", help="edit this footage instead of building a story")
    g.add_argument("--scenes", type=int, default=6); g.add_argument("--lang", default="ar")
    g.add_argument("--quality", choices=["draft", "standard", "high"], default="standard")
    g.add_argument("--preset", default="tiktok", choices=["tiktok", "shorts", "reels", "square", "landscape", "preview"])
    g.add_argument("--transcript"); g.add_argument("--plan-only", action="store_true", help="print the plan, render nothing"); g.add_argument("--no-llm", action="store_true")
    pp = sub.add_parser("params", help="list every reel parameter with defaults and choices"); pp.add_argument("--json", action="store_true")
    hl = sub.add_parser("highlights", help="find the best moments of a long video and cut each into a captioned reel")
    hl.add_argument("video"); hl.add_argument("--out-dir", default="highlights"); hl.add_argument("--count", type=int, default=5)
    hl.add_argument("--min", type=float, default=20); hl.add_argument("--max", type=float, default=45); hl.add_argument("--lang", default="ar")
    hl.add_argument("--words-json", help="reviewed words file [{w,start,end}] for the whole video"); hl.add_argument("--find-only", action="store_true")
    hl.add_argument("--style", default="hormozi"); hl.add_argument("--quality", choices=["draft", "standard", "high"]); hl.add_argument("--preset", default="tiktok")
    an = sub.add_parser("analyze", help="measure the editing style of a reference video"); an.add_argument("video", nargs="+")
    sk = sub.add_parser("stickman", help="stickman animation from text commands: transparent WebM, GIF, MP4, or overlay on a video")
    sk.add_argument("commands", nargs="?", help='e.g. "walk 2, wave 1.5 say \"Hi\", jump, يرقص 3"'); sk.add_argument("-o", "--out", default="stickman.webm")
    sk.add_argument("--video", help="overlay on this video instead of a standalone file"); sk.add_argument("--list", action="store_true", help="list actions")
    sk.add_argument("--style", default="classic", choices=["classic", "bold", "friendly", "neon"]); sk.add_argument("--color", default="#F7F2E7")
    sk.add_argument("--expression", choices=["happy", "sad", "angry", "surprised", "neutral"]); sk.add_argument("--ratio", default="vertical", choices=["vertical", "square", "wide"])
    sk.add_argument("--scale", type=float, default=0.5, help="output size multiplier (1 = 1080 px wide)"); sk.add_argument("--fps", type=int, default=30)
    sk.add_argument("--bg", help="#RRGGBB background (mp4 defaults to petrol)"); sk.add_argument("--onion", type=int, default=0, help="ghost frames (onion skin)")
    sk.add_argument("--x", type=float, default=0.2, help="overlay: start x, 0 to 1"); sk.add_argument("--ground", type=float, default=0.92, help="overlay: floor line, 0 to 1")
    sk.add_argument("--size", type=float, default=0.34, help="overlay: figure height as a fraction of the video"); sk.add_argument("--start", type=float, default=0.0, help="overlay: start second")
    sk.add_argument("--no-loop", action="store_true"); sk.add_argument("--sheet", help="also write a contact sheet PNG")
    sc = sub.add_parser("shortcut", help="write a desktop shortcut that opens the editor from an icon (no terminal)")
    sc.add_argument("--folder", help="where to put it (default: your Desktop)")
    u = sub.add_parser("ui", help="open the local visual editor in your browser (Windows, Linux, macOS)")
    u.add_argument("--port", type=int, default=8787); u.add_argument("--host", default="127.0.0.1"); u.add_argument("--no-open", action="store_true")

    a = ap.parse_args(argv)
    from . import api
    if a.cmd == "stickman":
        from . import stickman as SK
        if a.list:
            print(json.dumps({"actions": SK.ACTIONS, "arabic": sorted(SK.ALIASES)}, ensure_ascii=False, indent=1)); return
        if not a.commands:
            ap.error("give commands, e.g. 'walk 2, wave 1.5, jump'")
        try:
            if a.video:
                _p(SK.overlay(a.video, a.out, a.commands, x=a.x, ground=a.ground, size=a.size, start=a.start, loop=not a.no_loop, style=a.style, color=a.color, expression=a.expression))
            else:
                W, H, hf = SK.ratio_size(a.ratio, a.scale)
                if a.sheet:
                    SK.sheet(a.commands, a.sheet, W // 3, H // 3, style=a.style, color=a.color, height_frac=hf, expression=a.expression, onion=a.onion)
                _p(SK.export(a.commands, a.out, W, H, a.fps, style=a.style, color=a.color, height_frac=hf, bg=a.bg, expression=a.expression, onion=a.onion))
        except ValueError as e:
            ap.exit(2, f"stickman: {e}\n")
        return
    if a.cmd == "analyze":
        from . import analyze as AN
        for v in a.video:
            print(AN.analyze(v))
        return
    if a.cmd == "library":
        from . import textlib
        items = [i for i in textlib.catalog() if (not a.kind or i["kind"] == a.kind) and (not a.tag or a.tag in i["tags"])
                 and (not a.search or a.search.lower() in (i["id"] + " " + i["desc"] + " " + i["name_ar"] + " " + " ".join(i["tags"])).lower())]
        if a.sheet:
            import cv2, numpy as np
            tiles = []
            for i in items:
                t = cv2.imdecode(np.frombuffer(textlib.thumb_png(i["kind"], i["id"], a.lang), np.uint8), 1)
                t = np.ascontiguousarray(t[:, :300]); cv2.putText(t, i["id"], (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1); tiles.append(t)
            while len(tiles) % 4: tiles.append(np.zeros_like(tiles[0]))
            cv2.imwrite(a.sheet, np.vstack([np.hstack(tiles[k:k + 4]) for k in range(0, len(tiles), 4)])); print(a.sheet)
        elif a.json:
            print(json.dumps(items, ensure_ascii=False, indent=1))
        else:
            for i in items:
                print(f"{i['kind']:5} {i['id']:14} {i['name_ar']:14} [{', '.join(i['tags'])}]  {i['desc']}")
        return 0
    if a.cmd == "params":
        from . import params as PR
        if a.json:
            _p(PR.REEL_PARAMS)
        else:
            for x in PR.REEL_PARAMS:
                ch = f"  [{' | '.join(map(str, x['choices']))}]" if x.get("choices") else ""
                print(f"{x['name']:16} {x['type']:5} default={x['default']!s:10} {x['help']}{ch}")
        return
    if a.cmd == "reel" and a.config:
        from . import params as PR
        try:
            cfg = PR.load_config(a.config)
        except ValueError as e:
            ap.exit(2, f"config error: {e}\n")
        cfg = cfg
        res = api.reel(a.video, a.out, **{**cfg, **{k: v for k, v in {"style": a.style if a.style != "hormozi" else None, "lang": a.lang if a.lang != "ar" else None,
                       "pacing": a.pacing, "zoom_style": a.zoom_style, "transitions": a.transitions, "quality": a.quality, "hook": a.hook, "cta": a.cta,
                       "transcript": a.transcript}.items() if v is not None}})
        _p(res); return
    if a.cmd == "reel":
        res = api.reel(a.video, a.out, style=a.style, lang=a.lang, music=a.music, music_db=a.music_db, hook=a.hook, cta=a.cta, handle=a.handle,
                       lower_third=a.lower_third, broll=a.broll, sfx=not a.no_sfx, silence=not a.keep_silence, reframe=a.reframe,
                       preset=a.preset, whisper=a.whisper, confirm_captions=a.confirm_captions, transcript=a.transcript, align=a.align, hook_style=a.hook_style, echo=a.echo, anime_look=a.anime_look, anime_morph=a.anime_morph, anime_palette=a.anime_palette, anime_night=a.anime_night, bg_mode=a.bg_mode, bg_color=a.bg_color, bg_color2=a.bg_color2, bg_image=a.bg_image, bg_blur=a.bg_blur,
                       audio_add=[dict(zip(("path", "start", "db"), [x for x in (q.split("@") + [None, None])[:3]])) for q in (a.add_audio or [])] or None, lut=a.lut, lut_strength=a.lut_strength, cap_anim=a.cap_anim, cap_anim_dur=a.cap_anim_dur, cap_tilt=a.cap_tilt, cap_skew=a.cap_skew, cap_persp=a.cap_persp, cap_tilt_motion=a.cap_tilt_motion, cap_tilts={int(k): float(v) for k, v in (x.split("=", 1) for x in (a.cap_tilt_at or []))}, cap_preset=a.cap_preset, cap_x=a.cap_x, cap_y=a.cap_y, cap_positions={int(k): [float(v) for v in q.split(",")] for k, q in (x.split("=", 1) for x in (a.cap_pos or []))}, cap_motion=a.cap_motion, cap_motion_dur=a.cap_motion_dur, cap_behind=a.cap_behind, cap_guides=a.cap_guides, hl_box=a.hl_box, emphasis=a.emphasis, progress_bar=not a.no_progress_bar, progress_color=a.progress_color, progress_height=a.progress_height, progress_pos=a.progress_pos, reframe_mode=a.reframe_mode, look=a.look, auto_stickers=a.auto_stickers, stickers=dict(x.split("=", 1) for x in (a.sticker or [])),
                       brand_file=a.brand, pacing=a.pacing, no_zoom=a.no_zoom, no_zoom_ranges=_ranges(a.no_zoom_ranges), zoom_style=a.zoom_style, transitions=a.transitions, quality=a.quality, denoise=a.denoise, max_seconds=a.max_seconds, seed=a.seed,
                       words_override=(json.load(open(a.words_json, encoding='utf-8')) if a.words_json else None))
        _p(res)
    elif a.cmd == "story":
        if not a.script and not a.idea:
            ap.error("give a script or --idea")
        _p(api.story(a.script, a.idea, a.out, style=a.style, voice=a.voice, rate=a.rate, music=a.music, music_db=a.music_db,
                     outro=not a.no_outro, cta=a.cta, sfx=not a.no_sfx, preset=a.preset, brand_file=a.brand, seed=a.seed, quality=a.quality))
    elif a.cmd == "tts":
        _p(api.tts_say(a.text, a.out, a.voice, a.rate))
    elif a.cmd == "transcribe":
        _p(api.transcribe(a.video, a.lang, a.model))
    elif a.cmd == "styles":
        _p(api.styles())
    elif a.cmd == "preview-styles":
        _p(api.preview_styles(a.out, a.text))
    elif a.cmd == "stock":
        _p(api.stock_search(a.query, a.prefer))
    elif a.cmd == "qa":
        res = api.qa(a.video, max_seconds=a.max_seconds, transcript=a.transcript)
        _p(res)
        sys.exit(0 if res["ok"] else 2)
    elif a.cmd == "verify":
        sz = tuple(int(x) for x in a.size.lower().split("x")) if a.size else None
        res = api.verify(a.video, duration=a.duration, size=sz, fps=a.fps, audio=(a.audio == "yes") if a.audio else None, lufs=a.lufs, max_mb=a.max_mb, tol_sec=a.tol_sec)
        _p(res)
        sys.exit(0 if res["ok"] else 2)
    elif a.cmd == "ui-mograph":
        from .uimograph import render
        _p(render(a.spec,a.out,a.audio))
    elif a.cmd == "making-of":
        from .makingof import render
        _p(render(a.spec,a.out))
    elif a.cmd == "illustrate":
        from . import illustrate as IL
        if a.search is not None:
            from .icon_library import search
            _p(search(a.search,a.category))
        elif not a.out:
            ap.error("illustrate needs -o unless using --search")
        elif a.three_d:
            _p(IL.render_3d(a.concept,a.out,size=a.size))
        else:
            _p(IL.generate(a.concept, a.out, size=a.size, seconds=a.seconds, animate=a.animate, transparent=a.transparent))
    elif a.cmd == "parallax":
        from . import parallax as _pl
        _p(_pl.render(json.load(open(a.spec, encoding="utf-8")), a.out, size=a.size, transition=a.transition, match_colors=not a.no_color_match,
                      audio=a.audio, strict=not a.allow_unsourced_claims))
    elif a.cmd == "lyric":
        from . import lyric as _ly
        _p(_ly.lyric(a.audio, a.lyrics, a.photos, a.out, size=tuple(int(x) for x in a.size.lower().split("x")), fps=a.fps, bpm=a.bpm, handle=a.handle,
                     scene_beats=a.scene_beats, intro_beats=a.intro_beats, seed=a.seed, sfx=a.sfx, sfx_dir=a.sfx_dir, sfx_db=a.sfx_db, photo_treatment=a.photo_treatment))
    elif a.cmd == "studio":
        from . import studio as _st
        if a.list:
            print("cameras: " + ", ".join(_st.CAMERAS)); print("sizes: " + ", ".join(f"{k}={v[0]}x{v[1]}" for k, v in _st.PRESETS.items()) + ", or WxH"); sys.exit(0)
        if not a.out:
            sys.exit("error: -o/--out is required")
        try:
            if a.spec:
                spec = _st.load_spec(a.spec)
                if a.demo:     # demo layers go behind the layers in the file (so a file can hold only text and settings)
                    import tempfile
                    d = _st.demo_layers(tempfile.mkdtemp(prefix="o1studio-"), _st.parse_size(a.size or spec.get("size")))
                    spec = {**d, **spec, "layers": d["layers"] + list(spec.get("layers") or [])}
            elif a.layers:
                spec = _st.auto_spec(a.layers)
            elif a.demo:
                import tempfile
                spec = _st.demo_layers(tempfile.mkdtemp(prefix="o1studio-"), _st.parse_size(a.size))
            else:
                sys.exit("error: give --spec, --layers or --demo")
            for k, v in (("camera", a.camera), ("camera_strength", a.strength), ("size", a.size), ("duration", a.duration), ("fps", a.fps), ("seed", a.seed)):
                if v is not None:
                    spec[k] = v
            if a.snap_at is not None:
                spec["snap"] = {**(spec.get("snap") or {}), "at": a.snap_at}
            at = dict(spec.get("atmosphere") or {})
            for k, v in (("fog", a.fog), ("light", a.light), ("grain", a.grain), ("vignette", a.vignette)):
                if v is not None:
                    at[k] = v
            if at:
                spec["atmosphere"] = at
            if a.watermark:
                spec["watermark"] = {"image": a.watermark, "pos": a.wm_pos, "opacity": a.wm_opacity}
            if a.bumper:
                spec["bumper"] = {"file": a.bumper, "seconds": a.bumper_sec}
            _p(_st.studio(spec, a.out, still=a.still))
        except (ValueError, FileNotFoundError, KeyError) as e:
            sys.exit(f"error: {e}")
    elif a.cmd == "join":
        from . import join as _j
        try:
            d = _j.join(a.clip, a.out, trans=a.transition, tdur=a.transition_sec, size=a.size, fps=a.fps, fit=a.fit)
        except (ValueError, FileNotFoundError) as e:
            sys.exit(f"error: {e}")
        print(f"{a.out}  {d:.2f}s")
    elif a.cmd == "before-after":
        from .beforeafter import before_after as _ba
        try:
            _p(_ba(a.before, a.after, a.out, hold=a.hold, wipe=a.wipe, tail=a.tail))
        except (ValueError, FileNotFoundError, RuntimeError) as e:
            sys.exit(f"error: {e}")
    elif a.cmd == "blender":
        from . import blender as _b
        if a.template == "human":
            from . import human as _h
            try:
                if a.list_assets:
                    _h.ensure_human_stack(print)
                    print(json.dumps(_h.list_assets(), indent=1))
                    sys.exit(0)
                _p(_h.human(a.out, seconds=a.seconds, preset=a.preset, size=a.size, anim=a.anim, gender=a.gender, skin=a.skin, hair=a.hair, clothes=a.clothes, shot=a.shot or "full", samples=a.samples, skin_tone=a.skin_tone))
            except (ValueError, FileNotFoundError, RuntimeError) as e:
                sys.exit(f"error: {e}")
            sys.exit(0)
        if a.template == "character":
            try:
                kw = dict(seconds=a.seconds, preset=a.preset, size=a.size, anim=a.anim, model=a.model, base=a.base, hair=a.hair, hair_color=a.hair_color, hdri=not a.no_hdri, move=a.move, transparent=a.transparent, lighting=a.lighting, screen_image=a.screen_image, outfit=a.outfit, outfit_colors=a.outfit_colors, env=a.env, sign=a.sign, shot=a.shot, fg_prop=a.foreground_prop, grade=a.grade)
                if a.before_after:
                    from pathlib import Path as _P
                    from .beforeafter import before_after as _ba
                    _o = _P(a.out)
                    r1 = _b.character(_o.with_name(_o.stem + "_clay.mp4"), style="clay", **kw)
                    r2 = _b.character(_o.with_name(_o.stem + "_final.mp4"), style=a.style, **kw)
                    r2["before_after"] = _ba(r1["out"], r2["out"], a.out)
                    r2["total_render_seconds"] = round(r1["render_seconds"] + r2["render_seconds"], 1)
                    _p(r2)
                else:
                    _p(_b.character(a.out, style=a.style, **kw))
            except (ValueError, FileNotFoundError, RuntimeError) as e:
                sys.exit(f"error: {e}")
            sys.exit(0)
        if a.template == "world":
            try:
                _p(_b.world(a.text, a.out, seconds=a.seconds, preset=a.preset, size=a.size, theme=a.theme, product=a.product, character=not a.no_character, anim=a.anim, product_model=a.product_model))
            except (ValueError, FileNotFoundError, RuntimeError) as e:
                sys.exit(f"error: {e}")
            sys.exit(0)
        if a.template != "title3d":
            sys.exit("error: unknown template. Available: title3d, world")
        if not a.text and not a.image and a.template not in ("character",):
            sys.exit("error: --text or --image is required")
        try:
            _p(_b.title3d(a.text, a.out, move=a.move, seconds=a.seconds, preset=a.preset, size=a.size, engine=a.engine, front=a.front, side=a.side, bg=a.bg, bg2=a.bg2, depth=a.depth, transparent=a.transparent, image=a.image, reflect=not a.no_reflect))
        except (ValueError, FileNotFoundError, RuntimeError) as e:
            sys.exit(f"error: {e}")
    elif a.cmd == "accents":
        from . import accents as _ac
        try:
            if not a.out and not a.check:
                raise ValueError("-o/--out is required (or use --check)")
            words = _ac.load_words(a.words) if a.words else None
            items = []
            if a.spec:
                import yaml
                d = yaml.safe_load(open(a.spec, encoding="utf-8").read()) or {}
                items += d.get("items", d) if isinstance(d, dict) else d
            items += [{"type": "punch", "word": w} for w in a.punch]
            for sx in a.stroke:
                parts = sx.split(":")
                items.append({"type": "stroke", "at": float(parts[0]), "box": [float(v) for v in parts[1].split(",")], **({"shape": parts[2]} if len(parts) > 2 else {})})
            if a.auto_punch < 0:
                raise ValueError("--auto-punch must be zero or positive")
            if a.auto_punch:
                if not words:
                    raise ValueError("--auto-punch needs --words")
                items += _ac.auto_punch(words, a.auto_punch)
            r = _ac.run(a.video, a.out, items, words, check=a.check, auto_place=a.auto_place, replace_caption=a.replace_caption)
            _p(r.get("report") if a.check else r)
            if a.check:
                sys.exit(0 if r["ok"] else 1)
        except _ac.NoLegalPlace as e:
            _p(e.report); sys.exit(f"error: {e}")
        except (ValueError, FileNotFoundError, RuntimeError, IndexError) as e:
            sys.exit(f"error: {e}")
    elif a.cmd == "rhythm":
        from . import accents as _ac, rhythm as _rh
        try:
            words = _ac.load_words(a.words)
            total = a.total or words[-1]["end"] + 0.3
            res = {"cuts": _rh.propose(words, total, a.hook_seconds, a.hook_every, a.body_every, a.max_shot, a.min_shot, a.snap)}
            if a.check:
                existing = _rh.detect_cuts(a.check)
                if a.changes:
                    res["visual_changes"] = _rh.detect_changes(a.check)
                    existing = sorted(set(existing) | set(res["visual_changes"]))
                res["existing_cuts"] = existing
                res["warnings"] = _rh.check(existing, total, words, a.max_shot)
            _p(res)
        except (ValueError, FileNotFoundError, RuntimeError) as e:
            sys.exit(f"error: {e}")
    elif a.cmd == "track-text":
        from . import track as _t
        try:
            _p(_t.track_text(a.video, a.out, a.text, at=a.at, start=a.start, end=a.end, size=a.size, behind=a.behind, three_d=a.three_d, preset=a.preset, follow=a.follow))
        except (ValueError, FileNotFoundError, RuntimeError) as e:
            sys.exit(f"error: {e}")
    elif a.cmd == "edit":
        from . import edl
        d = edl.apply(a.video, a.out, [edl.parse_seg(x) for x in a.seg])
        print(f"{a.out}  {d:.2f}s")
    elif a.cmd == "thumbnail":
        _p(api.thumbnail(a.video, a.out, a.at, a.title))
    elif a.cmd == "doctor":
        rep = api.doctor(); _p(rep); sys.exit(0 if rep["ok"] else 1)
    elif a.cmd == "batch":
        from pathlib import Path
        outs = []
        for f in sorted(Path(a.folder).iterdir()):
            if f.suffix.lower() in (".mp4", ".mov", ".mkv", ".webm", ".m4v"):
                outd = Path(a.out_dir) if a.out_dir else Path(a.folder) / "reels"
                outs.append(api.reel(str(f), str(outd / (f.stem + "_reel.mp4")), style=a.style, lang=a.lang))
        _p(outs)
    elif a.cmd == "highlights":
        from . import highlights as HL
        words = json.load(open(a.words_json, encoding="utf-8")) if a.words_json else None
        if a.find_only:
            words = words or api.transcribe(a.video, a.lang)["words"]
            _p(HL.find_highlights(a.video, words, a.count, a.min, a.max))
        else:
            _p(HL.make_highlights(a.video, a.out_dir, words, a.count, a.min, a.max, a.lang, style=a.style, quality=a.quality, preset=a.preset))
    elif a.cmd == "agent":
        from . import agent
        if a.plan_only:
            _p(agent.plan_only(a.idea, a.scenes, a.lang, bool(a.video), not a.no_llm))
        else:
            _p(agent.produce(a.idea, a.out, a.video, a.scenes, a.lang, a.quality, a.preset, a.transcript, not a.no_llm))
    elif a.cmd == "shortcut":
        from . import launcher as L
        for f in L.all_for_this_platform(a.folder):
            print(f)
    elif a.cmd == "ui":
        from . import webui
        webui.serve(a.host, a.port, open_browser=not a.no_open)
    elif a.cmd == "mcp":
        from . import mcp_server
        mcp_server.serve(http_port=a.http, host=a.host)


if __name__ == "__main__":
    main()
