# 技術構成と実装計画 / Tech stack and plan

## 既存ライブラリの調査結果（私の知識に基づく。導入時に最新を要確認）
| 用途 | 候補 | 判断 |
|---|---|---|
| 切り替わり検出 | PySceneDetect（カット検出向き。フェード・スライドのアニメには不向き） / OpenCV 自前 | **OpenCV 自前**（ROI・安定フレーム・アニメ統合が要るため） |
| 動画読み込み | OpenCV VideoCapture / PyAV / FFmpeg | MVP は OpenCV。シーク・区間書き出しは FFmpeg |
| GUI | PySide6 (Qt) | **PySide6**（D&D、動画プレビュー、ROI 描画、サムネイル一覧） |
| PDF | img2pdf（再圧縮なし）/ Pillow | img2pdf |
| OCR（日本語） | Apple Vision（`ocrmac`、macOS 専用）/ Tesseract jpn / RapidOCR(PaddleOCR 系 ONNX) / EasyOCR / manga-ocr | **比較実験して決める**。本命: Apple Vision（Intel/Apple Silicon 両対応、OS 内蔵、通信なし）、代替: RapidOCR |
| 字幕の重複除去 | rapidfuzz 等 | 文字列類似度で連続同一字幕を統合 |

## OCR 選定の方法（段階 3 の最初）
実際の発表動画から字幕帯を切り出し 100〜200 枚の正解付きで、文字誤り率(CER)・1 枚あたり秒数・日英混在を、Apple Vision / Tesseract / RapidOCR で比較。外部 API は使わない。

## 段階
1. **MVP（実装済み）**: 読み込み、検出（ROI・感度・安定フレーム・アニメ統合・重複除外）、PNG と slides.csv。
2. 実動画での精度検証 → しきい値調整（検出漏れ・過検出の一覧を作る）。
3. GUI（PySide6）: D&D、プレビュー、ROI 指定、サムネイル、削除・手動追加・該当箇所へジャンプ。
4. 字幕 OCR: 字幕領域指定、日英、変化検出（スライドと独立に字幕だけを時系列で拾う）、重複統合、TXT/CSV/SRT。
5. PDF、Markdown、`.app` 化（PyInstaller、universal2 か 2 アーキ別）。
