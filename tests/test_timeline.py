import copy, random, time
import pytest
from o1montage import timeline as T


def base():
    d = T.new()
    m = T.add_media(d, "a.mp4", "video", 10.0)
    return d, m


def starts(d, tr="V1"):
    return [(round(c["start"], 3), round(T.clip_end(c), 3)) for c in T.on_track(d, tr)]


def test_add_overwrite_insert_place():
    d, m = base()
    a = T.add_clip(d, "V1", m, 0, 0, 4)
    T.add_clip(d, "V1", m, 4, 0, 4)
    assert starts(d) == [(0, 4), (4, 8)]
    T.add_clip(d, "V1", m, 2, 0, 4, mode="overwrite")  # cuts the tail of a and head of b
    assert starts(d) == [(0, 2), (2, 6), (6, 8)]
    assert T.check(d) == []
    T.add_clip(d, "V1", m, 2, 0, 1, mode="insert")  # pushes everything from 2 right
    assert starts(d) == [(0, 2), (2, 3), (3, 7), (7, 9)]
    with pytest.raises(T.TimelineError):
        T.add_clip(d, "V1", m, 0, 0, 1, mode="place")
    assert T.check(d) == []
    assert T.duration(d) == 9


def test_insert_in_middle_splits():
    d, m = base()
    T.add_clip(d, "V1", m, 0, 0, 6)
    T.add_clip(d, "V1", m, 3, 0, 2, mode="insert")
    assert starts(d) == [(0, 3), (3, 5), (5, 8)]
    last = T.on_track(d, "V1")[-1]
    assert abs(last["in"] - 3) < 1e-9 and abs(last["out"] - 6) < 1e-9  # the right half continues the source


def test_split_delete_ripple():
    d, m = base()
    a = T.add_clip(d, "V1", m, 0, 0, 4)
    b = T.add_clip(d, "V1", m, 4, 0, 4)
    r = T.split(d, a, 1.5)
    assert starts(d) == [(0, 1.5), (1.5, 4), (4, 8)]
    T.delete(d, r, ripple=True)
    assert starts(d) == [(0, 1.5), (1.5, 5.5)]
    with pytest.raises(T.TimelineError):
        T.split(d, a, 9)


def test_trim_modes():
    d, m = base()
    a = T.add_clip(d, "V1", m, 0, 0, 4)
    b = T.add_clip(d, "V1", m, 4, 0, 4)
    T.trim(d, a, "tail", 3, mode="ripple")
    assert starts(d) == [(0, 3), (3, 7)]
    T.trim(d, a, "tail", 2.5)  # normal: gap stays
    assert starts(d) == [(0, 2.5), (3, 7)]
    with pytest.raises(T.TimelineError):
        T.trim(d, a, "tail", 3.5)  # would hit b
    T.trim(d, b, "head", 4, mode="normal")
    assert starts(d) == [(0, 2.5), (4, 7)]
    assert abs(T.on_track(d, "V1")[1]["in"] - 1) < 1e-9
    assert T.check(d) == []


def test_roll_slip_slide_keep_length():
    d, m = base()
    a = T.add_clip(d, "V1", m, 0, 1, 4)
    b = T.add_clip(d, "V1", m, 3, 2, 5)
    c = T.add_clip(d, "V1", m, 6, 0, 3)
    total = T.duration(d)
    T.roll(d, a, b, 2)
    assert starts(d) == [(0, 2), (2, 6), (6, 9)] and T.duration(d) == total
    T.slip(d, b, 0.5)
    cb = [x for x in d["clips"] if x["id"] == b][0]
    assert abs(cb["in"] - 1.5) < 1e-9 and abs(cb["out"] - 5.5) < 1e-9 and starts(d)[1] == (2, 6)
    T.slide(d, b, 0.5)
    assert starts(d) == [(0, 2.5), (2.5, 6.5), (6.5, 9)] and T.duration(d) == total
    assert T.check(d) == []
    with pytest.raises(T.TimelineError):
        T.slip(d, b, 50)  # not enough media


