"""Measure face ratios from a photo with MediaPipe landmarks (private use, nothing uploaded)."""
import sys, numpy as np, mediapipe as mp
from mediapipe.tasks import python as T
from mediapipe.tasks.python import vision as V
IDX = dict(face_l=234, face_r=454, top=10, chin=152, eye_l_out=33, eye_l_in=133, eye_r_in=362, eye_r_out=263,
           nose_l=129, nose_r=358, mouth_l=61, mouth_r=291, jaw_l=172, jaw_r=397)
def ratios(path, model="/tmp/face_landmarker.task"):
    lm = V.FaceLandmarker.create_from_options(V.FaceLandmarkerOptions(base_options=T.BaseOptions(model_asset_path=model), num_faces=1))
    im = mp.Image.create_from_file(path); r = lm.detect(im)
    if not r.face_landmarks: return None
    L = r.face_landmarks[0]; p = {k: np.array([L[i].x * im.width, L[i].y * im.height]) for k, i in IDX.items()}
    d = lambda a, b: float(np.linalg.norm(p[a] - p[b]))
    fw, fh = d("face_l", "face_r"), d("top", "chin")
    return dict(h_over_w=fh / fw, eye_gap=d("eye_l_in", "eye_r_in") / fw, eye_w=d("eye_l_out", "eye_l_in") / fw,
                nose_w=d("nose_l", "nose_r") / fw, mouth_w=d("mouth_l", "mouth_r") / fw, jaw_w=d("jaw_l", "jaw_r") / fw)
if __name__ == "__main__":
    for f in sys.argv[1:]: print(f, ratios(f))
