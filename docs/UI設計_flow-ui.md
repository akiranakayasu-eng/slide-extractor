# UI 設計 v0 / UI design v0 (nodebase app)

[日本語](#日本語) | [English](#english)

## 日本語
決定（2026-12-29 Akira さん・ルール 8）: UI は nodebase（TypeScript）で作り、Python の `slidex`（検出・OCR・書き出し）は裏方にする。通信は `python -m slidex.service`（標準入出力の JSON 1 行形式、`slidex/service.py`、試験 `tests/test_service.py`）。

### 画面（フロー型・手順が上から下へ）
1. **動画を開く**: ドロップ。字幕帯を自動検出して、プレビューに橙の帯で表示。
2. **範囲を決める**: プレビュー上をドラッグ＝スライド検出の範囲（字幕・人物を外す）。書き出す画像は常に画面全体。
3. **検出する**: ☑ 字幕も文字起こしする（既定オン。検出と一括）。感度。進行バーは「スライド検出 → 字幕OCR」の 2 段階。中止ボタン。
4. **確認・直す**: タブ「スライド」（サムネイル、時刻、削除、今の位置を追加、ダブルクリックで該当位置へ）／「字幕」（一覧、時刻、クリックで移動、文字の手直し）。
5. **書き出す**: ラベルは中身どおりに変える。字幕あり =「画像・PDF・Markdown・字幕を書き出す」、字幕なし =「画像・PDF・Markdown を書き出す」。押す前に生成物の一覧を表示。
- 各手順の見出しの下に 1 行の説明。「検出すると何ができるか」「字幕をオフにすると何が出ないか」を明記。
- プレビュー: 再生/停止、シーク、現在時刻。

### 部品の分け方（基盤に移せるように）
アプリ固有: `slide.detect`・`slide.export` のプラグイン、`SlideGallery`・`CueTable` パネル。基盤に足すべき汎用部品（再生/停止つきプレビュー、段階つき進行バー、手順リスト）は、アプリ内で `generic/` に分けて作り、基盤側 PR で `@nodebase/ui` に移す（アプリ内に複製を残さない）。

## English
Decision (Akira, 2026-12-29, rule 8): the UI is built on nodebase (TypeScript); the Python `slidex` (detection, OCR, export) is the back end, spoken to via `python -m slidex.service` (one JSON object per line on stdin/stdout; `slidex/service.py`, test `tests/test_service.py`).

Flow, top to bottom: 1 Open video (drop; subtitle band auto-detected and shown in orange) → 2 Set the area (drag on the preview = slide-detection area; exported images are always the full frame) → 3 Detect (☑ also transcribe subtitles, on by default; sensitivity; a two-stage progress bar "slides → subtitles"; cancel) → 4 Review and fix (tabs Slides / Subtitles; thumbnails, times, delete, add current frame, jump to time, edit cue text) → 5 Export (label follows the content: "Export images, PDF, Markdown and subtitles" vs without subtitles; list of files shown before pressing). Each step has a one-line explanation of what it produces. Preview has play/pause, seek and time.

Generic parts (preview with transport, staged progress bar, step list) are built in a `generic/` folder and moved into `@nodebase/ui` through a base PR; no copy stays in the app.
