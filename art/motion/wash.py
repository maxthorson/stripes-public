"""Washing while he lies: on one hip, leaning on an elbow, with the hind legs out to the side.

lie <-> prop <-> side, and what he does there. `prop` is down on the right hip with the left paw free, `prop_r` its mirror image.
Orders and rates are from real cats: he licks a paw, then the head goes down past the paw and up again, a little further back each time.
"""
from mouth import *
from soften import SETTLE
from pose import BONES
def lead(t0,t1,at=.5): return t0+(t1-t0)*at
def both(name,make):
    """make() is on the right hip with the left paw free; the _r version is its mirror image, start and end too."""
    def go(side,flip):
        def f():
            c=make(); c.name=f'{name}_{side}'; c.flip=flip
            if flip and c.to=='prop': c.to='prop_r'
            if flip and c.start0 is PROP: c.frm='prop_r'
            return c
        f.__name__=f'{name}_{side}'; return clip(f)
    go('l',False); go('r',True)
def propped(name,**k): c=Clip(name,PROP,'prop',**k); c.start0=PROP; c.aim=8.5; return c      # his folded lower thigh always lies a little into the belly


# ---- the paw and the face ----
# Found by search on the skin: chest still leaning well over, nothing inside anything, armpit skin at rest. `mouth` and `j`: where the paw is held, and its elbow.
OFF_=.44; EARFOLD=np.array([20.,40,-70])      # a paw from behind folds the ear forward and over; any other way its rim cuts through the pad
# The tongue goes over the inner side of the paw, as cats do it, and that side then rubs the face: forearm turned palm inwards, wrist softly bent.
LICK_=dict(back=[-7,7,28],chest=[17,-5,16],neck=[31,18,3],head=[-19,38,-20],mouth=[8,342,288,-46,-4,-11,13.],j=[2,-15,11],lying=True)      # his head stays up over the leaning foreleg
A_=lambda *v:np.array(v,float)
FACE={'ear':(A_(68,260,396,10,-57,-44,-12),dict(back=[-6,1,25],chest=[18,7,16],neck=[33,4,-1],head=[-19,26,21]),[26,-16,14]),'brow':(A_(57,285,360,-22,-36,-27,11),dict(back=[-7,5,26],chest=[16,3,13],neck=[26,9,-2],head=[-18,31,14]),[23,-14,3]),'cheek':(A_(49,308,328,-35,-1,-10,12),dict(back=[-8,8,27],chest=[14,-1,8],neck=[19,13,-2],head=[-19,36,8]),[10,-7,4]),
    'behind':(A_(75,234,393,20,-54,-43,-8),dict(back=[-7,4,28],chest=[21,4,15],neck=[32,-2,2],head=[-18,17,34]),[20,-27,20])}
NAPE=(A_(68,220,395,27,-77,-50,-31),dict(back=[-8,4,29],chest=[22,2,15],neck=[32,-4,3],head=[-18,13,39]),[24,-30,22])      # over the back of the ear, on the nape
PASS=A_(68,306,338,-24,-26,-26,4)      # on the way up, outside the cheek
def wipe(c,t,top,d,g,lick=LICK_,face=FACE,p='fl'):
    """The head ducks past the paw, then comes up and back under it, so that the pad drags forward over ear, eye and cheek to the mouth."""
    down=.27*d+(.05 if top=='behind' else 0); j=lambda s=3.:np.r_[g.normal(0,s,3),0,g.normal(0,4),0,0]; q,A,J=face[top]; mouth=np.array(lick['mouth'],float); ear_,brow,cheek=(face[n][0] for n in ('ear','brow','cheek')); m=float(g.normal(1,.09))
    A={k:np.array(lick[k])+(np.array(v,float)-lick[k])*m for k,v in A.items()}; A['head']=A['head']+g.normal(0,2,3); H=lambda f:{k:np.array(lick[k])+(A[k]-lick[k])*f for k in A}
    c.go(t-.05,t+down,**{k:A[k] for k in ('head','neck')}); c.go(t-.02,t+down+.06,**{k:A[k] for k in ('chest','back')})
    ks=[(t+.45*down,PASS+j()),(t+down,q+[7,-3,5,0,0,0,0]+j(2.))]; e=t+d; up=e-t-down
    if top in('behind','ear'): ks+=[(t+down+.20*up,ear_+[1,4,0,0,0,0,0]),(t+down+.42*up,brow+j(1.5))]
    elif top=='brow': ks+=[(t+down+.3*up,brow+[0,6,-6,0,0,0,0])]
    ks+=[(t+down+.68*up,cheek+j(1.5)),(e,mouth+j(1.))]; c.path(p+'_h',t,*ks)
    c.go(t,t+down,**{p+'_j':J}); c.key(t+down+.68*up,**{p+'_j':face['cheek'][2]}); c.key(e,**{p+'_j':lick['j']})
    m_=t+down+.68*up; Z_=face['cheek'][1]; c.key(m_,head=Z_['head'],neck=Z_['neck']); c.go(t+down+.12*up,m_+.02,chest=Z_['chest'],back=Z_['back']); c.key(e+.04,chest=lick['chest'],back=lick['back']); c.key(e,head=np.array(lick['head'])+g.normal(0,1.5,3),neck=lick['neck'])
    fold=(1.15 if top=='behind' else 1. if top=='ear' else .35 if top=='brow' else .0)
    def ear(x,s,a=t+.7*down,b=t+down+OFF_*up):       # pressed flat and forward while the paw is on it, then it springs back past upright
        w=window(x,a,b,.09); r=(x-b)/.1; ring=np.exp(-r)*n_(TAU*(x-b)/.16)*.35 if x>b else 0; s['ear_'+p[1]][:]+=EARFOLD*min(fold,1.)*w-np.array([-14,8,-10])*fold*ring; s['lid']+=[.95*window(x,t-.12,e+.12,.14),.94*window(x,t-.12,e+.12,.14)]
    c.wave(ear); return e
