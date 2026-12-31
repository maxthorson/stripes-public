"""Upright head crops of the private references, with a ruler grid, for picking landmarks.

Every crop keeps the 2x3 matrix back to the original photo, so points picked here
are measured in original pixels. Output stays in the ignored build folder.
"""
import json,re
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageOps

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'build/face/crops'
SIZE=1400
F=1.8227  # Scale from my reading copies to the 4032 px originals.
# number: centre x, centre y, width in original pixels, clockwise tilt of the eye line in degrees
VIEWS={
    2:(554,240,345,0), 4:(440,510,600,87), 6:(606,334,560,0), 7:(440,765,800,68),
    16:(800,930,620,23), 34:(677,865,800,-43), 36:(960*F,640*F,1050*F,0),
    38:(760*F,480*F,930*F,-4), 42:(560,995,1010,100), 44:(860*F,900*F,1050*F,16.6),
    46:(870*F,640*F,1200*F,-13.7), 47:(380,600,740,31.5), 48:(290,600,640,-9.8)}


def files():
    text=(ROOT/'references/README.md').read_text()
    return {int(n):ROOT/'references'/p for n,p in re.findall(r'^\| (\d+) \| \[.*?\]\((photos/[^)]+)\)',text,re.M)}


def load(n):
    return np.array(ImageOps.exif_transpose(Image.open(files()[n])).convert('RGB'))


def matrix(n):
    cx,cy,w,tilt=VIEWS[n]
    a=np.radians(tilt); s=SIZE/w
    R=s*np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])
    return np.column_stack([R,np.array([SIZE/2,SIZE/2])-R@[cx,cy]])


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    meta={}
    for n in VIEWS:
        im=load(n); M=matrix(n)
        flat=cv2.warpAffine(im,M,(SIZE,SIZE),flags=cv2.INTER_AREA if M[0,0]**2+M[0,1]**2<1 else cv2.INTER_CUBIC)
        cv2.imwrite(str(OUT/f'{n}.png'),flat[...,::-1])
        # Lift the shadows only on the measuring copy.
        lab=flat.astype(float)/255
        g=np.clip(np.log(.42)/np.log(np.median(lab)+1e-3),.45,1)
        grid=(255*lab**g).astype('u1').copy(); lines=grid.copy()
        for k in range(100,SIZE,100):
            cv2.line(lines,(k,0),(k,SIZE),(0,255,255),1); cv2.line(lines,(0,k),(SIZE,k),(0,255,255),1)
        grid=cv2.addWeighted(grid,.72,lines,.28,0)
        for k in range(100,SIZE,100):
            for p in ((k-22,20),(k-22,SIZE-8)): cv2.putText(grid,str(k),p,0,.6,(255,60,60),2)
            for p in ((2,k+6),(SIZE-52,k+6)): cv2.putText(grid,str(k),p,0,.6,(255,60,60),2)
        cv2.imwrite(str(OUT/f'{n}g.png'),grid[...,::-1])
        meta[n]=dict(matrix=M.tolist(),width=im.shape[1],height=im.shape[0])
    (OUT/'crops.json').write_text(json.dumps(meta,indent=1))


if __name__=='__main__':
    main()
