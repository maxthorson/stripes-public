"""Detours judged by check.py itself: bends the legs' ways a little, bakes, checks, keeps what is better.

    STEP=1 tune.py [--rounds 60] NAME...     starts from detours.json and writes the best it found back

mend.py searches one place at a time and only sees depth. This one sees every check, so one cure does not cause another fault.
Clips tuned here set `c.make_room=False`: what was searched is what is exported.
"""
import os,re,sys,json,tempfile
from pathlib import Path
os.environ.setdefault('STEP','1'); sys.path.insert(0,str(Path(__file__).parent)); LAB=Path(__file__).resolve().parents[2]/'build/exp'
if (LAB/'fast.py').exists(): sys.path.append(str(LAB)); import touch,fast
import numpy as np,clips,check,mend
KEYS=('slide','floor','clash','joint','jerk','seam','skin','hover','inside','muzzle','reach','lean','joints'); TOL=.985
WAY={'thigh':'h','shin':'h','foot':'h','toes':'h','knee':'h','hock':'h','upperarm':'f','forearm':'f','hand':'f','fingers':'f','elbow':'f','wrist':'f','blade':'f'}
def limit(n,k): return check.LIMIT[k]*{'jerk':check.QUICK,'skin':check.LOOSE,'joints':check.SWIFT,'lean':check.TIPS}.get(k,{}).get(n,1)
def places(note,bad):
    """(paw, time) pairs named by the failing checks."""
    out=[]
    for k in bad:
        x=str(note.get(k,'')); t=re.search(r'@([\d.]+)',x)
        if not t: continue
        out+=[(p,float(t[1])) for p in re.findall(r'\b([hf][lr])\b',x)]+[(WAY[a]+s,float(t[1])) for a,s in re.findall(r'([a-z]+)_([lr])',x) if a in WAY]
    return out
def judge(a):
    n,ways=a; mend.WAYS[n]=ways; tmp=Path(tempfile.gettempdir())/f'tune{os.getpid()}'; tmp.mkdir(exist_ok=True); clips.OUT=check.OUT=tmp
    try: c=clips.ALL[n](); c.make_room=False; (tmp/'clips.json').write_text(json.dumps([clips.write(c.bake())])); _,o,note=check.check(n)
    except Exception as e: return 1e9,{},{},[repr(e)]
    r={k:o[k]/limit(n,k) for k in KEYS}; bad=[k for k in KEYS if r[k]>TOL]; return sum(((r[k]-TOL)*10)**1.5+1 for k in bad)+.002*sum((np.array(d)/mend.SIG).__pow__(2).sum() for *_,d in ways),o,note,bad
def change(ways,note,bad,g,size):
    ways=[[p,t,w,list(d)] for p,t,w,d in ways]; P=places(note,bad)
    if not P: P=[(p,t) for p,t,*_ in ways]
    if not P: return ways
    for _ in range(g.integers(1,3)):
        p,t=P[g.integers(len(P))]; near=[i for i,q in enumerate(ways) if q[0]==p and abs(q[1]-t)<q[2]]
        if (not near or g.random()<.12) and len(ways)<16: ways.append([p,round(t+g.normal()*.05,3),round(float(g.uniform(.26,.5)),3),[0.]*10]); near=[len(ways)-1]
        if not near: continue
        q=ways[near[g.integers(len(near))]]; z=np.array(q[3])+g.normal(size=10)*mend.SIG*size*(g.random(10)<.4); q[3]=z.round(1).tolist()
        if g.random()<.2: q[1]=round(max(.1,q[1]+g.normal()*.05),3); q[2]=round(float(np.clip(q[2]+g.normal()*.06,.2,.8)),3)
        if g.random()<.05: ways.remove(q)
    return ways
def main():
    from multiprocessing import get_context; a=sys.argv[1:]; R=int(a.pop(a.index('--rounds')+1)) if '--rounds' in a else 60; g=np.random.default_rng(int(os.environ.get('SEED',0)))
    with get_context('fork').Pool(min(5,int(os.environ.get('WORKERS',5)))) as pool:
        for n in [x for x in a if x in clips.ALL]:
            ways=mend.WAYS.get(n,[]); best=(ways,*judge((n,ways))); first=best; size=.6
            for r in range(R):
                if not best[4]: break
                W=[change(best[0],best[3],best[4],g,size*s) for s in (.3,.5,.8,1,1,1.3,1.6,2)]; T=[(w,*x) for w,x in zip(W,pool.imap(judge,[(n,w) for w in W]))]; top=min(T,key=lambda x:x[1])
                if top[1]<best[1]: best=top; size=min(1.,size*1.1)
                else: size=max(.12,size*.93)
                if r%15==14: print(f'  {n} {r+1}: {best[1]:.1f}',{k:round(best[2][k],1) for k in best[4]},flush=True)
            print(n,f'{first[1]:.1f} -> {best[1]:.1f}',{k:(round(best[2][k],1),best[3].get(k,'')) for k in best[4]} or 'passes',flush=True)
            now=json.loads(mend.FILE.read_text()); now[n]=best[0]
            if not best[0]: del now[n]
            mend.FILE.write_text('{\n'+',\n'.join(f' {json.dumps(k)}: {json.dumps(v)}' for k,v in sorted(now.items()))+'\n}\n')
if __name__=='__main__': main()
