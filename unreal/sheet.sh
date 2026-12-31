#!/bin/bash
# sheet.sh NAME [columns rows every]: contact sheet and mp4 of a filmed test.
set -euo pipefail
cd "$(dirname "$0")/../build/ue"
n="$1"; c="${2:-3}"; r="${3:-3}"; e="${4:-12}"
ffmpeg -v error -y -framerate 30 -pattern_type glob -i "frames/$n/*.png" -vf scale=1680:-2:flags=area -pix_fmt yuv420p -crf 17 "$n.mp4" &
ffmpeg -v error -y -pattern_type glob -i "frames/$n/*.png" -vf "select=not(mod(n\,$e)),scale=640:-1,tile=${c}x$r" -frames:v 1 -update 1 "$n.jpg" & wait
