"""Slide-change detection. Single sequential pass, local only.

Algorithm (see README "How detection works"):
 1. Sample the video at `sample_fps` (default 2).
 2. Only the detection ROI is compared; it is grayscaled, downscaled, blurred.
 3. A sample is "stable" when it barely differs from the previous sample
    (so fades/transitions are skipped).
 4. A stable frame becomes a new slide when it differs from the last accepted
    slide by more than `min_change` of the ROI pixels, and is not a duplicate of an
    earlier slide.  Small local changes (bullets, cursor, blinking) stay below
    `min_change` and are ignored.
 5. The saved image is the FULL original-resolution frame (subtitles included).
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Optional
import cv2
import numpy as np

# ROI is (x, y, w, h) as fractions 0..1 of the frame.
ROI = tuple[float, float, float, float]


@dataclass
class Params:
    sample_fps: float = 2.0
    min_change: float = 0.012     # fraction of ROI pixels that must differ (sensitivity)
    pixel_thresh: int = 28        # per-pixel gray difference counted as "different"
    stable_change: float = 0.004  # frames differing less than this are "stable"
    stable_mean: float = 0.5      # ...and mean gray difference below this (catches slow fades)
    stable_samples: int = 2       # consecutive stable samples required
    dup_change: float = 0.006     # <= this vs an earlier slide => duplicate
    dedupe_all: bool = True       # compare against all earlier slides, not only the last
    work_width: int = 320
    merge_animation: bool = True  # same-slide build animations are merged, keep final state
    retain: float = 0.85          # share of old (or new) edges that must survive to call it "same slide"


@dataclass
class Slide:
    index: int
    time: float          # seconds (start of the stable run)
    frame: np.ndarray    # full-resolution BGR
    small: Optional[np.ndarray] = None


def _roi_px(roi: Optional[ROI], w: int, h: int):
    if roi is None:
        return 0, 0, w, h
    x, y, rw, rh = roi
    x0, y0 = int(round(x * w)), int(round(y * h))
    x1, y1 = int(round((x + rw) * w)), int(round((y + rh) * h))
    return max(0, x0), max(0, y0), max(x0 + 8, min(w, x1)), max(y0 + 8, min(h, y1))


def prep(frame, roi: Optional[ROI], work_width: int):
    h, w = frame.shape[:2]
    x0, y0, x1, y1 = _roi_px(roi, w, h)
    g = cv2.cvtColor(frame[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
    s = work_width / g.shape[1]
    g = cv2.resize(g, (work_width, max(8, int(g.shape[0] * s))), interpolation=cv2.INTER_AREA)
    return cv2.GaussianBlur(g, (3, 3), 0)


def diff_ratio(a, b, thresh: int) -> float:
    if a.shape != b.shape:
        b = cv2.resize(b, (a.shape[1], a.shape[0]))
    return float(np.count_nonzero(cv2.absdiff(a, b) > thresh)) / a.size


def _edges(g):
    return cv2.Canny(g, 60, 150)


def retention(a, b) -> float:
    """Share of edge pixels of `a` that are still present (±2px) in `b`."""
    ea, eb = _edges(a), _edges(b)
    n = np.count_nonzero(ea)
    if n < 30:
        return 0.0
    eb = cv2.dilate(eb, np.ones((5, 5), np.uint8))
    return float(np.count_nonzero(cv2.bitwise_and(ea, eb))) / n


def video_info(path: str):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise IOError(f"cannot open {path}")
    info = dict(fps=cap.get(cv2.CAP_PROP_FPS) or 30.0,
                frames=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
                width=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
                height=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)))
    info["duration"] = info["frames"] / info["fps"] if info["fps"] else 0
    cap.release()
    return info


def detect_slides(path: str, roi: Optional[ROI] = None, params: Params = Params(),
                  progress: Optional[Callable[[float], None]] = None,
                  cancel: Optional[Callable[[], bool]] = None) -> list[Slide]:
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise IOError(f"cannot open {path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    step = max(1, int(round(fps / params.sample_fps)))
    slides: list[Slide] = []
    refs: list[np.ndarray] = []
    prev = None
    stable = 0
    run_start = 0.0
    idx = 0
    while True:
        if not cap.grab():
            break
        if idx % step == 0:
            ok, frame = cap.retrieve()
            if not ok:
                break
            t = idx / fps
            small = prep(frame, roi, params.work_width)
            if prev is None or diff_ratio(prev, small, params.pixel_thresh) > params.stable_change \
                    or float(cv2.absdiff(prev, small).mean()) > params.stable_mean:
                stable, run_start = 0, t
            else:
                stable += 1
            prev = small
            if stable >= params.stable_samples or (not refs and prev is not None and stable >= 1):
                if not refs:
                    slides.append(Slide(1, run_start, frame.copy(), small))
                    refs.append(small)
                elif diff_ratio(refs[-1], small, params.pixel_thresh) > params.min_change:
                    if params.merge_animation:
                        if retention(refs[-1], small) >= params.retain:      # content was added
                            refs[-1] = small
                            slides[-1].frame = frame.copy(); slides[-1].small = small  # keep the completed look
                            continue_ = True
                        else:
                            continue_ = False
                        if continue_:
                            if progress: progress(idx / total)
                            idx += 1
                            continue
                    cands = refs if params.dedupe_all else refs[-1:]
                    dup = any(diff_ratio(r, small, params.pixel_thresh) <= params.dup_change for r in cands)
                    refs.append(small)  # the new look becomes the reference either way
                    if not dup:
                        slides.append(Slide(len(slides) + 1, run_start, frame.copy(), small))
                elif (params.merge_animation and slides and refs
                      and diff_ratio(refs[-1], small, params.pixel_thresh) > params.dup_change
                      and retention(refs[-1], small) >= params.retain):
                    refs[-1] = small                                  # small build step: keep the completed look
                    slides[-1].frame = frame.copy(); slides[-1].small = small
            if progress:
                progress(idx / total)
            if cancel and cancel():
                break
        idx += 1
    cap.release()
    if params.dedupe_all:  # final look of a later slide equal to an earlier one => revisit/duplicate
        keep: list[Slide] = []
        for sl in slides:
            if not any(diff_ratio(k.small, sl.small, params.pixel_thresh) <= params.dup_change for k in keep):
                keep.append(sl)
        slides = keep
    for i, sl in enumerate(slides, 1):
        sl.index = i
    return slides
