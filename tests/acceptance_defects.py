"""Acceptance fixture for Story Studio style clips (local, invented, not a feature).
Builds a vertical 10 s clip with known "words" (tone bursts) and caption bars, then injects one defect at a time:
extra audio at the start, dead pause, caption ahead of speech, black frames, frozen frames.
Run: python tests/acceptance_defects.py  -> prints which existing QA check catches which defect.
All media is synthetic (tones and test patterns). No speech, no religious or client material."""
import subprocess, sys, tempfile, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from o1montage.common import ffmpeg
from o1montage import qa

WORDS = [(1.0 + 0.7 * i, 1.0 + 0.7 * i + 0.4) for i in range(11)]  # 11 invented "words" 1.0 .. 8.7 s


def build(out, extra_start=False, dead_pause=False, caption_shift=0.0, black=False, frozen=False):
    words = [w for w in WORDS if not (dead_pause and 3.5 <= w[0] <= 7.0)]
    aud = "+".join(f"0.5*sin(2*PI*({300 + 40 * i})*t)*between(t,{a},{b})" for i, (a, b) in enumerate(words))
    if extra_start:
        aud += "+0.5*sin(2*PI*220*t)*between(t,0,0.8)"
    cap = ",".join(f"drawbox=x=30:y=750:w=480:h=70:color=white@0.9:t=fill:enable='between(t,{max(0, a + caption_shift)},{b + caption_shift})'" for a, b in WORDS)
    vf = "[0:v]" + cap
    if black:
        vf += ",drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill:enable='between(t,3,5)'"
    if frozen:
        vf += ",loop=loop=100:size=1:start=75"
    vf += ",format=yuv420p[v]"
    cmd = [ffmpeg(), "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=540x960:r=25:d=10",
           "-f", "lavfi", "-i", f"aevalsrc='{aud}':s=44100:d=10", "-filter_complex", vf, "-map", "[v]", "-map", "1:a",
           "-t", "10", "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-c:a", "aac", str(out)]
    subprocess.run(cmd, check=True)


CASES = {
    "good (control)": {},
    "extra audio at start": {"extra_start": True},
    "dead pause 3.5 s": {"dead_pause": True},
    "caption 0.6 s ahead of speech": {"caption_shift": -0.6},
    "black frames 2 s": {"black": True},
    "frozen frames 4 s": {"frozen": True},
}


def run():
    d = Path(tempfile.mkdtemp())
    table = {}
    for name, kw in CASES.items():
        p = d / (name.split()[0] + ".mp4")
        build(p, **kw)
        r = qa.run_qa(p, expect_size=(540, 960), sheet=False)
        table[name] = [f"{c['check']}[{c['severity']}]" for c in r["checks"] if not c["pass"]]
    return table


if __name__ == "__main__":
    print(json.dumps(run(), indent=1, ensure_ascii=False))
