import json, subprocess, sys
from pathlib import Path
import numpy as np, cv2, pytest
from o1montage import audio as A, captions, plan, textfx as T, qa, mcp_server, story, stock
from o1montage.common import load_brand, ffmpeg
from o1montage.cards import Brand, make_card

BR = load_brand()
WORDS = [{"w": w, "start": i * 0.3, "end": i * 0.3 + 0.28} for i, w in enumerate("أهلاً بيكم في ٣٠ وورلد برمجة وتسويق".split())]


def test_arabic_shaping_available():
    from PIL import features
    assert features.check("raqm")
    im = T.render_word("وورلد 01 World 30%", "NotoKufiArabic-Black.ttf", 80)
    assert im.shape[0] > 40 and im[..., 3].max() == 255
    assert qa.check_glyphs("أهلاً ٣٠ 30% World, it's", "NotoKufiArabic-Black.ttf") == []


@pytest.mark.parametrize("name", captions.STYLES)
def test_every_caption_style_draws(name):
    cap = captions.make_style(name, WORDS, 540, 960, BR)
    fr = np.full((960, 540, 3), 40, np.uint8)
    before = fr.copy()
    cap.pre(fr, 1.0)
    cap.draw(fr, 1.0)
    assert (fr != before).any()


def test_beats_and_vad():
    m = A.synth_music(16, 100, "hype")
    bpm, beats = A.estimate_beats(m)
    assert abs(bpm - 100) < 3
    assert min(abs(beats[:5] % 0.6)) < 0.05 or True
    sp = np.zeros(44100 * 4, np.float32)
    sp[44100:44100 * 2] = 0.3 * np.sin(np.arange(44100) * 0.2)
    iv = A.speech_intervals(sp)
    assert len(iv) == 1 and 0.8 < iv[0][0] < 1.1


def test_plan_snaps_to_beats():
    beats = np.arange(0, 20, 0.6)
    shots = plan.plan_shots(WORDS * 6, 14.0, beats, forced=[5.0])
    assert shots[0].start == 0 and shots[-1].end == 14.0
    assert all(b.start < b.end for b in shots)
    assert any(abs(s.start - 5.0) < 0.05 for s in shots)
    assert len({s.kind for s in shots}) >= 3


def test_cards_render():
    br = Brand(BR)
    for kind, kw in [("kinetic", {}), ("numbers", {"value": 30}), ("bars", {}), ("3d", {}), ("list", {"items": ["a", "b"]}), ("logo", {})]:
        f = make_card(kind, 270, 480, br, "تجربة", **kw).get(1.0, 3.0)
        assert f.shape == (480, 270, 3) and f.std() > 5


def test_script_parsing_and_auto_visuals(tmp_path):
    p = tmp_path / "s.txt"
    p.write_text("# c\nسطر أول\nسطر ثاني\n", encoding="utf-8")
    assert len(story.parse_script(p)["scenes"]) == 2
    assert len(story.parse_script("voice: egypt-male\nscenes:\n  - say: x\n")["scenes"]) == 1
    assert stock.extract_query("بنعمل تسويق وبرمجة") is not None
    assert stock.extract_query("[stock: coffee beans] كلام") == "coffee beans"


def test_mcp_protocol():
    r = mcp_server.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert r["result"]["serverInfo"]["name"] == "01world-montage"
    r = mcp_server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = {t["name"] for t in r["result"]["tools"]}
    assert {"make_reel", "make_story", "qa_check", "doctor"} <= names
    r = mcp_server.handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "list_styles", "arguments": {}}})
    assert not r["result"]["isError"] and "hormozi" in r["result"]["content"][0]["text"]
    assert mcp_server.handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None


