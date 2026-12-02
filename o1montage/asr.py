"""Speech to words with timings (faster-whisper, free, local). Fallback: align a known text to speech."""
from __future__ import annotations
import re
from .common import log

_MODEL = {}


class CaptionReviewRequired(RuntimeError):
    """Machine-made Arabic captions are not burned in until a person has read them."""
    def __init__(self, message, srt=None, words=None):
        super().__init__(message); self.srt = srt; self.words = words


def _mem_available_gb():
    try:
        for ln in open("/proc/meminfo"):
            if ln.startswith("MemAvailable:"):
                return int(ln.split()[1]) / 1048576
    except OSError:
        pass
    return None


def pick_model(lang, requested="auto"):
    """'auto' = the biggest model the machine can hold for Arabic (medium, about 1.5 GB of RAM), else small. An explicit choice is kept."""
    if requested and requested != "auto":
        return requested
    if lang in ("ar", "auto"):
        mem = _mem_available_gb()
        if mem is None or mem >= 2.5:
            return "medium"
        log(f"WARNING: only {mem:.1f} GB of RAM free, using whisper 'small' for Arabic (less accurate than 'medium'; needs about 2.5 GB free)")
    return "small"


def transcribe(wav_path, lang="ar", model="auto", initial_prompt=None):
    model = pick_model(lang, model)
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise RuntimeError('captions need faster-whisper: pip install "01world-montage[asr]"')
    if model not in _MODEL:
        log(f"loading whisper '{model}' (first run downloads it)")
        _MODEL[model] = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=2)
    segs, info = _MODEL[model].transcribe(str(wav_path), language=None if lang == "auto" else lang, word_timestamps=True,
                                          vad_filter=True, initial_prompt=initial_prompt, beam_size=1,
                                          condition_on_previous_text=False)
    words = []
    for s in segs:
        for w in (s.words or []):
            t = w.word.strip()
            if t:
                words.append({"w": t, "start": float(w.start), "end": float(w.end)})
    return words


def align_text(text: str, intervals, total=None, voice=None, sr=16000):
    """Spread known words over speech intervals proportionally to character count.
    With `voice` (mono audio) each word boundary is then snapped to the nearest energy valley (the dip between syllables/words)."""
    toks = text.split()
    if not toks:
        return []
    if not intervals:
        intervals = [(0.0, total or max(1.0, 0.35 * len(toks)))]
    span = sum(b - a for a, b in intervals)
    weights = [max(len(t), 2) for t in toks]
    tot = sum(weights)
    words, acc = [], 0.0
    for t, wgt in zip(toks, weights):
        s0 = acc / tot * span
        s1 = (acc + wgt) / tot * span
        acc += wgt
        words.append({"w": t, "start": _map(s0, intervals), "end": _map(s1, intervals, end=True)})
    if voice is not None and len(words) > 1:
        words = by_syllable_events(toks, intervals, voice, sr) or words
    return words


def _syl_weight(tok):
    t = re.sub(r"[^\w]", "", tok)
    if re.search(r"[a-zA-Z]", t):
        return max(1, len(re.findall(r"[aeiouyAEIOUY]+", t)) - (1 if re.search(r"[^aeiouy]e$", t.lower()) and len(t) > 3 else 0))
    letters = len(re.sub(r"[\u064B-\u0652\u0640]", "", t))
    return max(1.0, letters / 2.2)


def syllable_events(voice, sr=16000, intervals=None, hop=0.01):
    """Times of syllable-like energy peaks in the voice band, inside speech intervals."""
    import numpy as np
    from scipy import signal
    x = voice[:, 0] if getattr(voice, "ndim", 1) == 2 else voice
    sos = signal.butter(4, [300, 3200], btype="band", fs=sr, output="sos")
    y = signal.sosfilt(sos, x)
    h = max(1, int(sr * hop)); n = len(y) // h
    env = 20 * np.log10(np.sqrt((y[: n * h].reshape(n, h) ** 2).mean(axis=1)) + 1e-6)
    env = np.convolve(env, np.hanning(7) / np.hanning(7).sum(), mode="same")
    pk, _ = signal.find_peaks(env, prominence=2.5, distance=int(0.075 / hop))
    ts = pk * hop
    if intervals:
        ts = np.array([t for t in ts if any(a <= t <= b for a, b in intervals)])
    return ts


def by_syllable_events(toks, intervals, voice, sr=16000):
    """Align words to detected syllable events: word i starts at the event whose rank matches its cumulative syllable share."""
    import numpy as np
    ev = syllable_events(voice, sr, intervals)
    if len(ev) < len(toks) * 0.8:
        return None
    wt = np.array([_syl_weight(t) for t in toks], float)
    cum = np.concatenate([[0], np.cumsum(wt)]) / wt.sum()
    idx = np.clip(np.round(cum[:-1] * len(ev)).astype(int), 0, len(ev) - 1)
    starts = []
    for k, i in enumerate(idx):
        t = ev[i]
        # an event is the loudest moment of a syllable: the word begins a little before it
        lead = 0.06 if k else 0.0
        st = max(intervals[0][0] if intervals else 0.0, t - lead)
        starts.append(st)
    starts[0] = intervals[0][0] if intervals else starts[0]
    for k in range(1, len(starts)):
        starts[k] = max(starts[k], starts[k - 1] + 0.06)
    out = []
    for k, t in enumerate(toks):
        en = starts[k + 1] if k + 1 < len(toks) else (intervals[-1][1] if intervals else starts[k] + 0.3)
        # do not let a word swallow a long pause
        en = min(en, starts[k] + 1.2)
        out.append({"w": t, "start": round(float(starts[k]), 3), "end": round(float(max(en, starts[k] + 0.08)), 3)})
    return out


