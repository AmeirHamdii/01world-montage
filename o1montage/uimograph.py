"""UI-mograph template: beat map plus zoom-through scenes.

Every scene is a fake screen drawn in code. The camera dives into a target
rectangle of one scene and that dive becomes the next scene. Zoom exists only
for that story reason and for an explicit, per-scene beat pulse (default 0).
"""
from pathlib import Path
import json, math
from functools import lru_cache
import numpy as np
import cv2
from PIL import Image, ImageDraw
from .makingof import text as _t

W, H = 720, 1280
PAL = {'bg': '#092830', 'petrol': '#0E3A43', 'sand': '#F7F2E7', 'coral': '#FF8A70', 'mint': '#8FD6C4', 'ink': '#0B2B33'}
KINDS = ['desktop', 'search', 'files', 'code', 'headline', 'map', 'end']
KEY = 0.15   # seconds between key presses in the search bar
PRE = 0.06   # camera push lands this many seconds before the beat


def beatmap(spec, audio=None):
    """Beat times. From spec bpm/offset, or estimated from supplied audio."""
    if audio is not None and not spec.get('fixed_grid'):
        from . import audio as A
        bpm, beats = A.estimate_beats(A.load_audio(audio))
        return float(bpm), [float(b) for b in beats]
    bpm = float(spec.get('bpm', 86));off = float(spec.get('offset', 0))
    n = int(spec['duration'] * bpm / 60) + 2
    return bpm, [off + k * 60 / bpm for k in range(n)]


def load(path):
    d = json.loads(Path(path).read_text(encoding='utf-8'))
    bpm = float(d.get('bpm', 86))
    if not 60 <= bpm <= 180: raise ValueError('bpm out of range')
    t = 0; sc = d.get('scenes', [])
    if len(sc) < 2: raise ValueError('need at least two scenes')
    for i, s in enumerate(sc):
        if s.get('kind') not in KINDS: raise ValueError('unknown scene kind')
        if int(s.get('beats', 0)) < 3: raise ValueError('scene needs at least 3 beats')
        s['start'] = t; s['len'] = int(s['beats']) * 60 / bpm; t += s['len']
        s.setdefault('pulse', 0.0)
        if not 0 <= s['pulse'] <= 0.08: raise ValueError('pulse must be 0 to 0.08')
        s['last'] = i == len(sc) - 1
    d['duration'] = t; d['bpm'] = bpm
    d['dive'] = float(d.get('dive_beats', 1)) * 60 / bpm
    return d


def typed(local, n, t0, step, land_on=None):
    """Characters typed. Optional land_on makes the final key land on that time."""
    if land_on is not None: t0 = land_on - (n - 1) * step
    return int(max(0, min(n, math.floor((local - t0) / step) + 1)))


def _text(im, txt, x, y, size=20, col='sand', anchor='right', maxw=460):
    _t(im, txt, x, y, size, PAL.get(col, col), anchor, maxw)


def _rr(d, box, r, fill, outline=None, w=1): d.rounded_rectangle(box, r, fill=fill, outline=outline, width=w)


def _folder(d, x, y, w, h, col):
    _rr(d, (x, y, x + w * .45, y + h * .22), 8, col); _rr(d, (x, y + h * .12, x + w, y + h), 14, col)


@lru_cache(maxsize=1)
def _grad(a, b):
    yy = np.linspace(0, 1, H)[:, None, None]; xx = np.linspace(0, 1, W)[None, :, None]
    ca = np.array([int(a[i:i + 2], 16) for i in (1, 3, 5)]); cb = np.array([int(b[i:i + 2], 16) for i in (1, 3, 5)])
    arr = ca + (cb - ca) * np.clip(yy * .8 + xx * .2, 0, 1); return Image.fromarray(arr.astype('uint8')).convert('RGBA')


