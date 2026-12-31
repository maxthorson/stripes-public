#!/bin/bash
# Both clips cover one 2.5 second cycle. Render every eyelid frame up close.
set -euo pipefail
cd "$(dirname "$0")/../.."
frames=$(mktemp -d "$PWD/build/ue/preview.XXXXXX")
if [[ "${1:-}" == Blink ]]; then
    blender -b build/ue/Stripes.blend -t 8 --python-exit-code 1 \
        --python-expr "import bpy; s=bpy.context.scene; s.render.resolution_x=640; s.render.resolution_y=720; s.cycles.samples=8; s.render.use_persistent_data=True; s.render.image_settings.file_format='PNG'" \
        -o "$frames/" -s 31 -e 54 -a
    # The camera and expression are stationary outside the blink.
    ffmpeg -loglevel error -framerate 24 -start_number 31 -i "$frames/%04d.png" \
        -vf 'tpad=start=30:start_mode=clone:stop=6:stop_mode=clone' \
        -vcodec libx264 -crf 15 -pix_fmt yuv420p -movflags +faststart -y build/ue/Blink.mp4
    exit
fi
blender -b build/ue/Loaf.blend -t 8 --python-exit-code 1 \
    --python-expr "import bpy; s=bpy.context.scene; s.render.resolution_x=640; s.render.resolution_y=424; s.cycles.samples=5; s.render.use_persistent_data=True; s.render.image_settings.file_format='PNG'" \
    -o "$frames/" -s 1 -e 59 -j 2 -a
ffmpeg -loglevel error -framerate 12 -pattern_type glob -i "$frames/*.png" \
    -vcodec libx264 -crf 17 -pix_fmt yuv420p -movflags +faststart -y build/ue/Rest.mp4