def lifted(c,p,t0,t1,up):
    """Raises a free paw by up to `up` mm in the room while one frame takes it over from another, so that it does not brush the floor."""
    def fn(T,S):
        for t,s in zip(T,S):
            k=up*np.sin(np.pi*np.clip((t-t0)/(t1-t0),0,1))**1.3
            if k>.01: s[p][2]+=k; s[p+'_h'][:3]+=solve(s,'spine')['head'][:3,:3].T@np.array([0,0,k])
    return c.after(fn)
def forearm_up(c,t0,t1,p='fl',lick=LICK_):
    """The free paw leaves the floor and meets the mouth on the way down."""
    if 'lying' in lick:      # lying: it starts from exactly where it lies, so that nothing flips as the head takes it over
        c.bind(**{p+'_h':LAID}); lifted(c,p,t0-.03,t0+.56,34.); c.path(p+'_h',t0,(t0+.20,LAID+[24,46,24,-4,2,-2,14]),(t0+.42,[34,340,254,-36,14,-8,34]),(t1+.07,lick['mouth'])); c.go(t0,t0+.34,**{p+'_w':[0,1]}); c.go(t0+.05,t1+.05,**{p+'_j':lick['j']})
    else: c.bind(**{p+'_h':[30,344,242,-20,44,0,44]}); c.go(t0,t1,**{p+'_w':[0,1]}); c.go(t0+.1,t1+.05,**{p+'_h':lick['mouth'],p+'_j':lick['j']})
    c.go(max(t0-.12,.0001),t1,head=lick['head'],neck=lick['neck']); c.go(max(t0-.05,.0001),t1+.08,chest=lick['chest'],back=lick['back'])
DOWN=[56,346,250,-36,8,-10,28]      # past the chin, clear of the face
LAID=carried_by(PROP,'fl',np.array(LICK_['mouth'],float),host='head')
def forearm_down(c,t0,to,p='fl',seated=False):
    if seated: c.path(p+'_h',t0,(t0+.42,[32,344,238,-20,50,0,46])); c.go(t0+.06,t0+.6,**{p+'_w':[0,0],p+'_j':to[p+'_j']}); a,b=.75,.85
    else: c.path(p+'_h',t0,(t0+.24,DOWN),(t0+.52,LAID+[24,46,20,-4,2,-2,14]),(t0+.84,LAID)); c.go(t0+.50,t0+.82,**{p+'_w':[0,0]}); lifted(c,p,t0+.30,t0+.90,26.); c.go(t0,t0+.8,**{p+'_j':to[p+'_j']}); a,b=.62,.78
    c.go(t0+.02,t0+a,**{k:to[k] for k in ('head','neck')}); c.go(t0+.05,t0+b,**{k:to[k] for k in ('chest','back','pel')}); return t0+.9
