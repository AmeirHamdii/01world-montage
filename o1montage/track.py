"""Text stuck to the scene: estimate camera motion with OpenCV (free), move a title with it.
Optional: the person stays in front of the text (person matte); optional 3D title rendered by Blender."""
from __future__ import annotations
import re, subprocess, shutil, tempfile
from pathlib import Path
import numpy as np
import cv2
from .common import ffmpeg, run, log
from .textfx import render_word
from .edl import has_audio


def parse_at(s):
    m = re.fullmatch(r"\s*([\d.]+)\s*,\s*([\d.]+)\s*", str(s))
    if not m or not all(0 <= float(g) <= 1 for g in m.groups()):
        raise ValueError(f"bad --at '{s}'. Use X,Y as fractions of the frame, e.g. 0.5,0.4")
    return float(m.group(1)), float(m.group(2))


def camera_path(frames_gray):
    """Cumulative 3x3 similarity transforms: frame0 coords -> frame i coords."""
    M = [np.eye(3)]
    cuts = []
    prev = frames_gray[0]
    H0, W0 = prev.shape[:2]
    for idx, g in enumerate(frames_gray[1:], 1):
        pts = cv2.goodFeaturesToTrack(prev, 300, 0.01, 12)
        step = np.eye(3)
        if pts is not None and len(pts) >= 8:
            nxt, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, pts, None)
            ok = st.ravel() == 1
            if ok.sum() >= 8:
                A, _ = cv2.estimateAffinePartial2D(pts[ok], nxt[ok], method=cv2.RANSAC, ransacReprojThreshold=3.0)
                if A is not None:
                    sc = float(np.hypot(A[0, 0], A[1, 0]))
                    rot = abs(np.degrees(np.arctan2(A[1, 0], A[0, 0])))
                    jump = max(abs(A[0, 2]), abs(A[1, 2]))
                    if 0.9 < sc < 1.1 and rot < 6 and jump < 0.15 * max(W0, H0):
                        step = np.vstack([A, [0, 0, 1]])
                    else:
                        cuts.append(idx)  # scene cut or failed track
                else:
                    cuts.append(idx)
            else:
                cuts.append(idx)
        else:
            cuts.append(idx)
        if float(np.abs(g.astype(np.int16) - prev.astype(np.int16)).mean()) > 30 and idx not in cuts:
            cuts.append(idx)
        M.append(step @ M[-1])
        prev = g
    return M, cuts


def _ease_out_back(t):
    c1 = 1.70158
    return 1 + (c1 + 1) * (t - 1) ** 3 + c1 * (t - 1) ** 2


