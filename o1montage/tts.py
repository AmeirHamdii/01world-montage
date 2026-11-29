"""Voiceover with word timings. Engine: Microsoft Edge neural voices via edge-tts (free, no key, needs internet)."""
from __future__ import annotations
import asyncio, hashlib, json
import numpy as np
from .common import CACHE, ffmpeg, run, log
from .audio import load_audio, SR
from .asr import align_text

VOICES = {
    "egypt-male": "ar-EG-ShakirNeural",
    "egypt-female": "ar-EG-SalmaNeural",
    "saudi-male": "ar-SA-HamedNeural",
    "saudi-female": "ar-SA-ZariyahNeural",
    "uae-male": "ar-AE-HamdanNeural",
    "uae-female": "ar-AE-FatimaNeural",
    "english-male": "en-US-GuyNeural",
    "english-female": "en-US-JennyNeural",
}
DEFAULT_VOICE = "egypt-male"
POLISH = ("highpass=f=75,equalizer=f=220:t=q:w=1:g=-1.5,equalizer=f=3200:t=q:w=1.2:g=2.5,"
          "acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=3,alimiter=limit=0.9")


async def _stream(text, voice, rate, pitch):
    import edge_tts
    c = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    audio, ev = bytearray(), []
    async for ch in c.stream():
        if ch["type"] == "audio":
            audio += ch["data"]
        elif ch["type"] == "WordBoundary":
            ev.append(ch)
    return bytes(audio), ev


def synth(text: str, voice: str = DEFAULT_VOICE, rate: str = "+0%", pitch: str = "+0Hz", polish=True):
    """Return (audio (n,2) float32 @44.1k, words [{w,start,end}])."""
    vid = VOICES.get(voice, voice)
    key = hashlib.sha1(f"{vid}|{rate}|{pitch}|{polish}|{text}".encode()).hexdigest()[:20]
    wav, js = CACHE / f"tts-{key}.wav", CACHE / f"tts-{key}.json"
    if wav.exists() and js.exists():
        return load_audio(wav), json.loads(js.read_text())
    last = None
    for attempt in range(3):
        try:
            data, ev = asyncio.run(_stream(text, vid, rate, pitch))
            if data:
                break
        except Exception as e:
            last = e
    else:
        raise RuntimeError(f"TTS failed (internet needed for edge-tts): {last}")
    mp3 = CACHE / f"tts-{key}.mp3"
    mp3.write_bytes(data)
    af = POLISH if polish else "anull"
    run([ffmpeg(), "-y", "-v", "error", "-i", str(mp3), "-af", af, "-ar", str(SR), "-ac", "1", str(wav)])
    mp3.unlink(missing_ok=True)
    words = [{"w": e["text"], "start": e["offset"] / 1e7, "end": (e["offset"] + e["duration"]) / 1e7} for e in ev]
    a = load_audio(wav)
    dur = len(a) / SR
    if len(words) < max(1, len(text.split()) // 2):
        words = align_text(text, [(0.05, max(0.2, dur - 0.1))])
    # words from the service can be merged tokens; split proportionally so captions stay short
    words = _split_long(words)
    js.write_text(json.dumps(words, ensure_ascii=False))
    return a, words


def _split_long(words):
    out = []
    for w in words:
        parts = w["w"].split()
        if len(parts) <= 1:
            out.append(w)
            continue
        d = (w["end"] - w["start"]) / len(parts)
        for i, p in enumerate(parts):
            out.append({"w": p, "start": w["start"] + i * d, "end": w["start"] + (i + 1) * d})
    return out
