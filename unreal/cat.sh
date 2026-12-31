#!/bin/bash
# cat.sh [strands]: rebuild Stripes from his source and import him into Unreal.
# FROM=pelt (default) starts at the coat, FROM=rig at the skeleton, FROM=export after both.
set -euo pipefail
cd "$(dirname "$0")/.."; mkdir -p build/ue
blender="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"; from="${FROM:-pelt}"
if [[ "$from" == rig ]]; then .venv/bin/python art/motion/rig.py; .venv/bin/python art/motion/body.py; fi
if [[ "$from" != export ]]; then .venv/bin/python art/motion/pelt.py | tail -3; fi
rm -f build/ue/CatFur.raw build/ue/CatWhiskers.raw build/ue/Cat.fbx      # nothing old may pass for new
"$blender" -b --python-exit-code 1 -P art/motion/unreal.py -- "${1:-1500000}" 2>&1 | grep -E "^CAT|Error|Traceback"
[[ build/ue/write-groom -nt art/stripes/groom.cpp ]] || art/stripes/compile-groom.sh build/ue/write-groom
rm -f build/ue/CatFur.abc build/ue/CatWhiskers.abc
for n in CatFur CatWhiskers; do build/ue/write-groom build/ue/$n.raw build/ue/$n.abc || { echo "write-groom failed on $n" >&2; exit 1; }; done
unreal/editor.sh --cat > build/ue/cat.log 2>&1 || true
grep -E "STRIPES_CAT_READY|LogPython: Error" build/ue/cat.log