def test_speed_and_snap_and_markers():
    d, m = base()
    a = T.add_clip(d, "V1", m, 0, 0, 4)
    T.add_clip(d, "V1", m, 4, 0, 2)
    T.set_speed(d, a, 2.0)  # shorter, fine
    assert T.clip_len([c for c in d["clips"] if c["id"] == a][0]) == 2
    with pytest.raises(T.TimelineError):
        T.set_speed(d, a, 0.5)  # would run to 8 and hit the second clip
    T.add_marker(d, 3.0, "beat")
    assert T.snap(d, 2.95) == 3.0 and T.snap(d, 3.5) == 3.5


def test_locked_tracks_and_kinds():
    d, m = base()
    a = T.add_clip(d, "V1", m, 0, 0, 2)
    T.set_track(d, "V1", locked=True)
    for fn, args in [(T.split, (a, 1)), (T.delete, (a,)), (T.move, (a, 3)), (T.add_clip, ("V1", m, 5))]:
        with pytest.raises(T.TimelineError):
            fn(d, *args)
    img = T.add_media(d, "p.png", "image", 5)
    with pytest.raises(T.TimelineError):
        T.add_clip(d, "A1", img, 0)
    T.set_track(d, "V1", locked=False)
    with pytest.raises(T.TimelineError):
        T.move(d, a, 0, track="A1")


def test_session_undo_redo_and_rollback():
    s = T.Session()
    m = s.do(T.add_media, "a.mp4", "video", 10.0)
    c = s.do(T.add_clip, "V1", m, 0, 0, 4)
    s.do(T.split, c, 2)
    snap3 = copy.deepcopy(s.doc)
    before = copy.deepcopy(s.doc)
    with pytest.raises(T.TimelineError):
        s.do(T.split, c, 99)
    assert s.doc == before and s.history() == ["add_media", "add_clip", "split"]  # failed edit left nothing behind
    assert s.undo() == "split" and len(s.doc["clips"]) == 1
    assert s.redo() == "split" and s.doc == snap3
    s.undo(); s.undo(); s.undo()
    assert s.doc["clips"] == [] and s.doc["media"] == {} and not s.can_undo()
    assert s.undo() is None
    s.redo()
    s.do(T.add_marker, 1.0)  # a new edit clears redo
    assert not s.can_redo()


def test_history_limit():
    s = T.Session()
    for i in range(T.HISTORY_LIMIT + 30):
        s.do(T.add_marker, i * 0.1)
    assert len(s.history()) == T.HISTORY_LIMIT


def test_save_load_autosave_recover_versions(tmp_path):
    d, m = base()
    T.add_clip(d, "V1", m, 0, 0, 3)
    T.save("مشروع تجريبي", d, work=tmp_path)
    assert T.load("مشروع تجريبي", work=tmp_path) == d
    assert T.recover("مشروع تجريبي", work=tmp_path) is None  # nothing newer than the saved file
    d2 = copy.deepcopy(d)
    T.add_marker(d2, 1.0, "x")
    time.sleep(0.02)
    T.autosave("مشروع تجريبي", d2, work=tmp_path)
    assert T.recover("مشروع تجريبي", work=tmp_path) == d2  # simulated crash: autosave is newer
    assert T.load("مشروع تجريبي", work=tmp_path) == d  # the saved file was never touched
    T.save("مشروع تجريبي", d2, work=tmp_path)
    assert T.recover("مشروع تجريبي", work=tmp_path) is None  # saving clears the recovery copy
    v = T.versions("مشروع تجريبي", work=tmp_path)
    assert len(v) == 1 and T.restore_version("مشروع تجريبي", v[0], work=tmp_path) == d
    with pytest.raises(FileNotFoundError):
        T.restore_version("مشروع تجريبي", "../../etc/passwd", work=tmp_path)