def leaning(c,p='fr',at=PROP):
    """The elbow he leans on stays where it is on the floor while the chest above it rocks."""
    q=f'forearm_{p[1]}'; el=lambda s: (solve(s)[q]@np.r_[BONES[q][1],1])[:3]; e0=el(rest_on_floor(at))
    def fn(T,S):
        x=np.zeros(3); X=[]
        for s in S:
            g=s['pel'].copy(); s['pel'][:]=rest_on_floor(s,2)['pel']; j0=s[p+'_j'].copy()
            def miss(x): s[p+'_j'][:]=j0+x; return np.r_[el(s)-e0,x*[.10,.35,.35]]
            for _ in range(3): r=miss(x); J=np.array([(miss(x+d)-r) for d in np.eye(3)]).T; x=np.clip(x+np.clip(np.linalg.solve(J.T@J,-J.T@r),-8,8),-24,24)
            s[p+'_j'][:]=j0; s['pel'][:]=g; X.append(x.copy())
        from scipy.ndimage import gaussian_filter1d as gf; X=gf(np.array(X),.06*c.fps,axis=0,mode='nearest'); e=ease(np.minimum(1,np.minimum(T,T[-1]-T)/.15))[:,None]
        for s,x in zip(S,X*e): s[p+'_j'][:]+=x
    return c.after(fn)
def lookup(c,t,g,lick,hold=.5,to=(18,-10)):
    """Something in the room: the head comes up in a moment, listens, and is back at work as quickly."""
    h=np.array(lick['head'])+[to[0]+g.normal(22,4),to[1]+g.normal(0,6),g.normal(6,3)]; c.go(t,t+.27,head=h,neck=np.array(lick['neck'])+[10,-4,0]); c.go(t+.27+hold,t+.27+hold+.27,head=lick['head'],neck=lick['neck']); c.wave(lambda x,s:(s['ear_l'].__iadd__(np.array([8,-10,0])*window(x,t+.1,t+.4+hold,.14)),s['ear_r'].__iadd__(np.array([8,-10,0])*window(x,t+.14,t+.4+hold,.14)))); return t+.54+hold


def face_wash(seed,plan,start=PROP,to='prop',lick=LICK_,face=FACE,seat={}):
    """plan: licks before each group of wipes, and how far back each wipe goes. seat: what else he needs to do to sit well while he is at it."""
    def make():
        g=np.random.default_rng(seed); c=Clip('wash_face',start,to,tags=['wash',to],needs='mouth'); c.start0=start; c.aim=8.5; forearm_up(c,.1,.72,lick=lick); seat and c.go(.05,.85,**seat); t=.78 if seat else .88; runs=[]; up=[]
        for n,tops,after in plan:
            L=Licks(seed+len(runs),t,[n],every=.51); runs.append(L); t=L.end+.03
            for k,top in enumerate(tops):
                t=wipe(c,t,top,float(g.uniform(.90,1.06)),g,lick,face)
                if k<len(tops)-1: M_=Licks(seed+40+len(runs),t,[int(g.integers(1,3))],every=.36,vary=.08); runs.append(M_); t=M_.end+.01       # one or two quick licks to wet the pad again
            if after: up.append(t+.03); t=lookup(c,t+.03,g,lick,after)+.03; up[-1]=(up[-1],t)
        for L in runs: answer(c,L,1.25); L.mark(c)
        def tongue(x,s):      # the paw is held, the mouth slides over it
            for L in runs:
                a,b,_=L.curve(x); s['fl_h'][2]-=6*a-4*window(x,L.t0,L.end,.12); s['fl_h'][1]+=3*b-2*window(x,L.t0,L.end,.12); s['neck'][0]+=3.*a; s['lid']+=.3*(L.t0<=x<=L.end)
        c.wave(tongue); end=forearm_down(c,t+.05,start,seated=to=='sit'); seat and c.go(t+.15,t+1.,**{k:start[k] for k in seat}); steady(c,'fl',lambda x:window(x,.8,t+.05,.2),up); to=='sit' and meet(c,runs); open_wrist(c); give(c); to=='prop' and leaning(c); drifting(c,seed+90,lambda x:window(x,.2,end,.5)); c.wave(lambda x,s:s['lid'].__setitem__(slice(None),np.clip(s['lid'],0,1))); return c.hold(end+.1*bool(seat))
    return make