def track_text(video, out, text, at="0.5,0.4", start=0.5, end=None, size=0.7, font="NotoKufiArabic-Black.ttf",
               color=(247, 242, 231), stroke=(14, 58, 67), behind=False, three_d=False, preset="draft", follow=1.0):
    if not str(text).strip():
        raise ValueError("text is empty")
    ax, ay = parse_at(at)
    if not 0.1 <= size <= 1.0:
        raise ValueError("--size is the title width as a fraction of the frame width, 0.1 to 1.0")
    if not 0 <= follow <= 1:
        raise ValueError("--follow must be 0 (fixed on screen) to 1 (fully stuck to the scene)")
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        raise FileNotFoundError(video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    W, H = int(cap.get(3)), int(cap.get(4))
    frames = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        frames.append(f)
    cap.release()
    n = len(frames)
    if n < 2:
        raise ValueError("video is too short")
    dur = n / fps
    end = dur if end is None else min(end, dur)
    if not 0 <= start < end:
        raise ValueError("start must be before end, inside the video")
    i0 = int(start * fps)
    # camera path measured from the start frame
    gray = [cv2.cvtColor(f, cv2.COLOR_BGR2GRAY) for f in frames[i0:]]
    M, cuts = camera_path(gray)
    if cuts:
        cut_t = (i0 + cuts[0]) / fps
        if cut_t < end:
            log(f"scene cut at {cut_t:.2f}s: the title ends there (it cannot follow across a cut)")
            end = max(start + 0.3, cut_t - 0.05)
    matte = None
    if behind:
        from .matte import try_matte
        matte = try_matte()
    # title layer(s)
    seq = None
    if three_d:
        from .blender import title3d
        tmp = Path(tempfile.mkdtemp(prefix="o1track_"))
        title3d(text, tmp / "t.mp4", move="swing", seconds=min(2.0, end - start), preset=preset, size="square",
                transparent=True, front="#%02X%02X%02X" % tuple(color), side="#FF8A70")
        seq = []
        for p in sorted((tmp / "t.mp4_frames").glob("f_*.png")):
            seq.append(cv2.cvtColor(cv2.imread(str(p), cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA))
        al = np.maximum.reduce([s[..., 3] for s in seq])
        ys, xs = np.where(al > 8)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        seq = [s[y0:y1, x0:x1] for s in seq]
        shutil.rmtree(tmp, ignore_errors=True)
        base = seq[-1]
    else:
        lines = [l.strip() for l in str(text).split("|") if l.strip()]
        imgs = [render_word(l, font, 200, fill=color, stroke=10, stroke_fill=stroke, shadow=(0, 8, 10, (0, 0, 0), 0.45)) for l in lines]
        wmax = max(i.shape[1] for i in imgs)
        rows = []
        for im in imgs:
            pad = np.zeros((im.shape[0], wmax, 4), np.uint8)
            x = (wmax - im.shape[1]) // 2
            pad[:, x:x + im.shape[1]] = im
            rows.append(pad)
        base = np.vstack(rows)
    tw = size * W
    sc0 = tw / base.shape[1]
    # writer
    tmpv = Path(tempfile.mkdtemp(prefix="o1trk_")) / "v.mp4"
    proc = subprocess.Popen([ffmpeg(), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", f"{fps}",
                             "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", str(tmpv)], stdin=subprocess.PIPE)
    for i, fr in enumerate(frames):
        t = i / fps
        if start <= t < end and i >= i0:
            k = i - i0
            Mi = M[k]
            # follow: blend scene-locked motion with a fixed screen position
            Mi = follow * Mi + (1 - follow) * np.eye(3)
            pt = Mi @ np.array([ax * W, ay * H, 1.0])
            ang = np.degrees(np.arctan2(Mi[1, 0], Mi[0, 0]))
            ss = float(np.hypot(Mi[0, 0], Mi[1, 0]))
            tin = min(1.0, (t - start) / 0.30)
            tout = min(1.0, (end - t) / 0.20)
            pop = _ease_out_back(tin)
            op = max(0.0, min(1.0, tin * 3)) * max(0.0, min(1.0, tout))
            lay = base if seq is None else seq[min(k, len(seq) - 1)]
            s = sc0 * ss * max(pop, 0.01)
            rgba = cv2.resize(lay, (max(2, int(lay.shape[1] * s)), max(2, int(lay.shape[0] * s))), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
            h2, w2 = rgba.shape[:2]
            R = cv2.getRotationMatrix2D((w2 / 2, h2 / 2), -ang, 1.0)
            cs = int(np.hypot(w2, h2)) + 4
            canvas = np.zeros((cs, cs, 4), np.uint8)
            canvas[(cs - h2) // 2:(cs - h2) // 2 + h2, (cs - w2) // 2:(cs - w2) // 2 + w2] = rgba
            R = cv2.getRotationMatrix2D((cs / 2, cs / 2), -ang, 1.0)
            canvas = cv2.warpAffine(canvas, R, (cs, cs), flags=cv2.INTER_LINEAR)
            ox, oy = int(pt[0] - cs / 2), int(pt[1] - cs / 2)
            x0, y0 = max(ox, 0), max(oy, 0)
            x1, y1 = min(ox + cs, W), min(oy + cs, H)
            if x1 > x0 and y1 > y0:
                sub = canvas[y0 - oy:y1 - oy, x0 - ox:x1 - ox].astype(np.float32)
                a = sub[..., 3:4] / 255 * op
                if matte is not None:
                    m = matte.mask(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB), t)
                    a = a * (1 - m[y0:y1, x0:x1, None])
                dst = fr[y0:y1, x0:x1].astype(np.float32)
                fr[y0:y1, x0:x1] = (sub[..., 2::-1] * a + dst * (1 - a)).astype(np.uint8)
        proc.stdin.write(fr.tobytes())
    proc.stdin.close()
    proc.wait()
    cmd = [ffmpeg(), "-y", "-v", "error", "-i", str(tmpv)]
    if has_audio(video):
        cmd += ["-i", str(video), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    else:
        cmd += ["-c:v", "copy"]
    cmd += ["-movflags", "+faststart", str(out)]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    run(cmd)
    shutil.rmtree(tmpv.parent, ignore_errors=True)
    return {"out": str(out), "seconds": round(dur, 2), "frames": n, "title": f"{start:.2f}-{end:.2f}s", "behind_person": matte is not None, "three_d": bool(three_d)}
