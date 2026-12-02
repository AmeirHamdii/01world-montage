#!/usr/bin/env bash
# Render one talking video into three formats with Arabic captions.
# Usage: examples/render_three_formats.sh path/to/talking-video.mp4 [output-folder]
# Needs the installed venv (see INSTALL_FOR_QA.md). Speech language is Arabic; change --lang for others.
set -euo pipefail
IN="${1:?usage: $0 input-video [output-folder]}"
OUT="${2:-./out-three-formats}"
mkdir -p "$OUT"
cd "$(dirname "$0")/.."
PY="${PYTHON:-.venv/bin/python}"
# Arabic captions from speech recognition need a person to read them first (the reel stops and writes a review .srt).
# For a quick demo only: CONFIRM=1 examples/render_three_formats.sh video.mp4  (burns the machine text as is)
# Reviewed text: WORDS=fixed.words.json examples/render_three_formats.sh video.mp4
CAPS=""
[ "${CONFIRM:-}" = "1" ] && CAPS="--confirm-captions"
[ -n "${WORDS:-}" ] && CAPS="--words-json $WORDS"
for preset in tiktok square landscape; do
  echo "== $preset =="
  "$PY" -m o1montage reel "$IN" -o "$OUT/reel-$preset.mp4" --preset "$preset" --lang ar --style kufi_bold --quality draft $CAPS
  "$PY" -m o1montage verify "$OUT/reel-$preset.mp4" --audio yes || true
done
ls -l "$OUT"
