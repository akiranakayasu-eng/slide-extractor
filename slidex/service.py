"""JSON-lines engine service. The UI (nodebase app, TypeScript) spawns `python -m slidex.service`
and talks to it over stdin/stdout. One JSON object per line; nothing leaves the machine.

Requests  (stdin):  {"id": 1, "cmd": "info"|"detect"|"export"|"frame"|"cancel", ...}
Events    (stdout): {"id": 1, "event": "progress", "stage": "slides"|"subtitles", "ratio": 0..1}
                    {"id": 1, "event": "done", "result": {...}}  |  {"id": 1, "event": "error", "message": "..."}
Slides and cues are kept in the service by id so the UI can delete / add / edit before export.
"""
import json, os, sys, threading, tempfile, base64
import cv2

from .detect import detect_slides, Params, video_info, Slide
from .export import save_png, save_index, save_subtitles, save_pdf, save_markdown
from .subtitles import transcribe, Cue

STATE = {"slides": [], "cues": [], "video": None, "cancel": False}
OUT_LOCK = threading.Lock()


def emit(obj):
    with OUT_LOCK:
        sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n"); sys.stdout.flush()


def thumb_b64(frame, w=240):
    h = int(frame.shape[0] * w / frame.shape[1])
    ok, buf = cv2.imencode(".jpg", cv2.resize(frame, (w, h), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 80])
    return "data:image/jpeg;base64," + base64.b64encode(buf).decode()


def slide_json(i, s):
    return {"index": i, "time": s.time, "thumb": thumb_b64(s.frame)}


def cmd_info(req):
    STATE["video"] = req["path"]
    from .autoroi import find_subtitle_band
    info = video_info(req["path"])
    band = find_subtitle_band(req["path"]) if req.get("auto_band", True) else None
    return {**info, "subtitle_band": band}


def cmd_frame(req):
    cap = cv2.VideoCapture(req.get("path") or STATE["video"])
    cap.set(cv2.CAP_PROP_POS_MSEC, req["time"] * 1000); ok, f = cap.read(); cap.release()
    if not ok: raise IOError("cannot read frame")
    return {"time": req["time"], "image": thumb_b64(f, req.get("width", 960))}


def cmd_detect(req, rid):
    path = req["path"]; STATE["video"] = path; STATE["cancel"] = False
    roi = tuple(req["roi"]) if req.get("roi") else None
    band = tuple(req["subtitle_band"]) if req.get("subtitle_band") else None   # (y0, y1) fractions
    params = Params(min_change=req.get("sensitivity", Params.min_change))
    with_subs = bool(req.get("subtitles", True)) and band is not None
    if band and roi is None:
        roi = (0.0, 0.0, 1.0, max(0.1, band[0] - 0.01))
    wspan = 0.5 if with_subs else 1.0
    slides = detect_slides(path, roi, params, cancel=lambda: STATE["cancel"],
                           progress=lambda r: emit({"id": rid, "event": "progress", "stage": "slides", "ratio": r * wspan}))
    STATE["slides"] = slides; STATE["cues"] = []
    emit({"id": rid, "event": "slides", "slides": [slide_json(i, s) for i, s in enumerate(slides)]})
    if with_subs and not STATE["cancel"]:
        from .ocr import get_engine
        name, ocr = get_engine(req.get("ocr", "auto"))
        cues = transcribe(path, (0.0, band[0], 1.0, band[1] - band[0]), ocr,
                          progress=lambda r: emit({"id": rid, "event": "progress", "stage": "subtitles", "ratio": 0.5 + r * 0.5}))
        STATE["cues"] = cues
        emit({"id": rid, "event": "cues", "ocr": name, "cues": [{"index": i, "start": c.start, "end": c.end, "text": c.text} for i, c in enumerate(cues)]})
    return {"slides": len(STATE["slides"]), "cues": len(STATE["cues"]), "cancelled": STATE["cancel"]}


def cmd_edit(req):
    """Edit results before export: delete_slides[], add_slide_at (seconds), delete_cues[], set_cue{index,text}."""
    for i in sorted(req.get("delete_slides", []), reverse=True): del STATE["slides"][i]
    if "add_slide_at" in req:
        cap = cv2.VideoCapture(STATE["video"]); cap.set(cv2.CAP_PROP_POS_MSEC, req["add_slide_at"] * 1000)
        ok, f = cap.read(); cap.release()
        if ok: STATE["slides"].append(Slide(0, req["add_slide_at"], f)); STATE["slides"].sort(key=lambda s: s.time)
    for i in sorted(req.get("delete_cues", []), reverse=True): del STATE["cues"][i]
    if "set_cue" in req: STATE["cues"][req["set_cue"]["index"]].text = req["set_cue"]["text"]
    return {"slides": [slide_json(i, s) for i, s in enumerate(STATE["slides"])],
            "cues": [{"index": i, "start": c.start, "end": c.end, "text": c.text} for i, c in enumerate(STATE["cues"])]}


def cmd_export(req):
    out = req["out"]; os.makedirs(out, exist_ok=True)
    slides, cues = STATE["slides"], STATE["cues"]
    for i, s in enumerate(slides, 1): s.index = i
    paths = save_png(slides, out); save_index(slides, paths, out)
    files = ["slide_*.png", "slides.csv"]
    if req.get("pdf", True) and slides: save_pdf(paths, os.path.join(out, "slides.pdf")); files.append("slides.pdf")
    if cues: save_subtitles(cues, out); files += ["subtitles.txt", "subtitles.csv", "subtitles.srt"]
    if req.get("markdown", True): save_markdown(slides, paths, cues, os.path.join(out, "slides.md")); files.append("slides.md")
    return {"out": out, "slides": len(slides), "cues": len(cues), "files": files}


def handle(req):
    rid = req.get("id")
    try:
        c = req["cmd"]
        if c == "cancel": STATE["cancel"] = True; return
        result = {"info": cmd_info, "frame": cmd_frame, "edit": cmd_edit, "export": cmd_export}.get(c)
        result = result(req) if result else (cmd_detect(req, rid) if c == "detect" else (_ for _ in ()).throw(ValueError(f"unknown cmd {c}")))
        emit({"id": rid, "event": "done", "result": result})
    except Exception as e:
        emit({"id": rid, "event": "error", "message": f"{type(e).__name__}: {e}"})


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line: continue
        req = json.loads(line)
        if req.get("cmd") == "cancel": STATE["cancel"] = True; continue
        threading.Thread(target=handle, args=(req,), daemon=True).start()   # so "cancel" can arrive during detect


if __name__ == "__main__":
    main()
