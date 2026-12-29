"""PySide6 GUI skeleton: drop a video, drag the detection area, detect, review thumbnails, export PNG."""
import sys, os
import cv2
from PySide6.QtCore import Qt, QThread, Signal, QRect, QPoint, QSize
from PySide6.QtGui import QImage, QPixmap, QPainter, QColor, QPen, QIcon
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QSlider, QPushButton, QListWidget,
                               QListWidgetItem, QVBoxLayout, QHBoxLayout, QFileDialog, QDoubleSpinBox, QProgressBar)
from .detect import detect_slides, Params, video_info
from .export import save_png, save_index, fmt


def to_qimage(bgr):
    h, w = bgr.shape[:2]
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    return QImage(rgb.data, w, h, 3 * w, QImage.Format_RGB888).copy()


class Preview(QLabel):
    """Shows a frame; drag with the mouse to set the detection area (fractions of the frame)."""
    roi_changed = Signal(object)

    def __init__(self):
        super().__init__("動画をここにドロップ / Drop a video here")
        self.setAlignment(Qt.AlignCenter); self.setMinimumSize(640, 360)
        self.setStyleSheet("background:#222;color:#ccc"); self.img = None
        self.roi = None; self._start = None

    def set_frame(self, bgr):
        self.img = to_qimage(bgr); self.update_view()

    def _rect(self):
        if not self.img: return QRect()
        s = self.img.size().scaled(self.size(), Qt.KeepAspectRatio)
        return QRect((self.width() - s.width()) // 2, (self.height() - s.height()) // 2, s.width(), s.height())

    def update_view(self):
        if not self.img: return
        r = self._rect(); pm = QPixmap.fromImage(self.img).scaled(r.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        if self.roi:
            p = QPainter(pm); x, y, w, h = self.roi
            box = QRect(int(x * pm.width()), int(y * pm.height()), int(w * pm.width()), int(h * pm.height()))
            p.fillRect(pm.rect(), QColor(0, 0, 0, 110)); p.drawPixmap(box, pm, box)
            p.setPen(QPen(QColor("#00e0ff"), 2)); p.drawRect(box); p.end()
        self.setPixmap(pm)

    def resizeEvent(self, e): self.update_view()

    def _frac(self, pos):
        r = self._rect()
        return (min(max((pos.x() - r.x()) / max(1, r.width()), 0), 1), min(max((pos.y() - r.y()) / max(1, r.height()), 0), 1))

    def mousePressEvent(self, e):
        if self.img: self._start = self._frac(e.position().toPoint())

    def mouseMoveEvent(self, e):
        if self._start:
            a, b = self._start, self._frac(e.position().toPoint())
            self.roi = (min(a[0], b[0]), min(a[1], b[1]), abs(a[0] - b[0]), abs(a[1] - b[1])); self.update_view()

    def mouseReleaseEvent(self, e):
        self._start = None
        if self.roi and (self.roi[2] < 0.05 or self.roi[3] < 0.05): self.roi = None; self.update_view()
        self.roi_changed.emit(self.roi)


class Worker(QThread):
    progress = Signal(int); done = Signal(list)
    def __init__(self, path, roi, params): super().__init__(); self.a = (path, roi, params); self._stop = False
    def run(self): self.done.emit(detect_slides(*self.a, progress=lambda r: self.progress.emit(int(r * 100)), cancel=lambda: self._stop))


class Main(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("slidex"); self.setAcceptDrops(True)
        self.path = None; self.info = None; self.slides = []; self.cap = None
        self.preview = Preview(); self.seek = QSlider(Qt.Horizontal); self.seek.valueChanged.connect(self.show_at)
        self.sens = QDoubleSpinBox(); self.sens.setDecimals(3); self.sens.setRange(0.001, 0.5); self.sens.setSingleStep(0.002); self.sens.setValue(Params.min_change)
        self.run_btn = QPushButton("検出 / Detect"); self.run_btn.clicked.connect(self.run)
        self.exp_btn = QPushButton("PNG書き出し / Export PNG"); self.exp_btn.clicked.connect(self.export)
        self.del_btn = QPushButton("削除 / Delete"); self.del_btn.clicked.connect(self.delete_sel)
        self.add_btn = QPushButton("今の位置を追加 / Add current frame"); self.add_btn.clicked.connect(self.add_current)
        self.sub_btn = QPushButton("字幕を文字起こし / Transcribe subtitles"); self.sub_btn.clicked.connect(self.transcribe_subs)
        self.cues = []
        self.bar = QProgressBar()
        self.list = QListWidget(); self.list.setViewMode(QListWidget.IconMode); self.list.setIconSize(QSize(200, 112))
        self.list.setResizeMode(QListWidget.Adjust); self.list.setMovement(QListWidget.Static); self.list.setSelectionMode(QListWidget.ExtendedSelection)
        self.list.itemDoubleClicked.connect(self.jump)
        row = QHBoxLayout()
        for w in (QLabel("感度 / Sensitivity"), self.sens, self.run_btn, self.add_btn, self.del_btn, self.sub_btn, self.exp_btn): row.addWidget(w)
        lay = QVBoxLayout(); lay.addWidget(self.preview, 3); lay.addWidget(self.seek); lay.addLayout(row); lay.addWidget(self.bar); lay.addWidget(self.list, 2)
        c = QWidget(); c.setLayout(lay); self.setCentralWidget(c); self.resize(1000, 900)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls(): e.acceptProposedAction()
    def dropEvent(self, e): self.load(e.mimeData().urls()[0].toLocalFile())

    def load(self, path):
        self.path = path; self.info = video_info(path); self.cap = cv2.VideoCapture(path)
        self.slides = []; self.list.clear(); self.preview.roi = None
        self.seek.setRange(0, max(0, self.info["frames"] - 1)); self.seek.setValue(0); self.show_at(0)
        self.setWindowTitle(f"slidex — {os.path.basename(path)}")

    def show_at(self, n):
        if not self.cap: return
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, n); ok, f = self.cap.read()
        if ok: self.preview.set_frame(f)

    def run(self):
        if not self.path: return
        roi = self.preview.roi
        if roi is None:                                   # nothing dragged: exclude an auto-detected subtitle band
            from .autoroi import find_subtitle_band
            band = find_subtitle_band(self.path)
            if band: roi = (0.0, 0.0, 1.0, max(0.1, band[0] - 0.01))
        self.run_btn.setEnabled(False)
        self.w = Worker(self.path, roi, Params(min_change=self.sens.value()))
        self.w.progress.connect(self.bar.setValue); self.w.done.connect(self.finished); self.w.start()

    def finished(self, slides):
        self.slides = slides; self.run_btn.setEnabled(True); self.bar.setValue(100); self.refresh()

    def refresh(self):
        self.list.clear()
        for s in self.slides:
            it = QListWidgetItem(QIcon(QPixmap.fromImage(to_qimage(s.frame)).scaled(200, 112, Qt.KeepAspectRatio, Qt.SmoothTransformation)), fmt(s.time)[:-4])
            it.setData(Qt.UserRole, s); self.list.addItem(it)

    def delete_sel(self):
        gone = {id(i.data(Qt.UserRole)) for i in self.list.selectedItems()}
        self.slides = [s for s in self.slides if id(s) not in gone]; self.refresh()

    def add_current(self):
        if not self.cap: return
        from .detect import Slide
        n = self.seek.value(); self.cap.set(cv2.CAP_PROP_POS_FRAMES, n); ok, f = self.cap.read()
        if ok:
            self.slides.append(Slide(0, n / self.info["fps"], f)); self.slides.sort(key=lambda s: s.time); self.refresh()

    def jump(self, item): self.seek.setValue(int(item.data(Qt.UserRole).time * self.info["fps"]))

    def transcribe_subs(self):
        """Subtitle area = the dragged area is the SLIDE area; the subtitle band is auto-detected (bottom strip)."""
        from .autoroi import find_subtitle_band
        from .subtitles import transcribe
        from .ocr import get_engine
        band = find_subtitle_band(self.path) if self.path else None
        if not band: self.setWindowTitle("slidex — subtitle band not found"); return
        _, ocr = get_engine("auto")
        self.cues = transcribe(self.path, (0.0, band[0], 1.0, band[1] - band[0]), ocr)
        self.setWindowTitle(f"slidex — {len(self.cues)} subtitle cues")

    def export(self):
        d = QFileDialog.getExistingDirectory(self, "Export folder")
        if not d: return
        from .export import save_subtitles, save_pdf, save_markdown
        paths = save_png(self.slides, d); save_index(self.slides, paths, d)
        if self.slides: save_pdf(paths, os.path.join(d, "slides.pdf"))
        if self.cues: save_subtitles(self.cues, d)
        save_markdown(self.slides, paths, self.cues, os.path.join(d, "slides.md"))


def main():
    app = QApplication(sys.argv); w = Main(); w.show()
    if len(sys.argv) > 1: w.load(sys.argv[1])
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
