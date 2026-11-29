"""Audio: decode, speech detection, beat tracking, procedural SFX and music, mixing."""
from __future__ import annotations
import subprocess, tempfile
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy import signal
from .common import ffmpeg, run, has_audio

SR = 44100


def load_audio(path, sr=SR, mono=False) -> np.ndarray:
    """Decode any media to float32 array shaped (n, ch)."""
    ch = 2  # always decode stereo; mono is averaged here (ffmpeg's own downmix can sum channels unnormalised)
    p = subprocess.run([ffmpeg(), "-v", "error", "-i", str(path), "-vn", "-ac", str(ch), "-ar", str(sr),
                        "-f", "f32le", "-"], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode("utf-8", "replace")[-500:])
    a = np.frombuffer(p.stdout, dtype=np.float32)
    a = a.reshape(-1, ch).copy() if a.size else np.zeros((0, ch), np.float32)
    return a.mean(axis=1, keepdims=True) if mono else a


def save_wav(path, a: np.ndarray, sr=SR):
    a = np.clip(a, -1, 1)
    wavfile.write(str(path), sr, (a * 32767).astype(np.int16))


def to_stereo(a: np.ndarray) -> np.ndarray:
    if a.ndim == 1:
        a = a[:, None]
    return np.repeat(a, 2, axis=1) if a.shape[1] == 1 else a[:, :2]


def fit(a: np.ndarray, n: int) -> np.ndarray:
    if len(a) >= n:
        return a[:n]
    return np.vstack([a, np.zeros((n - len(a), a.shape[1]), a.dtype)])


# ---------------------------------------------------------------- speech detection
def speech_intervals(mono: np.ndarray, sr=SR, frame=0.02, min_speech=0.18, min_gap=0.30, pad=0.06):
    """Energy based VAD with adaptive threshold. Returns [(start, end)] seconds."""
    x = mono[:, 0] if mono.ndim == 2 else mono
    hop = int(sr * frame)
    n = len(x) // hop
    if n == 0:
        return []
    rms = np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    floor = np.percentile(db, 10)
    peak = np.percentile(db, 95)
    thr = max(floor + 0.28 * (peak - floor), floor + 6)
    act = db > thr
    act = signal.medfilt(act.astype(np.uint8), 5).astype(bool)
    segs, i = [], 0
    while i < n:
        if act[i]:
            j = i
            while j < n and act[j]:
                j += 1
            segs.append([i * frame, j * frame])
            i = j
        else:
            i += 1
    merged = []
    for s in segs:
        if merged and s[0] - merged[-1][1] < min_gap:
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    total = n * frame
    out = [(max(0, a - pad), min(total, b + pad)) for a, b in merged if b - a >= min_speech]
    return out


# ---------------------------------------------------------------- beat tracking
def onset_envelope(mono, sr=SR, hop=512):
    x = mono[:, 0] if mono.ndim == 2 else mono
    f, t, S = signal.stft(x, sr, nperseg=1024, noverlap=1024 - hop)
    mag = np.log1p(10 * np.abs(S))
    flux = np.maximum(0, np.diff(mag, axis=1)).sum(axis=0)
    flux = np.concatenate([[0], flux])
    flux = flux - signal.medfilt(flux, 15)
    flux = np.maximum(flux, 0)
    return flux / (flux.max() + 1e-9), sr / hop