def snap_to_valleys(words, intervals, voice, sr=16000, hop=0.01, reach=0.45, max_move=0.22):
    """Move each internal word boundary to the quietest nearby moment (a real gap between words or syllables)."""
    import numpy as np
    from scipy import signal
    x = voice[:, 0] if getattr(voice, "ndim", 1) == 2 else voice
    h = max(1, int(sr * hop))
    n = len(x) // h
    if n < 10:
        return words
    env = 20 * np.log10(np.sqrt((x[: n * h].reshape(n, h) ** 2).mean(axis=1)) + 1e-6)
    env = signal.medfilt(env, 3)
    env = np.convolve(env, np.ones(3) / 3, mode="same")

    def at_gap(t):
        return not any(a - 0.02 <= t <= b + 0.02 for a, b in intervals)

    bounds = [w["start"] for w in words[1:]]
    prev_end = words[0]["start"]
    new = []
    for i, b in enumerate(bounds):
        dur = max(0.08, words[i]["end"] - words[i]["start"])
        r = min(max_move, reach * dur)
        lo = max(int((prev_end + 0.06) / hop), int((b - r) / hop))
        hi = min(n - 1, int((b + r) / hop))
        if hi <= lo:
            new.append(b); prev_end = b; continue
        seg = env[lo:hi + 1]
        # prefer deep valleys, and stay close to the proportional guess
        pen = np.abs(np.arange(lo, hi + 1) * hop - b) / r * 3.0
        j = int(np.argmin(seg + pen))
        nb = (lo + j) * hop
        new.append(nb); prev_end = nb
    out = []
    for i, w in enumerate(words):
        st = w["start"] if i == 0 else new[i - 1]
        en = w["end"] if i == len(words) - 1 else new[i]
        if en <= st + 0.05:
            en = st + 0.05
        out.append({"w": w["w"], "start": round(st, 3), "end": round(en, 3)})
    return out


def _map(x, intervals, end=False):
    for a, b in intervals:
        d = b - a
        if x <= d + 1e-9:
            return a + x
        x -= d
    return intervals[-1][1]


def _norm(t):
    t = re.sub(r"[\u064B-\u0652\u0640]", "", t)
    t = t.replace("أ", "ا").replace("إ", "ا").replace("آ", "ا").replace("ى", "ي").replace("ة", "ه")
    return re.sub(r"[^\w]", "", t).lower()


def align_with_asr(toks, asr_words, intervals=None):
    """Put a reviewed transcript on the timeline of an imperfect ASR run.
    The ASR text can be garbled (Egyptian Arabic), but its clock is good. Words are matched by a monotone
    sequence alignment on spelling similarity; matched words take the ASR time, the words in between are spread
    by length across the gap. Returns None when too few words match to trust the clock."""
    import numpy as np
    from difflib import SequenceMatcher
    A_ = [_norm(t) for t in toks]; B_ = [_norm(w["w"]) for w in asr_words]
    n, m = len(A_), len(B_)
    if n < 2 or m < 2:
        return None
    sim = np.zeros((n, m), np.float32)
    for i in range(n):
        for j in range(m):
            if A_[i] and B_[j]:
                sim[i, j] = 1.0 if A_[i] == B_[j] else SequenceMatcher(None, A_[i], B_[j]).ratio()
    gap = -0.35
    D = np.zeros((n + 1, m + 1), np.float32); D[:, 0] = np.arange(n + 1) * gap; D[0, :] = np.arange(m + 1) * gap
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            sc = sim[i - 1, j - 1]
            D[i, j] = max(D[i - 1, j - 1] + (sc * 2 - 1 if sc >= 0.6 else -1.0), D[i - 1, j] + gap, D[i, j - 1] + gap)
    i, j, pairs = n, m, {}
    while i > 0 and j > 0:
        sc = sim[i - 1, j - 1]
        if sc >= 0.6 and abs(D[i, j] - (D[i - 1, j - 1] + sc * 2 - 1)) < 1e-4:
            pairs[i - 1] = j - 1; i -= 1; j -= 1
        elif abs(D[i, j] - (D[i - 1, j] + gap)) < 1e-4:
            i -= 1
        else:
            j -= 1
    if len(pairs) < max(2, 0.3 * n):
        return None
    wt = np.array([_syl_weight(t) for t in toks], float)
    t0 = intervals[0][0] if intervals else asr_words[0]["start"]
    t1 = intervals[-1][1] if intervals else asr_words[-1]["end"]
    anchors = [(-1, t0)] + [(i, asr_words[j]["start"]) for i, j in sorted(pairs.items())] + [(n, t1)]
    starts = [0.0] * n
    for (ia, ta), (ib, tb) in zip(anchors, anchors[1:]):
        if 0 <= ia < n:
            starts[ia] = ta
        inner = list(range(ia + 1, ib))
        if inner:
            w = wt[inner]; base = wt[ia] if 0 <= ia < n else 0.0
            tot = w.sum() + base
            acc = base
            for k, ix in enumerate(inner):
                starts[ix] = ta + (tb - ta) * (acc / tot) if tot else ta
                acc += w[k]
    out = []
    for k, t in enumerate(toks):
        st = max(starts[k], (out[-1]["start"] + 0.06) if out else starts[k])
        out.append({"w": t, "start": round(float(st), 3), "end": 0.0})
    for k in range(n):
        nxt = out[k + 1]["start"] if k + 1 < n else t1
        out[k]["end"] = round(float(max(min(nxt, out[k]["start"] + 1.2), out[k]["start"] + 0.08)), 3)
    return out
