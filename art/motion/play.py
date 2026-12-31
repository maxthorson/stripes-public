"""Stretches, yawns, paws, rolling, kneading and rubbing.

Timing: a yawn lasts about 2 s (Gallup 2016, cats 1.97 s). Kneading paws take turns,
a push every 1 to 2 s per paw. Shapes are posed by eye from general knowledge of cats and still need his own videos.
"""
from clips import *


def tremble(t,a,b,rate=9.): return window(t,a,b,.4)*n_(TAU*rate*t)
def left_right(name,make):
    """make() builds the left version; the right one is its mirror about his midline, rejoined to the shared poses."""
    def go(side,flip):
        def f(): c=make(); c.name=f'{name}_{side}'; c.start0=c.start; return c if not flip else swapped(c)
        f.__name__=f'{name}_{side}'; return clip(f)
    go('l',False); go('r',True)
def swapped(c):
    """Mirror the movement, not the shared pose: he starts and ends in the same pose either way."""
    def dif(a,ref): return a-ref
    S0=c.start; M0=mirror(S0); sw=lambda k:k[0]+'lr'['rl'.index(k[1])]+k[2:] if k[:2] in PAWS else {'ear_l':'ear_r','ear_r':'ear_l'}.get(k,k); mir=lambda v,k:mirror({**copy(Z),k:np.array(v,float)})[sw(k)]
    c.keys={sw(k):[(t,S0[sw(k)]+mir(v,k)-M0[sw(k)]) for t,v in ks] for k,ks in c.keys.items()}; new=[]
    f=lambda p,v:S0[sw(p)]+mir(v,p)-M0[sw(p)]
    for op in c.steps:
        if op[0]=='path': _,p,ks=op; new.append(('path',sw(p),[(t,f(p,v)) for t,v in ks]))
        elif op[0]=='settle': new.append((op[0],sw(op[1]),*op[2:]))
        else: p,t0,t1,a,b,l,k=op; new.append((sw(p),t0,t1,f(p,a),f(p,b),l,k))
    c.steps=new; over=c.over; c.over=[lambda t,s,fn=fn:s.update(mirror(_run(fn,t,mirror(s)))) for fn in over]; last=c.last; c.last=[lambda T,S,fn=fn:_all(fn,T,S) for fn in last]; c.rootkeys=[(t,v*[-1,1,-1,1]) for t,v in c.rootkeys]; return c
def _run(fn,t,s): fn(t,s); return s
def _all(fn,T,S):
    m=[mirror(s) for s in S]; fn(T,m); [s.update(mirror(x)) for s,x in zip(S,m)]


