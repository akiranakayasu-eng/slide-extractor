"""Make a synthetic presentation video with known slide changes."""
import cv2, numpy as np, sys
W, H, FPS = 1280, 720, 10
rng = np.random.default_rng(0)
def slide(k, bullets):
    img = np.full((H, W, 3), 255, np.uint8)
    bg = [(255,255,255),(230,240,255),(40,40,60),(255,240,220),(220,255,230),(255,255,255)][k % 6]
    img[:] = bg
    col = (0,0,0) if k != 2 else (255,255,255)
    cv2.putText(img, f"Slide {k+1}", (60,110), cv2.FONT_HERSHEY_SIMPLEX, 2.5, col, 5)
    cv2.rectangle(img, (700, 150+30*k), (1150, 450), (60+30*k, 90, 200-20*k), -1)
    for b in range(bullets):
        cv2.putText(img, f"- point {b+1} about topic {k+1}", (80, 220+70*b), cv2.FONT_HERSHEY_SIMPLEX, 1.4, col, 3)
    return img
def overlay(img, t, sub):
    img = img.copy()
    cv2.rectangle(img, (0, 640), (W, H), (0,0,0), -1)
    cv2.putText(img, sub, (40, 690), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (255,255,255), 3)
    cam = rng.integers(0, 255, (160, 200, 3), dtype=np.uint8)  # noisy "speaker" picture
    img[470:630, 1060:1260] = cam
    return img
# (slide index, seconds, bullets-per-quarter timeline)
plan = [(0,6),(1,6),(2,6),(3,6),(4,6),(1,6)]   # last one repeats slide 2 -> duplicate
truth = []; frames = []; t = 0.0; prev = None
for n,(k,sec) in enumerate(plan):
    target_changes = n==0 or k != plan[n-1][0]
    if n>0:  # 1 s fade
        a, b = frames_prev_last, slide(k,1)
        for i in range(10):
            frames.append(cv2.addWeighted(a, 1-(i+1)/10, b, (i+1)/10, 0))
    for i in range(int(sec*FPS) - (10 if n>0 else 0)):
        bl = 1 + int(i*3//(sec*FPS*0.7))   # bullets appear one at a time (animation)
        frames.append(slide(k, min(bl,3)))
    frames_prev_last = frames[-1]
    truth.append(round(len(frames)/FPS - sec + (1 if n>0 else 0),1))
out = []
for i,f in enumerate(frames):
    sub = f"Subtitle number {i//20} spoken here"
    out.append(overlay(f, i/FPS, sub))
vw = cv2.VideoWriter(sys.argv[1], cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W,H))
for f in out: vw.write(f)
vw.release()
print("slide start times (s):", truth, "-> expected unique slides: 5 (6th duplicates slide 2)")