def estimate_beats(a, sr=SR, bpm_range=(70, 160)):
    """Return (bpm, beat_times). Autocorrelation tempo + phase search."""
    env, fps = onset_envelope(a, sr)
    # kick-band envelope disambiguates the downbeat phase from hats and off-beats
    xm = (a[:, 0] if a.ndim == 2 else a)
    bl, al = signal.butter(4, 160 / (sr / 2))
    env_lo, _ = onset_envelope(signal.lfilter(bl, al, xm).astype(np.float32), sr)
    env_lo = np.pad(env_lo, (0, max(0, len(env) - len(env_lo))))[: len(env)]
    env = 0.4 * env + env_lo
    if len(env) < fps * 4:
        return 100.0, np.arange(0, len(env) / fps, 0.6)
    ac = np.correlate(env, env, mode="full")[len(env) - 1:]
    lo, hi = int(fps * 60 / bpm_range[1]), int(fps * 60 / bpm_range[0])
    lag = lo + int(np.argmax(ac[lo:hi]))
    # refine with parabolic interpolation
    if 1 < lag < len(ac) - 1:
        y0, y1, y2 = ac[lag - 1], ac[lag], ac[lag + 1]
        d = (y0 - 2 * y1 + y2)
        lag = lag + (0.5 * (y0 - y2) / d if d != 0 else 0)
    period = lag / fps
    bpm = 60 / period
    best, phase = -1, 0
    for ph in np.arange(0, period, 0.01):
        idx = np.arange(ph, len(env) / fps, period)
        sc = env[np.clip((idx * fps).astype(int), 0, len(env) - 1)].sum()
        if sc > best:
            best, phase = sc, ph
    beats = np.arange(phase, len(env) / fps, period)
    return float(bpm), beats


def snap(t: float, beats, tol=0.28):
    if beats is None or len(beats) == 0:
        return t
    i = int(np.argmin(np.abs(beats - t)))
    return float(beats[i]) if abs(beats[i] - t) <= tol else t


# ---------------------------------------------------------------- procedural SFX
def _env(n, a=0.005, d=0.2, sr=SR):
    t = np.arange(n) / sr
    return np.minimum(t / a, 1) * np.exp(-t / d)


def sfx_whoosh(dur=0.45, sr=SR, up=True):
    n = int(dur * sr)
    noise = np.random.default_rng(1).standard_normal(n)
    t = np.linspace(0, 1, n)
    fc = (300 + 5000 * t ** 2) if up else (5300 - 5000 * t ** 0.5)
    out = np.zeros(n)
    # time varying band pass via short blocks
    blk = 512
    for i in range(0, n, blk):
        f = float(np.clip(fc[min(i, n - 1)], 200, 9000))
        b, a = signal.butter(2, [f * 0.7 / (sr / 2), min(f * 1.4 / (sr / 2), 0.99)], btype="band")
        seg = signal.lfilter(b, a, noise[i:i + blk + 256])[:blk]
        out[i:i + len(seg)] = seg[: n - i]
    shape = np.sin(np.pi * t) ** 1.5
    out = out * shape
    return (out / (np.abs(out).max() + 1e-9) * 0.5).astype(np.float32)


def sfx_pop(sr=SR):
    n = int(0.14 * sr)
    t = np.arange(n) / sr
    f = 900 * np.exp(-t * 22) + 180
    y = np.sin(2 * np.pi * np.cumsum(f) / sr) * _env(n, 0.001, 0.04)
    return (y * 0.6).astype(np.float32)


def sfx_click(sr=SR):
    n = int(0.05 * sr)
    y = np.random.default_rng(2).standard_normal(n) * _env(n, 0.0005, 0.008)
    b, a = signal.butter(2, 2500 / (sr / 2), btype="high")
    return (signal.lfilter(b, a, y) * 0.5).astype(np.float32)


def sfx_impact(sr=SR):
    n = int(0.9 * sr)
    t = np.arange(n) / sr
    f = 90 * np.exp(-t * 3) + 38
    y = np.sin(2 * np.pi * np.cumsum(f) / sr) * _env(n, 0.002, 0.28)
    nz = np.random.default_rng(3).standard_normal(n) * _env(n, 0.001, 0.05) * 0.4
    return np.tanh(1.6 * (y + nz)).astype(np.float32) * 0.7


def sfx_riser(dur=1.2, sr=SR):
    n = int(dur * sr)
    t = np.linspace(0, 1, n)
    f = 200 + 2400 * t ** 2
    y = np.sin(2 * np.pi * np.cumsum(f) / sr) * 0.25 + np.random.default_rng(4).standard_normal(n) * 0.12 * t
    return (y * t ** 1.5 * 0.7).astype(np.float32)


