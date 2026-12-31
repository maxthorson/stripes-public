#!/bin/bash
# toy.sh [strands]: rebuild Stripes' toy from its script and import it into Unreal.
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p build/ue
"${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}" -b -P art/stripes/toy.py -- "${1:-15000}" 2>&1 | grep -E "^TOY|Error|Traceback"
[[ -x build/ue/write-groom ]] || art/stripes/compile-groom.sh build/ue/write-groom
build/ue/write-groom build/ue/Toy.raw build/ue/Toy.abc
find unreal/MeowAstra/Content/Stripes -name 'ToyShag_Binding*.uasset' -delete 2>/dev/null || true
unreal/editor.sh --toy > build/ue/toy.log 2>&1 || true
grep -E "STRIPES_TOY_READY|STRIPES toy|LogPython: Error" build/ue/toy.log
