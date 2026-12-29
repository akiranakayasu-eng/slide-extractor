"""Subtitle transcription: independent of slide changes; consecutive identical text is merged."""
from dataclasses import dataclass
import cv2, numpy as np
from rapidfuzz import fuzz
from .detect import _roi_px, ROI

@dataclass
class Cue:
    start: float
    end: float
    text: str

def _norm(s: str) -> str:
    return "".join(s.split())

def extract_runs(path: str, roi: ROI, sample_fps: float = 4.0, change: float = 0.004, min_dur: float = 0.4, progress=None):
    """Split the subtitle strip into runs of constant look. Yield (start, end, image) with a mid-run image."""
    cap = cv2.VideoCapture(path); fps = cap.get(cv2.CAP_PROP_FPS) or 30
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    step = max(1, int(round(fps / sample_fps))); idx = 0
    runs = []; cur = None; prev = None
    while cap.grab():
        if idx % step == 0:
            ok, f = cap.retrieve()
            if not ok: break
            h, w = f.shape[:2]; x0, y0, x1, y1 = _roi_px(roi, w, h)
            crop = f[y0:y1, x0:x1]; t = idx / fps
            g = cv2.GaussianBlur(cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY), (3, 3), 0)
            same = prev is not None and (np.count_nonzero(cv2.absdiff(g, prev) > 40) / g.size) <= change
            if same: cur["end"] = t; cur["imgs"].append(crop.copy()) if len(cur["imgs"]) < 8 else None
            else:
                cur = {"start": t, "end": t, "imgs": [crop.copy()]}; runs.append(cur)
            prev = g
            if progress: progress(idx / total)
        idx += 1
    cap.release()
    for r in runs:
        r["end"] += step / fps
        if r["end"] - r["start"] >= min_dur: yield r["start"], r["end"], r["imgs"][len(r["imgs"]) // 2]

def looks_like_text(t: str) -> bool:
    """Reject OCR garbage from blank/transition frames (mostly spaces and symbols)."""
    import re
    n = _norm(t)
    if len(n) < 2: return False
    if len(n) < 4 and not re.search(r"[\u3040-\u30ff\u3400-\u9fff]", n): return False   # 'ee', 'a' etc.
    if t.count(' ') / max(1, len(t)) > 0.3: return False                 # scattered specks, not text
    good = len(re.findall(r"[0-9A-Za-z\u3040-\u30ff\u3400-\u9fff]", n))
    return good / len(n) >= 0.6 and len(t) <= 3 * len(n) + 2

def transcribe(path: str, roi: ROI, ocr, sim: int = 90, progress=None, **kw) -> list[Cue]:
    cues: list[Cue] = []
    runs = list(extract_runs(path, roi, progress=(lambda r: progress(r * 0.6)) if progress else None, **kw))
    for n, (s, e, img) in enumerate(runs):
        if progress: progress(0.6 + 0.4 * n / max(1, len(runs)))
        text = ocr(img)
        if not looks_like_text(text): continue
        if cues and fuzz.ratio(_norm(cues[-1].text), _norm(text)) >= sim and s - cues[-1].end < 1.5:
            cues[-1].end = e                       # same subtitle continues (flicker / fade)
        else:
            cues.append(Cue(s, e, text))
    return cues