@clip
def stretch_bow():
    """Forepaws walk far out, the chest sinks low, the rump stays high. He pulls, eases, and pulls deeper with a small tremble;
    then he pours himself forward over his paws, one hind leg is drawn out long behind him off the floor, the other trails after it."""
    X=116.; F=lambda p,lift=None:STAND[p]+[0,X if p[0]=='f' else 0,0,0,0 if lift is None else lift-STAND[p][4],0,0]
    c=Clip('stretch_bow',STAND,'stand',tags=['stretch'])
    c.key(.2,pel=[-3,-164,281,-1,0,-2]); c.step('fr',.12,.46,F('fr',76)-[0,62,0,0,0,0,0],22); c.step('fl',.40,.82,F('fl',62),24); c.step('fr',.80,1.18,F('fr',58),18); c.settle('fl',.95,1.7,27); c.settle('fr',1.2,1.85,27)
    c.key(.75,pel=[4,-170,288,-14,0,2.5],back=[2,0,-2]); c.go(.75,1.85,pel=[0,-186,296,-34,0,0],back=[13,0,0]); c.go(.35,1.95,chest=[16,0,0]); c.go(.5,2.05,neck=[15,0,0])
    c.go(.15,.9,head=[-18,0,0]); c.key(1.9,head=[2,0,0]); c.go(.5,1.9,tail=[4,30,8,55,10,40])
    c.key(2.25,pel=[-2,-182,294,-32,1,-1],back=[11,-1,0]); c.key(2.95,pel=[1,-189,297,-35,0,1],back=[14.5,.8,0],chest=[16,0,0],neck=[17,0,0],head=[18,0,5]); c.key(2.9,tail=[-8,40,-16,70,-24,58])
    c.wave(lambda t,s:(s['pel'].__iadd__([0,0,0,0,0,.4*tremble(t,2.6,3.5)]),s['fl'].__setitem__(6,s['fl'][6]-6*window(t,2.4,3.6)),s['fr'].__setitem__(6,s['fr'][6]-6*window(t,2.55,3.7)),s['lid'].__setitem__(slice(None),.8*window(t,2.1,3.7,.5))))
    c.settle('fl',3.4,4.15,STAND['fl'][4]); c.settle('fr',3.5,4.25,STAND['fr'][4])
    # The chest leads up and forward, the back sags after it, the hips are towed along last.
    c.go(3.25,4.4,pel=[4,-106,272,-1,0,1]); c.go(3.2,4.2,chest=[6,0,0]); c.go(3.35,4.5,back=[9,0,0]); c.go(3.2,4.4,neck=[2,0,0]); c.key(4.2,head=[14,0,-3]); c.key(5.1,pel=[12,-64,277,0,-1,3],back=[8,0,0]); c.key(5.8,pel=[-6,-50,281,0,.5,-2])
    c.settle('hr',3.7,4.55,100); c.settle('hl',4.2,5.5,92); h=STAND['hr']
    c.path('hr',4.5,(4.78,[h[0]-4,h[1]-22,34,-4,128,0,26]),(5.10,[h[0]-6,h[1]-28,46,-5,134,-3,14]),(5.46,[h[0]-2,h[1]+50,30,0,104,0,22]),(5.72,h+[0,X,0,0,0,0,0]))
    c.step('hl',5.70,6.14,STAND['hl']+[0,X,0,0,0,0,0],22)
    c.key(5.2,head=[4,0,3]); c.key(6.1,head=STAND['head']); c.go(5.2,6.3,back=STAND['back'],chest=STAND['chest'],neck=STAND['neck']); c.go(3.5,4.8,tail=[4,-4,8,-20,10,-6]); c.key(5.4,tail=[14,-14,24,-34,30,6]); c.key(6.6,tail=STAND['tail']); c.key(6.5,pel=STAND['pel']+[0,X,0,0,0,0])
    c.hold(6.8); c.root(4.0,0,0); c.root(6.3,0,X); return c


@clip
def stretch_arch():
    """Paws draw together, the back is pulled up from the loins forward into a high bridge, the head hangs; he sways on tiptoe and lets go in the other order."""
    c=Clip('stretch_arch',STAND,'stand',tags=['stretch']); c.step('hl',.1,.45,[23,-40,5,0,74,0,0],16); c.step('hr',.4,.75,[-23,-56,5,0,75,0,0],16)
    c.key(.25,pel=[3,-158,278,0,0,2]); c.go(.3,1.45,pel=[-2,-131,265,42,0,-1]); c.go(.3,1.5,back=[-63,0,0]); c.go(.45,1.7,chest=[-25.5,0,0]); c.go(.7,1.9,neck=[-16,0,0]); c.go(.5,1.8,tail=[4,-44,8,-74,10,-30]); c.go(.6,1.95,head=[-39,0,0])
    c.settle('hl',.9,1.7,86); c.settle('hr',1.0,1.8,88)
    c.key(2.45,pel=[2,-131,267,44,0,1],back=[-67.5,1,0],head=[-41,0,2],tail=[-10,-40,-18,-70,-26,-20]); c.wave(lambda t,s:(s['pel'].__iadd__([0,0,0,0,0,.4*tremble(t,1.8,2.8)]),s['lid'].__setitem__(slice(None),.85*window(t,1.4,3.0,.5))))
    c.go(2.75,3.85,pel=[2,-156,279,-3,0,-1]); c.go(2.7,3.75,back=[5,0,0]); c.go(2.65,3.7,chest=[3,0,0]); c.go(2.9,4.0,neck=[4,0,0],head=[12,0,0]); c.key(4.7,pel=STAND['pel'],back=STAND['back'],chest=STAND['chest'],neck=STAND['neck']); c.go(2.8,4.4,tail=STAND['tail']); c.step('hl',3.0,3.36,STAND['hl'],16); c.step('hr',3.4,3.76,STAND['hr'],16); c.key(4.8,head=STAND['head']); return c.hold(4.9)


