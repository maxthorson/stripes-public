"""Every joint of every baked clip against limits.py: joints.py [NAME...]"""
import sys; from check import *; import limits
def measure(n):
    names,A,_,sec=load(n); I={x:i for i,x in enumerate(names)}; o={}
    def rot_(b): U,_,V=np.linalg.svd(A[:,I[b],:3,:3]); return U@V
    for p,q in PAWS.items():
        hind=p[0]=='h'; s=p[1]; sg=1 if s=='l' else -1; J_=REST[q]; bs=[f'{b}_{s}' for b in LEG[q[:4]]]; prev='pelvis' if hind else 'withers'
        for k,b in enumerate(bs): o[b]=limits.angles(np.swapaxes(rot_(prev),1,2)@rot_(b),limits.along(J_[k+1]-J_[k]),sg); prev=b
    return n,o,len(A)/sec
if __name__=='__main__':
    names=[d['name'] for d in json.loads((OUT/'clips.json').read_text())]; R={n:o for n,o,_ in map(measure,sys.argv[1:] or names)}
    for q in ('fore_l','hind_l'):
        J_=REST[q]; print(q,'rest angles',[round(float(included(J_[i],J_[i+1],J_[i+2]))) for i in range(len(J_)-2)])
    for b in ('blade','upperarm','forearm','hand','fingers','thigh','shin','foot','toes'):
        for k,w in enumerate(('bend','lean','twist')):
            hi=sorted(((o[f'{b}_{s}'][:,k].max(),n) for n,o in R.items() for s in 'lr'),reverse=True); lo=sorted(((o[f'{b}_{s}'][:,k].min(),n) for n,o in R.items() for s in 'lr'))
            X=np.concatenate([o[f'{b}_{s}'][:,k] for o in R.values() for s in 'lr']); print(b.ljust(9),w.ljust(6),'p1 %4.0f p99 %4.0f'%tuple(np.percentile(X,[1,99])),' low',*[f'{v:.0f}:{n}' for v,n in lo[:7]],' high',*[f'{v:.0f}:{n}' for v,n in hi[:7]])
