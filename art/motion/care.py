"""Washing, scratching, shaking, sniffing, looking up, crouching, eating and drinking.

Timing: one lick stroke about every 0.69 s (Noel & Hu 2018, PMC6298077 has the tongue path);
a cat's body shake runs near 6 to 9 Hz (Dickerson 2012, PMC3481573). No measured rate was found
for scratching or lapping on a cat like him: 5 and 3.5 Hz here are estimates to compare with video.
"""
from play import *
LICK=.69


def licks(c,paw,t0,n,head,every=LICK,bob=7.,slide=11.):
    """Tongue out on the up stroke. The head does the work, so the paw (if any) slides back in its frame."""
    a=np.zeros(3); a[0]=1
    for i in range(n): c.event(t0+(i+.25)*every,'lick')
    def fn(t,s):
        u=(t-t0)/every
        if not 0<=u<=n: return
        e=float(ease(min(u,n-u)/.3)); k=n_(TAU*(u%1)-.9)+n_(.9); up=.5-.5*np.cos(TAU*np.clip((u%1)/.62,0,1))
        s['head'][0]+=e*bob*.5*k; s['neck'][0]+=e*bob*.3*k; s['jaw'][0]+=e*13*up; s['tongue'][:]+=e*np.array([15*up,14*n_(TAU*(u%1))*up])
        if paw: s[paw+'_h'][2]-=e*slide*.5*k
        s['lid']+=e*.35
    return c.wave(fn)


# ---- paw, then face ----
MOUTH=np.array([13,328,281,20,165,0,25.]); EAR=np.array([48,264,380,0,255,0,50.]); BROW=np.array([46,280,366,-10,262,0,50.]); CHEEK=np.array([42,304,340,-20,235,0,50.])      # elbow low, forearm up beside the cheek


SCR=np.array([143,33,152,0,-20,0,30.])
def _scratch():
    """Curls toward the foot, squints, two bursts of quick strokes at the neck, then puts the foot back."""
    c=Clip('scratch',SIT,'sit',fps=60,tags=['scratch']); c.bind(hl_b=[112,-40,110,0,20,0,30]); A=dict(back=[-24,21,0],chest=[-20,23,0],neck=[-10,20,0]); T0,T1=1.35,2.55; T2,T3=2.8,3.6
    c.go(.05,1.0,pel=[-16,-90,None,36,-9,-20],**A); c.go(.05,1.0,head=[-20,60,36]); c.go(.35,.95,hl_w=[1,0]); c.go(.55,1.2,hl_b=SCR); c.go(.3,1.1,hl_j=[20,0,0]); c.hold(T3+.15)
    c.go(T3+.15,T3+.75,hl_b=[112,-40,110,0,20,0,30]); c.go(T3+.4,T3+1.05,hl_w=[0,0],hl_j=SIT['hl_j']); c.go(T3+.35,T3+1.4,pel=SIT['pel'],back=SIT['back'],chest=SIT['chest'],neck=SIT['neck']); c.go(T3+.4,T3+1.5,head=SIT['head'])
    def fn(t,s):
        w=window(t,T0,T1,.16)+window(t,T2,T3,.16)
        if w>0: a=n_(TAU*5.*t); b=n_(TAU*5.*t+1.3); s['hl_b'][:]+=w*np.array([4*b,15*a,13*b,0,9*a,0,10*a]); s['head'][:]+=w*np.array([1.6*b,1.2*a,1.5*a]); s['pel'][5]+=w*.7*a; s['lid']+=[.75*min(w,1),.6*min(w,1)]; s['ear_l']+=np.array([-14,18,-10])*w
    return c.wave(fn).hold(T3+1.7)
left_right('scratch',_scratch)