both('wash_face',face_wash(11,[(4,['cheek','brow'],0),(2,['ear','ear','behind'],.55),(3,['behind','ear'],0),(2,[],0)]))
both('wash_face2',face_wash(23,[(6,[],.4),(2,['brow','ear','behind','behind'],0),(5,['ear'],0)]))


# ---- his own body ----
CHEST=changed(PROP,pel=[0,-126,129.6,-.5,0,-76],back=[-1,2,26],chest=[-12,6,37],neck=[80,-9,20],head=[-80,-26,10])
THIGH=changed(PROP,pel=[0,-126,137.9,-9.6,0,-76],back=[-53,47,42],chest=[-31,45,29],neck=[50,62,16],head=[-115,84,63],fl=[83,262,8.6,11,9,9,0],fl_j=[-22,-4,-13],fr=[-25,261,5,-8,6,-3,7],fr_j=[15,0,6])
SHOULDER_=changed(PROP,pel=[0,-126,139,-14,0,-72],back=[1,41,19],chest=[17,63,14],neck=[51,68,10],head=[-42,98,44],ground=[1,0,8,0],fl=[98,249,9.4,-36,4,-5,4],fl_j=[4,-5,1],fr=[7,279,8,-25,7,-12,4],fr_j=[-7,-11,5])
FREE=('pel','back','chest','ground'); 
def to_place(c,t0,t1,A,paws=True):
    """He turns to a place: eyes and head first, then the neck, and the trunk comes after."""
    d=t1-t0; c.go(t0,t0+.8*d,head=A['head']); c.go(t0+.1*d,t0+.9*d,neck=A['neck']); c.go(t0+.2*d,t1,**{k:A[k] for k in FREE if not np.allclose(c.now[k],A[k])})
    for i,p in enumerate(('fl','fr')):
        if not np.allclose(c.now[p],A[p]): a=t0+(.18+.22*i)*d; c.step(p,a,a+.26,A[p],9,14); c.go(a,a+.4,**{p+'_j':A[p+'_j']})
def body_wash(name,A,bone,seed,runs,rests,every,ups=(),**k):
    """ups: which of the pauses are spent looking up; in the others the nose stays in the fur."""
    def make():
        g=np.random.default_rng(seed); c=propped(name,tags=['wash','prop'],needs='mouth'); turn_=k.get('turn',.75); to_place(c,.05,.05+turn_,A); L=Licks(seed,.1+turn_,runs,rests,every).mark(c); t=L.end; gone=[]
        for i,(a,b) in enumerate(L.gaps):
            if i in ups: lookup(c,a+.08,g,A,b-a-.72,k.get('look',(26,-22))); gone.append((a,b))
        w=lambda x:window(x,.05+.7*turn_,t+.22,.3)*(1-max([window(x,a-.02,b-.02,.3) for a,b in gone]+[0])); nuzzle(c,A,bone,L,w,k.get('long',26.),k.get('off',16.),rock=k.get('rock',1.),toss=k.get('toss',0.),give=k.get('give',GIVE)); e=t+.15; to_place(c,e,e+turn_+.1,PROP)
        drifting(c,seed+70,lambda x:window(x,.3,e+turn_,.5),.9); c.wave(lambda x,s:s['lid'].__iadd__(.45*window(x,.8,t,.3))); return c.hold(e+turn_+.3)
    return make
both('wash_breast',body_wash('wash_breast',CHEST,'withers',5,[5,1,7],[.9,1.6],.80,(1,),long=34.,off=20.,rock=1.6,toss=24.,give=NECKY,look=(30,14),turn=.6))
both('wash_leg',body_wash('wash_leg',THIGH,'pelvis',7,[4,9,3],[1.3,2.0],.58,(1,),long=24.,off=12.,turn=1.0,look=(60,-46)))
both('wash_shoulder',body_wash('wash_shoulder',SHOULDER_,'thorax2',9,[6,3,8],[.8,1.5],.64,(),long=30.,off=14.,turn=.85))


