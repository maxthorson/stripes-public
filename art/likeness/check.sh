#!/bin/bash
# One round: rebuild him, lay him over his real photos and video, measure, and keep the sheet.
#   check.sh "what changed" [--keep]      --keep skips rebuilding the coat
cd "$(dirname "$0")/../.."; mkdir -p build/rounds build/motion/side; note=$1
bad() { grep -E "Error|error|line [0-9]"; }
if [ "$2" != --keep ]; then
 .venv/bin/python art/motion/rig.py >/dev/null && .venv/bin/python art/motion/body.py 3 >/dev/null || exit 1
 .venv/bin/python art/motion/pelt.py 1 200 600 >/dev/null & (.venv/bin/python art/stripes/coat.py .8 250 >/dev/null && blender -b -P art/stripes/head.py 2>&1 | bad) & wait
fi
.venv/bin/python art/motion/side.py fit; .venv/bin/python art/motion/side.py score | tee build/rounds/score.txt & 
for v in stand walk; do ph=$(.venv/bin/python -c "import json;print(json.load(open('build/motion/side/cam_$v.json'))['phase'])"); (blender -b -P art/motion/cat.py -- build/motion/cat.npz build/motion/side/r match_$v 1080 32 $ph 2>&1 | bad; mv build/motion/side/r_match_${v}_$ph.png build/motion/side/model_$v.png; .venv/bin/python art/motion/side.py show $v build/motion/side/sheet_$v.jpg) & done; wait
(blender -b build/face/head.blend -P art/likeness/shoot.py -- build/face/cam54.json build/face/m 700 40 54 2>&1 | bad; .venv/bin/python art/likeness/mid.py show build/face/m54.png build/face/m54.jpg) &
for v in 38 48 44; do blender -b build/face/head.blend -P art/likeness/shoot.py -- build/face/cams.json build/face/fur 700 40 $v 2>&1 | bad & done; wait
.venv/bin/python art/likeness/round.py "$note"