def test_versions_are_capped_and_corrupt_files_rejected(tmp_path):
    d, m = base()
    for i in range(6):
        d2 = copy.deepcopy(d)
        T.add_marker(d2, i)
        T.save("p", d2, work=tmp_path, keep_versions=3)
    assert len(T.versions("p", work=tmp_path)) == 3
    root = T._root(tmp_path)
    (root / "p.autosave.o1t.json").write_text("{not json")
    assert T.recover("p", work=tmp_path) is None
    bad = T.new()
    bad["clips"].append({"id": "c1", "track": "V1", "media": "nope", "start": 0, "in": 0, "out": 1, "speed": 1, "link": None})
    with pytest.raises(T.TimelineError):
        T.save("bad", bad, work=tmp_path)
    with pytest.raises(T.TimelineError):
        T._slug("../..")


def test_fuzz_invariants_and_full_undo(monkeypatch):
    monkeypatch.setattr(T, "HISTORY_LIMIT", 100000)
    """Random edits: the timeline stays valid after every step, and undoing everything gives back the empty start."""
    rnd = random.Random(7)
    s = T.Session()
    start = copy.deepcopy(s.doc)
    ms = [s.do(T.add_media, f"{i}.mp4", "video", 12.0) for i in range(3)]
    done = 0
    for _ in range(400):
        cl = s.doc["clips"]
        op = rnd.choice(["add", "add", "split", "del", "rdel", "move", "trim", "roll", "slip", "slide", "speed"])
        try:
            if op == "add" or not cl:
                a = rnd.uniform(0, 10); ln = rnd.uniform(0.2, 4)
                s.do(T.add_clip, "V1", rnd.choice(ms), rnd.uniform(0, 20), a, min(12, a + ln), mode=rnd.choice(["insert", "overwrite", "place"]))
            else:
                c = rnd.choice(cl)
                if op == "split": s.do(T.split, c["id"], c["start"] + rnd.uniform(0, 1) * T.clip_len(c))
                elif op in ("del", "rdel"): s.do(T.delete, c["id"], ripple=op == "rdel")
                elif op == "move": s.do(T.move, c["id"], rnd.uniform(0, 25))
                elif op == "trim": s.do(T.trim, c["id"], rnd.choice(["head", "tail"]), c["start"] + rnd.uniform(-1, 1) * T.clip_len(c), mode=rnd.choice(["normal", "ripple"]))
                elif op == "roll":
                    cc = T.on_track(s.doc, "V1"); i = rnd.randrange(len(cc))
                    if i + 1 < len(cc): s.do(T.roll, cc[i]["id"], cc[i + 1]["id"], T.clip_end(cc[i]) + rnd.uniform(-1, 1))
                elif op == "slip": s.do(T.slip, c["id"], rnd.uniform(-2, 2))
                elif op == "slide": s.do(T.slide, c["id"], rnd.uniform(-1, 1))
                elif op == "speed": s.do(T.set_speed, c["id"], rnd.uniform(0.2, 4))
            done += 1
        except T.TimelineError:
            pass
        assert T.check(s.doc) == [], op
    assert done > 100
    while s.can_undo():
        s.undo()
    assert s.doc == start


