"""Compose one round of real | overlay | model, stamp its score, and keep it."""
import sys,time
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[2]; R=ROOT/'build/rounds'; note=sys.argv[1]; k=len(list(R.glob('[0-9]*.jpg')))+1; W=1800; rows=[]
for v in('stand','walk'):
    a=cv2.imread(str(ROOT/f'build/motion/side/sheet_{v}.jpg')); rows.append(cv2.resize(a,(W,a.shape[0]*W//a.shape[1]),interpolation=cv2.INTER_AREA))
for v in('38','48','44'):
    a=cv2.resize(cv2.imread(str(ROOT/f'build/face/crops/{v}.png')),(700,700)); r=cv2.imread(str(ROOT/f'build/face/fur{v}.png'),-1); m=r[...,3:]/255.; r=(r[...,:3]*m+115*(1-m)).astype('uint8'); rows.append(cv2.resize(np.hstack([i[130:530,50:650] for i in(a,cv2.addWeighted(a,.5,r,.5,0),r)]),(W,400)))
a=cv2.imread(str(ROOT/'build/face/m54.jpg')); rows.append(cv2.resize(a,(W,W//3),interpolation=cv2.INTER_AREA))
s=(R/'score.txt').read_text().strip(); bar=np.full((64,W,3),28,'uint8'); cv2.putText(bar,f'Round {k}: {note}',(12,26),0,.75,(255,255,255),2,cv2.LINE_AA); cv2.putText(bar,'Real  |  half overlay  |  model.  '+s.split(': ',1)[-1][:190],(12,52),0,.45,(190,190,190),1,cv2.LINE_AA)
out=R/f'{k:03d}.jpg'; cv2.imwrite(str(out),np.vstack([bar,*rows]),[1,88]); open(R/'log.txt','a').write(f'{k}\t{time.strftime("%F %H:%M")}\t{note}\t{s}\n'); print(out)
