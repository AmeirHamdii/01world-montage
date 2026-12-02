"""Every reel parameter in one place: name, type, default, choices, help. Used by `01world-montage params`,
`--config project.yaml`, the MCP `list_parameters` tool and the docs. A project file may set any of these."""
from __future__ import annotations
from . import looks, captions, textlib

P = lambda name, typ, default, help, choices=None: {"name": name, "type": typ, "default": default, "help": help, **({"choices": choices} if choices else {})}

REEL_PARAMS = [
    P("look", "str", None, "One-name look bundle: sets style, pacing, zoom and transitions together", list(looks.LOOKS)),
    P("style", "str", "hormozi", "Caption style", captions.STYLES),
    P("lang", "str", "ar", "Speech language code (ar, en, ...)"),
    P("music", "str", "auto", "auto | none | hype | chill | cinematic | path to a music file"),
    P("music_db", "float", -17, "Music level under the voice, dB"),
    P("hook_style", "str", "pop", "How the hook title appears. pop = bounce in; sweep = slides in through a motion-blur trail; rise = lifts up through a vertical blur", ["pop", "sweep", "rise"]),
    P("hl_box", "str", "none", "Colour box behind the active caption word (keyword-box look). none = off (default)", ["none", "coral", "yellow", "mint", "white"]),
    P("cap_x", "float", None, "Caption centre X, 0..1 of width. Unset = the style's own position", None),
    P("cap_y", "float", None, "Caption centre Y, 0..1 of height. Unset = the style's own position", None),
    P("cap_positions", "dict", None, "Per caption block position memory: {block_index: [x, y]} (0..1)", None),
    P("cap_motion", "str", "none", "Caption entrance motion. none = off (default); slide, pop, rise, drift", ["none", "slide", "pop", "rise", "drift"]),
    P("cap_motion_dur", "float", 0.25, "Seconds the caption entrance takes", None),
    P("cap_behind", "bool", False, "Put captions behind the person (free person matte; falls back to in front if unavailable)", None),
    P("cap_guides", "bool", False, "Draw safe-area guides on the render (preview only)", None),
    P("cap_tilt", "float", None, "Caption rotation in degrees. Unset = 0", None),
    P("cap_skew", "float", None, "Caption slant (italic-like shear), about -0.4..0.4. Unset = 0", None),
    P("cap_persp", "float", None, "3D-ish perspective tilt, -1..1. Unset = 0", None),
    P("cap_tilt_motion", "str", None, "Animated tilt: none, in (swings in), wobble, settle (damped swing)", ["none", "in", "wobble", "settle"]),
    P("cap_tilts", "dict", None, "Per caption block rotation memory: {block_index: degrees}", None),
    P("cap_preset", "str", "none", "Bundle of tilt and motion defaults. Explicit cap_* options win", ["none", "comic", "swing", "slant", "tilt3d", "poster"]),
    P("cap_anim", "str", "none", "Text animation from the library (typewriter, wave, glitch, karaoke...). none = off (default)", ["none"] + list(textlib.ANIMS)),
    P("cap_anim_dur", "float", 0.3, "Seconds the text animation takes", None),
    P("lut", "str", None, "Colour LUT: built-in name (teal_orange, warm_film, cool_clean, mono, punch, anime, fuji) or path to a 3D .cube file. Unset = off", None),
    P("lut_strength", "float", 1.0, "0..1 mix of the LUT", None),
    P("bg_mode", "str", "none", "Background behind the speaker (free person matte). none = off (default); remove = person on a solid colour; color, gradient, blur, image, video", ["none", "remove", "color", "gradient", "blur", "image", "video"]),
    P("bg_color", "str", "#0B4F5C", "Background colour for remove/color/gradient", None),
    P("bg_color2", "str", "#071C22", "Second colour for gradient", None),
    P("bg_image", "str", None, "Image or video file for bg_mode image or video", None),
    P("bg_blur", "int", 28, "Blur radius for bg_mode blur", None),
    P("audio_add", "list", None, "Your own sounds to mix in: [{path, start (s), db}]", None),
    P("anime_look", "float", 0.0, "Anime look strength 0-1 on the whole clip (flat colour, outlines, glow). 0 = off (default)", None),
    P("anime_morph", "str", None, "Live-action to anime morph: START or START:DURATION seconds (default 1.1). Unset = off", None),
    P("anime_palette", "str", "neon", "Anime palette: neon, sunset or natural", ["neon", "sunset", "natural"]),
    P("anime_night", "bool", False, "Anime look: background to a dark night palette, person stays bright (needs the person matte). Off by default", None),
    P("echo", "str", "none", "Ghost trail on the subject. none = off (default); emphasis = a short trail on emphasis words and energy peaks; always = continuous", ["none", "emphasis", "always"]),
    P("hook", "str", None, "Big title shown in the first seconds"),
    P("cta", "str", None, "End card text"),
    P("handle", "str", None, "Social handle on the end card"),
    P("lower_third", "str", None, "Name|Role label"),
    P("broll", "str", "auto", "Automatic stock b-roll", ["auto", "off"]),
    P("stock_prefer", "str", "image", "Prefer stock images or videos", ["image", "video"]),
    P("sfx", "bool", True, "Whoosh, pop, impact sound effects"),
    P("silence", "bool", True, "Remove silences (jump cuts)"),
    P("reframe", "str", "face", "9:16 reframe focus", ["face", "center"]),
    P("preset", "str", "tiktok", "Output format", ["tiktok", "shorts", "reels", "square", "landscape", "preview"]),
    P("quality", "str", "standard", "Output quality", list(looks.QUALITY)),
    P("pacing", "str", "balanced", "Cut pacing", list(looks.PACING)),
    P("zoom_style", "str", "none", "Zoom look. Default none: zoom is opt-in. contextual = no camera moves, a small punch-in only on emphasis words and energy peaks", list(looks.ZOOM_STYLES)),
    P("transitions", "str", "pro", "Transition look", list(looks.TRANSITIONS)),
    P("no_zoom", "bool", False, "No zoom at all"),
    P("no_zoom_ranges", "list", [], "[[start,end],...] seconds with zoom off"),
    P("overrides", "dict", {}, "Per-shot edits {index: {zoom, effect}}"),
    P("grade", "bool", True, "Colour grade"),
    P("denoise", "bool", False, "Reduce noise in the voice"),
    P("progress_bar", "bool", True, "Show the progress bar (full width, fills from the first frame to the last)"),
    P("progress_color", "str", None, "Bar colour as #RRGGBB (default: brand coral)"),
    P("progress_height", "int", 10, "Bar height in pixels at 1080 wide"),
    P("progress_pos", "str", "bottom", "Bar position", ["bottom", "top", "bottom-safe"]),
    P("progress_track", "float", 0.28, "Brightness of the empty track behind the bar, 0 = none"),
    P("reframe_mode", "str", "auto", "fill = crop to fill (needs big source), fit = whole frame sharp on blurred backdrop, auto = pick by source size", ["auto", "fill", "fit"]),
    P("stickers", "dict", {}, "Icon pops above a spoken word {word: icon}. Icons: star check cross bolt heart arrow clock pin dollar warning spark"),
    P("auto_stickers", "bool", False, "Add icons on common keywords (Arabic and English) from the reviewed transcript"),
    P("emphasis", "list", [], "Words that get a punch-in"),
    P("max_seconds", "float", None, "Only process the first N seconds"),
    P("whisper", "str", "auto", "Speech recognition model: auto (Arabic gets medium when the machine has the RAM, else small), tiny, base, small, medium, large-v3"),
    P("confirm_captions", "bool", False, "Arabic captions made by speech recognition are NOT burned in until a person has read them: the first run writes <output>.review.srt and .review.words.json and stops. Fix the words and pass them as words_override (CLI: --words-json), or set this to true to accept the machine text as is"),
    P("words_override", "list", None, "Reviewed words [{w,start,end}] used instead of speech recognition"),
    P("transcript", "str", None, "Known text instead of speech recognition (recommended for Arabic)"),
    P("align", "str", "auto", "How the reviewed transcript is timed. auto = placed on the speech-recognition clock (its text may be wrong, its timing is good); proportional = spread by word length only", ["auto", "proportional"]),
    P("seed", "int", 3, "Random seed: same seed, same cuts"),
    P("crf", "int", 20, "x264 quality override (lower is better); quality sets it by default"),
]
NAMES = {p["name"] for p in REEL_PARAMS}


def validate(cfg: dict) -> dict:
    """Check a project dict against the registry. Raises ValueError with a clear message."""
    out = {}
    for k, v in (cfg or {}).items():
        k2 = k.replace("-", "_")
        if k2 not in NAMES:
            raise ValueError(f"unknown parameter '{k}'. Run `01world-montage params` to see all of them")
        spec = next(p for p in REEL_PARAMS if p["name"] == k2)
        if v is not None and "choices" in spec and v not in spec["choices"]:
            raise ValueError(f"{k2}: '{v}' is not valid. Choose: {', '.join(map(str, spec['choices']))}")
        out[k2] = v
    return out


def load_config(path) -> dict:
    import yaml, pathlib
    d = yaml.safe_load(pathlib.Path(path).read_text(encoding="utf-8")) or {}
    return validate(d)
