"""Merge the independent landmark passes into one weighted set."""
import json,sys
import numpy as np
from solve import FACE
a,b=[{p['photo']:{q['name']:(q['x'],q['y'],q['confidence']) for q in p['points']} for p in json.load(open(f))['photos']} for f in sys.argv[1:3]]
mine={int(k):v for k,v in json.load(open(FACE/'mine.json')).items()}; out={}; gaps=[]
for n in sorted(set(a)|set(b)):
    out[n]={}
    for k in sorted(set(a.get(n,{}))|set(b.get(n,{}))|set(mine.get(n,{}))):
        v=np.array([s[n][k] for s in (a,b,mine) if k in s.get(n,{})],float)
        m=np.median(v[:,:2],0); gap=np.hypot(*(v[:,:2]-m).T).max() if len(v)>1 else 15
        c=v[:,2].mean()/(1+(gap/14)**2); out[n][k]=[*m.round(1).tolist(),round(float(c),3)]
        gaps.append((round(float(gap),1),n,k,len(v)))
json.dump(out,open(FACE/'landmarks.json','w'))
print('median disagreement',np.median([g[0] for g in gaps if g[3]>1]),'worst',sorted(gaps)[-14:])
