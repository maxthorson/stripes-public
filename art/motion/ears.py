"""ears.py: hang the ears of every baked clip on the pivots his head has now, and change nothing else.

Most clips carry no ear bones; the game hangs those ears itself. A clip that turns an ear holds a matrix E = H T(p) R T(-p)
with the pivot p in it. When the head is rebuilt and p moves by d, E's shift grows by (H - E) d. Run after light.py.
"""
import struct; from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; OUT=ROOT/'unreal/MeowAstra/Content/Motion'
def main():
    root=np.load(ROOT/'build/motion/light.npz')['ear_root']*.1; done=0; far=0.
    for f in sorted(OUT.glob('*.bin')):
        if f.name.endswith('.toy.bin'): continue
        b=f.read_bytes(); n,k=struct.unpack('<ii',b[:8]); names=[b[16+24*i:40+24*i].rstrip(b'\0').decode() for i in range(n)]
        if 'ear_l' not in names and 'ear_r' not in names: continue
        A=np.frombuffer(b[16+24*n:],'<f4').reshape(k,n,3,4).copy(); H=A[:,names.index('head')].astype(float)
        for e in ('ear_l','ear_r'):
            if e not in names: continue
            E=A[:,names.index(e)].astype(float); D=H[...,:3]-E[...,:3]; t=E[...,3]-H[...,3]; still=abs(D).max((1,2))<1e-3
            if still.all(): continue
            new=root[0 if e=='ear_l' else 1]; d,*_=np.linalg.lstsq(D.reshape(-1,3),(np.einsum('fij,j->fi',D,new)-t).reshape(-1),rcond=1e-3)      # the least move that explains it: along the axis an ear turns about, a move shows nothing
            miss=abs(np.einsum('fij,j->fi',D,new-d)-t).max(); assert miss<.02,(f.name,e,miss)
            far=max(far,np.linalg.norm(d)); A[:,names.index(e),:,3]+=np.einsum('fij,j->fi',D,d).astype('f')
        f.write_bytes(b[:16+24*n]+A.astype('<f4').tobytes()); done+=1
    print(done,'clips carry ears; furthest pivot move',round(far*10,1),'mm')
if __name__=='__main__': main()
