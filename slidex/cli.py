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
    a = ap.parse_args(argv)
    roi = tuple(float(v) for v in a.roi.split(",")) if a.roi else None
    p = Params(min_change=a.sensitivity, sample_fps=a.fps)
    info = video_info(a.video)
    print(f"{info['width']}x{info['height']} {info['fps']:.2f}fps {info['duration']:.1f}s", file=sys.stderr)
    slides = detect_slides(a.video, roi, p, progress=lambda r: print(f"\r{r*100:3.0f}%", end="", file=sys.stderr))
    paths = save_png(slides, a.out); save_index(slides, paths, a.out)
    print(f"\n{len(slides)} slides -> {a.out}")
if __name__ == "__main__":
    main()
