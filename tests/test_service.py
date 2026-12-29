"""python3 tests/test_service.py -> drives the JSON-lines service like the UI will."""
import json, os, subprocess, sys, tempfile
root = os.path.join(os.path.dirname(__file__), "..")
d = tempfile.mkdtemp(); v = os.path.join(d, "syn.mp4")
subprocess.check_call([sys.executable, os.path.join(root, "tests", "make_synthetic.py"), v], stdout=subprocess.DEVNULL)
p = subprocess.Popen([sys.executable, "-m", "slidex.service"], cwd=root, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
def call(req):
    p.stdin.write(json.dumps(req) + "\n"); p.stdin.flush(); ev = []
    while True:
        e = json.loads(p.stdout.readline()); ev.append(e)
        if e["event"] in ("done", "error"): return ev
info = call({"id": 1, "cmd": "info", "path": v, "auto_band": True})[-1]["result"]
assert info["width"] == 1280 and info["subtitle_band"] is not None, info
ev = call({"id": 2, "cmd": "detect", "path": v, "roi": [0, 0, 0.8, 0.88], "subtitles": False})
assert ev[-1]["event"] == "done" and ev[-1]["result"]["slides"] == 5, ev[-1]
assert any(e["event"] == "progress" for e in ev) and any(e["event"] == "slides" for e in ev)
r = call({"id": 3, "cmd": "edit", "delete_slides": [0]})[-1]["result"]; assert len(r["slides"]) == 4
out = os.path.join(d, "out")
r = call({"id": 4, "cmd": "export", "out": out})[-1]["result"]
assert r["slides"] == 4 and os.path.exists(os.path.join(out, "slides.pdf")), r
p.stdin.close(); p.wait(timeout=10); print("OK")