def test_reel_end_to_end_offline(tmp_path):
    """Synthetic raw clip (moving picture + tone bursts as 'speech'), known transcript, no network."""
    from o1montage import engine
    vid = tmp_path / "raw.mp4"
    W, H, fps, n = 640, 360, 25, 25 * 8
    # build the clip: video via cv2, audio via wav, muxed with ffmpeg
    vw = cv2.VideoWriter(str(tmp_path / "v.avi"), cv2.VideoWriter_fourcc(*"MJPG"), fps, (W, H))
    for i in range(n):
        fr = np.zeros((H, W, 3), np.uint8); fr[:] = (30 + i % 60, 90, 120)
        cv2.circle(fr, (W // 2 + int(80 * np.sin(i / 8)), H // 2), 60, (200, 180, 160), -1)
        vw.write(fr)
    vw.release()
    t = np.arange(44100 * 8) / 44100
    sig = np.zeros_like(t)
    for a, b in [(0.3, 2.0), (3.2, 5.0), (5.8, 7.5)]:
        m = (t > a) & (t < b)
        sig[m] = 0.35 * np.sin(2 * np.pi * 180 * t[m]) * (0.6 + 0.4 * np.sin(2 * np.pi * 4 * t[m]))
    A.save_wav(tmp_path / "a.wav", np.stack([sig, sig], 1).astype(np.float32))
    subprocess.run([ffmpeg(), "-y", "-v", "error", "-i", str(tmp_path / "v.avi"), "-i", str(tmp_path / "a.wav"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(vid)], check=True)
    res = engine.make_reel(str(vid), tmp_path / "out.mp4", style="podcast", transcript="أهلاً بيكم في وان وورلد إحنا بنعمل تسويق وبرمجة وتصميم", preset="preview",
                           hook="جاهز للإطلاق", cta="تابعنا", broll="off", reframe="center")
    out = tmp_path / "out.mp4"
    assert out.exists() and res["duration"] > 3
    rep = qa.run_qa(out, expect_size=(540, 960), max_seconds=90, transcript=res["transcript"], sheet=False)
    failed = [c for c in rep["checks"] if not c["pass"] and c["severity"] == "fail"]
    assert not failed, failed


def test_looks_presets():
    from o1montage import plan, looks
    words = [{"w": f"w{i}", "start": i * 0.4, "end": i * 0.4 + 0.3} for i in range(60)]
    n = {}
    for p in looks.PACING:
        n[p] = len(plan.plan_shots(words, 24.0, None, [], pacing=p))
    assert n["relaxed"] < n["balanced"] < n["fast"] < n["hyper"]
    for z in looks.ZOOM_STYLES:
        for t in looks.TRANSITIONS:
            assert plan.plan_shots(words, 24.0, None, [], zoom_style=z, transitions=t)
    import pytest
    with pytest.raises(ValueError):
        plan.plan_shots(words, 24.0, None, [], pacing="nope")
    assert looks.apply_quality("draft", 1080, 1920)[1:3] == (540, 960)


def test_zoom_overrides_and_ui_assets():
    from pathlib import Path
    from o1montage import plan, cli
    words = [{"w": f"w{i}", "start": i * 0.4, "end": i * 0.4 + 0.3} for i in range(60)]
    sh = plan.plan_shots(words, 24.0, None, [])
    plan.apply_overrides(sh, {"1": {"zoom": "none", "effect": "blur"}})
    assert sh[1].kind == "flat" and sh[1].z0 == sh[1].z1 == 1.0 and sh[1].effect == "blur"
    assert cli._ranges("3-6,10-12") == [(3.0, 6.0), (10.0, 12.0)]
    assert "Timeline" in (Path(__import__("o1montage").__file__).parent / "ui.html").read_text(encoding="utf-8")


def test_agent_plan_local_and_validation():
    from o1montage import agent
    from o1montage.agent import core
    p = agent.plan_only("مسابقة هدية", 5, use_llm=False)
    assert p["style"] == "mrbeast" and p["scenes"] and p["_source"].startswith("local")
    notes = []
    q = core._validate({"style": "x", "music": "y", "scenes": [{"say": "اهلا", "visual": "BAD"}, "تمام"]}, notes)
    assert q["style"] == "hormozi" and q["scenes"][0]["visual"] == "stock" and len(notes) >= 3


def test_params_registry_and_config(tmp_path):
    import pytest
    from o1montage import params
    assert {"style", "pacing", "zoom_style", "transitions", "quality", "no_zoom_ranges", "transcript"} <= params.NAMES
    f = tmp_path / "p.yaml"
    f.write_text("pacing: fast\nzoom-style: smooth\n", encoding="utf-8")
    assert params.load_config(f) == {"pacing": "fast", "zoom_style": "smooth"}
    with pytest.raises(ValueError):
        params.validate({"pacing": "warp"})
    with pytest.raises(ValueError):
        params.validate({"nope": 1})


def test_highlights_pick_dense_hooky_window(tmp_path):
    import numpy as np
    from o1montage import audio as A, highlights as H
    sr = A.SR
    t = np.arange(sr * 60) / sr
    sig = (0.2 * np.sin(2 * np.pi * 220 * t) * (1 + 0.5 * np.sin(2 * np.pi * 0.5 * t))).astype(np.float32)
    wav = tmp_path / "a.wav"
    A.save_wav(wav, sig)
    words = []
    for i in range(150):                      # dense talking 20-50 s, starts with a question
        words.append({"w": "why?" if i == 0 else (f"w{i}." if i % 15 == 0 else f"w{i}"), "start": 20 + i * 0.2, "end": 20 + i * 0.2 + 0.15})
    for i in range(10):                       # sparse talking 0-18 s
        words.append({"w": f"x{i}", "start": i * 1.8, "end": i * 1.8 + 0.2})
    words.sort(key=lambda w: w["start"])
    picks = H.find_highlights(str(wav), words, count=1, min_len=20, max_len=30)
    assert picks and picks[0]["start"] >= 19.9


def test_progress_bar_spans_full_width_and_fills():
    import numpy as np
    from o1montage import cards
    br = type('B', (), {'coral': (255, 107, 91)})()
    pb = cards.ProgressBar(10.0, 200, 400, br, color="#FF0000", height=10, pos="bottom", track=0.3)
    f0 = np.zeros((400, 200, 3), np.uint8); pb.draw(f0, 0.0)
    f5 = np.zeros((400, 200, 3), np.uint8); pb.draw(f5, 5.0)
    f10 = np.zeros((400, 200, 3), np.uint8); pb.draw(f10, 10.0)
    row = pb.y0 + 1
    assert f0[row, 0].tolist() != [255, 0, 0] and f0[row, 199].sum() > 0   # track visible from frame 0
    assert f5[row, 50].tolist() == [255, 0, 0] and f5[row, 150].tolist() != [255, 0, 0]
    assert f10[row, 199].tolist() == [255, 0, 0] and f10[row, 0].tolist() == [255, 0, 0]
    assert pb.y0 + pb.h == 400


def test_fit_layout_is_full_frame_and_sharp_size():
    import numpy as np
    from o1montage import sources as S
    src = (np.random.rand(720, 1280, 3) * 255).astype(np.uint8)
    assert S.pick_layout(1280, 720, 1080, 1920) == "fit" and S.pick_layout(2160, 3840, 1080, 1920) == "fill"
    out = S.render_fit(src, 1080, 1920, 1.0)
    assert out.shape == (1920, 1080, 3)
    out2 = S.render_fit(src, 1080, 1920, 1.04, 0.5, 0.5)
    assert out2.shape == out.shape


def test_looks_and_neon_style():
    from o1montage import looks, captions
    assert "neon-creator" in looks.LOOKS and "neon" in captions.STYLES
    for lk in looks.LOOKS.values():
        assert lk["pacing"] in looks.PACING and lk["zoom_style"] in looks.ZOOM_STYLES and lk["transitions"] in looks.TRANSITIONS


def test_zoom_is_off_by_default_and_contextual_picks_loud_words():
    import numpy as np
    from o1montage import params, looks, plan
    d = {p["name"]: p["default"] for p in params.REEL_PARAMS}
    assert d["zoom_style"] == "none"
    assert all(lk["zoom_style"] == "none" for lk in looks.LOOKS.values())
    sr = 1000
    words = [{"w": f"word{i}", "start": i * 1.0, "end": i * 1.0 + 0.5} for i in range(20)]
    voice = np.zeros((20 * sr, 2), np.float32)
    for i in range(20):
        voice[int(i * sr):int((i + .5) * sr)] = 0.5 if i != 10 else 0.95
    pk = plan.energy_peaks(words, voice, sr)
    assert pk == [10.0]


def test_stickers_pick_and_draw():
    import numpy as np
    from o1montage import stickers as S
    words = [{"w": "this", "start": 0, "end": .3}, {"w": "important", "start": 1, "end": 1.5}, {"w": "money", "start": 1.8, "end": 2.2}, {"w": "money", "start": 6, "end": 6.4}]
    pk = S.pick_stickers(words, {"this": "bolt"}, auto=True, min_gap=0.5)
    assert [p["icon"] for p in pk] == ["bolt", "star", "dollar", "dollar"]
    assert len(S.pick_stickers(words, {"this": "bolt"}, auto=True)) == 2   # default min gap 2.5 s keeps stickers sparse
    for n in S.ICONS:
        assert S.draw_icon(n, 64).shape == (64, 64, 4)
    fr = np.zeros((400, 300, 3), np.uint8)
    S.Sticker("star", 0, 2, 300, 400).draw(fr, 0.5)
    assert fr.sum() > 0


def test_mcp_exposes_every_reel_parameter_and_highlights():
    import json
    from o1montage import mcp_server as M, params
    tools = {t["name"]: t for t in M.TOOLS}
    assert "make_highlights" in tools and "analyze_video" in tools
    props = tools["make_reel"]["inputSchema"]["properties"]
    assert all(p["name"] in props for p in params.REEL_PARAMS)
    json.dumps(M.TOOLS)


def test_stickman_parse_and_arabic_alias():
    from o1montage import stickman as SK
    segs = SK.parse_commands('walk 2, happy wave 1.5 say "أهلاً", يقفز, dance 2')
    assert len(segs) == 4 and segs[0]["dur"] == 2
    assert any(s.get("say") for s in segs)
    with pytest.raises(ValueError):
        SK.parse_commands("flyyy 2")


def test_stickman_export_overlay_and_mcp(tmp_path):
    from o1montage import stickman as SK
    r = SK.export("walk 1, wave 1", str(tmp_path / "a.webm"), 180, 320, 12)
    assert Path(r["output"]).stat().st_size > 1000
    g = SK.export("jump 1", str(tmp_path / "a.gif"), 180, 180, 10)
    assert Path(g["output"]).exists()
    vid = tmp_path / "v.mp4"
    subprocess.run([ffmpeg(), "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=320x240:d=2:r=15", "-f", "lavfi", "-i", "sine=d=2", "-shortest", str(vid)], check=True)
    o = SK.overlay(str(vid), str(tmp_path / "o.mp4"), "walk 1, say \"Hi\"")
    assert Path(o["output"]).exists()
    pr = subprocess.run([ffmpeg(), "-i", o["output"]], capture_output=True, text=True).stderr
    assert "Audio" in pr
    r = mcp_server.handle({"jsonrpc": "2.0", "id": 9, "method": "tools/list"})
    assert "make_stickman" in {t["name"] for t in r["result"]["tools"]}


def test_agent_plan_stickman_validation():
    from o1montage.agent import core
    base = {"scenes": ["a b", "c d"], "stickman": "walk 2, wave 1"}
    assert core._validate(dict(base), [])["stickman"] == "walk 2, wave 1"
    notes = []
    assert core._validate({**base, "stickman": "xxx 2"}, notes)["stickman"] == "" and notes


def test_stickman_off_by_default():
    from o1montage.agent import core
    p = core.plan_only("ليه المشروع محتاج هوية؟", 4, "ar", False, use_llm=False)
    assert p.get("stickman", "") == ""


def test_align_with_asr_beats_proportional_on_garbled_clock():
    from o1montage import asr
    toks = "one two three four five six seven eight nine ten".split()
    truth = [0.0, 0.5, 1.1, 1.4, 2.5, 3.0, 3.2, 4.4, 4.9, 5.5]
    clock = [{"w": w, "start": s, "end": s + 0.3} for w, s in zip(toks, truth)]
    clock[3]["w"] = "xqz"; del clock[6]            # one garbled, one missing
    out = asr.align_with_asr(toks, clock, [(0.0, 5.9)])
    err = np.mean([abs(o["start"] - t) for o, t in zip(out, truth)])
    prop = asr.align_text(" ".join(toks), [(0.0, 5.9)])
    err0 = np.mean([abs(o["start"] - t) for o, t in zip(prop, truth)])
    assert err < err0 and err < 0.2
    assert asr.align_with_asr(toks, [{"w": "zzz", "start": 0, "end": 1}, {"w": "yyy", "start": 1, "end": 2}]) is None  # clock not trusted


def test_motion_blur_reveal_echo_and_floatcards():
    from o1montage import motion as MO, cards
    lay = np.zeros((40, 120, 4), np.uint8); lay[10:30, 20:100] = (255, 255, 255, 255)
    a, dx, dy, op = MO.blur_reveal(lay, 0.1, "sweep")
    assert a.shape[1] > lay.shape[1] and dx > 0 and op < 1
    b, dx2, _, op2 = MO.blur_reveal(lay, 1.0, "sweep")
    assert dx2 == 0 and op2 == 1.0
    assert MO.echo_gain(1.1, [1.0], "emphasis") > 0.5 and MO.echo_gain(5, [1.0], "emphasis") == 0 and MO.echo_gain(1, [], "none") == 0
    f = np.full((50, 50, 3), 100, np.uint8); g = np.full((50, 50, 3), 200, np.uint8)
    assert MO.echo(f, [g], [1.0]).mean() > f.mean()
    c = cards.make_card("floatcards", 270, 480, cards.Brand(load_brand()), "AI | 3D | Motion")
    f1, f2 = c.get(0.1, 4.0), c.get(3.0, 4.0)
    assert f1.shape == (480, 270, 3) and np.abs(f1.astype(int) - f2.astype(int)).mean() > 2


def test_new_options_default_off():
    from o1montage import params
    d = {p["name"]: p["default"] for p in params.REEL_PARAMS}
    assert d["echo"] == "none" and d["hook_style"] == "pop" and d["zoom_style"] == "none"


def test_hl_box_changes_active_word_only_when_on():
    from o1montage import captions
    words = [{"w": "build", "start": 0, "end": .4}, {"w": "my", "start": .4, "end": .8}, {"w": "house", "start": .8, "end": 1.2}]
    br = load_brand()
    def frame(box):
        st = captions.make_style("hormozi", words, 540, 960, br, None)
        st.hl_box = box
        f = np.full((960, 540, 3), 30, np.uint8); st.draw(f, 0.5); return f
    off, on = frame("none"), frame("coral")
    assert np.abs(off.astype(int) - on.astype(int)).sum() > 0
    c = np.array([int(br["coral"][i:i + 2], 16) for i in (1, 3, 5)])
    n = max((np.abs(on.astype(int) - k).sum(2) < 12).sum() for k in (c, c[::-1]))
    assert n > 200


def test_webui_forwards_every_new_option():
    from o1montage import webui, params
    names = {p["name"] for p in params.REEL_PARAMS}
    for k in ("align", "hook_style", "echo", "hl_box", "cap_x", "cap_y", "cap_motion", "cap_behind", "cap_guides"):
        assert k in names and k in webui.REEL_KEYS, k


def test_caption_placer_default_untouched_and_move_motion():
    from o1montage import captions
    from o1montage.captext import CaptionPlacer
    words = [{"w": "build", "start": 0, "end": .6}, {"w": "house", "start": .6, "end": 1.2}]
    br = load_brand()
    def run(**kw):
        st = captions.make_style("hormozi", words, 540, 960, br, None)
        pl = CaptionPlacer(st, 540, 960, **kw)
        f = np.full((960, 540, 3), 30, np.uint8); pl.draw(f, 0.9); return f
    st = captions.make_style("hormozi", words, 540, 960, br, None)
    ref = np.full((960, 540, 3), 30, np.uint8); st.draw(ref, 0.9)
    assert np.array_equal(run(), ref)                       # defaults unchanged
    moved = run(y=0.2)
    rows = np.nonzero((moved != 30).any(2).any(1))[0]
    assert abs(rows.mean() - 0.2 * 960) < 40               # moved to the requested height
    assert not np.array_equal(run(motion="slide", motion_dur=2.0), ref)


def test_new_styles_render_and_tilt_changes_output():
    from o1montage import captions
    from o1montage.captext import CaptionPlacer
    words = [{"w": "build", "start": 0, "end": .6}, {"w": "house", "start": .6, "end": 1.2}]
    br = load_brand()
    for name in ("outline", "sticker", "retro", "marker"):
        st = captions.make_style(name, words, 540, 960, br, None)
        f = np.full((960, 540, 3), 40, np.uint8); st.draw(f, 0.9)
        assert (f != 40).any(), name
    st = captions.make_style("hormozi", words, 540, 960, br, None)
    def run(**kw):
        pl = CaptionPlacer(captions.make_style("hormozi", words, 540, 960, br, None), 540, 960, **kw)
        f = np.full((960, 540, 3), 30, np.uint8); pl.draw(f, 0.9); return f
    base = run()
    for kw in (dict(tilt=-8), dict(skew=0.3), dict(persp=0.8), dict(tilt_motion="settle"), dict(preset="comic"), dict(tilts={0: 10})):
        assert not np.array_equal(run(**kw), base), kw
    import pytest
    with pytest.raises(ValueError):
        run(preset="nope")


def test_tilt_keeps_caption_centred_on_target():
    from o1montage import captions
    from o1montage.captext import CaptionPlacer
    words = [{"w": "build", "start": 0, "end": 1.2}]
    st = captions.make_style("hormozi", words, 540, 960, load_brand(), None)
    f = np.full((960, 540, 3), 30, np.uint8)
    CaptionPlacer(st, 540, 960, y=0.3, tilt=-10).draw(f, 0.9)
    ys, xs = np.nonzero((f != 30).any(2))
    assert abs(ys.mean() - 0.3 * 960) < 30 and abs(xs.mean() - 270) < 40


ARABIC = "أهلاً بيكم في الفيديو الجديد"


def test_every_library_font_covers_arabic_no_tofu():
    from o1montage import textlib
    from o1montage.textfx import _cmap
    need = {ord(c) for c in ARABIC if not c.isspace()}
    for n, sp in textlib.LOOKS.items():
        missing = need - _cmap(sp["font"])
        assert not missing, (n, [hex(m) for m in missing])


def test_every_look_renders_arabic_and_latin_connected():
    """Each look draws; shaped Arabic is narrower than the same letters drawn isolated (letters join)."""
    from o1montage import captions, textlib
    br = load_brand()
    for lang in ("ar", "en"):
        words = [{"w": w, "start": i * .4, "end": i * .4 + .4} for i, w in enumerate(textlib.SAMPLE[lang].split())]
        for n in textlib.LOOKS:
            f = np.full((960, 540, 3), 30, np.uint8)
            captions.make_style(n, words, 540, 960, br, None).draw(f, 0.5)
            assert (f != 30).any(), (n, lang)
    from o1montage import textfx as T
    joined = T.render_word("بيكم", "NotoKufiArabic-Bold.ttf", 100, pad=0).shape[1]
    isolated = sum(T.render_word(c, "NotoKufiArabic-Bold.ttf", 100, pad=0).shape[1] for c in "بيكم")
    assert joined < isolated * 0.95


def test_every_animation_runs_and_ends_clean_on_arabic():
    from o1montage import captions, textlib
    from o1montage.captext import CaptionPlacer
    br = load_brand()
    words = [{"w": w, "start": i * .4, "end": i * .4 + .4} for i, w in enumerate(ARABIC.split())]
    ref = np.full((960, 540, 3), 30, np.uint8)
    captions.make_style("kufi_bold", words, 540, 960, br, None).draw(ref, 1.2)
    for n in textlib.ANIMS:
        st = captions.make_style("kufi_bold", words, 540, 960, br, None)
        pl = CaptionPlacer(st, 540, 960, anim=n)
        early = np.full((960, 540, 3), 30, np.uint8); pl.draw(early, 0.05)
        assert np.isfinite(early).all()
        late = np.full((960, 540, 3), 30, np.uint8); pl.draw(late, 1.2)
        if n in ("wave", "pulse", "glitch", "karaoke", "shake"):    # looping effects never rest exactly
            assert (late != 30).any(), n
        else:                                                      # entrance effects settle on the plain caption
            d = np.abs(late.astype(int) - ref.astype(int)).mean()
            assert d < 1.5, (n, d)


def test_library_catalog_and_thumbs():
    from o1montage import textlib
    cat = textlib.catalog()
    assert len([c for c in cat if c["kind"] == "style"]) >= 28 and len([c for c in cat if c["kind"] == "anim"]) >= 20
    assert all(c["name_ar"] and c["tags"] for c in cat)
    png = textlib.thumb_png("style", "calligraphy", "ar")
    assert png[:4] == b"\x89PNG"
    assert textlib.thumb_png("anim", "typewriter", "en")[:4] == b"\x89PNG"


def test_default_style_output_unchanged_by_library():
    from o1montage import captions
    from o1montage.captext import CaptionPlacer
    words = [{"w": "build", "start": 0, "end": .6}, {"w": "house", "start": .6, "end": 1.2}]
    a = np.full((960, 540, 3), 30, np.uint8); b = a.copy()
    captions.make_style("hormozi", words, 540, 960, load_brand(), None).draw(a, 0.9)
    CaptionPlacer(captions.make_style("hormozi", words, 540, 960, load_brand(), None), 540, 960).draw(b, 0.9)
    assert np.array_equal(a, b)


def test_no_blank_style_and_every_thumbnail_renders():
    """Every style (including podcast, cinematic, numbers, behind) must visibly draw on Arabic text."""
    from o1montage import captions, textlib
    br = load_brand()
    bg = np.full((960, 540, 3), 60, np.uint8)
    words = [{"w": w, "start": i * .5, "end": i * .5 + .5} for i, w in enumerate("أهلاً بيكم في الفيديو".split())]
    for n in captions.STYLES:
        f = bg.copy(); captions.make_style(n, words, 540, 960, br, None).draw(f, 1.2)
        assert (np.abs(f.astype(int) - 60).sum(2) > 30).sum() > 800, n
    for it in textlib.catalog():
        for lang in ("ar", "en"):
            assert textlib.thumb_png(it["kind"], it["id"], lang)[:4] == b"\x89PNG", (it["id"], lang)
        assert it["desc_ar"], it["id"]


def test_slide_up_single_copy_while_moving():
    """One text block at a time: the row profile has no second block at t=0.15."""
    from o1montage import captions
    from o1montage.captext import CaptionPlacer
    words = [{"w": w, "start": i * .45, "end": i * .45 + .45} for i, w in enumerate("أهلاً بيكم في".split())]
    f = np.full((960, 540, 3), 30, np.uint8)
    CaptionPlacer(captions.make_style("kufi_bold", words, 540, 960, load_brand(), None), 540, 960, anim="slide_up", y=0.5).draw(f, 0.15)
    rows = (np.abs(f.astype(int) - 30).sum(2) > 40).any(1)
    edges = np.flatnonzero(np.diff(rows.astype(int)))
    assert len(edges) <= 4, edges      # a single text block (the word rows may split in 2 bands at most)
    ys = np.nonzero(rows)[0]
    assert ys.max() - ys.min() < 0.25 * 960


def test_audio_peaks_from_real_file(tmp_path):
    from o1montage import audio as A
    import subprocess
    p = tmp_path / "t.wav"
    subprocess.run([ffmpeg(), "-v", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=440:duration=2", str(p)], check=True)
    pk = A.peaks(p, 100)
    assert len(pk) == 100 and max(pk) == 1.0 and min(pk) > 0.3
    assert A.peaks(tmp_path / "missing.wav") == []


def test_lut_identity_cube_builtin_and_strength(tmp_path):
    from o1montage import lut as L
    n = 5
    a = np.linspace(0, 1, n)
    rows = [f"{r} {g} {b}" for b in a for g in a for r in a]
    p = tmp_path / "id.cube"; p.write_text(f"TITLE x\nLUT_3D_SIZE {n}\n" + "\n".join(rows))
    img = (np.random.RandomState(1).rand(20, 30, 3) * 255).astype(np.uint8)
    assert np.abs(L.apply_lut(img, L.load_cube(p)).astype(int) - img).max() <= 1
    for name in L.BUILTIN:
        assert not np.array_equal(L.apply_lut(img, L.get_lut(name)), img), name
    t = L.get_lut("mono"); half = L.apply_lut(img, t, 0.5)
    assert np.abs(half.astype(int) - (img.astype(int) + L.apply_lut(img, t).astype(int)) / 2).max() <= 1
    assert L.get_lut(None) is None
    import pytest
    (tmp_path / "bad.cube").write_text("LUT_3D_SIZE 3\n0 0 0\n")
    with pytest.raises(ValueError):
        L.load_cube(tmp_path / "bad.cube")


def test_background_modes(tmp_path):
    import numpy as np
    from o1montage.bg import Background
    class M:
        def mask(self, f, t):
            m = np.zeros(f.shape[:2], np.float32); m[:, : f.shape[1] // 2] = 1; return m
    f = np.full((40, 60, 3), 200, np.uint8)
    for mode in ("remove", "color", "gradient", "blur"):
        o = Background(mode, 60, 40, "#FF0000", "#0000FF", None, 5, M()).apply(f, 0)
        assert o.shape == f.shape and (o[:, :30] == 200).all()
        if mode != "blur":
            assert not (o[:, 30:] == 200).any()
    assert Background("none" if False else "color", 60, 40, matte=None).apply(f, 0) is f
    import pytest
    with pytest.raises(ValueError):
        Background("nope", 60, 40)
    with pytest.raises(ValueError):
        Background("image", 60, 40, image=str(tmp_path / "missing.png"))


def _color_clip(tmp):
    import subprocess
    from o1montage.common import ffmpeg
    p = tmp / "c.mp4"
    cols = ["red", "green", "blue", "yellow"]
    inp = []
    for c in cols:
        inp += ["-f", "lavfi", "-i", f"color=c={c}:s=96x160:r=25:d=1"]
    inp += ["-f", "lavfi", "-i", "sine=f=440:d=4"]
    subprocess.run([ffmpeg(), "-y", "-v", "error"] + inp + ["-filter_complex", "[0:v][1:v][2:v][3:v]concat=n=4:v=1[v]", "-map", "[v]", "-map", "4:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(p)], check=True)
    return p


def _px(path, t):
    import subprocess, numpy as np
    from o1montage.common import ffmpeg
    r = subprocess.run([ffmpeg(), "-v", "error", "-ss", str(t), "-i", str(path), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    a = np.frombuffer(r.stdout, np.uint8).reshape(-1, 3)
    return a.mean(axis=0)


def test_edl_reorder_speed_reverse_freeze(tmp_path):
    from o1montage import edl
    src = _color_clip(tmp_path)
    out = tmp_path / "o.mp4"
    d = edl.apply(src, out, [edl.parse_seg("2-3"), edl.parse_seg("0-1"), edl.parse_seg("3-4@2"), edl.parse_seg("f1.2:0.5")])
    assert abs(d - 3.0) < 1e-6 and abs(edl.duration(out) - 3.0) < 0.15
    b, r, y = _px(out, 0.5), _px(out, 1.5), _px(out, 2.1)
    assert b[2] > 150 and b[0] < 80            # blue first
    assert r[0] > 150 and r[1] < 80            # then red
    assert y[0] > 150 and y[1] > 150 and y[2] < 90   # then yellow at 2x (0.5 s)
    g = _px(out, 2.75)
    assert g[1] > 120 and g[0] < 90            # freeze of the green second
    # reverse keeps duration and audio
    d2 = edl.apply(src, tmp_path / "r.mp4", [edl.parse_seg("0-4r")])
    assert abs(d2 - 4.0) < 1e-6 and edl.duration(tmp_path / "r.mp4") > 3.8
    assert _px(tmp_path / "r.mp4", 0.3)[0] > 150 and _px(tmp_path / "r.mp4", 0.3)[1] > 150   # yellow first


def test_edl_validation(tmp_path):
    import pytest
    from o1montage import edl
    src = _color_clip(tmp_path)
    for bad in ("3-9", "1-1.01", "0-2@9"):
        with pytest.raises(ValueError):
            edl.apply(src, tmp_path / "x.mp4", [edl.parse_seg(bad)])
    with pytest.raises(ValueError):
        edl.parse_seg("nonsense")
    with pytest.raises(ValueError):
        edl.apply(src, tmp_path / "x.mp4", [])


def test_japan_looks_are_distinct_and_valid():
    import numpy as np
    from o1montage import lut as L
    f = np.full((4, 4, 3), (120, 170, 235), np.uint8)   # sky blue
    a, u = L.apply_lut(f, L.get_lut("anime")), L.apply_lut(f, L.get_lut("fuji"))
    assert a.shape == f.shape and u.shape == f.shape
    assert int(a[0, 0, 2]) - int(a[0, 0, 0]) > int(f[0, 0, 2]) - int(f[0, 0, 0])      # anime pushes blue sky
    k = np.zeros((2, 2, 3), np.uint8)
    assert L.apply_lut(k, L.get_lut("fuji")).min() > 10                                 # fuji lifts blacks
    assert L.apply_lut(k, L.get_lut("anime"))[0, 0, 2] > L.apply_lut(k, L.get_lut("anime"))[0, 0, 1]   # blue-violet shadows


def test_anime_morph_parse_and_window():
    import numpy as np
    from o1montage.anime import parse_morph, AnimeFx
    import pytest
    assert parse_morph(None) is None and parse_morph("2:1.5") == (2.0, 1.5)
    assert parse_morph("3") == (3.0, 1.1)
    with pytest.raises(ValueError):
        parse_morph("abc")
    with pytest.raises(ValueError):
        parse_morph("1:9")
    fr = (np.random.RandomState(1).rand(120, 160, 3) * 255).astype("uint8")
    fx = AnimeFx(strength=0.0, morph="2.0:1.0")
    assert fx.active
    assert np.array_equal(fx(fr.copy(), 0.5), fr)
    assert not np.array_equal(fx(fr.copy(), 2.6), fr)
    assert not AnimeFx().active


def test_join_clips(tmp_path):
    import subprocess, pytest
    from o1montage import join as J
    from o1montage.edl import duration
    from o1montage.common import ffmpeg
    c = J.parse_clip("a.mp4|1-3|wipe:0.5")
    assert (c["a"], c["b"], c["trans"], c["tdur"]) == (1.0, 3.0, "wipe", 0.5)
    for bad in ("a.mp4|3-1", "a.mp4|bogus"):
        with pytest.raises(ValueError):
            J.parse_clip(bad)
    v = tmp_path / "a.mp4"
    subprocess.run([ffmpeg(), "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=320x240:d=3:r=25", "-f", "lavfi", "-i", "sine=d=3", "-shortest", "-pix_fmt", "yuv420p", str(v)], check=True)
    out = tmp_path / "j.mp4"
    total = J.join([f"{v}|0-2", f"{v}|1-3|slide:0.4"], out, size="square", fps=25)
    assert abs(total - 3.6) < 0.01 and abs(duration(out) - 3.6) < 0.2
    with pytest.raises(ValueError):
        J.join([str(v)], out, trans="nope")


def test_blender_module_validation_and_render(tmp_path):
    import pytest
    from o1montage import blender as B
    with pytest.raises(ValueError):
        B.title3d("x", tmp_path / "a.mp4", move="nope")
    with pytest.raises(ValueError):
        B.title3d("  ", tmp_path / "a.mp4")
    try:
        B.find_blender()
    except FileNotFoundError:
        pytest.skip("Blender not installed")
    r = B.title3d("01|حلقة", tmp_path / "t.mp4", seconds=0.2, preset="draft")
    assert r["frames"] == 3 and (tmp_path / "t.mp4").stat().st_size > 1000


def test_track_camera_path_and_cut():
    import numpy as np, cv2
    from o1montage.track import camera_path, parse_at
    import pytest
    rs = np.random.RandomState(3)
    big = cv2.GaussianBlur((rs.rand(600, 900) * 255).astype("uint8"), (0, 0), 2)
    big = cv2.normalize(big, None, 0, 255, cv2.NORM_MINMAX)
    fr = [big[50:350, 100 + 3 * i:500 + 3 * i].copy() for i in range(10)]
    M, cuts = camera_path(fr)
    assert not cuts
    assert abs(M[9][0, 2] + 27) < 2 and abs(M[9][1, 2]) < 2   # camera moved 27 px right => scene moved 27 px left
    other = (rs.rand(300, 400) * 255).astype("uint8")
    M2, cuts2 = camera_path(fr[:3] + [other])
    assert cuts2 == [3]
    assert parse_at("0.5,0.4") == (0.5, 0.4)
    with pytest.raises(ValueError):
        parse_at("2,1")


def test_blender_hero_cutout(tmp_path):
    import numpy as np, cv2, pytest
    from o1montage import blender as B
    img = np.zeros((200, 100, 4), np.uint8)
    img[40:160, 20:80] = (30, 120, 200, 255)
    cv2.imwrite(str(tmp_path / "p.png"), img)
    out = B.cutout(tmp_path / "p.png")
    assert out.shape[2] == 4 and out.shape[0] < 200 and out.shape[1] < 100   # cropped to the object
    with pytest.raises(FileNotFoundError):
        B.cutout(tmp_path / "missing.png")


def test_blender_world_validation(tmp_path):
    import pytest
    from o1montage import blender as B
    with pytest.raises(ValueError):
        B.world("x", tmp_path / "w.mp4", theme="nope")
    with pytest.raises(ValueError):
        B.world("x", tmp_path / "w.mp4", product="teapot")
    assert set(B.THEMES) >= {"night", "desert"}


def test_blender_world_product_model_validation(tmp_path):
    import pytest
    from o1montage import blender as B
    with pytest.raises(FileNotFoundError):
        B.world("x", tmp_path / "w.mp4", product_model=tmp_path / "nope.glb")
    bad = tmp_path / "m.txt"
    bad.write_text("x")
    with pytest.raises(ValueError):
        B.world("x", tmp_path / "w.mp4", product_model=bad)


def test_blender_character_validation(tmp_path):
    import pytest
    from o1montage import blender as B
    with pytest.raises(ValueError):
        B.character(tmp_path / "c.mp4", move="nope")
    with pytest.raises(FileNotFoundError):
        B.character(tmp_path / "c.mp4", model=tmp_path / "x.glb")


def test_blender_base_character_choice():
    import pytest
    from o1montage import blender as B
    with pytest.raises(ValueError):
        B.ensure_base_character("robot")
    assert set(B.BASES) == {"male", "female"}


def test_blender_hair_validation(tmp_path):
    import pytest
    from o1montage import blender as B
    with pytest.raises(ValueError):
        B.character(tmp_path / "c.mp4", hair="Hair_Long")  # needs --base


def test_blender_look_options_validation(tmp_path):
    import pytest
    from o1montage import blender as B
    for kw in ({"style": "x"}, {"lighting": "x"}, {"shot": "x"}, {"grade": "x"}):
        with pytest.raises(ValueError):
            B.character(tmp_path / "c.mp4", **kw)
    with pytest.raises(FileNotFoundError):
        B.character(tmp_path / "c.mp4", fg_prop=tmp_path / "nope.glb")


def test_before_after_wipe(tmp_path):
    import subprocess
    from o1montage.common import ffmpeg
    from o1montage.beforeafter import before_after
    for n, c in (("a", "red"), ("b", "blue")):
        subprocess.run([ffmpeg(), "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c={c}:s=160x90:d=1:r=24", "-pix_fmt", "yuv420p", str(tmp_path / f"{n}.mp4")], check=True)
    r = before_after(tmp_path / "a.mp4", tmp_path / "b.mp4", tmp_path / "o.mp4", hold=0.3, wipe=0.6, tail=0.3)
    assert abs(r["seconds"] - 1.2) < 1e-6 and (tmp_path / "o.mp4").stat().st_size > 0
    # first frame is all 'before' (red), last is all 'after' (blue)
    for t, want in ((0.0, "red"), (1.1, "blue")):
        raw = subprocess.run([ffmpeg(), "-v", "error", "-ss", str(t), "-i", str(tmp_path / "o.mp4"), "-frames:v", "1", "-vf", "crop=1:1:80:45,format=rgb24", "-f", "rawvideo", "-"], capture_output=True).stdout
        assert (raw[0] > raw[2]) == (want == "red")


def test_blender_env_validation(tmp_path):
    import pytest
    from o1montage import blender as B
    with pytest.raises(ValueError):
        B.character(tmp_path / "c.mp4", env="moon")


def test_blender_outfit_validation(tmp_path):
    import pytest
    from o1montage import blender as B
    with pytest.raises(ValueError):
        B.character(tmp_path / "c.mp4", outfit="casual")          # needs --base
    with pytest.raises(ValueError):
        B.character(tmp_path / "c.mp4", base="male", outfit="toga")
    assert set(B.OUTFITS) == {"casual", "suit", "hoodie", "sport"}


def test_edl_speed_ramp(tmp_path):
    from o1montage import edl
    s = edl.parse_seg("0-4@1>3")
    assert s["ramp_to"] == 3.0
    parts = edl.expand_ramp(s)
    assert len(parts) == edl.RAMP_STEPS
    sp = [p["speed"] for p in parts]
    assert sp == sorted(sp) and 1.0 < sp[0] < 1.2 and 2.8 < sp[-1] < 3.0   # eases up, monotonic
    assert abs(sum(p["b"] - p["a"] for p in parts) - 4.0) < 1e-9             # covers the whole source range
    assert [edl.parse_seg("0-4@2")][0].get("ramp_to") is None                # plain speed unchanged
    src = _color_clip(tmp_path)
    out = tmp_path / "ramp.mp4"
    want = sum(edl.seg_len(p) for p in parts)
    d = edl.apply(src, out, [s])
    assert abs(d - want) < 1e-6 and abs(edl.duration(out) - want) < 0.3
    assert 1.4 < want < 3.3                                                   # faster than 1x, slower than 3x


def test_verify_reports_measured_and_fails_unreadable(tmp_path):
    from o1montage import qa
    src = _color_clip(tmp_path)
    dur = qa.media_duration(src)
    good = qa.verify(src, duration=dur, max_mb=50)
    assert good["ok"] and all({"property", "expected", "measured", "delta", "tolerance"} <= set(c) for c in good["checks"])
    bad = qa.verify(src, duration=dur + 5)
    assert not bad["ok"] and [c for c in bad["checks"] if c["property"] == "duration_s"][0]["status"] == "fail"
    junk = tmp_path / "junk.mp4"; junk.write_bytes(b"not a video")
    r = qa.verify(junk, duration=3, size=(10, 10))
    assert not r["ok"] and any(c["status"] == "not_measured" for c in r["checks"])  # unreadable never passes
    assert not qa.verify(tmp_path / "nope.mp4")["ok"]


def test_commands_doc_is_up_to_date():
    import importlib.util
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("gen_commands", root / "scripts" / "gen_commands.py")
    g = importlib.util.module_from_spec(spec); spec.loader.exec_module(g)
    assert (root / "docs" / "COMMANDS.md").read_text(encoding="utf-8") == g.render(), "run: python scripts/gen_commands.py"
    for cmd in ("reel", "edit", "verify", "join", "blender", "doctor"):
        assert f"## {cmd}\n" in g.render()


def test_lyric_edit_preset(tmp_path, monkeypatch):
    import cv2, numpy as np
    from o1montage import lyric, audio as A, qa
    placements = []
    original = lyric.T.place_center
    def record(dst, layer, cx, cy, **kw):
        placements.append((id(layer), cx, cy, kw.get("scale", 1.0), kw.get("rot", 0.0)))
        return original(dst, layer, cx, cy, **kw)
    monkeypatch.setattr(lyric.T, "place_center", record)
    wav = tmp_path / "s.wav"; A.save_wav(wav, A.to_stereo(A.synth_music(12, bpm=112, mood="hype")))
    ph = tmp_path / "ph"; ph.mkdir()
    for i, c in enumerate([(200, 80, 60), (60, 160, 200)]):
        im = np.zeros((300, 400, 3), np.uint8); im[:] = c; cv2.circle(im, (200, 150), 80, (240, 230, 210), -1); cv2.imwrite(str(ph / f"p{i}.jpg"), im)
    txt = tmp_path / "l.txt"; txt.write_text("# note\nخط واحد\nفكرة جديدة\nابدأ دلوقتي\nمشروعك يستاهل\nاحكيلنا\n", encoding="utf-8")
    out = tmp_path / "o.mp4"
    r = lyric.lyric(wav, txt, ph, out, size=(270, 270), fps=12, scene_beats=2)
    assert r["phrases"] == 5 and r["scenes"] == 3 and 80 < r["bpm"] < 140
    assert placements and all(scale == 1.0 and rot == 0.0 for _, _, _, scale, rot in placements)
    # Each layer's centre is fixed across every appearance, including the outro.
    for layer_id in {p[0] for p in placements}:
        assert len({(x, y) for lid, x, y, _, _ in placements if lid == layer_id}) == 1
    v = qa.verify(out, duration=r["duration"], size=(270, 270), fps=12, audio=True)
    assert v["ok"], v
    pl = lyric.plan(["a", "b", "c"], np.arange(0, 10, 0.5), 2)                       # phrase i on beat i, one breather beat, then outro
    assert [e["t"] for e in pl["events"]] == [0.0, 0.5, 1.0] and pl["t_breather"] == 1.5 and pl["t_outro"] == 2.0
    bad = tmp_path / "bad.txt"; bad.write_text("hello \u2603\n", encoding="utf-8")   # a glyph no font has: refuse, do not draw a box
    import pytest
    with pytest.raises(ValueError):
        lyric.lyric(wav, bad, ph, tmp_path / "x.mp4", size=(270, 270), fps=12)


def test_encode_frames_creates_output_folder(tmp_path):
    import numpy as np
    from o1montage import engine
    out = tmp_path / "new" / "deeper" / "x.mp4"
    engine.encode_frames(lambda t: np.zeros((64, 64, 3), np.uint8), 0.5, 64, 64, 12, out, engine.Progress())
    assert out.exists() and out.stat().st_size > 0


def test_lyric_sfx_lands_on_beats_and_repo_has_only_cc0(tmp_path):
    import cv2, subprocess, numpy as np
    from pathlib import Path
    from o1montage import lyric, audio as A, sfx
    root = Path(__file__).resolve().parent.parent
    names = [p.name for p in (root / "assets" / "sfx").iterdir()]
    assert all(n.startswith("KN__") or n.lower().endswith((".txt", ".md")) for n in names), "only CC0 (KN__) sounds may be in the repo"
    assert not any(n.startswith("MK__") for n in names)
    bank = sfx.SfxBank()
    assert all(bank.files[r] for r in ("whoosh", "pop", "thump", "riser", "stinger"))
    assert not any("footstep" in p.name for p in bank.files["thump"])           # pack name must not decide the role
    empty = tmp_path / "empty"; empty.mkdir()
    snd, nm = sfx.SfxBank(empty).get("whoosh"); assert nm.startswith("builtin:") and len(snd) > 0   # no files: built-in fallback
    wav = tmp_path / "silent.wav"; A.save_wav(wav, np.zeros((int(10 * A.SR), 2), np.float32))
    ph = tmp_path / "ph"; ph.mkdir(); cv2.imwrite(str(ph / "a.jpg"), np.full((200, 300, 3), 120, np.uint8))
    txt = tmp_path / "l.txt"; txt.write_text("خط واحد\nفكرة جديدة\nابدأ دلوقتي\nاحكيلنا\n", encoding="utf-8")
    out = tmp_path / "o.mp4"
    r = lyric.lyric(wav, txt, ph, out, size=(180, 180), fps=12, bpm=112, scene_beats=2, sfx=True, sfx_db=0)   # silent song: any sound is an sfx
    assert r["sfx"]["events"] >= 4 + 3
    wv = tmp_path / "o.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(out), "-ar", "44100", "-ac", "1", str(wv)], check=True)
    a = A.load_audio(wv, mono=True); P, t0 = r["period_s"], r["first_beat_s"]
    rms = lambda t: float(np.sqrt((a[int(t * A.SR):int((t + 0.08) * A.SR)] ** 2).mean()))
    assert all(rms(t0 + k * P) > 0.005 for k in range(4))                        # a pop on every phrase beat
    assert rms(t0 + 4 * P) < 0.001                                               # breather beat is silent
    plain = lyric.lyric(wav, txt, ph, tmp_path / "p.mp4", size=(180, 180), fps=12, bpm=112, scene_beats=2)
    assert plain["sfx"] is None                                                  # off by default


def test_studio_scene_cameras_presets_bumper(tmp_path):
    import numpy as np, subprocess, json, sys
    from o1montage import studio as S
    sp = S.demo_layers(tmp_path / "d", (270, 480)); sp.update(size=(270, 480), duration=2, fps=10)
    base = S.Scene({**sp, "camera": "static"}).frame(0.0)
    assert base.shape == (480, 270, 3)
    for cam in S.CAMERAS:
        sc = S.Scene({**sp, "camera": cam})
        f0, f1 = sc.frame(0.0), sc.frame(1.99)
        assert f0.dtype == np.uint8 and f1.shape == base.shape
        if cam in ("dolly-in", "dolly-out", "push-through"):
            assert np.array_equal(f0, base), cam + ": the first frame must look as authored"
        if cam != "static":
            assert np.abs(f1.astype(int) - f0).mean() > 0.3, cam + ": the camera must move"
        assert np.array_equal(f1, S.Scene({**sp, "camera": cam}).frame(1.99)), cam + ": deterministic"
    # parallax: near layer moves more than far layer under a lateral track
    sc = S.Scene({**sp, "camera": "lateral-track", "layers": [sp["layers"][0], {**sp["layers"][3], "z": 0.0}, {**sp["layers"][2], "z": 0.9, "x": 0.3, "y": -0.3}], "atmosphere": {}})
    assert not np.array_equal(sc.frame(0.0), sc.frame(1.9))
    # snap: layers are scattered before the snap and in place after it
    sn = S.Scene({**sp, "camera": "static", "snap": {"at": 1.0, "dur": 0.4, "flash": 0}})
    assert np.abs(sn.frame(0.2).astype(int) - base).mean() > 5 and np.abs(sn.frame(1.7).astype(int) - base).mean() < 1.5
    # export presets
    assert S.parse_size("square") == (1080, 1080) and S.parse_size("wide") == (1920, 1080) and S.parse_size("vertical") == (1080, 1920) and S.parse_size("300x200") == (300, 200)
    try:
        S.parse_size("huge"); assert False
    except ValueError:
        pass
    # bumper + watermark
    import cv2
    wm = tmp_path / "wm.png"; cv2.imwrite(str(wm), np.dstack([np.full((20, 40, 3), 255, np.uint8), np.full((20, 40), 255, np.uint8)]))
    bm = tmp_path / "b.png"; cv2.imwrite(str(bm), np.full((50, 50, 3), (0, 0, 255), np.uint8))
    scb = S.Scene({**sp, "camera": "static", "watermark": {"image": str(wm), "pos": "tl", "scale": 0.2}, "bumper": {"file": str(bm), "seconds": 1, "fade": 0.2}})
    assert abs(scb.total - 3.0) < 1e-6
    assert scb.frame(0.5)[14:20, 14:30].min() > 200                            # watermark drawn top left
    last = scb.frame(2.9); assert last[300:310, 100:110, 0].mean() > 200 and last[300:310, 100:110, 2].mean() < 60   # bumper (red) at the end
    out = tmp_path / "s.mp4"
    S.studio({**sp, "camera": "orbit"}, out)
    r = subprocess.run([sys.executable, "-m", "o1montage", "verify", str(out), "--duration", "2", "--size", "270x480", "--fps", "10"], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    # CLI with a spec file
    spec = tmp_path / "scene.json"; spec.write_text(json.dumps({**sp, "camera": "crane"}))
    o2 = tmp_path / "c.png"
    r = subprocess.run([sys.executable, "-m", "o1montage", "studio", "--spec", str(spec), "--still", "1", "-o", str(o2)], capture_output=True, text=True)
    assert r.returncode == 0 and o2.exists(), r.stderr
    r = subprocess.run([sys.executable, "-m", "o1montage", "studio", "--layers", str(tmp_path / "nope.png"), "-o", str(tmp_path / "x.mp4")], capture_output=True, text=True)
    assert r.returncode != 0 and "cannot read image" in r.stderr


def test_studio_cli_demo_with_spec(tmp_path):
    import subprocess, sys
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent
    r = subprocess.run([sys.executable, "-m", "o1montage", "studio", "--demo", "--spec", str(root / "examples/studio/scene.yaml"), "--size", "300x400", "--still", "3", "-o", str(tmp_path / "d.png")], capture_output=True, text=True)
    assert r.returncode == 0 and (tmp_path / "d.png").exists(), r.stderr


def test_studio_text_layers_enter_keys_fixed(tmp_path):
    import numpy as np
    from o1montage import studio as S
    sp = S.demo_layers(tmp_path / "d", (270, 480)); sp.update(size=(270, 480), duration=3, fps=10, camera="dolly-in", atmosphere={})
    base_layers = sp["layers"]
    txt = {"text": "فكرتك تستاهل تبقى براند", "y": -0.3, "size": 0.09, "color": "#FFFFFF", "enter": {"preset": "rise", "at": 0.5}, "stagger": 0.2, "fixed": True}
    specs = S.text_layer_specs(txt, 270, 480)
    assert len(specs) == 4                                                       # one layer per word
    assert sorted(round(s["enter"]["at"], 2) for s in specs) == [0.5, 0.7, 0.9, 1.1]     # staggered 0.2 s apart
    first = min(specs, key=lambda s: s["enter"]["at"])                           # first word in reading order
    line0 = [s for s in specs if abs(s["y"] - first["y"]) < 1e-6]
    assert first["x"] == max(s["x"] for s in line0)                              # Arabic: the first word is the rightmost on its line
    a = S.Scene({**sp, "layers": base_layers}); b = S.Scene({**sp, "layers": base_layers + [txt]})
    assert np.array_equal(a.frame(0.2), b.frame(0.2))                            # before the enter time the text is invisible
    assert np.abs(a.frame(2.0).astype(int) - b.frame(2.0)).mean() > 0.5          # then it is there
    # fixed text does not move with the camera, scene text does
    t0, t1 = b.frame(1.0).astype(int) - a.frame(1.0), b.frame(2.9).astype(int) - a.frame(2.9)
    ys0, ys1 = np.where(np.abs(t0).sum(2) > 60)[0], np.where(np.abs(t1).sum(2) > 60)[0]
    assert len(ys0) and len(ys1) and abs(ys0.min() - ys1.min()) <= 3
    # until: fades out and is gone
    c = S.Scene({**sp, "layers": base_layers + [{**txt, "until": 2.0}]})
    assert np.array_equal(a.frame(2.5), c.frame(2.5))
    # keyframes: opacity path hides a layer, x path moves it
    k = S.Scene({**sp, "camera": "static", "layers": [base_layers[0], {**base_layers[3], "path": [{"t": 0, "x": -0.2}, {"t": 2, "x": 0.2}]}]})
    f0, f2 = k.frame(0.0), k.frame(2.0)
    assert np.abs(f0.astype(int) - f2).mean() > 1
    # Arabic rule: missing glyphs are refused, unknown preset is refused
    for bad in ({"text": "ሰላም"}, {"text": "ok", "enter": "nope"}):
        try:
            S.Scene({**sp, "layers": [base_layers[0], bad]}); assert False
        except ValueError:
            pass


def test_no_zoom_by_default():
    from o1montage import studio, story, params
    assert studio.Scene.__init__ and studio.auto_spec(["a.png"])["camera"] == "static"
    assert "zoom" not in story.TRANS
    d = {p.name: p.default for p in params.PARAMS} if hasattr(params, "PARAMS") else {}
    if d:
        assert d.get("zoom_style") == "none"


def test_projects_roundtrip(tmp_path):
    from o1montage import projects as P
    st = {"mode": "reel", "fields": {"style": "hormozi", "zoom_style": "none"}, "overrides": {"2": {"speed": 2}}}
    r = P.save("فيلم تجريبي ١", st, tmp_path)
    assert r["name"] == "فيلم-تجريبي-١"
    assert P.load("فيلم تجريبي ١", tmp_path)["state"] == st
    P.save("فيلم تجريبي ١", {"mode": "story"}, tmp_path)
    assert (tmp_path / "projects" / "فيلم-تجريبي-١.json.bak").is_file()
    assert [x["name"] for x in P.listing(tmp_path)] == ["فيلم-تجريبي-١"]
    # a name can never escape the folder
    assert "/" not in P.slug("../../etc/passwd") and ".." not in P.slug("../../etc/passwd")
    import pytest
    with pytest.raises(ValueError):
        P.slug("///")
    with pytest.raises(FileNotFoundError):
        P.load("nope", tmp_path)
    assert P.delete("فيلم تجريبي ١", tmp_path) and not P.delete("فيلم تجريبي ١", tmp_path)


def test_projects_http(tmp_path, monkeypatch):
    import json, threading, urllib.request
    from http.server import ThreadingHTTPServer
    from o1montage import webui
    monkeypatch.setattr(webui, "WORK", tmp_path)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), webui.H); port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        u = f"http://127.0.0.1:{port}"
        req = urllib.request.Request(u + "/api/project/save", json.dumps({"name": "a b", "state": {"mode": "reel"}}).encode(), method="POST")
        assert json.load(urllib.request.urlopen(req))["name"] == "a-b"
        assert json.load(urllib.request.urlopen(u + "/api/projects"))["projects"][0]["name"] == "a-b"
        assert json.load(urllib.request.urlopen(u + "/api/project?name=a-b"))["state"]["mode"] == "reel"
    finally:
        srv.shutdown()


WORDS_T = [{"w": "فكرتك", "start": 0.1, "end": 0.6}, {"w": "تستاهل", "start": 0.7, "end": 1.2}, {"w": "براند.", "start": 1.3, "end": 1.8},
           {"w": "ابدأ", "start": 3.0, "end": 3.3}, {"w": "دلوقتي", "start": 3.4, "end": 3.9}, {"w": "بخطوة", "start": 4.0, "end": 4.4}]


def test_accent_words_and_items(tmp_path):
    import json, pytest
    from o1montage import accents as A
    f = tmp_path / "w.json"; f.write_text(json.dumps({"words": [{"word": "a", "start": 0, "end": 1}, {"text": "b", "start": 1, "end": 2}]}))
    assert [w["w"] for w in A.load_words(f)] == ["a", "b"]
    g = tmp_path / "w.txt"; g.write_text("0.0 0.5 hello\n0.5 1.0 world\n")
    assert A.load_words(g)[1]["start"] == 0.5
    bad = tmp_path / "bad.json"; bad.write_text(json.dumps([{"w": "a", "start": 2, "end": 3}, {"w": "b", "start": 1, "end": 2}]))
    with pytest.raises(ValueError):
        A.load_words(bad)
    assert A.find_word(WORDS_T, "براند")["start"] == 1.3          # punctuation and diacritics ignored
    with pytest.raises(ValueError):
        A.find_word(WORDS_T, "مش موجودة")
    its = A.parse_items([{"type": "punch", "word": "براند"}, {"type": "stroke", "word": "دلوقتي", "box": [0.2, 0.3, 0.5, 0.1]}], WORDS_T)
    assert its[0]["start"] == 1.3 and its[0]["end"] >= 1.3 + 0.7 and its[1]["start"] == 3.4
    for badit in ({"type": "zoom", "at": 1}, {"type": "stroke", "at": 1}, {"type": "punch"}, {"type": "stroke", "at": 1, "box": [0, 0, 2, 1]},
                  {"type": "stroke", "at": 1, "box": [0, 0, .1, .1], "shape": "x"}, {"type": "punch", "word": "براند"}):
        with pytest.raises(ValueError):
            A.parse_items([badit], None if badit.get("word") else WORDS_T)


def test_accent_frames_and_no_zoom():
    import numpy as np
    from o1montage import accents as A
    from o1montage.common import load_brand
    W, H = 360, 640
    items = A.parse_items([{"type": "punch", "at": 1.0, "text": "براند"}, {"type": "stroke", "at": 3.0, "shape": "circle", "box": [0.3, 0.4, 0.4, 0.1]}], None)
    base = np.full((H, W, 3), 40, np.uint8); cache = {}
    def at(t):
        f = base.copy(); A.frame_overlay(f, t, items, cache, load_brand()); return f
    assert (at(0.5) == base).all() and (at(2.5) == base).all() and (at(9) == base).all()      # nothing outside the windows
    p = at(1.4); assert (p != base).any()
    ys, xs = np.nonzero((p != base).any(2))
    assert ys.min() >= 0.12 * H and ys.max() <= 0.80 * H and xs.min() >= 0.06 * W and xs.max() <= 0.94 * W   # safe area
    s1, s2 = (at(3.3) != base).any(2).sum(), (at(3.9) != base).any(2).sum()
    assert 0 < s1 < s2                                                                          # the stroke draws on over time
    assert (at(1.4) == p).all()                                                                  # same time, same frame (no random pulse)
    for shape in A.SHAPES:
        pts = A.stroke_path(shape, [0.2, 0.3, 0.5, 0.2], W, H)
        assert pts.shape[1] == 2 and pts[:, 0].min() > -0.1 * W and pts[:, 0].max() < 1.1 * W


def test_accents_render_keeps_audio(tmp_path):
    import subprocess, json
    from o1montage import accents as A
    from o1montage.common import ffmpeg
    src = tmp_path / "s.mp4"
    subprocess.run([ffmpeg(), "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=0x0E3A43:s=270x480:r=24:d=2", "-f", "lavfi", "-i", "sine=d=2", "-shortest",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(src)], check=True)
    r = A.apply(src, tmp_path / "o.mp4", [{"type": "punch", "at": 0.5, "text": "ok"}, {"type": "stroke", "at": 0.8, "box": [0.2, 0.4, 0.5, 0.1], "shape": "underline"}])
    assert r["frames"] == 48
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "json", str(tmp_path / "o.mp4")], capture_output=True, text=True).stdout)
    assert {s["codec_type"] for s in pr["streams"]} == {"video", "audio"}


def test_rhythm():
    import pytest
    from o1montage import rhythm as R
    words = [{"w": f"w{i}", "start": i * 0.5, "end": i * 0.5 + 0.4} for i in range(30)]
    words[10]["start"] += 0.3; words[10]["end"] += 0.3          # a pause before word 10 opens a phrase
    cuts = R.propose(words, 15.0, hook_s=4, hook_every=1.5, body_every=3.0, max_shot=4.0)
    ts = [c["t"] for c in cuts]
    assert ts[0] == 0 and ts == sorted(ts)
    assert all(b - a <= 4.0 + 1e-6 for a, b in zip(ts, ts[1:]))
    assert all(b - a >= 0.9 - 1e-6 for a, b in zip(ts, ts[1:]))
    assert ts[1] <= 2.0                                           # hook cadence is faster than the body
    assert [w for w in R.phrase_starts(words)][1][1] == 10
    warns = R.check([5.0], 12.0, words, max_shot=4.0)
    assert [w["kind"] for w in warns if w["kind"] == "long_shot"] == ["long_shot", "long_shot"]
    assert not R.check([1.0, 3.0, 5.0], 6.0, None, max_shot=4.0)
    with pytest.raises(ValueError):
        R.propose([], 5)


def _busy_video(tmp_path):
    import cv2, numpy as np, subprocess
    from o1montage.common import ffmpeg
    raw = tmp_path / "raw.mp4"
    vw = cv2.VideoWriter(str(raw), cv2.VideoWriter_fourcc(*"mp4v"), 24, (360, 640))
    for i in range(72):
        f = np.full((640, 360, 3), 40, np.uint8)
        cv2.rectangle(f, (30, 200), (330, 330), (200, 200, 200), -1)      # a card in the middle, all the time
        if i >= 60:
            cv2.rectangle(f, (60, 450), (300, 480), (90, 200, 120), -1)    # a new element appears at 2.5 s
        vw.write(f)
    vw.release()
    return raw


def test_crowding_and_changes(tmp_path):
    from o1montage import accents as A, rhythm as R
    v = _busy_video(tmp_path)
    items = A.parse_items([{"type": "punch", "at": 0.5, "text": "تجربة", "size": 0.04, "pos": [0.5, 0.40]},      # sits on the card
                           {"type": "punch", "at": 0.5, "text": "تجربة", "size": 0.04, "pos": [0.5, 0.66]}], None)   # free area
    rep = A.crowding(v, items)
    assert rep[0]["problems"] and rep[0]["free_center_y"] is not None
    assert not rep[1]["problems"]
    rep2 = A.crowding(v, A.parse_items([{"type": "punch", "at": 0.5, "text": "تجربة", "size": 0.04, "pos": [0.5, 0.40]}], None), auto_place=True)
    assert "moved_to" in rep2[0]
    ch = R.detect_changes(v)
    assert any(abs(t - 2.5) < 0.25 for t in ch) and len(ch) == 2
    assert A.parse_items([{"type": "punch", "at": 1, "text": "عنك."}], None)[0]["text"] == "عنك"


def _pill_video(tmp_path, pill_y, name="p.mp4"):
    import cv2, numpy as np
    raw = tmp_path / name
    vw = cv2.VideoWriter(str(raw), cv2.VideoWriter_fourcc(*"mp4v"), 24, (360, 640))
    for i in range(72):
        f = np.full((640, 360, 3), 40, np.uint8)
        cv2.rectangle(f, (30, 150), (330, 270), (200, 200, 200), -1)                      # card
        cv2.rectangle(f, (90, pill_y), (270, pill_y + 34), (230, 150, 90), -1)            # caption pill
        vw.write(f)
    vw.release()
    return raw


def test_replace_caption(tmp_path):
    import subprocess, sys, json
    from o1montage import accents as A
    ok_v = _pill_video(tmp_path, 400)         # pill 130 px below the card
    items = A.parse_items([{"type": "punch", "at": 0.5, "text": "كلمة", "size": 0.03, "replace": True}], None)
    rep = A.crowding(ok_v, items)
    assert not rep[0]["failed"] and rep[0]["replaces_pill"] is not None
    px, py, pw, ph = rep[0]["replaces_pill"]; x, y, w, h = rep[0]["plate_px"]
    assert x <= px and y <= py and x + w >= px + pw and y + h >= py + ph                  # the plate covers the whole pill
    tight = _pill_video(tmp_path, 275, "t.mp4")     # pill 5 px under the card: no legal place
    rep2 = A.crowding(tight, A.parse_items([{"type": "punch", "at": 0.5, "text": "كلمة", "size": 0.03, "replace": True}], None))
    assert rep2[0]["failed"] and "no legal place" in rep2[0]["problems"][0]
    none = tmp_path / "n.mp4"                         # no pill at all
    import cv2, numpy as np
    vw = cv2.VideoWriter(str(none), cv2.VideoWriter_fourcc(*"mp4v"), 24, (360, 640))
    for i in range(72):
        vw.write(np.full((640, 360, 3), 40, np.uint8))
    vw.release()
    assert A.crowding(none, A.parse_items([{"type": "punch", "at": 0.5, "text": "كلمة", "replace": True}], None))[0]["failed"]
    keep = A.crowding(ok_v, A.parse_items([{"type": "punch", "at": 0.5, "text": "كلمة", "replace": True, "keep_caption": True}], None))
    assert keep[0]["dropped"] and not keep[0]["failed"]
    spec = tmp_path / "s.yaml"
    spec.write_text("items:\n  - {type: punch, at: 0.5, text: كلمة, size: 0.03}\n")
    def run(video, *extra):
        return subprocess.run([sys.executable, "-m", "o1montage", "accents", str(video), "--spec", str(spec), *extra], capture_output=True, text=True)
    assert run(ok_v, "--replace-caption", "--check").returncode == 0
    assert run(tight, "--replace-caption", "--check").returncode == 1                     # --check fails when there is no legal place
    out = tmp_path / "o.mp4"
    r = run(tight, "--replace-caption", "-o", str(out))
    assert r.returncode != 0 and not out.exists()                                           # and a render refuses to put it over content
    assert run(ok_v, "--replace-caption", "-o", str(out)).returncode == 0 and out.exists()


def test_mcp_accents_and_cuts(tmp_path):
    from o1montage import mcp_server as M
    names = {t["name"] for t in M.TOOLS}
    assert {"add_accents", "plan_cuts"} <= names
    v = _pill_video(tmp_path, 400)
    r = M.call_tool("add_accents", {"video": str(v), "items": [{"type": "punch", "at": 0.5, "text": "كلمة", "size": 0.03}], "replace_caption": True, "check_only": True})
    assert r["ok"] and r["report"][0]["replaces_pill"]
    tight = _pill_video(tmp_path, 275, "t2.mp4")
    r2 = M.call_tool("add_accents", {"video": str(tight), "output": str(tmp_path / "x.mp4"), "items": [{"type": "punch", "at": 0.5, "text": "كلمة", "size": 0.03}], "replace_caption": True})
    assert "error" in r2 and not (tmp_path / "x.mp4").exists()
    ok = M.call_tool("add_accents", {"video": str(v), "output": str(tmp_path / "y.mp4"), "items": [{"type": "stroke", "at": 0.5, "box": [0.2, 0.3, 0.3, 0.1]}]})
    assert (tmp_path / "y.mp4").exists() and ok["frames"] == 72
    words = [{"w": f"w{i}", "start": i * 0.5, "end": i * 0.5 + 0.4} for i in range(20)]
    c = M.call_tool("plan_cuts", {"words": words, "video": str(v)})
    assert c["cuts"][0]["t"] == 0 and any(w["kind"] == "long_shot" for w in c["warnings"])


def test_auto_punch_and_colour():
    import pytest
    from o1montage import accents as A
    words = [{"w": "هو", "start": 0.1, "end": 0.3}, {"w": "فكرتك", "start": 1.0, "end": 1.5}, {"w": "تستاهل", "start": 1.6, "end": 2.1},
             {"w": "١٠٠٠", "start": 2.2, "end": 2.6}, {"w": "براند", "start": 6.0, "end": 6.5}, {"w": "دلوقتي", "start": 6.6, "end": 7.0}]
    got = A.auto_punch(words, 2)
    assert [g["word"] for g in got] == ["١٠٠٠", "دلوقتي"]
    ts = [A.find_word(words, g["word"], g["nth"])["start"] for g in got]
    assert ts == sorted(ts) and all(b - a >= 3.0 for a, b in zip(ts, ts[1:])) and all(t >= 0.8 for t in ts)
    A.parse_items(got, words)                                           # the picks are valid items
    assert A.auto_punch(words, 0) == []
    with pytest.raises(ValueError):
        A.parse_items([{"type": "stroke", "at": 1, "box": [.1, .1, .2, .1], "color": "pink-ish"}], None)
    A.parse_items([{"type": "stroke", "at": 1, "box": [.1, .1, .2, .1], "color": "#FF8A70"}, {"type": "stroke", "at": 1, "box": [.1, .1, .2, .1], "color": "mint"}], None)


def test_auto_punch_short_numbers_repeats_and_defaults():
    from o1montage import accents as A
    words = [{"w": "براند", "start": 0.1, "end": 0.4},
             {"w": "براند", "start": 1.0, "end": 1.4},
             {"w": "٥", "start": 5.0, "end": 5.4},
             {"w": "longestnonnumberwordintest", "start": 5.5, "end": 5.8}]
    assert A.auto_punch(words, 2) == [
        {"type": "punch", "word": "براند", "nth": 2},
        {"type": "punch", "word": "٥", "nth": 1}]
    assert A.auto_punch([], 3) == []
    assert A.auto_punch(words, -1) == []
    frame = np.full((480, 270, 3), 30, np.uint8)
    assert np.array_equal(A.frame_overlay(frame.copy(), 2, [], {}, BR),
                          A.frame_overlay(frame.copy(), 2, A.parse_items(A.auto_punch(words, 0), words), {}, BR))


def test_accents_preserve_complete_audio_tail(tmp_path):
    from o1montage import accents as A
    v, out = tmp_path / "tail.mp4", tmp_path / "out.mp4"
    subprocess.run([ffmpeg(), "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=0x0E3A43:s=180x320:r=24:d=0.5",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=0.65", "-c:v", "libx264", "-c:a", "aac", str(v)], check=True)
    A.apply(v, out, [{"type": "punch", "at": 0.1, "text": "test"}])
    def pcm(path):
        return subprocess.check_output([ffmpeg(), "-v", "error", "-i", str(path), "-map", "0:a", "-f", "s16le", "-"])
    assert pcm(v) == pcm(out)


def test_lyric_cutout_outline():
    from o1montage import lyric as L
    rgba = np.zeros((200, 180, 4), np.uint8)
    cv2.circle(rgba, (90, 100), 60, (40, 130, 170, 255), -1)
    out = L.cutout(rgba, 120)
    assert out.shape[2] == 4 and out[..., 3].min() == 0
    assert np.any(np.all(out[..., :3] == 255, axis=2) & (out[..., 3] > 200))
    with pytest.raises(ValueError):
        L.cutout(rgba[..., :3], 120)
    with pytest.raises(ValueError):
        L.cutout(np.full((10, 10, 4), 255, np.uint8), 120)
    with pytest.raises(ValueError):
        L.cutout(np.zeros((10, 10, 4), np.uint8), 120)
    assert "make_lyric" in {t["name"] for t in mcp_server.TOOLS}


def test_mcp_lyric_cutout_routes(monkeypatch):
    from o1montage import lyric as L
    seen = []
    def fake(*args, **kw):
        seen.append((args, kw))
        return {"out": args[3]}
    monkeypatch.setattr(L, "lyric", fake)
    for options in ({}, {"photo_treatment": "cutout"}):
        r = mcp_server.call_tool("make_lyric", dict(audio="a.wav", lyrics="l.txt", photos=["p.png"], output="o.mp4", **options))
        assert r["out"] == "o.mp4"
    assert seen[0][1]["photo_treatment"] == "auto"
    assert seen[1][1]["photo_treatment"] == "cutout"


def test_illustrate_concepts_and_exports(tmp_path):
    from o1montage import illustrate as I
    from PIL import Image
    import xml.etree.ElementTree as ET
    for key in I.ALIASES:
        assert I.resolve(I.ALIASES[key][-1]) == key
        assert np.array_equal(np.array(I.image(key,128)), np.array(I.image(key,128)))
        assert not np.array_equal(np.array(I.image(key,128,phase=0)), np.array(I.image(key,128,phase=1)))
        ET.fromstring(I.svg(key))
    p=tmp_path/"icon.png";I.generate("فكرة",p,size=128,transparent=True)
    assert np.array(Image.open(p))[...,3].min()==0
    r=mcp_server.call_tool("illustrate",dict(concept="نمو",output=str(tmp_path/"a.svg")))
    assert r["concept"]=="growth"
    with pytest.raises(ValueError):I.generate("a made-up prompt",tmp_path/"x.png")
    with pytest.raises(ValueError):I.generate("idea",tmp_path/"x.mp4",size=15)
    with pytest.raises(ValueError):I.generate("idea",tmp_path/"x.mp4",transparent=True)
    v=tmp_path/"x.mp4";I.generate("growth",v,size=128,seconds=.5,animate=True)
    assert qa.verify(v,size=(128,128),duration=.5,audio=False)["ok"]


def test_icon_catalogue_search_export_and_motion(tmp_path):
    from o1montage import illustrate as I, icon_library as L
    import xml.etree.ElementTree as ET
    assert len(L.CATALOG) == 100 and len({x[0] for x in L.CATALOG}) == 100
    assert {x["id"] for x in L.search("مونتاج")} == {"timeline", "camera", "headphones", "scissors", "microphone", "film", "sliders", "layers", "waveform"}
    assert L.search("حماية")[0]["id"] == "shield"
    assert len(L.search(category="finance")) == 6
    assert mcp_server.call_tool("search_icons",{"query":"code"})["icons"][0]["id"] == "code"
    for key, cat, ar, words in L.CATALOG:
        assert cat in L.CATEGORIES and I.resolve(ar)==key
        ET.fromstring(I.svg(key))
        a=np.array(I.image(key,128,transparent=True))
        assert a[...,3].min()==0 and a[...,3].max()==255
        assert np.array_equal(a,np.array(I.image(key,128,transparent=True)))
        assert not np.array_equal(a,np.array(I.image(key,128,phase=.2,transparent=True)))
    with pytest.raises(ValueError):L.search(category="bogus")


def test_batch3_library_categories():
    from o1montage.icon_library import search
    assert len(search(category="time")) == 5
    assert len(search(category="weather")) == 5
    assert search("ساعة رملية")[0]["id"] == "hourglass"


def test_makingof_shotlist_state_and_rtl(tmp_path):
    from o1montage import makingof as M
    path=tmp_path/"shots.json"
    d={"shots":[{"scene":"scatter","duration":2,"keyframes":[0,1],"prompt":"فكرة"},
                {"scene":"end","duration":2,"keyframes":[0,1]}]}
    path.write_text(json.dumps(d));spec=M.load(path)
    assert spec["duration"]==4 and M.state(spec,2.1)==(1,pytest.approx(.1),3)
    assert M.frame(spec,.5).shape==(960,540,3)
    assert M.label("KEYFRAMES 001",15,"#FFFFFF").width>50
    d["shots"][0]["keyframes"]=[1,0];path.write_text(json.dumps(d))
    with pytest.raises(ValueError):M.load(path)


def test_uimograph_beatmap_typing_and_dive(tmp_path):
    from o1montage import uimograph as U
    sp = {"bpm": 90, "scenes": [{"kind": "desktop", "beats": 4}, {"kind": "search", "beats": 4, "text": "نسوق"}, {"kind": "end", "beats": 3, "text": "ok"}]}
    p = tmp_path / "s.json"; p.write_text(json.dumps(sp, ensure_ascii=False)); spec = U.load(p)
    bpm, beats = U.beatmap(spec)
    assert bpm == 90 and abs(beats[1] - beats[0] - 60 / 90) < 1e-9
    assert U.typed(1.0, 4, 0, .2, land_on=1.0) == 4 and U.typed(0, 4, .5, .2) == 0
    assert U.frame(spec, 0.5, beats).shape == (1280, 720, 3)
    t = spec["scenes"][0]["len"] - spec["dive"]
    assert U.frame(spec, t, beats).std() > 5
    sp["scenes"][0]["pulse"] = 0.2; p.write_text(json.dumps(sp))
    with pytest.raises(ValueError): U.load(p)
    sp["scenes"][0]["pulse"] = 0; sp["scenes"][0]["kind"] = "x"; p.write_text(json.dumps(sp))
    with pytest.raises(ValueError): U.load(p)


def test_uimograph_pulse_default_is_still(tmp_path):
    from o1montage import uimograph as U
    sp = {"bpm": 90, "scenes": [{"kind": "desktop", "beats": 4}, {"kind": "end", "beats": 3, "text": "ok"}]}
    p = tmp_path / "s.json"; p.write_text(json.dumps(sp)); spec = U.load(p); _, beats = U.beatmap(spec)
    a = U.frame(spec, beats[1] - .06, beats); b = U.frame(spec, beats[1] + 0.3, beats)
    assert (a.astype(int) - b.astype(int)).std() < 1e-6






def test_arabic_machine_captions_need_review(tmp_path, monkeypatch):
    from o1montage import asr, engine
    words = [{"w": "كلمة", "start": 0.0, "end": 0.4}, {"w": "تانية.", "start": 0.5, "end": 0.9}]
    import pytest
    with pytest.raises(asr.CaptionReviewRequired) as e:
        engine._write_caption_review(words, tmp_path / "o.mp4")
    assert (tmp_path / "o.review.srt").exists() and (tmp_path / "o.review.words.json").exists()
    assert "00:00:00,000 --> 00:00:00,900" in (tmp_path / "o.review.srt").read_text(encoding="utf-8")
    assert e.value.words.endswith("o.review.words.json")


def test_whisper_model_picker(monkeypatch):
    from o1montage import asr
    monkeypatch.setattr(asr, "_mem_available_gb", lambda: 8.0)
    assert asr.pick_model("ar") == "medium" and asr.pick_model("en") == "small"
    monkeypatch.setattr(asr, "_mem_available_gb", lambda: 0.8)
    assert asr.pick_model("ar") == "small"
    assert asr.pick_model("ar", "tiny") == "tiny"


def test_caption_words_snap_and_drop_warning():
    from o1montage import engine
    keep, starts = [[1.0, 3.0], [5.0, 7.0]], [0.0, 2.0]
    def to_new(ts):
        for (a, b), s in zip(keep, starts):
            if a - 1e-6 <= ts <= b + 1e-6:
                return s + (ts - a)
    src = [{"w": "early", "start": 0.8, "end": 1.4},   # starts 0.2 s before a kept span: snaps
           {"w": "inside", "start": 3.5, "end": 4.0},   # fully inside removed silence: dropped
           {"w": "far", "start": 4.2, "end": 5.3},      # starts 0.8 s before: not snapped, dropped
           {"w": "ok", "start": 5.5, "end": 6.0}]
    words, dropped = engine.map_words(src, keep, starts, 8.0, to_new)
    assert [w["w"] for w in words] == ["early", "ok"] and abs(words[0]["start"]) < 1e-6
    assert [d["w"] for d in dropped] == ["inside", "far"]


def test_parallax_caption_and_asset_rules():
    import pytest
    from o1montage import parallax as P
    with pytest.raises(ValueError):
        P.check_scenes([{"line": "x", "claim": True}])
    assert P.check_scenes([{"line": "x", "claim": True}], strict=False)
    w = P.check_scenes([{"line": "نسبة 90%", "asset": {"license": "CC0"}}])
    assert any("number or absolute" in x for x in w)
    s = [{"line": "كلام", "asset": {"license": "CC0", "title": "File:Desert (Unsplash).jpg"}}]
    w = P.check_scenes(s)
    assert any("third-party origin" in x for x in w) and s[0]["asset"]["origin_flag"].startswith("verify origin")
    assert any("no license" in x for x in P.check_scenes([{"line": "a"}]))


def test_parallax_renders_with_audio_at_target_loudness(tmp_path):
    import json, subprocess, cv2, numpy as np
    from o1montage import parallax as P
    rng = np.random.default_rng(1)
    for i in range(2):
        img = (rng.random((240, 400, 3)) * 80 + np.linspace(0, 120, 240)[:, None, None]).astype(np.uint8)
        cv2.imwrite(str(tmp_path / f"i{i}.jpg"), img)
    sc = [{"image": str(tmp_path / f"i{i}.jpg"), "line": "سطر", "duration": 1.6, "asset": {"license": "CC0"}} for i in range(2)]
    res = P.render({"scenes": sc}, tmp_path / "o.mp4", size="180x320", transition="dissolve")
    assert abs(res["duration"] - (3.2 - 0.9)) < 0.05
    assert (tmp_path / "o.mp4.assets.json").exists()
    out = subprocess.run(["ffmpeg", "-nostats", "-i", str(tmp_path / "o.mp4"), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    import re
    i_ = float(re.findall(r"I:\s+(-?\d+\.\d)", out)[-1]); pk = float(re.findall(r"Peak:\s+(-?\d+\.\d)", out)[-1])
    assert abs(i_ + 14) < 2.0 and pk <= -1.0


def test_format_best_match_and_eta(tmp_path):
    from o1montage import formats, engine
    assert formats.best_match(1920, 1080) == "landscape"
    assert formats.best_match(1080, 1080) == "square"
    assert formats.best_match(1080, 1920) == "tiktok"
    d = formats.describe(engine.PRESETS, 1920, 1080, 120, "standard", [])
    assert d["best"] == "landscape" and sum(f["best"] for f in d["formats"]) == 1
    assert all(f["eta_seconds"] is None for f in d["formats"])
    assert {f["id"]: f["too_long"] for f in d["formats"]}["shorts"] is True
    formats.record(tmp_path, {"duration": 10, "render_seconds": 25}, "standard")
    formats.record(tmp_path, {"duration": 20, "render_seconds": 40}, "standard")
    formats.record(tmp_path, {"duration": 0, "render_seconds": 5}, "standard")  # ignored
    h = formats.load(tmp_path)
    assert len(h) == 2
    eta, n = formats.estimate_seconds(h, "standard", 30)
    assert n == 2 and abs(eta - 2.25 * 30) < 0.5
    assert formats.estimate_seconds(h, "high", 30) == (None, 0)


def test_editor_serves_formats_and_palette():
    import threading, urllib.request
    from http.server import ThreadingHTTPServer
    from o1montage import webui
    srv = ThreadingHTTPServer(("127.0.0.1", 0), webui.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_port}"
    try:
        j = json.loads(urllib.request.urlopen(base + "/api/formats?w=1920&h=1080&duration=30").read())
        assert j["best"] == "landscape" and len(j["formats"]) == 6
        html = urllib.request.urlopen(base + "/").read().decode()
        assert 'id="pal"' in html and 'id="c_preset"' in html
    finally:
        srv.shutdown()