def sfx_ding(sr=SR):
    n = int(0.9 * sr)
    t = np.arange(n) / sr
    y = sum(np.sin(2 * np.pi * f * t) * a for f, a in [(1318, 1), (1976, 0.5), (2637, 0.25)]) * _env(n, 0.002, 0.25)
    return (y * 0.25).astype(np.float32)


def sfx_type(sr=SR):
    return sfx_click(sr)


SFX = {"whoosh": sfx_whoosh, "pop": sfx_pop, "click": sfx_click, "impact": sfx_impact,
       "riser": sfx_riser, "ding": sfx_ding}
_SFX_CACHE: dict = {}


def get_sfx(name: str) -> np.ndarray:
    if name not in _SFX_CACHE:
        _SFX_CACHE[name] = SFX[name]()
    return _SFX_CACHE[name]


# ---------------------------------------------------------------- procedural music
def _tone(f, n, sr=SR, kind="saw"):
    t = np.arange(n) / sr
    if kind == "saw":
        y = 2 * ((f * t) % 1) - 1
    elif kind == "sq":
        y = np.sign(np.sin(2 * np.pi * f * t))
    else:
        y = np.sin(2 * np.pi * f * t)
    return y


def synth_music(duration: float, bpm: float = 100, mood="chill", sr=SR, seed=7):
    """Deterministic loopable background track. Beat 0 sits at t=0."""
    rng = np.random.default_rng(seed)
    n_total = int(duration * sr) + sr
    out = np.zeros((n_total, 2), np.float32)
    beat = 60.0 / bpm
    nb = int(duration / beat) + 2
    prog = {"chill": [57, 53, 60, 55], "hype": [57, 60, 55, 62], "cinematic": [50, 46, 53, 48]}[mood]
    for b in range(nb):
        t0 = int(b * beat * sr)
        bar, pos = divmod(b, 4)
        root = prog[bar % 4]
        f0 = 440 * 2 ** ((root - 69) / 12)
        # kick on every beat
        if mood != "cinematic" or pos == 0:
            n = int(0.28 * sr)
            t = np.arange(n) / sr
            f = 120 * np.exp(-t * 18) + 45
            k = np.sin(2 * np.pi * np.cumsum(f) / sr) * _env(n, 0.001, 0.12) * (0.9 if pos == 0 else 0.7)
            out[t0:t0 + n, :] += k[: len(out[t0:t0 + n])][:, None]
        # off-beat hat
        for sub in (0.5,) if mood == "chill" else (0.25, 0.5, 0.75):
            h0 = t0 + int(sub * beat * sr)
            n = int(0.04 * sr)
            h = rng.standard_normal(n) * _env(n, 0.0005, 0.01) * 0.18
            if h0 + n < n_total:
                out[h0:h0 + n, :] += h[:, None]
        # bass note on each beat
        n = int(beat * 0.9 * sr)
        bass = _tone(f0 / 2, n, kind="sine") * _env(n, 0.01, beat * 0.5) * 0.35
        bass += _tone(f0 / 2, n, kind="saw") * _env(n, 0.01, beat * 0.3) * 0.06
        out[t0:t0 + n, :] += bass[: len(out[t0:t0 + n])][:, None]
        # pad chord every bar
        if pos == 0:
            n = int(beat * 4 * sr)
            third = 3 if mood != "hype" else 4
            pad = sum(_tone(f0 * 2 ** (s / 12), n, kind="saw") for s in (0, third, 7)) / 3
            bF, aF = signal.butter(2, 900 / (sr / 2))
            pad = signal.lfilter(bF, aF, pad) * np.minimum(np.arange(n) / (0.6 * sr), 1) * np.minimum((n - np.arange(n)) / (0.4 * sr), 1) * 0.18
            seg = out[t0:t0 + n, :]
            seg += pad[: len(seg)][:, None]
    out = out[: int(duration * sr)]
    out = np.tanh(out * 1.2) * 0.55
    fade = int(0.8 * sr)
    if len(out) > fade * 2:
        out[-fade:] *= np.linspace(1, 0, fade)[:, None]
    return out.astype(np.float32)