# ---- the paw behind the head ----
def nape_stroke(c,t,g,rubs):
    """The head tips down and turns into the paw as it goes up over the ear to the nape. It rubs there, head against paw, and is then drawn forward over ear and cheek to the mouth."""
    N,A,J=NAPE; E,Ea,Ej=FACE['ear']; C,Ca,Cj=FACE['cheek']; j=lambda s=2.: np.r_[g.normal(0,s,3),0,g.normal(0,3),0,0]; t1=t+.50; h=np.array(A['head'],float); n=np.array(A['neck'],float); L=LICK_
    c.go(t-.05,t1,head=h,neck=n); c.go(t-.02,t1+.06,chest=A['chest'],back=A['back']); c.go(t,t1,fl_j=J); ks=[(t+.23,PASS+j()),(t1,N+j())]; x=t1
    for k in range(rubs):      # the pad goes forward to the root of the ear and back, while he pushes his head the other way
        d=float(g.uniform(.40,.5)); f=float(g.uniform(.38,.55)); ks+=[(x+.55*d,N+(E-N)*f+[0,8,0,0,0,0,0]),(x+d,N+j())]; c.key(x+.55*d,head=h+[8,-6+g.normal(0,2),-11],neck=n+[2,-2,-3]); c.key(x+d,head=h+[-1,3,2],neck=n); x+=d
    e=x+.74; ks+=[(x+.24,E+j(1.5)),(x+.50,C+j(1.5)),(e,np.array(L['mouth'],float)+j(1.))]; c.path('fl_h',t,*ks)
    c.key(x+.24,head=Ea['head'],neck=Ea['neck'],fl_j=Ej); c.key(x+.50,head=Ca['head'],neck=Ca['neck'],fl_j=Cj); c.key(e,head=L['head'],neck=L['neck'],fl_j=L['j']); c.go(x+.1,e+.05,chest=L['chest'],back=L['back'])
    def ear(y,s,a=t+.32,b=x+.38): w=window(y,a,b,.1); r=(y-b)/.1; ring=np.exp(-r)*n_(TAU*(y-b)/.16)*.35 if y>b else 0; s['ear_l'][:]+=EARFOLD*w-np.array([-14,8,-10])*ring; s['lid']+=[.95*window(y,t-.12,e+.12,.14),.94*window(y,t-.12,e+.12,.14)]
    c.wave(ear); return e
def neck_wash():
    """A few licks, then the paw goes over the back of the ear to the nape and is rubbed forward, three times over, with a lick of the paw in between."""
    g=np.random.default_rng(31); c=propped('wash_neck',tags=['wash','prop'],needs='mouth'); forearm_up(c,.1,.72); t=.88; runs=[]; up=[]
    for i,(n,rubs) in enumerate(((3,1),(2,2),(1,1),(4,None))):
        L=Licks(60+i,t,[n],every=.50); runs.append(L); t=L.end+.02
        if rubs is None: break
        t=nape_stroke(c,t,g,rubs)+.02
        if i==1: a=t; t=lookup(c,t,g,LICK_,.45)+.03; up.append((a,t))
    for L in runs: answer(c,L,1.2); L.mark(c)
    def tongue(x,s):
        for L in runs: a,b,_=L.curve(x); s['fl_h'][2]-=6*a-4*window(x,L.t0,L.end,.12); s['fl_h'][1]+=3*b-2*window(x,L.t0,L.end,.12); s['neck'][0]+=3.*a; s['lid']+=.3*(L.t0<=x<=L.end)
    c.wave(tongue); end=forearm_down(c,t+.05,PROP); steady(c,'fl',lambda x:window(x,.8,t+.05,.2),up); open_wrist(c); give(c); leaning(c); drifting(c,95,lambda x:window(x,.2,end,.5)); c.wave(lambda x,s:s['lid'].__setitem__(slice(None),np.clip(s['lid'],0,1))); return c.hold(end)
both('wash_neck',neck_wash)


# ---- onto one hip and back ----
def sided(side,**k):
    """Channel values written for the right hip, mirrored if he goes down on the left one."""
    if side=='l': return k
    m=mirror({**copy(Z),**{a:np.array([0. if x is None else x for x in v],float) for a,v in k.items()}}); sw=lambda a:a[0]+'lr'['rl'.index(a[1])]+a[2:] if a[:2] in PAWS else a
    return {sw(a):[None if x is None else y for x,y in zip(v,m[sw(a)])] for a,v in k.items()}