def _pix(path, t):
    import subprocess
    from o1montage.common import ffmpeg
    r = subprocess.run([ffmpeg(), "-loglevel", "error", "-ss", str(t), "-i", str(path), "-frames:v", "1", "-vf", "scale=2:2", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    return tuple(r.stdout[:3])


def test_render_matches_the_model(tmp_path):
    import subprocess
    from o1montage import timeline_render as R
    from o1montage.common import ffmpeg
    srcs = {}
    for n, col in (("red", "red"), ("blue", "blue")):
        p = tmp_path / f"{n}.mp4"
        subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c={col}:s=160x90:r=25:d=6", "-f", "lavfi", "-i", "sine=f=500:d=6",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(p)], check=True)
        srcs[n] = p
    d = T.new(160, 90, 25)
    T.add_track(d, "video")
    r = T.add_media(d, srcs["red"], "video", 6)
    b = T.add_media(d, srcs["blue"], "video", 6)
    T.add_clip(d, "V1", r, 0, 0, 2)          # red 0-2
    T.add_clip(d, "V1", b, 3, 0, 2, speed=2)  # gap 2-3 (black), blue 3-4 (2s of source at 2x)
    T.add_clip(d, "V2", r, 3.5, 0, 1)        # red on top 3.5-4.5
    out = R.render(d, tmp_path / "o.mp4")
    assert abs(T.duration(d) - 4.5) < 1e-9
    assert _pix(out, 1.0)[0] > 200 and _pix(out, 1.0)[2] < 60       # red
    assert max(_pix(out, 2.5)) < 30                                   # black gap
    assert _pix(out, 3.2)[2] > 200 and _pix(out, 3.2)[0] < 60       # blue
    assert _pix(out, 4.0)[0] > 200 and _pix(out, 4.0)[2] < 60       # red overlay on top of blue's end
    assert _pix(out, 4.3)[0] > 200                                    # overlay alone
    from o1montage.edl import duration
    assert abs(duration(out) - 4.5) < 0.1
    with pytest.raises(T.TimelineError):
        R.render(T.new(), tmp_path / "e.mp4")


def test_audio_speed_chain():
    from o1montage.timeline_render import _atempo
    assert _atempo(1.0) == "atempo=1.000000"
    assert _atempo(4.0) == "atempo=2.0,atempo=2.000000"
    assert _atempo(0.25).startswith("atempo=0.5")


def test_proxy_keeps_duration_and_swaps_back(tmp_path, monkeypatch):
    import subprocess
    from o1montage import proxy, timeline_render as R
    from o1montage.common import ffmpeg
    from o1montage.edl import duration
    monkeypatch.setenv("O1M_PROXY", str(tmp_path / "px"))
    src = tmp_path / "big.mp4"
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=4", "-f", "lavfi", "-i", "sine=f=300:d=4",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(src)], check=True)
    p = proxy.make(src)
    assert p.is_file() and not list((tmp_path / "px").glob("*.part*"))
    assert abs(duration(p) - duration(src)) < 0.1
    from o1montage.common import video_size
    assert min(video_size(p)) == 540
    assert proxy.make(src) == p  # reused, not rebuilt
    d = T.new(320, 180, 30)
    m = T.add_media(d, src, "video", 4.0)
    T.add_clip(d, "V1", m, 0, 0, 3)
    dp = proxy.swap(d, True)
    assert dp["media"][m]["path"] == str(p) and dp["media"][m]["orig"] == str(src)
    assert proxy.swap(dp, False) == d  # exact way back
    assert d["media"][m]["path"] == str(src)  # input untouched
    R.render(dp, tmp_path / "o.mp4")
    assert abs(duration(tmp_path / "o.mp4") - 3.0) < 0.1
    src.write_bytes(src.read_bytes() + b"\0")  # changed file gets a new proxy name
    assert proxy.proxy_path(src) != p
    with pytest.raises(FileNotFoundError):
        proxy.make(tmp_path / "nope.mp4")


# ---- linked picture and sound ----

def _pair(doc):
    """A 2 s picture on V1 and its sound on A1, linked."""
    v = T.add_clip(doc, "V1", T.add_media(doc, "/tmp/v.mp4", "video", 10.0), 1.0, 0.0, 2.0)
    a = T.add_clip(doc, "A1", T.add_media(doc, "/tmp/a.m4a", "audio", 10.0), 1.0, 0.0, 2.0)
    T.link(doc, v, a)
    return v, a


def test_linking_needs_the_same_length_and_moves_the_pair_together():
    doc = T.new()
    v, a = _pair(doc)
    assert T.check(doc) == []
    assert {c["id"] for c in T.linked(doc, v)} == {v, a}
    T.move(doc, v, 4.0)
    assert T.clip_of(doc, a)["start"] == pytest.approx(4.0)
    T.move(doc, a, 2.5)
    assert T.clip_of(doc, v)["start"] == pytest.approx(2.5)
    T.add_track(doc, "video")
    T.move(doc, v, 6.0, "V2")          # picture changes track; the sound keeps the time on its own
    assert T.clip_of(doc, v)["track"] == "V2" and T.clip_of(doc, a)["start"] == pytest.approx(6.0)


def test_linking_refuses_clips_of_different_length():
    doc = T.new()
    v = T.add_clip(doc, "V1", T.add_media(doc, "/tmp/v.mp4", "video", 10.0), 0.0, 0.0, 2.0)
    a = T.add_clip(doc, "A1", T.add_media(doc, "/tmp/a.m4a", "audio", 10.0), 0.0, 0.0, 1.0)
    with pytest.raises(T.TimelineError):
        T.link(doc, v, a)


def test_a_refused_move_leaves_the_pair_alone():
    doc = T.new()
    v, a = _pair(doc)
    other = T.add_clip(doc, "A1", T.add_media(doc, "/tmp/b.m4a", "audio", 10.0), 5.0, 0.0, 1.0)
    with pytest.raises(T.TimelineError):
        T.move(doc, v, 4.5)            # the sound would land on the other audio clip
    assert T.clip_of(doc, v)["start"] == pytest.approx(1.0)
    assert T.clip_of(doc, a)["start"] == pytest.approx(1.0)
    assert T.clip_of(doc, other)["start"] == pytest.approx(5.0)


def test_deleting_or_splitting_one_side_carries_the_other():
    doc = T.new()
    v, a = _pair(doc)
    right = T.split(doc, v, 2.0)
    assert len(doc["clips"]) == 4
    right_a = [c for c in doc["clips"] if c["track"] == "A1" and c["id"] != a][0]
    assert {c["id"] for c in T.linked(doc, v)} == {v, a}
    assert {c["id"] for c in T.linked(doc, right)} == {right, right_a["id"]}
    assert T.clip_of(doc, v)["link"] != T.clip_of(doc, right)["link"]
    T.delete(doc, right)
    assert {c["id"] for c in doc["clips"]} == {v, a}
    T.unlink(doc, v)
    assert T.clip_of(doc, v)["link"] is None and T.clip_of(doc, a)["link"] is None
    T.move(doc, v, 7.0)
    assert T.clip_of(doc, a)["start"] == pytest.approx(1.0)
    assert T.check(doc) == []


def test_audio_doubles_flags_the_same_media_on_two_tracks():
    from o1montage import timeline as T
    d = T.new(1080, 1920, 30)
    m = T.add_media(d, "/tmp/x.mp4", "video", 10.0)
    v = T.add_clip(d, "V1", m, 0.0, 0.0, 5.0)
    assert T.audio_doubles(d) == []          # one copy: the picture carries its own sound
    a = T.add_clip(d, "A1", m, 0.0, 0.0, 5.0)
    got = T.audio_doubles(d)
    assert len(got) == 1 and got[0]["video"] == v and got[0]["audio"] == a
    assert got[0]["from"] == 0.0 and got[0]["to"] == 5.0


def test_audio_doubles_ignores_other_media_and_other_times():
    from o1montage import timeline as T
    d = T.new(1080, 1920, 30)
    m1 = T.add_media(d, "/tmp/a.mp4", "video", 10.0)
    m2 = T.add_media(d, "/tmp/b.mp4", "video", 10.0)
    T.add_clip(d, "V1", m1, 0.0, 0.0, 5.0)
    T.add_clip(d, "A1", m2, 0.0, 0.0, 5.0)     # a different file: fine
    assert T.audio_doubles(d) == []
    T.add_clip(d, "A1", m1, 6.0, 0.0, 4.0)     # the same file, but after the picture ends
    assert T.audio_doubles(d) == []
