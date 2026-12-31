"""blender -b -P art/motion/light.py: a light copy of the finished cat for previews and checks.

build/motion/light.npz: 12k body and head triangles, ears and eyes, with the
real skin weights and coat pattern. Nothing here goes in the game.
"""
import bpy,bmesh,sys; from pathlib import Path
import numpy as np; from mathutils.kdtree import KDTree
ROOT=Path(__file__).resolve().parents[2]; z=np.load(ROOT/'build/motion/cat.npz'); k=z['body_weights'].shape[1]
def cut(p,f,ratio):
    me=bpy.data.meshes.new('m'); me.from_pydata(p.tolist(),[],f.tolist()); o=bpy.data.objects.new('m',me); bpy.context.scene.collection.objects.link(o)
    m=o.modifiers.new('d','DECIMATE'); m.ratio=ratio; e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
    v=np.array([list(a.co) for a in e.vertices]); t=np.array([list(a.vertices) for a in e.loop_triangles]); T=KDTree(len(p)); [T.insert(q,i) for i,q in enumerate(p)]; T.balance(); return v,t,np.array([T.find(q)[1] for q in v])
P=[];F=[];W=[];C=[];tag=[];n=0
def put(v,f,w,c,g):
    global n
    P.append(v); F.append(f+n); W.append(w); C.append(c); tag.append(np.full(len(v),g)); n+=len(v)
q=z['body_quads']; tri=np.vstack([q[:,[0,1,2]],q[:,[0,2,3]]]); v,f,i=cut(z['body'],tri,.13); put(v,f,z['body_weights'][i],z['body_tone'][i],0)
v,f,i=cut(z['head'],z['head_faces'],.035); put(v,f,z['head_weights'][i],z['head_tone'][i],1)
for e,g,t in zip(z['ears'],z['ear_faces'],z['ear_tone']): v,f,i=cut(e,g,.02); w=np.zeros((len(v),k),'f'); put(v,f,w,t[i],2 if e[:,0].mean()>0 else 3)
seen=lambda e:e.reshape(2,-1,90,3)[:,12:].reshape(-1,3)      # without the 12 rows of root hidden in his head (form.ear_sheet), so each ear turns where it meets his fur
np.savez(ROOT/'build/motion/light.npz',points=np.concatenate(P),faces=np.concatenate(F),weights=np.concatenate(W),tone=np.concatenate(C),part=np.concatenate(tag),
  ear_root=np.array([e[np.argsort(e[:,2])[:len(e)//8]].mean(0) for e in map(seen,sorted(z['ears'],key=lambda e:-e[:,0].mean()))])); print('LIGHT',n,sum(map(len,F)))