def hip(side): return (PROP,'prop',('hl','hr','fl','fr')) if side=='l' else (PROP_R,'prop_r',('hr','hl','fr','fl'))      # upper hind, lower hind, free fore, leaning fore
L2_=0.2; U1=(0.587,0.867); LIFT_=24.7; OUT_=(1,-29,-9,5,-6,-3.5); OUT2=(-3,17,-20,5,-4,-5); LIFT2_=47.5; PUSH2_=53.5; FRONT_=33.7; FRONT2_=40; PUSH_=46.8; LEG_=1.05; TAIL_=4.7; SWEEP=(0.054,0.393); UP_=(26,20); AT_=(0.268,0.782); J_=(0.532,0.958); UP2=(26,30); AT2=(0.577,1.144); J2=(0.629,1.342); E1=(0.77,1.05); LE1=(9,16); JE1=(0.467,0.983); E2=(0.588,0.954); LE2=(5,12); U2=(0.573,0.963)      # he shoves his rump up a little to get the leg through
def over_floor(c,l,t0,t1,lift,out=(0,0,0,0,0,0)):
    """The lower hind leg is lifted as the rump rolls over it, not dragged: `lift` mm up in the room, whichever way the trunk lies, and `out` (mm and turns of its joint) round the belly in the trunk's own frame."""
    out=np.array(out,float)*([1,1,1,1,1,1] if l=='hr' else [-1,1,1,-1,1,1])
    def fn(T,S):
        for t,s in zip(T,S):
            k=lift*np.sin(np.pi*np.clip((t-t0)/(t1-t0),0,1))**1.2*s[l+'_w'][0]
            if k>.01: s[l+'_b'][:3]+=solve(s,'spine')['pelvis'][:3,:3].T@np.array([0,0,k])
            q=np.sin(np.pi*np.clip((t-t0)/(t1-t0),0,1))**2*s[l+'_w'][0]
            if q>.001: s[l+'_b'][:3]+=out[:3]*q; s[l+'_j'][:3]+=out[3:]*q
    return c.after(fn)
def settle_flesh(c,t0,t1,E): c.go(t0,t1,soft=E['soft'],spread=E['spread'],ground=E['ground'])
def prop_down(side):
    """The head turns, the rump tips over and drops the last of the way, the lower hind leg comes out from under him, and the elbows shuffle after it."""
    E,to,(u,l,f,e)=hip(side); c=Clip(f'prop_down_{side}',LIE,to); c.aim=8.5; S=lambda **k:sided(side,**k); a=carried_by(LIE,l); b=carried_by(E,l); c.bind(**{l+'_b':a})
    c.go(.02,.45,**S(head=[-10,22,-6])); c.key(1.25,head=E['head']); c.go(.12,.5,neck=[24,*(E['neck'][1:]*1.5)]); c.key(1.2,neck=E['neck'])
    c.go(.22,.62,**S(pel=[-6,None,None,14,0,-26])); c.key(.92,pel=E['pel']+S(pel=[0,0,0,0,0,-3])['pel']); c.key(1.2,pel=E['pel']); c.go(.3,1.05,back=E['back']); c.go(.35,1.15,chest=E['chest'])
    c.step(u,*U1,E[u],16,10); c.go(U1[0],U1[1]+.1,**{u+'_j':E[u+'_j']})
    c.go(.24,.36,**{l+'_w':[1,0]}); c.go(.34,LEG_,**{l+'_b':b,l+'_j':E[l+'_j']}); c.go(1.0,1.2,**{l+'_w':[0,0]}); c.wave(lambda t,s:(s['ground'].__iadd__(np.array([0,0,PUSH_*window(t,.3,1.0,.26),FRONT_*window(t,.45,1.12,.26)])),s['tail'].__iadd__(np.array([0,-1,0,-1.4,0,0])*TAIL_*window(t,.34,1.05,.26)))); c.keys[l]=[(0.,LIE[l].copy()),(.36,LIE[l].copy()),(.9,E[l].copy())]; c.now[l]=E[l].copy()
    c.step(f,*AT_,E[f],*UP_); c.go(*J_,**{f+'_j':E[f+'_j']}); c.step(e,*E1,E[e],*LE1); c.go(*JE1,**{e+'_j':E[e+'_j']}); c.go(*SWEEP,tail=E['tail']); trail(c,.07,.13); over_floor(c,l,.34,LEG_+.1,LIFT_,OUT_); settle_flesh(c,.55,1.35,E); c.wave(lambda t,s:s['ground'].__iadd__(np.array([0,0,3*window(t,0.,.4,.1),0]))); return c.hold(1.7)
