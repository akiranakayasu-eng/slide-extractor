"""OCR engines (all local). get_engine('vision'|'rapid'|'tesseract'|'auto') -> callable(bgr)->str"""
import cv2, numpy as np

_CJK = r"\u3000-\u30ff\u3400-\u9fff\uff00-\uffef"

def _tesseract(lang="jpn+eng"):
    import pytesseract, re
    def run(img):
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        if g.mean() < 128: g = 255 - g           # tesseract prefers dark text on light
        g = cv2.resize(g, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        g = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
        t = pytesseract.image_to_string(g, lang=lang, config="--psm 7").strip()
        return re.sub(rf"(?<=[{_CJK}])\s+(?=[{_CJK}])", "", t)   # no spaces between Japanese characters
    return run

def _rapid():
    from rapidocr_onnxruntime import RapidOCR
    eng = RapidOCR()
    def run(img):
        res, _ = eng(img)
        if not res: return ""
        res = sorted(res, key=lambda r: (round(r[0][0][1] / 20), r[0][0][0]))   # top-to-bottom, left-to-right
        return " ".join(r[1] for r in res).strip()
    return run

def _vision():
    from ocrmac import ocrmac          # macOS only (Apple Vision); Intel and Apple Silicon
    from PIL import Image
    def run(img):
        im = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        r = ocrmac.OCR(im, recognition_level="accurate", language_preference=["ja-JP", "en-US"]).recognize()
        return " ".join(t[0] for t in sorted(r, key=lambda t: (-t[2][1], t[2][0]))).strip()
    return run

ENGINES = {"vision": _vision, "rapid": _rapid, "tesseract": _tesseract}

def get_engine(name="auto"):
    if name == "auto":
        for n in ("vision", "tesseract"):      # rapid's bundled model is Chinese/English: poor on kana
            try: return n, ENGINES[n]()
            except Exception: continue
        raise RuntimeError("no OCR engine available")
    return name, ENGINES[name]()
