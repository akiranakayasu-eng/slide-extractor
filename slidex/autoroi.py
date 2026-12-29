"""Guess the subtitle band: bottom rows whose pixels change far more often than the slide above."""
import cv2, numpy as np

def find_subtitle_band(path: str, samples: int = 400, work_h: int = 180):
    """Return (y0, y1) as fractions of frame height, or None."""
    cap = cv2.VideoCapture(path)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); fps = cap.get(cv2.CAP_PROP_FPS) or 30
    idxs = np.linspace(0, max(0, n - 2), min(samples, n)).astype(int)
    prev = None; rate = None; pairs = 0
    for i in idxs:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(i)); ok, f = cap.read()
        if not ok: continue
        g = cv2.GaussianBlur(cv2.cvtColor(cv2.resize(f, (320, work_h)), cv2.COLOR_BGR2GRAY), (3, 3), 0)
        if prev is not None:
            ch = (cv2.absdiff(g, prev) > 28).mean(axis=1)       # per-row changed fraction
            rate = (ch > 0.01).astype(float) if rate is None else rate + (ch > 0.01)
            pairs += 1
        prev = g
    cap.release()
    if rate is None or pairs < 20: return None
    r = rate / pairs                      # share of sample pairs in which the row changed
    lo = int(work_h * 0.65)
    quiet = r < 0.015
    best = None
    y = work_h - 1
    # walk up from the bottom: find the lowest quiet gap (>=3 rows) that has activity below it
    while y >= lo:
        if quiet[y]:
            y1 = y
            while y >= lo and quiet[y]: y -= 1
            gap = (y + 1, y1)
            if gap[1] - gap[0] + 1 >= 3 and (r[gap[1] + 1:] > 0.03).any() and gap[1] < work_h - 4:
                best = gap; break
        else:
            y -= 1
    if best is None: return None
    return (best[1] + 1 - 1) / work_h, 1.0
