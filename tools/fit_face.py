"""Fit the MPFB head to face ratios measured from photos (private, local). Usage:
  python tools/fit_face.py params.json target_photo1 [target_photo2 ...] [--iters 3] [--save out_params.json]
Renders a front view in Blender, measures it with MediaPipe landmarks (tools/face_ratios.py), nudges the sliders."""
import json, subprocess, sys, os, copy
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from face_ratios import ratios
BL = os.path.expanduser("~/.o1montage/blender42/blender-4.2.23-linux-x64/blender")
SCENE = os.path.join(os.path.dirname(__file__), "..", "o1montage", "blender_scenes", "human.py")
KEYS = ["h_over_w", "eye_gap", "eye_w", "nose_w", "mouth_w", "jaw_w"]
# metric -> list of (slider, sign, gain): slider moves by sign*gain*relative_error
MAP = {
    "h_over_w": [("head/head-scale-horiz-decr|incr", -1, 2.0)],
    "eye_gap": [("eyes/l-eye-trans-in|out", 1, 2.0), ("eyes/r-eye-trans-in|out", 1, 2.0)],
    "eye_w": [("eyes/l-eye-scale-decr|incr", 1, 2.0), ("eyes/r-eye-scale-decr|incr", 1, 2.0)],
    "nose_w": [("nose/nose-scale-horiz-decr|incr", 1, 2.0)],
    "mouth_w": [("mouth/mouth-scale-horiz-decr|incr", 1, 2.0)],
    "jaw_w": [("chin/chin-width-decr|incr", 1, 1.5)],
}


def main():
    a = sys.argv[1:]
    iters = int(a[a.index("--iters") + 1]) if "--iters" in a else 3
    save = a[a.index("--save") + 1] if "--save" in a else None
    photos = [x for i, x in enumerate(a) if i > 0 and not x.startswith("--") and a[i - 1] not in ("--iters", "--save")]
    P = json.load(open(a[0]))
    tr = [ratios(p) for p in photos]; tr = [t for t in tr if t]
    target = {k: float(np.mean([t[k] for t in tr])) for k in KEYS}
    print("target", {k: round(v, 3) for k, v in target.items()}, "from", len(tr), "photos")
    P.update(out="/tmp/bgt/still/fit.png", samples=4, width=600, height=750, lens=85, cam_x=0.0, dof=False)
    P.setdefault("face_targets", {})
    for it in range(iters):
        json.dump(P, open("/tmp/bgt/fit.json", "w"))
        subprocess.run([BL, "-b", "--factory-startup", "-P", SCENE, "--", "/tmp/bgt/fit.json"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        m = ratios("/tmp/bgt/still/fit.png")
        if not m: print("no face found in render"); break
        err = {k: (target[k] - m[k]) / m[k] for k in KEYS}
        print(it, "measured", {k: round(m[k], 3) for k in KEYS}, "rel err", {k: round(v, 2) for k, v in err.items()}, flush=True)
        for k, lst in MAP.items():
            for name, sign, gain in lst:
                v = P["face_targets"].get(name, 0.0) + sign * gain * err[k]
                P["face_targets"][name] = float(max(-1.0, min(1.0, v)))
        if save: json.dump(P, open(save, "w"))
    print("face_targets", json.dumps(P["face_targets"]))


if __name__ == "__main__":
    main()
