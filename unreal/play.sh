#!/bin/bash
# play.sh                       play him: WASD, mouse, Shift hurries, wheel zooms
# play.sh test NAME SECONDS "seconds,forward,right,hurry/..." [extra flags]
#                               film a scripted walk at 30 fps into build/ue/NAME.mp4
#                               A fifth part is a word to act on: sit, wash, jump, poke:tail4, pet:head
#                               WIDE=1120 HIGH=700 before the command films it smaller
# play.sh film [NAME] [flags]   one unbroken take (walk, run, jump up, sit, wash, stretch, loaf) into build/ue/NAME.mp4
#                               TAKE="..." changes what he does; `film dry` only works out the numbers. See unreal/film.py
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "${1:-}" == film ]]; then shift; exec python3 unreal/film.py "$@"; fi
if [[ "${1:-}" != test ]]; then exec unreal/editor.sh /Game/Stripes/Room -game -windowed -ResX=2880 -ResY=1800 -NoSplash "$@"; fi
if [[ "$2" == speed ]]; then    # play.sh test speed: real-time frame rate at full window size
    unreal/editor.sh /Game/Stripes/Room -game -windowed -ResX=2880 -ResY=1800 -ForceRes -NoSplash -unattended -nosound -stdout -FullStdOutLogOutput "-Drive=1,0,0,0/4,1,0,0/3,0,1,0/3,1,0,1" -Quit=12 > build/ue/speed.log 2>&1 || true
    grep -E "STRIPES .*frames|Fatal|out of memory" build/ue/speed.log | cut -c30-; exit
fi
if [[ "$2" == dry ]]; then      # play.sh test dry NAME SECONDS "drive" [flags]: the numbers only, no picture, much faster than real time
    name="$3"; seconds="$4"; drive="$5"; shift 5; mkdir -p build/ue
    "${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" "$PWD/unreal/MeowAstra/MeowAstra.uproject" /Game/Stripes/Room -game -nullrhi -unattended -nosound -NoSplash -Bare \
        -stdout -FullStdOutLogOutput -benchmark -fps=30 "-benchmarkseconds=$seconds" "-Drive=$drive" "$@" > "build/ue/$name.log" 2>&1 || true
    grep -aE "STRIPES|Fatal|Ensure|Assertion" "build/ue/$name.log" | sed 's/^.*STRIPES/STRIPES/' | cut -c1-420; exit
fi
name="$2"; seconds="$3"; drive="$4"; shift 4
if (( seconds > 12 )); then echo "Keep captures to 12 seconds: a long one once ran out of Metal memory" >&2; exit 2; fi
frames="$PWD/build/ue/frames/$name"; mkdir -p "$frames"; shots="$PWD/unreal/MeowAstra/Saved/Screenshots/MacEditor"; mkdir -p "$shots"; find "$frames" "$shots" -name '*.png' -delete
unreal/editor.sh /Game/Stripes/Room -game -windowed -ResX=${WIDE:-2240} -ResY=${HIGH:-1400} -ForceRes -NoSplash -unattended -nosound \
    "-ini:Engine:[DevOptions.Shaders]:bAllowAsynchronousShaderCompiling=False" -stdout -FullStdOutLogOutput \
    -benchmark -fps=30 "-benchmarkseconds=$seconds" -DumpMovie "-Drive=$drive" "$@" > "build/ue/$name.log" 2>&1 || true
grep -E "STRIPES|Fatal|Ensure|out of memory|LogMetal: Error|LogHair.*(Error|Warning)" "build/ue/$name.log" | sed 's/^.*STRIPES/STRIPES/' | cut -c1-420 | head -60
find "$shots" -name 'MovieFrame*.png' -exec mv {} "$frames/" \;
find "$frames" -name '*.png' | wc -l
