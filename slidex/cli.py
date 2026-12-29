import argparse, sys
from .detect import detect_slides, Params, video_info
from .export import save_png, save_index

def main(argv=None):
    ap = argparse.ArgumentParser(prog="slidex", description="Extract slides from a presentation video (local only).")
    ap.add_argument("video"); ap.add_argument("-o", "--out", default="slides_out")
    ap.add_argument("--roi", help="detection area as x,y,w,h fractions 0-1, e.g. 0,0,1,0.85")
    ap.add_argument("--sensitivity", type=float, default=Params.min_change,
                    help="fraction of area that must change (lower = more sensitive), default %(default)s")
    ap.add_argument("--fps", type=float, default=Params.sample_fps, help="sampling rate")
    ap.add_argument("--auto-subtitle", action="store_true", help="find the subtitle band, exclude it from slide detection and transcribe it")
    ap.add_argument("--subtitle-roi", help="subtitle area x,y,w,h (fractions); implies transcription")
    ap.add_argument("--ocr", default="auto", choices=["auto", "vision", "tesseract", "rapid"])
    ap.add_argument("--pdf", action="store_true"); ap.add_argument("--markdown", action="store_true")
    a = ap.parse_args(argv)
    roi = tuple(float(v) for v in a.roi.split(",")) if a.roi else None
    sub_roi = tuple(float(v) for v in a.subtitle_roi.split(",")) if a.subtitle_roi else None
    if a.auto_subtitle and not sub_roi:
        from .autoroi import find_subtitle_band
        band = find_subtitle_band(a.video)
        if band: sub_roi = (0.0, band[0], 1.0, band[1] - band[0]); print(f"subtitle band: y {band[0]:.3f}-{band[1]:.3f}", file=sys.stderr)
        else: print("no subtitle band found", file=sys.stderr)
    if sub_roi and roi is None: roi = (0.0, 0.0, 1.0, max(0.1, sub_roi[1] - 0.01))
    p = Params(min_change=a.sensitivity, sample_fps=a.fps)
    info = video_info(a.video)
    print(f"{info['width']}x{info['height']} {info['fps']:.2f}fps {info['duration']:.1f}s", file=sys.stderr)
    slides = detect_slides(a.video, roi, p, progress=lambda r: print(f"\r{r*100:3.0f}%", end="", file=sys.stderr))
    paths = save_png(slides, a.out); save_index(slides, paths, a.out)
    print(f"\n{len(slides)} slides -> {a.out}")
    cues = []
    if sub_roi:
        from .subtitles import transcribe
        from .ocr import get_engine
        from .export import save_subtitles
        name, ocr = get_engine(a.ocr); print(f"OCR engine: {name}", file=sys.stderr)
        cues = transcribe(a.video, sub_roi, ocr); save_subtitles(cues, a.out); print(f"{len(cues)} subtitle cues -> {a.out}")
    if a.pdf:
        from .export import save_pdf; save_pdf(paths, f"{a.out}/slides.pdf")
    if a.markdown:
        from .export import save_markdown; save_markdown(slides, paths, cues, f"{a.out}/slides.md")
if __name__ == "__main__":
    main()