@clip
def shake():
    """Starts at the head and runs down the back to the tail."""
    c=Clip('shake',STAND,'stand',fps=60,tags=['shake']); F=6.2
    c.go(.02,.35,pel=[0,-156,272,-1,0,0],head=[-14,0,0],neck=[-10,0,0]); c.hold(1.45); c.go(1.45,1.95,pel=STAND['pel'],head=STAND['head'],neck=STAND['neck'])
    def fn(t,s):
        a=lambda lag,x,y:window(t,x,y,.22)*n_(TAU*F*(t-lag)); h=a(0,.22,1.2); n=a(.018,.24,1.25); b=a(.04,.3,1.4); p=a(.06,.4,1.5)
        s['head'][2]+=30*h; s['head'][1]+=5*h; s['neck'][2]+=11*n; s['chest'][2]+=9*b; s['back'][2]-=3*b; s['pel'][5]+=5*p; s['pel'][0]+=2*p; s['soft'][0]+=4*a(.075,.35,1.5); s['soft'][3]+=3*b
        s['tail'][2]+=12*a(.09,.5,1.65); s['tail'][4]+=26*a(.12,.55,1.7); q=a(.03,.22,1.25); s['ear_l']+=np.array([0,16*q,22*q]); s['ear_r']+=np.array([0,-16*q,-22*q]); s['lid']+=.9*window(t,.22,1.3,.15)
    return c.wave(fn).hold(2.1)


@clip
def sniff():
    """Leans down to a spot, whisks over it with quick little nose movements, then thinks about it."""
    c=Clip('sniff',STAND,'stand',tags=['look']); D_=dict(pel=[0,-150,274,-11,0,0],back=[-2,0,0],chest=[-14,0,0],neck=[-34,0,0])
    c.go(.1,1.05,**D_); c.go(.05,1.1,head=[-56,0,0]); c.key(1.7,head=[-42,9,3]); c.key(2.3,head=[-45,-8,-3]); c.go(2.6,3.6,pel=STAND['pel'],back=STAND['back'],chest=STAND['chest'],neck=STAND['neck']); c.go(2.6,3.5,head=[6,-5,0]); c.key(4.2,head=STAND['head'])
    c.wave(lambda t,s:(s['head'].__iadd__(np.array([1.5*n_(TAU*4.5*t),0,0])*window(t,1.,2.6,.2)),s['ear_l'].__iadd__(np.array([10,-8,0])*window(t,.8,2.8)),s['ear_r'].__iadd__(np.array([10,-8,0])*window(t,.8,2.8)))); c.event(1.2,'sniff'); return c.hold(4.3)
@clip
def look_up():
    """Chin up, something high is interesting; follows it a little and lets it go."""
    c=Clip('look_up',STAND,'stand',tags=['look']); c.go(.05,.75,head=[36,-6,0]); c.go(.1,.9,neck=[8,-3,0],pel=[0,-162,281,3,0,0]); c.go(1.5,2.0,head=[42,14,3]); c.go(2.7,3.6,head=STAND['head'],neck=STAND['neck'],pel=STAND['pel'])
    c.wave(lambda t,s:(s['tail'].__iadd__(np.array([0,0,6,0,14,0])*n_(TAU*.9*t)*window(t,.4,3.3,.6)),s['ear_l'].__iadd__(np.array([10,-8,0])*window(t,.3,3.)),s['ear_r'].__iadd__(np.array([10,-8,0])*window(t,.3,3.)))); return c.hold(3.7)


# ---- low to the ground ----
@clip
def crouch_down():
    """Head and eyes first; the hind feet tread in, the breast sinks between the elbows, and the hips let go last, with the tail after them."""
    from mouth import trail
    c=Clip('crouch_down',STAND,'crouch',tags=['crouch']); C=CROUCH; c.make_room=False
    c.go(.0001,.34,head=[-14,6,0],neck=[-20,0,0]); c.key(.80,head=[-10,2,0]); c.key(1.5,head=C['head'],neck=C['neck'])
    c.step('hr',.16,.44,C['hr'],14); c.step('fr',.30,.52,C['fr'],8); c.step('hl',.50,.76,C['hl'],14); c.step('fl',.66,.86,C['fl'],8)
    c.go(.14,.62,pel=[-4,-152,252,-10,0,2]); c.key(.98,pel=[3,-150,212,-9,0,-1.6]); c.key(1.30,pel=C['pel'])
    c.go(.16,.70,chest=[-3,0,2]); c.key(1.25,chest=C['chest']); c.go(.2,1.2,back=C['back']); c.go(.2,.8,fl_j=C['fl_j'],fr_j=C['fr_j'],hl_j=C['hl_j'],hr_j=C['hr_j'])
    c.go(.80,1.5,tail=C['tail']); trail(c,.08,.18); thud(c,1.22,7.,fall=.10,up=.3,belly=5.); return c.hold(1.75)
