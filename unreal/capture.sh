#!/bin/bash
# Capture a still or short sequence, then end the test without leaving the GPU active.
set -euo pipefail
cd "$(dirname "$0")/.."
case "${1:-Loaf}" in
    Loaf|Motion) scene=Loaf; width=1200; height=800 ;;
    Portrait|Blink) scene=Portrait; width=840; height=900 ;;
    *) echo "Usage: $0 [Loaf|Portrait|Motion|Blink]" >&2; exit 2 ;;
esac
delay="${2:-24}"
if [[ ! "$delay" =~ ^[0-9]{1,2}$ ]] || (( 10#$delay < 1 || 10#$delay > 65 )); then
    echo "Choose a capture delay of 1 to 65 frames" >&2
    exit 2
fi
mode=("-ExecCmds=r.HighResScreenshotDelay $delay,HighResShot 1")
seconds=3
if [[ "${1:-}" == Motion || "${1:-}" == Blink ]]; then
    mode=(-DumpMovie)
    # Let the temporal history converge on subpixel hairs before the review loop.
    seconds=5
fi
exec unreal/editor.sh "/Game/Study/$scene" -game -windowed -ResX="$width" -ResY="$height" -NoSplash \
    -unattended -nosound "-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False" -stdout -FullStdOutLogOutput -benchmark -fps=24 "-benchmarkseconds=$seconds" \
    "${mode[@]}"
