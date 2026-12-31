#!/bin/bash
# Use Xcode only for this process. Leave the user's xcode-select setting alone.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -z "${DEVELOPER_DIR:-}" && -d /Applications/Xcode-beta.app/Contents/Developer ]]; then
    export DEVELOPER_DIR=/Applications/Xcode-beta.app/Contents/Developer
fi
engine="${UE_ROOT:-/Users/Shared/Epic Games/UE_5.9}"
editor="$engine/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
project="$PWD/unreal/MeowAstra/MeowAstra.uproject"
xcrun --no-cache metal --version
if [[ "${1:-}" == --import || "${1:-}" == --groom || "${1:-}" == --cat || "${1:-}" == --toy ]]; then
    script=study
    if [[ "$1" == --groom ]]; then script=groom; fi
    if [[ "$1" == --toy ]]; then script=toy; fi
    if [[ "$1" == --cat ]]; then script=cat; [[ "${STRIPES_ONLY:-fur}" != *fur* ]] || find unreal/MeowAstra/Content/Stripes -name 'Cat*_Binding*.uasset' -delete 2>/dev/null || true; fi
    shift
    exec unreal/turn.sh "$editor" "$project" -run=pythonscript "-script=$PWD/unreal/$script.py" -unattended -nosplash -nop4 -nullrhi -stdout -FullStdOutLogOutput "$@"
fi
queue=(); if [[ " $* " == *" -unattended "* ]]; then queue=(unreal/turn.sh); fi      # tests take turns, playing does not wait
exec ${queue[@]+"${queue[@]}"} "$editor" "$project" -nop4 "$@"