def yawning(name,state,posture):
    """Slow opening, a held peak with the head back and eyes shut, a quicker close, then a lick of the lips."""
    c=Clip(name,state,posture,tags=['yawn'],needs='mouth'); h=state['head']; n=state['neck']
    c.go(.2,1.25,head=h+[24,0,-5],neck=n+[8,0,0]); c.go(.25,1.2,jaw=[52]); c.key(1.65,jaw=[56]); c.key(2.2,jaw=[0]); c.go(.35,1.2,tongue=[5,-16]); c.key(2.1,tongue=[0,0]); c.go(.4,1.1,lid=[1,1]); c.hold(1.9,'lid'); c.key(2.7,lid=[0,0]); c.go(1.65,2.6,head=h,neck=n)
    c.go(2.55,2.75,jaw=[9],tongue=[13,12]); c.key(3.0,jaw=[0],tongue=[0,0]); c.event(.35,'yawn'); c.hold(3.3)
    return c.wave(lambda t,s:(s['ear_l'].__iadd__(np.array([-16,26,16])*window(t,.7,2.0,.5)),s['ear_r'].__iadd__(np.array([-16,26,16])*window(t,.7,2.0,.5)),s['soft'].__isub__(np.array([0,0,3,0,0,4.])*window(t,.5,1.9,.7))))
@clip
def yawn(): return yawning('yawn',SIT,'sit')
@clip
def yawn_lie(): return yawning('yawn_lie',LIE,'lie')


def _poke():
    """A slow, careful reach: he looks at it, the paw hangs, touches, waits, touches again."""
    c=Clip('poke',SIT,'sit',tags=['play']); f=SIT['fl']; c.go(.05,.6,head=[-16,-4,4]); c.go(.15,.8,pel=[-7,-88,None,53,-2,-2],chest=[-10,-2,0])
    c.path('fl',.3,(.62,[27,170,46,-2,122,0,34]),(1.05,[26,226,108,-3,96,0,22]),(1.5,[24,286,98,-3,60,0,2]),(1.72,[24,294,84,-3,52,0,-10]),(1.95,[24,290,86,-3,54,0,-6]),(2.25,[24,276,112,-3,68,0,8]),(2.5,[24,298,82,-3,50,0,-12]),(2.75,[24,292,86,-3,56,0,-4]),(3.15,[26,216,96,-2,104,0,26]),(3.5,[26,168,40,0,112,0,26]),(3.75,f))
    c.go(1.0,1.6,pel=[-8,-78,None,48,-3,-2],chest=[-4,-4,0]); c.key(1.72,head=[-20,-5,8]); c.go(2.7,3.6,pel=SIT['pel'],chest=SIT['chest']); c.go(3.0,3.8,head=SIT['head']); c.event(1.74,'touch'); c.event(2.52,'touch')
    c.wave(lambda t,s:(s['ear_l'].__iadd__(np.array([4,-10,0])*window(t,.6,2.8)),s['ear_r'].__iadd__(np.array([4,-10,0])*window(t,.6,2.8)))); return c.hold(4.0)
def _bat():
    """Two quick swipes from above. A strike takes about a tenth of a second; the lift before it is slower."""
    c=Clip('bat',SIT,'sit',fps=60,tags=['play']); f=SIT['fl']; c.go(.05,.45,head=[4,-6,2]); c.go(.1,.6,pel=[-8,-88,None,57,-3,-3],chest=[-8,-2,0])
    U=[40,232,206,-6,82,0,16]; H=[8,276,96,14,58,0,34]; c.path('fl',.2,(.45,[30,176,70,-2,120,0,30]),(.8,U),(.95,[42,234,212,-8,80,0,6]),(1.07,H),(1.2,[4,250,84,14,86,0,40]),(1.42,[36,236,196,-6,84,0,14]),(1.52,[40,240,202,-8,80,0,4]),(1.64,H),(1.8,[6,244,80,12,92,0,40]),(2.1,[24,176,48,2,116,0,28]),(2.35,f))
    c.go(.95,1.08,pel=[-6,-82,None,53,-1,-1]); c.key(1.45,pel=[-8,-88,None,57,-3,-3]); c.key(1.64,pel=[-6,-80,None,52,-1,-1]); c.go(.95,1.12,head=[-12,-2,-2]); c.key(1.42,head=[2,-6,2]); c.key(1.68,head=[-14,-2,-2]); c.go(1.9,2.5,pel=SIT['pel'],chest=SIT['chest'],head=SIT['head']); c.event(1.05,'touch'); c.event(1.62,'touch')
    c.wave(lambda t,s:(s['ear_l'].__iadd__(np.array([-4,14,8])*window(t,.7,1.9)),s['ear_r'].__iadd__(np.array([-4,14,8])*window(t,.7,1.9)))); return c.hold(2.7)
