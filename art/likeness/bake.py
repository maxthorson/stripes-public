"""Pack solved cameras and traced outlines into numbers the head build reads.
Outlines only: no pixels leave build/face."""
import json
import world
cams,points=world.cameras(); out={}
for n,c in cams.items():
    cs=[dict(name=k,closed=cl,points=p.round(1).tolist()) for k,p,cl,_ in world.curves(n)]
    if cs: out[n]=dict(matrix=c['matrix'],lens=c['lens'],shift=c['shift'],size=c['size'],curves=cs)
json.dump(out,open(world.FACE.parents[1]/'art/stripes/likeness.json','w'),separators=(',',':'))
print(len(out),'views')
