"""Person matte for the 'text behind person' caption style (MediaPipe selfie segmentation, free, CPU)."""
from __future__ import annotations
import hashlib, urllib.request
import numpy as np
import cv2
from .common import CACHE, log

# pinned model: the "latest" alias can change under us, so pin the generation and verify the bytes
URL = "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite?generation=1683436453600523"
SHA256 = "191ac9529ae506ee0beefa6b2c945a172dab9d07d1e802a290a4e4038226658b"


def _model_path():
    p = CACHE / "selfie_segmenter.tflite"
    if p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() != SHA256:
        log("cached person model failed its checksum; downloading it again")
        p.unlink()
    if not p.exists():
        log("downloading person segmentation model (about 250 KB)")
        tmp = p.with_suffix(".part")
        urllib.request.urlretrieve(URL, tmp)
        if hashlib.sha256(tmp.read_bytes()).hexdigest() != SHA256:
            tmp.unlink()
            raise RuntimeError("person segmentation model failed its checksum; refusing to use it")
        tmp.replace(p)
    return p


class PersonMatte:
    def __init__(self, every=0.05):
        import mediapipe as mp
        from mediapipe.tasks import python as mpp
        from mediapipe.tasks.python import vision
        self.mp = mp
        opts = vision.ImageSegmenterOptions(
            base_options=mpp.BaseOptions(model_asset_path=str(_model_path())),
            running_mode=vision.RunningMode.IMAGE, output_confidence_masks=True, output_category_mask=False)
        self.seg = vision.ImageSegmenter.create_from_options(opts)
        self.every = every
        self.last_t = -9.0
        self.last = None

    def mask(self, frame_rgb: np.ndarray, t: float):
        """Float mask 0..1 (H, W), 1 = person. Cached for `every` seconds, smoothed."""
        if self.last is not None and 0 <= t - self.last_t < self.every:
            return self.last
        h, w = frame_rgb.shape[:2]
        small = cv2.resize(frame_rgb, (256, int(256 * h / w)), interpolation=cv2.INTER_AREA)
        img = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=np.ascontiguousarray(small))
        res = self.seg.segment(img)
        cm = res.confidence_masks
        m = cm[0].numpy_view() if len(cm) == 1 else cm[-1].numpy_view()
        m = np.squeeze(m).astype(np.float32)
        # model outputs background prob for index 0 on some versions; person is the larger central blob
        if m.mean() > 0.6:
            m = 1 - m
        m = cv2.resize(m, (w, h), interpolation=cv2.INTER_LINEAR)
        m = cv2.GaussianBlur(m, (0, 0), 2.0)
        m = np.clip((m - 0.35) / 0.3, 0, 1)
        if self.last is not None and t - self.last_t < 0.3:
            m = 0.6 * m + 0.4 * self.last
        self.last, self.last_t = m, t
        return m


def try_matte():
    try:
        return PersonMatte()
    except Exception as e:  # missing mediapipe or model, offline
        log(f"person matte unavailable ({type(e).__name__}: {e}); 'behind' style falls back to text in front")
        return None