def scene_img(s, local, spec):
    """Return (RGBA image, target rect x0,y0,x1,y1). Pure function of local time."""
    k = s['kind']; step = KEY; beat = 60 / spec['bpm']; cstep = 5 / spec['bpm']
    im = _grad('#0E3A43', '#092830').copy(); d = ImageDraw.Draw(im)
    if k == 'desktop':
        for j in range(4):
            _rr(d, (70 + j * 160, 200 + (j % 2) * 120, 200 + j * 160, 330 + (j % 2) * 120), 20, '#16505A')
        _text(im, '01 WORLD', W / 2, 560, 54, 'sand', 'center')
        _rr(d, (0, 1150, W, H), 0, '#071F26')
        for j in range(4): _rr(d, (230 + j * 100, 1175, 310 + j * 100, 1255), 18, '#1B5C66')
        _rr(d, (70, 1165, 190, 1265), 26, PAL['coral']); d.ellipse((108, 1190, 142, 1224), outline=PAL['sand'], width=6); d.line((136, 1220, 156, 1242), fill=PAL['sand'], width=6)
        return im, (70, 1165, 190, 1265)
    if k == 'search':
        im = _grad('#F7F2E7', '#E8DFCB').copy(); d = ImageDraw.Draw(im)
        _rr(d, (50, 150, 670, 270), 60, '#FFFFFF', '#CBBFA6', 2); d.ellipse((92, 190, 130, 228), outline=PAL['petrol'], width=6); d.line((125, 223, 145, 245), fill=PAL['petrol'], width=6)
        full = s.get('text', ''); n = typed(local, len(full), s.get('type_start', .3), step, s.get('land_on'))
        _text(im, full[:n] or ' ', 635, 182, 40, 'ink', 'right', 500)
        if int(local / (beat / 2)) % 2 == 0 and n < len(full): d.line((70, 180, 70, 240), fill=PAL['coral'], width=4)
        a = min(1, max(0, (local - 1.6) / .5))
        for j, nm in enumerate(['مشاريع', 'أفكار', 'ملفات']):
            y = 360 + j * 170; _rr(d, (50, y, 670, y + 130), 22, '#FFFFFF' if a else '#F7F2E7', '#D9CDB4', 2)
            if a: _folder(d, 70, y + 22, 90, 80, [PAL['coral'], PAL['mint'], '#D9CDB4'][j]); _text(im, nm, 640, y + 40, 36, 'ink', 'right', 400)
        return im, (70, 382, 160, 462)
    if k == 'files':
        im = _grad('#F7F2E7', '#E8DFCB').copy(); d = ImageDraw.Draw(im)
        _rr(d, (0, 0, W, 130), 0, PAL['petrol']); _text(im, 'المشاريع', 650, 40, 44, 'sand', 'right')
        items = [('تسويق', PAL['mint']), ('برمجة', PAL['coral']), ('فيديو', '#D9CDB4'), ('هوية', '#D9CDB4')]
        for j, (nm, c) in enumerate(items):
            x = 60 + (j % 2) * 320; y = 220 + (j // 2) * 340
            if nm == 'برمجة' and local > 1.2: _rr(d, (x - 18, y - 18, x + 278, y + 298), 26, None, PAL['coral'], 5)
            _folder(d, x, y, 260, 200, c); _text(im, nm, x + 130, y + 225, 38, 'ink', 'center', 240)
        return im, (380, 238, 640, 438)
    if k == 'code':
        im = Image.new('RGBA', (W, H), '#071F26'); d = ImageDraw.Draw(im)
        _rr(d, (0, 0, W, 110), 0, '#0B2B33'); _rr(d, (30, 30, 300, 110), 14, '#071F26'); _text(im, 'app.js', 52, 52, 28, 'mint', 'left')
        _text(im, 'برمجة بالإحساس', 680, 150, 36, 'coral', 'right')
        lines = ['const idea = brief();', 'const look = brand();', 'build(idea, look);', 'launch();']
        tot = sum(len(x) for x in lines); n = typed(local, tot, s.get('type_start', .2), cstep)
        y = 260; left = n
        for j, ln in enumerate(lines):
            seg = ln[:max(0, min(len(ln), left))]; left -= len(ln)
            _text(im, str(j + 1), 40, y, 28, '#4F7A82', 'left'); 
            if seg: _text(im, seg, 100, y, 31, ['mint', 'sand', 'coral', 'sand'][j], 'left', 560)
            y += 72
        for j in range(5): _rr(d, (100, 620 + j * 56, 100 + [380, 250, 460, 190, 320][j], 636 + j * 56), 8, '#123F48')
        _rr(d, (470, 1100, 670, 1200), 24, PAL['coral']); _text(im, 'RUN', 570, 1124, 40, 'bg', 'center')
        return im, (470, 1100, 670, 1200)
    if k == 'headline':
        im = _grad('#F7F2E7', '#E8DFCB').copy(); d = ImageDraw.Draw(im)
        _rr(d, (50, 60, 670, 1220), 10, '#FFFFFF', '#CBBFA6', 3); d.line((90, 210, 630, 210), fill=PAL['ink'], width=4)
        _text(im, '01 WORLD', W / 2, 105, 48, 'ink', 'center')
        _text(im, s.get('text', ' '), 640, 260, 78, 'ink', 'right', 540)
        _text(im, s.get('sub', ' '), 640, 400, 34, '#35515A', 'right', 540)
        _rr(d, (110, 560, 610, 960), 14, PAL['petrol']); d.ellipse((330, 700, 390, 760), fill=PAL['coral']); d.polygon([(360, 840), (330, 740), (390, 740)], fill=PAL['coral'])
        for j in range(4): _rr(d, (110, 1010 + j * 42, 610 - j * 70, 1022 + j * 42), 6, '#D9CDB4')
        return im, (330, 690, 390, 760)
    if k == 'map':
        im = _grad('#0E3A43', '#092830').copy(); d = ImageDraw.Draw(im)
        for j in range(9): d.line((0, 120 + j * 140, W, 60 + j * 150), fill='#1B5C66', width=6)
        for j in range(7): d.line((60 + j * 110, 0, 140 + j * 100, H), fill='#16505A', width=5)
        d.line((0, 880, W, 360), fill=PAL['mint'], width=14)
        bounce = abs(math.sin(min(local, 1.2) * math.pi * 2)) * 14 * max(0, 1 - local / 1.2)
        d.ellipse((310, 560 - bounce, 410, 660 - bounce), fill=PAL['coral']); d.polygon([(360, 730 - bounce), (318, 640 - bounce), (402, 640 - bounce)], fill=PAL['coral']); d.ellipse((345, 595 - bounce, 375, 625 - bounce), fill=PAL['sand'])
        _text(im, s.get('text', ' '), W / 2, 780, 52, 'sand', 'center', 560)
        return im, (310, 560, 410, 660)
    # end card
    im = _grad('#0E3A43', '#092830').copy(); d = ImageDraw.Draw(im)
    for j, c in enumerate(['mint', 'coral', 'sand']): _rr(d, (230 + j * 90, 470 - j * 40, 290 + j * 90, 640), 12, PAL[c])
    _text(im, '01 WORLD', W / 2, 700, 76, 'sand', 'center'); _text(im, s.get('text', ' '), W / 2, 820, 42, 'mint', 'center', 600)
    _text(im, '@01worldagency', W / 2, 960, 28, 'sand', 'center')
    return im, (0, 0, W, H)


def _ease(q): q = min(1, max(0, q)); return q * q * (3 - 2 * q)


def _warp(img, m): return cv2.warpAffine(img, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def _pulse_scale(spec, beats, t, amp):
    """Gentle push-in toward each beat, peaking PRE seconds before it, then settling."""
    if amp <= 0: return 1.0
    v = 0.0
    for b in beats:
        dt = t - (b - PRE)
        if -0.14 <= dt <= 0.32: v = max(v, math.exp(-(dt / .08) ** 2) if dt < 0 else math.exp(-dt / .12))
    return 1 + amp * v


def _scene_at(spec, t):
    for i, s in enumerate(spec['scenes']):
        if s['start'] <= t < s['start'] + s['len'] or s['last']: 
            if t < s['start'] + s['len'] or s['last']: return i
    return len(spec['scenes']) - 1


def frame(spec, t, beats=None):
    beats = beats if beats is not None else beatmap(spec)[1]
    sc = spec['scenes']; i = _scene_at(spec, t); s = sc[i]; local = t - s['start']
    dive_t0 = s['start'] + s['len'] - spec['dive'] - PRE
    base, rect = scene_img(s, local, spec); a = np.array(base.convert('RGB'))
    if not s['last'] and t >= dive_t0:
        q = (t - dive_t0) / spec['dive']; nxt = sc[i + 1]
        outs = []
        for sub in range(6):   # 6-sample shutter gives motion blur on the push
            qq = min(1, (t - dive_t0 + sub * .35 / 24 / 6 - .17 / 24) / spec['dive']); e = _ease(qq)
            rw = rect[2] - rect[0]; S = min(W / max(rw, 60), 7.0); sf = math.exp(math.log(S) * e)
            c = ((rect[0] + rect[2]) / 2, (rect[1] + rect[3]) / 2); cc = (W / 2 + (c[0] - W / 2) * e, H / 2 + (c[1] - H / 2) * e)
            m = np.float32([[sf, 0, -cc[0] * sf + W / 2], [0, sf, -cc[1] * sf + H / 2]]); cur = _warp(a, m)
            nimg, _ = scene_img(nxt, max(0, t - dive_t0), spec); n = np.array(nimg.convert('RGB'))
            rc = ((c[0] - cc[0]) * sf + W / 2, (c[1] - cc[1]) * sf + H / 2); sn = sf * rw / W
            m2 = np.float32([[sn, 0, rc[0] - sn * W / 2], [0, sn, rc[1] - sn * H / 2]]); nn = _warp(n, m2)
            al = min(1, max(0, (qq - .35) / .25)); outs.append(cur * (1 - al) + nn * al)
        return np.clip(np.mean(outs, axis=0), 0, 255).astype('uint8')
    # no dive: only the optional explicit beat pulse
    p = _pulse_scale(spec, beats, t, s['pulse'])
    if p != 1.0: a = _warp(a, np.float32([[p, 0, (1 - p) * W / 2], [0, p, (1 - p) * H / 2]]))
    return a


def sfx_events(spec, beats):
    ev = []; step = KEY; cstep = 5 / spec['bpm']
    for i, s in enumerate(spec['scenes']):
        if not s['last']: ev.append((s['start'] + s['len'] - spec['dive'] - PRE, 'whoosh', -8))
        if s['kind'] == 'headline': ev.append((s['start'], 'impact', -2))
        if s['kind'] == 'end': ev.append((s['start'] + .2, 'ding', -8))
        n = len(s.get('text', '')) if s['kind'] == 'search' else 0
        if n:
            t0 = s.get('type_start', .3) if s.get('land_on') is None else s['land_on'] - (n - 1) * step
            ev += [(s['start'] + t0 + j * step, 'click', -14) for j in range(n)]
        if s['kind'] == 'code':
            tot = 4 * 0 + sum(len(x) for x in ['const idea = brief();', 'const look = brand();', 'build(idea, look);', 'launch();']); ev += [(s['start'] + s.get('type_start', .2) + j * cstep, 'click', -18) for j in range(0, tot, 2)]
        if s['kind'] == 'headline' and i > 0: ev.append((s['start'] - 1.4, 'riser', -10))
    return ev


def render(spec_path, output, audio=None):
    from .engine import encode_frames
    from .common import Progress
    from . import audio as A
    spec = load(spec_path); out = Path(output); out.parent.mkdir(parents=True, exist_ok=True)
    bpm, beats = beatmap(spec, audio); tmp = out.with_suffix('.silent.mp4'); wav = out.with_suffix('.wav')
    fps = int(spec.get('fps', 24))
    encode_frames(lambda t: frame(spec, t, beats), spec['duration'], W, H, fps, tmp, Progress())
    if audio:
        music = A.to_stereo(A.load_audio(audio))
    else:
        music = A.to_stereo(A.synth_music(spec['duration'], spec['bpm'], 'chill', seed=int(spec.get('seed', 21))))
    if audio:   # supplied track: fade the last 1.2 s so the cut ends cleanly
        n_ = int(spec['duration'] * A.SR); music = A.fit(music, n_); f_ = int(1.2 * A.SR); music[-f_:] *= np.linspace(1, 0, f_)[:, None]
    mix = A.mix_tracks(spec['duration'], music=music, sfx_events=sfx_events(spec, beats), music_db=-6, duck=False)
    A.save_wav(wav, np.clip(mix * .9, -1, 1)); A.loudnorm_mux(tmp, wav, out); tmp.unlink(); wav.unlink()
    (out.with_suffix('.beats.json')).write_text(json.dumps({'bpm': bpm, 'beats': beats[:int(spec['duration'] * bpm / 60) + 1]}), encoding='utf-8')
    return {'output': str(out), 'duration': spec['duration'], 'bpm': bpm, 'scenes': len(spec['scenes']), 'dives': len(spec['scenes']) - 1,
            'limits': 'procedural fake screens, camera dive between them; no cinematic footage'}
