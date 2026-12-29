import sys, os, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import numpy as np
from slidex.detect import Slide
from slidex.subtitles import Cue, looks_like_text
from slidex.export import save_png, save_pdf, save_subtitles, save_markdown
d = tempfile.mkdtemp()
sl = [Slide(i, t, np.full((72, 128, 3), 40 * i, np.uint8)) for i, t in ((1, 0.0), (2, 5.0))]
cues = [Cue(1.0, 3.2, "こんにちは Hello"), Cue(6.0, 8.0, "二枚目")]
p = save_png(sl, d); save_pdf(p, d + "/s.pdf"); save_subtitles(cues, d); save_markdown(sl, p, cues, d + "/s.md")
srt = open(d + "/subtitles.srt", encoding="utf-8").read()
assert "00:00:01,000 --> 00:00:03,200" in srt and "二枚目" in srt
md = open(d + "/s.md", encoding="utf-8").read(); assert md.index("こんにちは") < md.index("slide 2") < md.index("二枚目")
assert open(d + "/s.pdf", "rb").read(4) == b"%PDF"
assert looks_like_text("光を映す") and not looks_like_text("ee") and not looks_like_text("n .   e 8   =    '  e ft")
print("OK")
