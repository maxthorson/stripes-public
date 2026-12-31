#!/bin/bash
# clip.sh view strides width samples out.mp4 : he walks past at real speed, 30 fps
cd "$(dirname "$0")/../.."; v=$1 n=$2; d=build/motion/clip/$v; mkdir -p $d
f=$(.venv/bin/python -c "print(round($n*1.1*30))"); export TRAVEL=$(.venv/bin/python -c "print($n/2)")
for k in 0 1 2; do (ph=$(.venv/bin/python -c "print(*['t%.4f'%(i/33) for i in range($f*$k//3,$f*($k+1)//3)])"); s=$((f*k/3)); mkdir -p $d/$k
 blender -b -P art/motion/cat.py -- build/motion/cat.npz $d/$k/p $v $3 $4 $ph 2>&1 | grep -E "Error|line [0-9]"; i=0; for q in $(.venv/bin/python -c "print(*['%03d'%i for i in range($f*($k+1)//3-$f*$k//3)])"); do mv $d/$k/p_${v}_$q.png $d/$(printf %03d $((s+i))).png; i=$((i+1)); done) & done; wait
ffmpeg -v error -y -framerate 30 -start_number 0 -i $d/%03d.png -frames:v $f -c:v libx264 -crf 16 -pix_fmt yuv420p "$5"