def prop_up(side):
    """Head first, then the breast comes round and the rump rolls back over both hind feet."""
    E,to,(u,l,f,e)=hip(side); c=Clip(f'prop_up_{side}',E,'lie'); c.aim=8.5; S=lambda **k:sided(side,**k); a=carried_by(E,l); b=carried_by(LIE,l); c.bind(**{l+'_b':a})
    c.go(.02,.4,**S(head=[4,-14,4])); c.key(1.35,head=LIE['head']); c.go(.1,1.0,neck=LIE['neck']); c.go(.2,.85,chest=LIE['chest']); c.go(.26,1.0,back=LIE['back']); c.go(.3,.7,**S(pel=[8,None,None,14,0,-34])); c.key(1.1,pel=LIE['pel'])
    c.step(e,*E2,LIE[e],*LE2); c.go(.30,.7,**{e+'_j':LIE[e+'_j']}); c.step(f,*AT2,LIE[f],*UP2); c.go(*J2,**{f+'_j':LIE[f+'_j']}); c.wave(lambda t,s:(s['ground'].__iadd__(np.array([0,0,PUSH2_*window(t,.35,1.0,.26),FRONT2_*window(t,.28,.95,.26)])),s['tail'].__iadd__(np.array([0,-1,0,-1.4,0,0])*TAIL_*window(t,.34,1.05,.26))))
    c.go(.24,.36,**{l+'_w':[1,0]}); c.go(.34,.98,**{l+'_b':b,l+'_j':LIE[l+'_j']}); c.key(1.12,**{l+'_w':[0,0]}); c.keys[l]=[(0.,E[l].copy()),(.4,E[l].copy()),(.98,LIE[l].copy())]; c.now[l]=LIE[l].copy()
    c.step(u,*U2,LIE[u],16,10); c.go(.7,1.2,**{u+'_j':LIE[u+'_j']}); c.go(.45,1.5,tail=LIE['tail']); trail(c); over_floor(c,l,L2_,1.06,LIFT2_,OUT2); settle_flesh(c,.2,.9,LIE); c.wave(lambda t,s:s['ground'].__iadd__(np.array([0,0,3*window(t,1.4,2.2,.12),0]))); return c.hold(1.7)
for _s in 'lr':
    for _f in (prop_down,prop_up): ALL[f'{_f.__name__}_{_s}']=(lambda f=_f,s=_s:f(s))


@clip
def prop_side():
    """Enough of that: the head goes down first, the elbow folds under it, shoulder and head land together and the spine uncurls."""
    c=Clip('prop_side',PROP,'side'); c.aim=8.5; c.bind(**{p+'_b':carried_by(PROP,p,SIDE[p+'_b']) for p in PAWS}); w=.10
    c.go(.02,.30,neck=[-14,4,2],head=[-22,4,-8],headw=[0.]); c.key(.62,neck=[-12,-12,0],head=[-14,-10,-14]); c.key(1.35,neck=SIDE['neck'],head=SIDE['head'])
    c.go(w,w+.24,chest=[-16,4,-2],back=[-24,6,8]); c.key(1.4,chest=SIDE['chest'],back=SIDE['back']); c.go(w,w+.26,pel=[0,-122,None,-6,0,-88]); c.key(1.1,pel=SIDE['pel']); c.go(w,w+.3,ground=SIDE['ground'])
    for i,p in enumerate(('fr','fl','hr','hl')): a=w-.04+.04*i; c.go(a,a+.16,**{p+'_w':[1,0]}); c.go(a+.02,a+.55+.08*i,**{p+'_b':SIDE[p+'_b'],p+'_j':SIDE[p+'_j']})
    c.wave(slap(.55,.5)); c.go(.2,1.5,tail=SIDE['tail']); return c.hold(1.5)
@clip
def side_prop():
    """He crunches up from flat on his side: head and chest come off the floor at once and the elbow slides under them."""
    c=Clip('side_prop',SIDE,'prop'); c.aim=8.5; c.bind(**{p:PROP[p] for p in PAWS}); e={p:carried_by(PROP,p,SIDE[p+'_b']) for p in PAWS}
    c.go(.02,.34,neck=[-26,16,6],head=[-10,22,-8],headw=[1.]); c.key(.95,neck=PROP['neck'],head=PROP['head']); c.go(.12,.52,chest=[-14,16,20],back=[-26,16,26]); c.key(1.1,chest=PROP['chest'],back=PROP['back']); c.go(.14,.6,pel=[0,-126,None,0,0,-72]); c.key(1.1,pel=PROP['pel']); c.go(.12,.6,ground=PROP['ground'])
    for i,p in enumerate(('fr','fl','hr','hl')): a=.10+.09*i; c.go(a,a+.42,**{p+'_b':e[p],p+'_j':PROP[p+'_j']}); c.go(a+.3,a+.55,**{p+'_w':[0,0]})
    c.go(.3,1.4,tail=PROP['tail']); return c.hold(1.3)


