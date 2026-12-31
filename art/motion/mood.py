"""Faces, answers to touch, stalking and pouncing, and a few quieter habits.

The face clips move his jaw, tongue, lids and ears; the game wears them over whatever the body is doing.
Rates for the chatter and the rump wiggle are estimates, not measurements.
"""
from leap import *; from care import licks,LICK; from gaits import Gait,Past
EARS=lambda s,v,k:(s['ear_l'].__iadd__(np.array(v,float)*k),s['ear_r'].__iadd__(np.array(v,float)*k))
BACKWARD=[-16,26,16]; FORWARD=[8,-10,0]
def faceclip(fn):
    def f(): c=fn(); return c.hold(c.long)
    f.__name__=fn.__name__.rstrip('_'); return clip(f)


# ---- faces ----
def face(name,T,sound=None,at=.04):
    c=Clip(name,STAND,'stand',fps=60,tags=['face'],needs='mouth',blur=.015); c.long=T; return c.event(at,sound) if sound else c
@faceclip
def blink_():
    c=face('blink',.3); c.more['needs']='lids'; return c.go(.0001,.11,lid=[1,1]).hold(.15,'lid').key(.29,lid=[0,0])
@faceclip
def meow():
    """Short: the mouth pops open and closes more slowly."""
    c=face('meow',.62,'meow'); c.go(.02,.2,jaw=[19],tongue=[2,-5]); c.key(.3,jaw=[21]); c.key(.56,jaw=[0],tongue=[0,0]); c.go(.02,.24,head=STAND['head']+[6,0,0]); c.key(.6,head=STAND['head']); return c.wave(lambda t,s:EARS(s,FORWARD,.6*window(t,.02,.6,.2)))
@faceclip
def meow_long():
    """Demanding: opens, widens through the call, and lets it trail off."""
    c=face('meow_long',1.35,'meow'); c.go(.02,.24,jaw=[17],tongue=[2,-5]); c.key(.62,jaw=[29],tongue=[3,-8]); c.key(.9,jaw=[20]); c.key(1.25,jaw=[0],tongue=[0,0]); c.go(.02,.55,head=STAND['head']+[12,0,-3]); c.go(.85,1.33,head=STAND['head'])
    return c.wave(lambda t,s:(EARS(s,[-6,10,6],window(t,.15,1.2,.3)),s['lid'].__iadd__(.3*window(t,.25,1.1,.3))))
@faceclip
def hiss():
    c=face('hiss',1.15,'hiss'); c.go(.02,.2,jaw=[31],tongue=[4,-14]); c.key(.72,jaw=[33]); c.key(1.05,jaw=[0],tongue=[0,0]); c.go(.02,.25,head=STAND['head']+[-6,0,0],neck=STAND['neck']+[8,0,0]); c.go(.75,1.13,head=STAND['head'],neck=STAND['neck'])
    return c.wave(lambda t,s:(EARS(s,[-24,40,30],window(t,.0,1.14,.2)),s['lid'].__iadd__(.35*window(t,.05,1.05,.2))))
@faceclip
def trill():
    """Mouth all but shut; a small lift of the chin with the sound."""
    c=face('trill',.6,'trill'); c.go(.02,.18,jaw=[4],head=STAND['head']+[8,0,3]); c.key(.4,jaw=[3]); c.key(.57,jaw=[0],head=STAND['head']); return c.wave(lambda t,s:EARS(s,FORWARD,window(t,.02,.58,.2)))
@faceclip
def chatter():
    """At something out of reach: a half open mouth whose jaw shivers."""
    c=face('chatter',1.6,'chatter'); return c.wave(lambda t,s:(lambda a:(s['jaw'].__iadd__(a*(8+5*n_(TAU*8*t))),s['head'].__iadd__([a*(3+.5*n_(TAU*8*t)),0,0]),EARS(s,FORWARD,a)))(window(t,.02,1.55,.22)))


# ---- being touched ----
def pushed(name,state,posture,stand):
    """He pushes his head up into the hand, chin rising, eyes nearly shut, and lets the neck go gently (his own clip, IMG_4304 near 22-25 s)."""
    c=Clip(name,state,posture,tags=['affection']); h,n=state['head'],state['neck']; c.go(.05,.7,head=h+[24,8,-8],neck=n+[9,2,0]); c.key(1.25,head=h+[29,-6,7]); c.key(1.8,head=h+[24,4,-3]); c.go(1.9,2.9,head=h,neck=n)
    if stand: c.go(.1,.8,pel=[0,-155,284,2.5,0,0],tail=[4,20,8,40,-6,50]); c.go(1.9,2.9,pel=state['pel']); c.go(2.1,3.4,tail=state['tail'])
    c.wave(lambda t,s:(s['lid'].__setitem__(slice(None),np.maximum(s['lid'],.8*window(t,.4,2.4,.45))),EARS(s,[-6,14,10],window(t,.2,2.4,.4)))); return c.hold(3.5 if stand else 3.0)