@clip
def crouch_up():
    """The head lifts and looks, the breast follows, and the hips come up last and a little too far."""
    from mouth import trail
    c=Clip('crouch_up',CROUCH,'stand',tags=['crouch']); S=STAND; c.make_room=False
    c.go(.0001,.36,head=[4,-6,0],neck=[-8,0,0]); c.key(1.0,head=[2,-3,0],neck=S['neck']); c.key(1.7,head=S['head'])
    c.go(.12,.60,pel=[2,-150,214,5,0,-1.6],chest=[2,0,-1]); c.key(1.02,pel=[-3,-155,276,0,0,1.6]); c.key(1.36,pel=S['pel']+[0,0,3,-1,0,0]); c.key(1.72,pel=S['pel']); c.key(1.2,chest=S['chest'])
    c.step('fr',.26,.50,S['fr'],8); c.step('hr',.52,.82,S['hr'],14); c.step('fl',.72,.94,S['fl'],8); c.step('hl',.94,1.22,S['hl'],14); c.go(.2,1.1,back=S['back'],fl_j=S['fl_j'],fr_j=S['fr_j'],hl_j=S['hl_j'],hr_j=S['hr_j'])
    c.go(.40,1.45,tail=S['tail']); trail(c,.09,.20); return c.hold(1.8)
@clip
def crouch_idle():
    """Watching something. Small treads of the hips, a tail tip that cannot keep still."""
    T=6.; c=Clip('crouch_idle',CROUCH,'crouch','loop',tags=['idle','crouch']); c.exits=[0.]; c.go(1.2,1.8,head=[-4,14,0]); c.go(3.2,3.8,head=[-10,-10,2]); c.go(5.,5.8,head=CROUCH['head']); c.hold(T)
    c.wave(lambda t,s:(s['pel'].__iadd__(np.array([3.5*n_(TAU*2*t/T*2),0,0,0,0,1.2*n_(TAU*2*t/T*2)])*ease(min(t-2.,4.6-t)/.6)),s['tail'].__iadd__([0,0,8*n_(TAU*4*t/T),0,22*n_(TAU*4*t/T-.8)+22*n_(.8),0]))); return c.wave(breathe(3/T,.8))


FEED=dict(pel=[0,-150,184,-8,0,0],chest=[5,0,0],neck=[-64,0,0])
@clip
def eat():
    """Rump high, elbows bent. Bites, lifts his head to chew, goes back down."""
    T=7.5; c=Clip('eat',CROUCH,'crouch','loop',tags=['eat'],needs='mouth'); c.exits=[0.]; c.go(.1,.9,**FEED); c.go(.05,.95,head=[-56,0,0]); c.key(2.6,head=[-56,4,5]); c.go(3.3,3.9,head=[-20,0,0],neck=[-26,0,0]); c.go(5.7,6.9,fl_j=CROUCH['fl_j'],fr_j=CROUCH['fr_j'],pel=CROUCH['pel'],chest=CROUCH['chest'],neck=CROUCH['neck']); c.go(5.7,7.,head=CROUCH['head']); c.hold(T)
    def fn(t,s): a=window(t,1.,3.3,.25); b=window(t,3.7,6.2,.4); k=.5-.5*np.cos(TAU*2.4*t); s['jaw'][0]+=a*20*k+b*9*k; s['head'][:]+=[a*5*(k-.5)+b*1.5*k,0,b*3*n_(TAU*1.2*t)]; s['tongue'][0]+=a*7*k
    for i in range(5): c.event(1.2+i/2.4,'bite')
    return c.wave(fn).wave(breathe(3/T,.6))
@clip
def drink():
    T=6.; c=Clip('drink',CROUCH,'crouch','loop',tags=['drink'],needs='mouth'); c.exits=[0.]; c.go(.1,.9,**FEED); c.go(.05,.95,head=[-56,0,0]); c.go(4.5,5.6,fl_j=CROUCH['fl_j'],fr_j=CROUCH['fr_j'],pel=CROUCH['pel'],chest=CROUCH['chest'],neck=CROUCH['neck']); c.go(4.5,5.7,head=CROUCH['head']); c.hold(T)
    def fn(t,s): a=window(t,1.,4.5,.2); k=.5-.5*np.cos(TAU*3.5*t); s['jaw'][0]+=a*10*k; s['tongue'][:]+=[a*13*k,a*24*k]; s['head'][0]+=a*1.6*(k-.5); s['lid']+=.3*a
    for i in range(12): c.event(1.1+i/3.5,'lap')
    return c.wave(fn).wave(breathe(2/T,.6))