def prop_rest():
    """Leaning on the elbow: he looks about, loses interest, and the tail slaps the floor once or twice."""
    T=13.; c=Clip('prop_idle',PROP,'prop','loop',fps=24,tags=['idle']); c.start0=PROP; c.aim=8.5; c.exits=[0.]; h=PROP['head']
    c.go(1.4,1.85,head=h+[4,26,-3],neck=PROP['neck']+[2,5,0]); c.go(3.6,4.5,head=h+[-6,8,3],neck=PROP['neck']); c.go(6.7,7.05,head=h+[8,-22,3]); c.go(9.3,10.6,head=h); c.go(4.6,5.3,pel=PROP['pel']+[4,3,0,0,0,2.5],back=PROP['back']+[0,2,-2]); c.go(10.2,11.,pel=PROP['pel'],back=PROP['back']); c.hold(T)
    alive(c,41); return c.wave(breathe(5/T)).wave(slap(3.,.8)).wave(slap(8.1,1.)).wave(slap(8.95,.5)).wave(blink(5.6,1.6,.8))
both('prop_idle',prop_rest)


# ---- flat on his side ----
FLAT=dict(back=SIDE['back'],chest=[-19,7,4],neck=[2,5,0],head=[-40,0,-13])
CURLED=dict(back=[-22,4,6],chest=[-22,8,4],neck=[6,4,0],head=[-46,6,-14])
def flat_wash(name,p,A,at,seed,runs,rests,lifts,j=(0,0,0)):
    """Too lazy to sit up for it: the head stays on the floor, a forepaw comes to the mouth, and only the chin and the paw move."""
    def f():
        c=Clip(name,SIDE,'side',tags=['wash','side'],needs='mouth'); c.bind(**{p+'_h':carried_by(SIDE,p,host='head')}); H=np.array(at,float)
        c.go(.05,.75,neck=A['neck'],head=A['head']); c.go(.12,.95,chest=A['chest'],back=A['back']); c.go(.08,.24,**{p+'_w':[0,1]}); c.path(p+'_h',.2,(.52,H+[2,6,-44,0,-26,0,14]),(.86,H)); c.go(.2,.85,**{p+'_j':j})
        L=Licks(seed,.98,runs,rests,.54,.15).mark(c); answer(c,L,.55); t=L.end
        def fn(x,s): a,b,q=L.curve(x); s[p+'_h'][2]-=6*a; s[p+'_h'][1]+=6*b; s['head'][2]-=5*a+4*L.place(x)*window(x,.9,t,.4); s['neck'][0]+=2.4*a; s['lid']+=[.55*window(x,.7,t+.3,.5)]*2
        c.wave(fn)
        for i in lifts: a,b=L.gaps[i]; c.go(a+.1,a+.42,neck=np.array(A['neck'])+[3,14,4],head=np.array(A['head'])+[14,8,4]); c.go(b-.36,b-.02,neck=A['neck'],head=A['head'])
        c.go(t+.02,t+.6,neck=np.array(SIDE['neck'])+[2,5,0],head=SIDE['head']+[-4,6,-2]); c.key(t+1.35,neck=SIDE['neck'],head=SIDE['head']); c.go(t+.05,t+1.05,chest=SIDE['chest'],back=SIDE['back'])
        q=c.keys[p+'_h'][-1][1] if not c.steps else c.now[p+'_h']; c.path(p+'_h',t+.06,(t+.36,H+[2,6,-44,0,-26,0,14]),(t+.8,carried_by(SIDE,p,host='head'))); c.go(t+.45,t+.85,**{p+'_w':[1,0]}); c.go(t+.1,t+.85,**{p+'_j':SIDE[p+'_j']})
        c.wave(slap(L.gaps[0][0]+.2,.7)); drifting(c,seed+9,lambda x:window(x,.3,t+.9,.5),.45); return c.hold(t+1.4)
    f.__name__=name; return clip(f)
flat_wash('wash_side_r','fr',FLAT,[-8,330,276,-10,150,0,25],71,[5,2,7],[1.5,1.1],(0,))
flat_wash('wash_side_l','fl',CURLED,[11,332,277,15,163,-5,30],72,[3,6],[1.9],(),(0,-1,0))
