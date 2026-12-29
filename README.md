# slidex — Presentation video → slides (local only) / プレゼン動画からスライド抽出（ローカル完結）

[日本語](#日本語) | [English](#english)

## 日本語
ライセンス: MIT（`LICENSE`）。利用ライブラリは `THIRD_PARTY.md`。**動画・抽出結果は外部に送信されません**（すべてローカル処理）。学生の発表動画など第三者の動画を扱うときは、各自で本人の同意・大学の規則を確認してください。
**対象OS: macOS 専用（Intel / Apple Silicon）。ウェブ版・Windows 版はありません。**

**状態: 実験版（0.2.0）。** 動画の読み込み、スライド切り替わり検出、字幕OCR、PNG・PDF・SRT/CSV/TXT・Markdown 書き出し、GUI（骨組み）が入っています。実際の発表動画1本での確認のみで、Mac実機での試験はこれからです。計画は `PLAN.md`。動画も抽出データも外部へ送りません。

### インストール（macOS, Intel / Apple Silicon 共通）
```
bash setup.sh   # 初回だけ。venv 作成・ライブラリ・Tesseract
bash run.sh     # GUI を起動
```
`pip` というコマンドが無くても動きます（`python3 -m pip` を使います）。
FFmpeg は MVP では不要です（OpenCV が MP4 を読みます）。OCR・動画の区間書き出しを足す段階で `brew install ffmpeg` を使います。

### 使い方
```
python3 -m slidex.cli talk.mp4 -o out --roi 0,0,0.8,0.88 --sensitivity 0.012
```
- `--roi x,y,w,h`: 検出対象の範囲（画面に対する 0〜1 の割合）。字幕帯・話者映像を除外。書き出す画像は常に画面全体。
- `--sensitivity`: 画面のうち変化した割合がこの値を超えたら新スライド。小さいほど敏感（既定 0.012）。
- `out/slide_001.png …` と `out/slides.csv`（番号・時刻・ファイル）を出力。

GUI（骨組み）: `python3 -m slidex.gui [talk.mp4]` — ドロップで読み込み、プレビュー上をドラッグして検出範囲を指定、感度、検出、サムネイル（ダブルクリックで該当位置へ）、削除、現在位置の手動追加、PNG書き出し。

### 字幕・書き出し（第2段階）
```
python3 -m slidex.cli talk.mp4 -o out --auto-subtitle --pdf --markdown
```
`--auto-subtitle` は画面下の字幕帯を自動で探し、スライド検出から外して OCR します（`--subtitle-roi x,y,w,h` で手動指定）。出力: `slide_NNN.png`, `slides.csv`, `slides.pdf`, `slides.md`, `subtitles.txt/.csv/.srt`。連続する同一字幕は 1 件にまとめます。
OCR は `--ocr auto|vision|tesseract`。`vision`（Apple Vision, `pip install ocrmac`）が Mac では最優先、無ければ Tesseract（`brew install tesseract tesseract-lang`）。実測（日本語字幕6行・CER）: Tesseract 3倍拡大+二値化 2.8%、RapidOCR 既定モデル 54%（中国語モデルでかな不可）。Apple Vision は Mac で未測定。

### 検出の仕組み
2 fps で検出範囲だけを比較 → 連続 2 サンプルが静止して初めて採用（フェード途中を除外）→ 直前のスライドから十分変化し、過去のスライドと重複しないものを採用 → 同じスライドに項目が足されるだけの変化は同一スライドとして統合し、完成した状態の画面を保存。

### テスト
`python3 tests/test_synthetic.py`（合成動画：フェード・箇条書きアニメ・字幕・ノイズ映像つき）。**実際の発表動画での精度検証はこれから**です。

## English
License: MIT (`LICENSE`); dependencies in `THIRD_PARTY.md`. **Videos and results never leave your machine** (all processing is local). When using other people's videos (e.g. student presentations), check consent and your institution's rules yourself.
**Platform: macOS only (Intel / Apple Silicon). No web or Windows version.**

**Status: experimental (0.2.0)** — slide-change detection, subtitle OCR, export (PNG, PDF, SRT/CSV/TXT, Markdown) and a GUI skeleton. Checked on one real talk video only; Mac testing is still pending (see `PLAN.md`). Nothing leaves your machine.

Install: `bash setup.sh` once (creates a venv, installs dependencies and Tesseract; no bare `pip` needed), then `bash run.sh` for the GUI (macOS Intel/Apple Silicon). Run: `python3 -m slidex.cli talk.mp4 -o out --roi 0,0,0.8,0.88`. `--roi` excludes subtitle bars / speaker video from detection only; exported PNGs are always the whole frame. `--sensitivity` is the fraction of the area that must change (lower = more sensitive). Output: `slide_NNN.png` and `slides.csv`.

GUI skeleton: `python3 -m slidex.gui [talk.mp4]` (drop, drag the detection area, detect, thumbnails, delete, add frame, export PNG).

Subtitles: `--auto-subtitle` finds the subtitle band, excludes it from slide detection and OCRs it; `--pdf`, `--markdown`; OCR `--ocr auto|vision|tesseract` (Apple Vision via `ocrmac` preferred on Mac; Tesseract fallback: `brew install tesseract tesseract-lang`). Measured on 6 Japanese subtitle lines: Tesseract 3x+Otsu CER 2.8%; RapidOCR default model 54% (Chinese model). Apple Vision not yet measured.

Verified so far only on a synthetic video (`tests/test_synthetic.py`); validation on real talks is the next step.