@clip
def pet_head(): return pushed('pet_head',STAND,'stand',True)
@clip
def pet_head_sit(): return pushed('pet_head_sit',SIT,'sit',False)
@clip
def pet_head_lie(): return pushed('pet_head_lie',LIE,'lie',False)
@clip
def pet_back():
    """The rump comes up to meet the hand and the tail goes up with it."""
    c=Clip('pet_back',STAND,'stand',tags=['affection','pet_rump']); c.go(.1,.9,pel=[0,-154,293,-7,0,0],back=[7,0,0],chest=[4,0,0],neck=[4,0,0]); c.go(.05,1.0,tail=[4,46,8,74,-10,84]); c.go(.2,1.0,head=[8,0,-4]); c.key(1.7,pel=[3,-154,294,-8,0,2],head=[5,10,3])
    c.go(2.1,3.1,pel=STAND['pel'],back=STAND['back'],chest=STAND['chest'],neck=STAND['neck'],head=STAND['head']); c.go(2.1,3.6,tail=STAND['tail']); c.wave(lambda t,s:s['tail'].__iadd__(np.array([0,0,4,0,12,0])*n_(TAU*.8*t)*window(t,.8,3.,.5))); return c.wave(blink(.9,1.7,.8)).hold(3.7)
def flinch(name,state,posture):
    """A tap on the head: it ducks away, ears out, then he looks to see what that was."""
    c=Clip(name,state,posture,fps=60,tags=['react'],blur=.025); h,n=state['head'],state['neck']; c.go(.0001,.16,head=h+[-13,-10,4],neck=n+[-6,-3,0]); c.key(.5,head=h+[-10,-12,4]); c.go(.6,1.0,head=h+[8,16,-3],neck=n); c.hold(1.5,'head'); c.key(2.1,head=h)
    c.wave(lambda t,s:(s['lid'].__setitem__(slice(None),np.maximum(s['lid'],.9*window(t,0.,.5,.12))),EARS(s,BACKWARD,window(t,0.,.8,.14)))); return c.hold(2.2)
@clip
def react_head(): return flinch('react_head',STAND,'stand')
@clip
def react_head_sit(): return flinch('react_head_sit',SIT,'sit')
def _behind():
    """Something touched him behind: he bends round to look, the tail flicks."""
    c=Clip('react_back',STAND,'stand',fps=60,tags=['react','react_rump','react_tail'],blur=.03); c.go(.0001,.55,head=[-6,66,2]); c.go(.08,.7,neck=[-6,28,0],chest=[-2,12,0],back=[0,12,0],pel=[-3,-158,281,0,0,3]); c.go(1.3,1.95,head=STAND['head']); c.go(1.3,2.1,neck=STAND['neck'],chest=STAND['chest'],back=STAND['back'],pel=STAND['pel'])
    c.wave(lambda t,s:(s['tail'].__iadd__(np.array([0,0,12,0,30,8])*n_(TAU*1.9*t)*window(t,.05,1.4,.25)),EARS(s,[-8,16,8],window(t,.05,1.4,.2)))); return c.hold(2.2)
left_right('react_back',_behind)
def _shake_paw():
    """One forepaw comes up and is flicked, three times, as if it were wet."""
    c=Clip('shake_paw',STAND,'stand',fps=60,tags=['react_paw']); c.go(.0001,.4,pel=[-9,-160,282,1,0,-2.5],head=[-14,8,0]); U=np.array([24,196,66,0,112,0,34.]); c.path('fl',.12,(.5,U),(1.25,U),(1.62,STAND['fl'])); c.go(1.25,1.8,pel=STAND['pel'],head=STAND['head'])
    c.wave(lambda t,s:(lambda a:s['fl'].__iadd__([3*a,9*a,5*a,0,-13*a,0,-34*a]))(window(t,.5,1.25,.12)*n_(TAU*4*(t-.5)))); return c.hold(2.)
