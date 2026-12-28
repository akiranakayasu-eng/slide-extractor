"""python3 tests/test_synthetic.py  -> builds a synthetic video, checks slide times."""
import subprocess, sys, tempfile, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from slidex.detect import detect_slides
d = tempfile.mkdtemp(); v = os.path.join(d, "syn.mp4")
subprocess.check_call([sys.executable, os.path.join(os.path.dirname(__file__), "make_synthetic.py"), v], stdout=subprocess.DEVNULL)
got = [round(s.time) for s in detect_slides(v, (0, 0, 0.8, 0.88))]
want = [0, 7, 13, 19, 25]
assert all(abs(a - b) <= 1 for a, b in zip(got, want)) and len(got) == len(want), (got, want)
print("OK", got)