# ---------------------------------------------------------------- mixing
def duck_envelope(voice_mono: np.ndarray, sr=SR, depth_db=-12, attack=0.05, release=0.35):
    """Gain curve (per sample) that lowers music while the voice is active."""
    hop = int(sr * 0.01)
    n = len(voice_mono) // hop + 1
    pad = np.pad(voice_mono, (0, n * hop - len(voice_mono)))
    rms = np.sqrt((pad.reshape(n, hop) ** 2).mean(axis=1))
    act = (20 * np.log10(rms + 1e-9) > -42).astype(float)
    g = np.zeros(n)
    cur = 0.0
    a_c, r_c = np.exp(-0.01 / attack), np.exp(-0.01 / release)
    for i in range(n):
        tgt = act[i]
        cur = tgt + (cur - tgt) * (a_c if tgt > cur else r_c)
        g[i] = cur
    gain_db = depth_db * g
    gain = 10 ** (gain_db / 20)
    return np.interp(np.arange(len(voice_mono)) / hop, np.arange(n), gain).astype(np.float32)


def mix_tracks(total_dur, voice=None, music=None, sfx_events=(), music_db=-14, duck=True, sr=SR):
    """voice/music: (n,2) arrays. sfx_events: [(time, name, gain_db)]. Returns (n,2)."""
    n = int(total_dur * sr)
    mix = np.zeros((n, 2), np.float32)
    if voice is not None:
        mix += fit(to_stereo(voice), n)
    if music is not None:
        m = fit(to_stereo(music), n) * 10 ** (music_db / 20)
        if duck and voice is not None:
            m = m * duck_envelope(fit(to_stereo(voice), n).mean(axis=1), sr)[:, None]
        mix += m
    for t, name, gdb in sfx_events:
        s = to_stereo(name if isinstance(name, np.ndarray) else get_sfx(name)) * 10 ** (gdb / 20)   # name: built-in sfx key or a ready array
        i = int(max(0, t) * sr)
        if i >= n:
            continue
        seg = s[: n - i]
        mix[i:i + len(seg)] += seg
    return mix


def loudnorm_mux(video_path, audio_wav, out_path, target_lufs=-14, vcodec_copy=True):
    af = f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11,alimiter=limit=0.95"
    run([ffmpeg(), "-y", "-v", "error", "-i", str(video_path), "-i", str(audio_wav), "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", "copy", "-af", af, "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest",
         "-movflags", "+faststart", str(out_path)])


def measure_audio(path):
    """Return dict(rms_db, peak_db, silence_ratio, loudness_lufs?)"""
    st = load_audio(path) if has_audio(path) else np.zeros((0, 2), np.float32)
    a = np.abs(st).max(axis=1) if len(st) else np.zeros(0)
    if len(a) == 0:
        return {"has_audio": False}
    rms = 20 * np.log10(np.sqrt((a ** 2).mean()) + 1e-9)
    peak = 20 * np.log10(np.abs(a).max() + 1e-9)
    hop = 2205
    n = len(a) // hop
    fr = 20 * np.log10(np.sqrt((a[: n * hop].reshape(n, hop) ** 2).mean(axis=1)) + 1e-9)
    return {"has_audio": True, "rms_db": float(rms), "peak_db": float(peak), "silence_ratio": float((fr < -50).mean()),
            "clipping": bool(np.mean(np.abs(a) > 0.999) > 0.001)}


def peaks(path, n=800):
    """Waveform peaks 0..1 (n values) of a media file's audio, via ffmpeg. Returns [] when there is no audio."""
    import subprocess
    from .common import ffmpeg
    try:
        raw = subprocess.run([ffmpeg(), "-v", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                             capture_output=True, timeout=120).stdout
    except Exception:
        return []
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    if len(a) < n:
        return []
    k = len(a) // n
    pk = np.abs(a[:k * n]).reshape(n, k).max(1)
    return [round(float(v), 3) for v in np.clip(pk / max(float(pk.max()), 1e-6), 0, 1)]
