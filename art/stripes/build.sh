#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
art/stripes/compile-groom.sh
.venv/bin/python art/stripes/sculpt.py
blender -b --factory-startup -t 8 --python-exit-code 1 -P art/stripes/portrait.py -- 0 alert match bed -22 32 90 half blink blink32
blender -b build/ue/Stripes.blend --python-exit-code 1 -P art/stripes/export.py
blender -b build/ue/Stripes.blend --python-exit-code 1 -P art/stripes/check.py
.venv/bin/python art/stripes/loaf.py
blender -b --factory-startup -t 8 --python-exit-code 1 -P art/stripes/rest.py -- loaf rear low
blender -b build/ue/Loaf.blend --python-exit-code 1 -P art/stripes/export.py
blender -b build/ue/Loaf.blend --python-exit-code 1 -P art/stripes/check_rest.py
