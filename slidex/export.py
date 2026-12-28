import os, cv2
from .detect import Slide

def fmt(t: float) -> str:
    m, s = divmod(t, 60); h, m = divmod(int(m), 60)
    return f"{h:02d}:{m:02d}:{s:06.3f}"

def save_png(slides: list[Slide], outdir: str, stem: str = "slide") -> list[str]:
    os.makedirs(outdir, exist_ok=True)
    paths = []
    for i, s in enumerate(slides, 1):
        p = os.path.join(outdir, f"{stem}_{i:03d}.png")
        cv2.imwrite(p, s.frame)  # full-resolution, lossless
        paths.append(p)
    return paths

def save_index(slides: list[Slide], paths: list[str], outdir: str):
    with open(os.path.join(outdir, "slides.csv"), "w", encoding="utf-8") as f:
        f.write("no,time_sec,timecode,file\n")
        for i, (s, p) in enumerate(zip(slides, paths), 1):
            f.write(f"{i},{s.time:.3f},{fmt(s.time)},{os.path.basename(p)}\n")