left_right('poke',_poke); left_right('bat',_bat)


BODY=('pel','back','chest','neck','head','tail','ground','ear_l','ear_r')
@clip
def roll_back():
    """From his side he throws the upper legs over and the trunk follows onto his back."""
    c=Clip('roll_back',SIDE,'back',tags=['roll']); c.go(.05,.5,head=[-10,10,4],neck=[-10,6,0]); c.key(1.5,head=BACK['head'],neck=BACK['neck'])
    c.go(.15,.55,pel=[0,-120,90,0,0,-78]); c.key(1.45,pel=BACK['pel']); c.go(.3,1.5,back=BACK['back'],chest=BACK['chest'],ground=BACK['ground'],ear_l=BACK['ear_l'],ear_r=BACK['ear_r']); c.go(.2,1.7,tail=BACK['tail'])
    for p,a in zip(('fl','hl','fr','hr'),(.1,.2,.4,.5)): c.go(a,a+1.05,**{p+'_b':BACK[p+'_b'],p+'_j':BACK[p+'_j']})
    return c.hold(1.9)
@clip
def roll_side():
    c=Clip('roll_side',BACK,'side',tags=['roll']); c.go(.05,.6,head=[-8,8,4],neck=[-10,4,0]); c.key(1.3,head=SIDE['head'],neck=SIDE['neck']); c.go(.15,1.15,pel=[0,-120,90,0,0,-79]); c.key(1.5,pel=SIDE['pel']); c.go(.15,1.3,back=SIDE['back'],chest=SIDE['chest'],ground=SIDE['ground'],ear_l=SIDE['ear_l'],ear_r=SIDE['ear_r']); c.go(.2,1.5,tail=SIDE['tail'])
    for p,a in zip(('fl','hl','fr','hr'),(.15,.25,.1,.2)): c.go(a,a+1.05,**{p+'_b':SIDE[p+'_b'],p+'_j':SIDE[p+'_j']})
    return c.hold(1.7)
@clip
def back_idle():
    T=11.; c=Clip('back_idle',BACK,'back','loop',fps=24,tags=['idle']); c.exits=[0.]; c.go(2.,3.2,head=BACK['head']+[0,-34,-20],neck=BACK['neck']+[0,-22,0]); c.go(6.4,7.8,head=BACK['head'],neck=BACK['neck']); c.hold(T)
    def paws(t,s): a=window(t,3.4,5.4,.6); s['fl_b'][:]+=np.array([0,16,12,0,-30,0,-20])*a; b=window(t,7.8,9.6,.6); s['hr_b'][:]+=np.array([0,-14,10,0,-12,0,-10])*b; s['tail'][4]+=24*window(t,4,9,1.)*n_(TAU*(t-4)/2.5)
    return c.wave(paws).wave(breathe(4/T)).wave(blink(5.,3.))
@clip
def roll_wriggle():
    """Side to side on his back: the hips lead one way while the chest and head go the other."""
    c=Clip('roll_wriggle',BACK,'back',tags=['roll','affection']); T=5.6; w=TAU/1.7
    def fn(t,s): a=window(t,.15,T-.25,.8); x=n_(w*t)*a; y=n_(w*t-1.1)*a; z=n_(w*t+.7)*a; s['pel'][5]+=24*x; s['pel'][4]+=7*y; s['back'][1]-=20*y; s['chest'][1]-=14*y; s['back'][2]-=10*y; s['neck'][1]+=16*y; s['head'][1]+=20*z; s['head'][2]+=12*x; s['tail'][[0,2,4]]+=np.array([18,30,40])*n_(w*t-1.8)*a; \
        [s[p+'_b'].__iadd__(np.array([12*n_(w*t+q)*a,9*n_(w*t*.5+q)*a,10*n_(w*t+q+1)*a,0,18*n_(w*t+q)*a,0,0])) for p,q in (('fl',0),('fr',2.2),('hl',1.2),('hr',3.3))]
    return c.wave(fn).hold(T)


