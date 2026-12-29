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


def _srt_t(t: float) -> str:
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def save_subtitles(cues, outdir: str, stem: str = "subtitles"):
    import csv
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, stem + ".txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(c.text for c in cues) + "\n")
    with open(os.path.join(outdir, stem + ".csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["no", "start", "end", "text"])
        for i, c in enumerate(cues, 1): w.writerow([i, fmt(c.start), fmt(c.end), c.text])
    with open(os.path.join(outdir, stem + ".srt"), "w", encoding="utf-8") as f:
        for i, c in enumerate(cues, 1): f.write(f"{i}\n{_srt_t(c.start)} --> {_srt_t(c.end)}\n{c.text}\n\n")

def save_pdf(png_paths, out_pdf: str):
    """One page per slide, full image, no re-compression (img2pdf)."""
    import img2pdf
    with open(out_pdf, "wb") as f: f.write(img2pdf.convert(list(png_paths)))

def save_markdown(slides, png_paths, cues, out_md: str, title: str = "Slides"):
    """Each slide image followed by the subtitles spoken while it is on screen."""
    ends = [s.time for s in slides[1:]] + [float("inf")]
    lines = [f"# {title}", ""]
    for i, (s, p, e) in enumerate(zip(slides, png_paths, ends), 1):
        lines += [f"## {i}. {fmt(s.time)[:-4]}", "", f"![slide {i}]({os.path.basename(p)})", ""]
        for c in cues:
            if s.time <= c.start < e: lines.append(f"- `{fmt(c.start)[:-4]}` {c.text}")
        lines.append("")
    open(out_md, "w", encoding="utf-8").write("\n".join(lines))