left_right('shake_paw',_shake_paw)
@clip
def startle():
    """All at once down and back, ears flat, back rounded, tail up; a frozen look; then he decides it was nothing."""
    c=Clip('startle',STAND,'stand',fps=60,tags=['startle'],blur=.02); c.go(.0001,.17,pel=[0,-186,246,5,0,0],back=[-22,0,0],chest=[-8,0,0],neck=[12,0,0],head=[-2,0,0]); c.hold(.95,'pel','back','chest','neck'); c.go(.03,.35,tail=[4,20,8,14,10,30]); c.go(.45,.75,head=[2,14,-2]); c.key(1.05,head=[2,-12,2])
    c.go(1.1,2.1,pel=STAND['pel'],back=STAND['back'],chest=STAND['chest'],neck=STAND['neck'],head=STAND['head']); c.go(1.2,2.5,tail=STAND['tail']); return c.wave(lambda t,s:EARS(s,BACKWARD,window(t,0.,1.5,.12))).hold(2.6)


# ---- hunting ----
def stalk_trunk(s,w):
    c,n=np.cos,np.sin; s['pel'][:]=[3*n(w),-152,214+2*c(2*w),-6,1.5*c(w-.2),1.5*n(w-.6)]; s['back'][:]=[2,-4*c(w-.2),0]; s['chest'][:]=[2,-3*c(w-.4),0]; s['neck'][:]=[-14,0,0]; s['head'][:]=[4,0,0]
    s['tail'][:]=[3*n(w-.8),-34,5*n(w-1.7),-44,10*n(w-2.6),0]; s['ear_l'][:]=s['ear_r'][:]=FORWARD; s['soft'][:]=[1*n(w-1.),0,-1.5*c(2*w),0,0,0]