@clip
def knead():
    """Forepaws take turns: a push down and forward with spread toes, then a slow pull back. The shoulders rock with it."""
    c=Clip('knead',LIE,'lie',tags=['affection']); U=(.72,8); P=U[0]; a={'fl':[32,234,5,-2,34,0,0],'fr':[-32,234,5,2,34,0,0]}; pull={'fl':[31,220,24,-1,72,0,40],'fr':[-31,220,24,1,72,0,40]}
    c.go(.1,.9,pel=[0,-126,128,30,0,0],neck=[20,0,0],ground=[1,1,8,46]); c.go(.1,1.0,head=[-14,0,0]); t=1.0; c.path('fr',.25,(.6,pull['fr']),(.95,a['fr'])); c.path('fl',.65,(1.0,pull['fl']),(1.35,a['fl'])); t=1.35
    for i in range(U[1]):
        p=('fr','fl')[i%2]; c.path(p,t+.04,(t+.36,pull[p]),(t+.36+.32,a[p])); t+=P
    c.wave(lambda x,s,e=t:(lambda k,q:(s['pel'].__iadd__([4*q*k,0,0,0,0,2.4*q*k]),s['chest'].__iadd__([0,2.*q*k,1.5*q*k]),s['head'].__iadd__([1.5*k*abs(q),0,-2.*q*k])))(window(x,1.1,e+.2,.4),n_(TAU*(x-1.35)/(2*P))))
    c.wave(blink(2.2,2.6,.75)); c.wave(blink(5.2,1.8,.75))
    for i in range(U[1]): c.event(1.35+P*i+.6,'knead')
    c.path('fr',t+.05,(t+.4,[-36,246,26,2,60,0,24]),(t+.75,LIE['fr'])); c.path('fl',t+.45,(t+.8,[35,252,26,-2,60,0,24]),(t+1.15,LIE['fl'])); c.go(t+.3,t+1.25,pel=LIE['pel'],neck=LIE['neck'],ground=LIE['ground'],head=LIE['head']); return c.hold(t+1.4)


def _rub():
    """Cheek first, low to high: the head dips, turns and presses up and along, the shoulder leans after it. Tail up."""
    c=Clip('head_rub',STAND,'stand',tags=['affection']); c.go(.0001,1.0,tail=[4,55,8,82,-12,92])
    c.step('fl',.35,.72,[34,196,5,4,76,0,0],18); c.go(.1,.75,pel=[5,-154,278,-3,3,1],back=[-3,4,0],chest=[-8,6,2],neck=[-22,6,0],head=[-26,14,-10])
    for a,k in ((.75,1.),(2.05,.9)):
        c.key(a+.55,pel=[13,-148,277,-2,8*k,4],back=[-2,7,2],chest=[-5,12*k,5],neck=[-10,16*k,0],head=[-6,34*k,-38*k]); c.key(a+.95,pel=[14,-142,279,0,9*k,4],back=[0,8,2],chest=[0,13*k,5],neck=[4,16*k,0],head=[16,40*k,-30*k])
        if a<2: c.key(a+1.3,pel=[6,-152,277,-3,4,1],back=[-3,4,0],chest=[-8,6,2],neck=[-20,7,0],head=[-24,14,-12])
    c.event(1.1,'rub'); c.event(2.4,'rub'); c.go(3.05,4.0,pel=STAND['pel'],back=STAND['back'],chest=STAND['chest'],neck=STAND['neck'],head=STAND['head']); c.go(3.2,4.4,tail=STAND['tail']); c.step('fl',3.5,3.85,STAND['fl'],16)
    c.wave(lambda t,s:(s['lid'].__setitem__(slice(None),.75*window(t,.9,3.1,.4)),s['ear_l'].__iadd__(np.array([-8,18,14])*window(t,1.,3.1)))); return c.hold(4.5)
left_right('head_rub',_rub)
