"""Draw traced curves over a crop: python show.py N out.png [x y w]"""
import json,sys,colorsys
import cv2,numpy as np
from solve import FACE
n,out,*win=sys.argv[1:]; k=2 if not win else 1400/int(win[2])
x,y,w=map(int,win) if win else (0,0,1400); 
im=cv2.imread(str(FACE/f'crops/{n}.png'))[max(y,0):y+w,max(x,0):x+w]; k=1400/w; im=cv2.resize(im,None,fx=k,fy=k,interpolation=cv2.INTER_CUBIC)
for i,c in enumerate(json.load(open(FACE/f'curves/{n}.json'))['curves']):
    col=tuple(int(255*v) for v in colorsys.hsv_to_rgb(i*.381%1,1,1)); p=((np.array(c['points'],float)-[x,y])*k).round().astype(np.int32)
    cv2.polylines(im,[p.reshape(-1,1,2)],bool(c.get('closed')),col,2,cv2.LINE_AA); cv2.putText(im,c['name'],tuple(int(v) for v in p[len(p)//2]),0,.5,col,1,cv2.LINE_AA)
cv2.imwrite(out,im)