STALK=Gait(190.,1.7,(.82,.80),dict(hl=0.,fl=.25,hr=.5,fr=.75),(76,96),(17.,26.),stalk_trunk,x=(27,24)); STALK=Past(STALK,[-2.0,2.4,.1,2.8,4.7,19.7,-5.8,-13.9,-14.5,-20.7,.4,.1,-3.8,-11.4,-13.2,-3.8])
@clip
def stalk(): c=Clip('stalk',STAND,'stand','loop',fps=48/STALK.cycle,tags=['stalk']); c.length=STALK.cycle; c.fn=STALK; c.stride=STALK.stride; c.exits=[.21,.71]; return c
@clip
def pounce():
    """Sinks and fixes on it, the hind feet tread, the rump wiggles faster; then his weight is thrown up and over in a short arc.
    Both forepaws pin it almost together, the nose follows them down, and he looks before he gets up, front first."""
    X=430; L=5; D=2.; c=Leap('pounce',STAND,'stand',fps=60,tags=['pounce'],blur=.02); c.loose=.6
    c.step('hl',.20,.44,[28,-48,5,3,62],16); c.step('hr',.50,.74,[-28,-66,5,-3,64],16)
    for i,(p,f) in enumerate((('hr',-58),('hl',-42),('hr',-50),('hl',-34),('hr',-44),('hl',-27))): t=1.22+.215*i-.008*i*i; c.step(p,t,t+.17,[None,f],9)
    for t,v in ((.10,[0,-156,284,0,0,0]),(.55,[3,-160,238,-3,0,2]),(.95,[-2,-164,206,-5,0,-1]),(1.6,[0,-164,207,-4,0,0]),(2.2,[0,-158,209,-2,0,0]),(2.44,[0,-140,212,3,0,0]),(2.5,[0,-134,214,6,0,0])): c.key(t,pel=v)
    for t,pt,r in ((.60,14,0),(.68,29,-2),(.76,27,-3),(.85,7,-1),(.94,-14,2),(1.02,-19,3),(1.12,-15,2)): c.key(t+D,pel=[0,None,None,pt,0,r])
    c.key(3.34,pel=[3,X-172,254,-9,-1,1]); c.key(3.66,pel=[0,X-164,272,-2,0,-1]); c.key(4.0,pel=STAND['pel']+[0,X,0,0,0,0])
    for t,b,ch in ((.1,0,0),(.6,-3,0),(1.0,-3,1),(1.7,-4,1),(2.3,-9,-1),(2.5,-15,-3),(2.6,-13,6),(2.7,7,9),(2.78,8,4),(2.88,-2,0),(2.96,-15,-3),(3.05,-26,-6),(3.16,-24,-5),(3.4,-13,-2),(3.8,0,0)): c.key(t,back=[b,0,0],chest=[ch,0,0])
    for t,n,h in ((.02,-3,3),(.45,-16,-4),(1.0,-20,2),(1.8,-22,4),(2.42,-20,6),(2.56,-4,6),(2.68,2,2),(2.80,-2,-14),(2.92,-6,-30),(3.06,-16,-40),(3.28,-18,-36),(3.56,-10,-14),(3.8,-1,6),(4.0,-3,3)): c.key(t,neck=[n,0,0],head=[h,0,0])
    for t,q in ((.1,[4,-20,8,-60,10,-6]),(.8,[2,-40,6,-58,14,6]),(1.6,[-2,-42,-6,-60,-10,8]),(2.4,[2,-42,6,-62,8,4]),(2.62,[4,-30,10,-54,16,-20]),(2.76,[2,0,4,-26,8,-30]),(2.94,[-2,26,-4,4,-6,-16]),(3.12,[-6,34,-12,24,-18,12]),(3.4,[-2,4,-2,-14,-10,24]),(3.75,[6,-20,12,-46,18,0]),(4.15,STAND['tail'])): c.key(t,tail=q)
    c.fly=dict(t0=2.5,t1=2.715,t2=2.94,p=(98,276),v=(1080,1050),to=((2.9,X-44,246),(3.15,X-34,226),(3.42,X-14,240),(3.8,X+14,260)),soft=(1.05,1.8),damp=(.95,.62),t3=3.35,t4=3.95); c.event(2.715,'launch'); c.event(2.935,'land'); c.event(2.95,'touch')
    c.free('fr',2.555,2.925,[-23,X+62,L,0,72,0,0],(2.63,[32,54,-186,0,110,0,30]),(2.71,[27,108,-140,0,118,0,36]),(2.83,[24,152,-168,0,100,0,16]))
    c.free('fl',2.575,2.95,[23,X+74,L,0,72,0,0],(2.655,[34,72,-188,0,108,0,28]),(2.74,[27,114,-138,0,118,0,36]),(2.86,[24,158,-168,0,100,0,16]))
    for t,j in ((.6,0),(1.0,12),(2.3,12),(2.52,0)): c.key(t,hl_j=[j,0,0],hr_j=[j,0,0])
    for t,j in ((2.45,0),(2.58,-12),(2.70,0)): c.key(t,fl_j=[j,0,0],fr_j=[j,0,0])
    c.settle('hl',2.57,2.705,106); c.settle('hr',2.58,2.695,106)
    c.free('hl',2.715,3.12,[31,X-110,L,3,64,0,0],(2.78,[36,-108,-206,0,120,0,26]),(2.89,[41,-46,-184,0,108,0,22]),(3.02,[42,14,-206,0,88,0,14]))
    c.free('hr',2.705,3.04,[-33,X-140,L,-3,64,0,0],(2.77,[36,-112,-204,0,120,0,26]),(2.86,[41,-50,-182,0,108,0,22]),(2.96,[42,4,-206,0,88,0,14]))
    c.step('fr',3.44,3.66,spot('fr',X,0),16); c.step('hr',3.60,3.80,spot('hr',X,0),14); c.step('fl',3.72,3.92,spot('fl',X,0),16); c.step('hl',3.86,4.05,spot('hl',X,0),12)
    c.hold(4.15)
    for t,f in ((2.44,16),(2.715,120),(2.94,X-130),(3.2,X-50),(3.7,X)): c.root(t,0,f)
    def wiggle(t,s): a=window(t,1.15,2.5,.4); r=TAU*(1.7*(t-1.15)+.45*(t-1.15)**2); s['pel'][0]+=9*a*n_(r); s['pel'][5]+=3.2*a*n_(r); s['back'][1]-=5*a*n_(r); s['tail'][4]+=22*a*n_(r*.8-.8); EARS(s,FORWARD,window(t,.4,3.3,.4))
    return c.wave(wiggle)


# ---- quieter habits ----
def _look_back():
    """Seated, he turns to look over his shoulder; the chest follows a little."""
    c=Clip('look_back',SIT,'sit',tags=['look']); c.go(.0001,.75,head=[4,72,-4]); c.go(.12,1.0,neck=[-14,30,0],chest=[-10,14,0]); c.key(1.9,head=[8,64,-6]); c.go(2.3,3.2,head=SIT['head']); c.go(2.35,3.4,neck=SIT['neck'],chest=SIT['chest']); return c.wave(blink(1.3,.7)).hold(3.6)
left_right('look_back',_look_back)
