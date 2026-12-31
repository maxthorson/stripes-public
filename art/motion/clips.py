"""Every clip of Stripes, and their export for the game.

    clips.py export [NAME...]   bake to unreal/MeowAstra/Content/Motion/*.bin and clips.json
"""
import json,struct,sys
from postures import *; from postures import ALL_POSES; from gaits import TROT,RUN,RUN_B; import gait as G
import os; OUT=Path(os.environ.get('CLIPS_OUT',ROOT/'unreal/MeowAstra/Content/Motion')); ALL={}
def clip(f): ALL[f.__name__]=f; return f
n_=np.sin; TAU=2*np.pi


def breathe(rate=.42,depth=1.):
    """Belly first, then ribs. Rest is about 20-25 breaths a minute."""
    def fn(t,s): a=n_(TAU*rate*t); b=n_(TAU*rate*t-.7)+n_(.7); s['soft'][2]-=1.6*depth*(a+0); s['soft'][5]-=.7*depth*b; s['chest'][0]+=.35*depth*b
    return fn
def alive(c,seed,k=1.,still=()):
    """Drift for a loop: hips, chest, neck and head each wander at their own slow rates, 3 to 11 s, and all of it is zero at the seam."""
    T=c.length; g=np.random.default_rng(seed); size=dict(pel=[3.4,2.4,0,.55,.5,.9],back=[.7,.9,.8],chest=[.8,1.1,1.],neck=[1.1,1.6,.6],head=[1.8,2.4,1.3]); W={}
    for n,a in size.items():
        if n in still: continue
        m=[]
        for x in a: f=g.choice(np.arange(max(1,round(T/11)),max(3,round(T/3.2))+1),3,replace=False); q=g.uniform(0,TAU,3); v=g.uniform(.5,1,3)/np.sqrt(f); m.append((f,q,v/np.sqrt((v*v).sum()/1.4)*x*k))
        W[n]=m
    def fn(t,s):
        for n,m in W.items(): s[n]+=np.array([float((v*(n_(TAU*f*t/T+q)-n_(q))).sum()) for f,q,v in m])
    return c.wave(fn)
def slap(t0,h=1.,up=.32,stay=.14,down=.16):
    """The end of a lying tail lifts and slaps down: up slowly, a moment in the air, down fast."""
    def fn(t,s): a=float(ease((t-t0)/up)*(1-ease((t-t0-up-stay)/down)))*h; s['tail'][3]+=16*a; s['tail'][5]+=58*a; s['tail'][4]+=9*a
    return fn
def unwrapped(S,k,j): return np.array([s[k][j] for s in S])
def follow(c,chest=.25,hips=.08,lean=1.):
    """The body goes with the head: the chest takes a quarter of every turn a quarter of a second later, the hips a little of it after that."""
    from scipy.ndimage import gaussian_filter1d as gf
    def fn(T,S):
        loop=c.kind=='loop'; n=len(S); h=unwrapped(S,'head',1); h=h-h[0]; mode='wrap' if loop else 'nearest'; k=lambda d:gf(np.roll(h,int(round(d*c.fps))) if loop else np.r_[np.zeros(int(round(d*c.fps))),h][:n],.13*c.fps,mode=mode)
        a,b=k(.25),k(.45); e=np.ones(n) if loop else ease(T/.3)*ease((T[-1]-T)/.7); a=(a-a[0])*e; b=(b-b[0])*e
        for s,x,y in zip(S,a,b): s['chest'][1]+=chest*x*.62; s['back'][1]+=chest*x*.38; s['pel'][4]+=hips*y; s['pel'][5]+=.03*lean*y; s['pel'][0]+=.05*lean*y
    return c.after(fn)
def thud(c,t,drop=22.,tip=0.,fall=.13,up=.55,belly=9.,breast=3.):
    """The last of the way down is let go: his weight hangs `drop` mm (and `tip` degrees) above the floor, falls, and the soft parts bounce twice."""
    def fn(T,S):
        for x,s in zip(T,S):
            w=float(ease((x-t+up)/(up-fall*.6))*(1-np.clip((x-t+fall)/fall,0,1)**2)); r=x-t; s['pel'][2]+=drop*w; s['ground'][2:]+=np.array([1,.25])*drop*w; s['pel'][3]+=tip*w
            if r>0: b=float(np.exp(-r/.17)*n_(TAU*3.1*r)); s['soft'][:]+=np.array([0,0,-belly*b,0,.4*breast*b,-breast*b]); s['pel'][2]-=.10*drop*b; s['ground'][2:]-=.10*drop*b; s['neck'][0]-=.12*drop*b; s['head'][0]-=.10*drop*b
    return c.after(fn)
def window(t,a,b,r=.35): return float(ease((t-a)/r)*ease((b-t)/r))
def loopy(T,cycles): return lambda t:n_(TAU*cycles*t/T)


# ---- A: stand, go, sit ----



@clip
def walk(name='walk'):
    from stride import WALKS,PACE
    T=G.CYCLE*PACE[name]; c=Clip(name,STAND,'stand','loop',fps=48/T); c.length=T; c.fn=WALKS[name]; c.stride=G.STRIDE; c.exits=[.262,.762]; return c
@clip
def walk_b():
    """The same walk, one stride a little quicker, his feet a little higher or lower, a glance to his left."""
    return walk('walk_b')
@clip
def walk_c(): return walk('walk_c')


def travel(c,X,T,v0,v1,delay=0.):
    """Root runs X mm with given speeds at both ends; the trunk rides on it, paws stay put."""
    def r(t): u=np.clip((t-delay)/(T-delay),0,1); return np.array([0,G.hermite(u,0,X,v0*(T-delay),v1*(T-delay)),0.])
    c.rootfn=r; c.wave(lambda t,s:s['pel'].__setitem__(1,s['pel'][1]+r(t)[1])); return c
SPEED=G.STRIDE/G.CYCLE
def shifted(s,X):
    s=copy(s)
    for p in PAWS: s[p][1]+=X
    return s
def paws_to(c,state,X,plan):
    for p,t0,t1,lift in plan: b=state[p].copy(); b[1]+=X; c.step(p,t0,t1,b,lift)


TRUNK=('pel','back','chest','neck','head','tail','soft')
def rolling(c,phase,T,into):
    """The walk's own bob, roll and sway fade in before he joins it, or run on and die away as he leaves it."""
    from stride import WALK
    a=WALK(phase)
    def fn(t,s):
        u=np.clip((T-t if into else t)/T,0,1); k=float(1-ease(u/.92)); turn=T/G.CYCLE*(u-u*u*.5)      # his rhythm slows with him
        if k>0: b=WALK(phase-turn if into else phase+turn); [s[n].__iadd__(k*(b[n]-a[n])) for n in TRUNK]
    return c.wave(fn)
@clip
def walk_start():
    """Weight goes back a touch, the head reaches, the right forepaw goes first; joins the walk at phase .262."""
    T=1.12; e=walking(.262); X=float(STAND['hr'][1]-e['hr'][1]); c=Clip('walk_start',STAND,'walk',fps=44); c.more=dict(to_phase=.262)
    c.go(.02,.24,pel=[4,-163,280,0,0,1.5]); c.pose(.22,T,e,lag=dict(head=-.12,fix=0)); paws_to(c,e,X,[('fr',.14,.50,24),('hl',.50,.83,20),('fl',.76,1.09,24)]); b=e['hr'].copy(); b[:2]=c.now['hr'][:2]
    c.go(.45,T,hr=b); c.end=e; rolling(c,.262,T,True); return travel(c,X,T,0,SPEED,.10)


def stop(name,phase,X,plan,T=1.5):
    a=walking(phase); c=Clip(name,a,'stand',fps=44); c.frm='walk'; c.more=dict(from_phase=phase); c.pose(.0001,T-.12,STAND); paws_to(c,STAND,X,plan); c.hold(T); rolling(c,phase,T-.3,False); return travel(c,X,T-.5,SPEED,0)
@clip
def walk_stop_l(): return stop('walk_stop_l',.262,90.,[('hr',.02,.30,17),('fr',.26,.58,22),('hl',.62,.92,14),('fl',.86,1.14,13)])
@clip
def walk_stop_r(): return stop('walk_stop_r',.762,92.,[('hl',.03,.31,17),('fl',.24,.57,22),('hr',.64,.94,13),('fr',.88,1.16,13)])


@clip
def trot(): c=Clip('trot',STAND,'stand','loop',fps=40/TROT.cycle); c.length=TROT.cycle; c.fn=TROT; c.stride=TROT.stride; c.exits=[.26,.76]; return c
@clip
def run(): c=Clip('run',STAND,'stand','loop',fps=36/RUN.cycle); c.length=RUN.cycle; c.fn=RUN; c.stride=RUN.stride; c.exits=[.2,.62]; return c
@clip
def run_b(): c=run(); c.name='run_b'; c.fps=36/(RUN.cycle*1.05); c.length=RUN.cycle*1.05; c.fn=RUN_B; return c


def between(name,a,pa,b,pb,T,**more):
    """Changing gait. See change.py."""
    from change import change
    F,S,r=change(a,pa,b,pb,T,60,**more); c=Clip(name,S[0],b,fps=60); c.frm=a; c.more=dict(from_phase=pa,to_phase=pb); c.length=T; c.T=F; c.states=lambda:[copy(s) for s in S]; c.rootfn=lambda t:np.array([0,r(t),0.]); return c
@clip
def run_start_l(): return between('run_start_l','walk',.262,'run',.2,1.4)
@clip
def run_start_r(): return between('run_start_r','walk',.762,'run',.2,1.42)
@clip
def run_slow_l(): return between('run_slow_l','run',.2,'walk',.262,1.9,turns=dict(fr=1))
@clip
def run_slow_r(): return between('run_slow_r','run',.62,'walk',.762,2.12)
@clip
def trot_start_l(): return between('trot_start_l','walk',0.262,'trot',0.26,0.8)
@clip
def trot_start_r(): return between('trot_start_r','walk',0.762,'trot',0.76,0.8)
@clip
def trot_slow_l(): return between('trot_slow_l','trot',.26,'walk',.762,2.2)
@clip
def trot_slow_r(): return between('trot_slow_r','trot',.76,'walk',.262,2.2)
@clip
def trot_run_l(): return between('trot_run_l','trot',0.26,'run',0.2,0.86)
@clip
def trot_run_r(): return between('trot_run_r','trot',0.76,'run',0.2,0.8)
@clip
def run_trot_l(): return between('run_trot_l','run',.2,'trot',.26,1.36)
@clip
def run_trot_r(): return between('run_trot_r','run',0.62,'trot',0.26,1.32)


def breast(s):
    """Where the front of his ribs is: the point his forelegs hold up."""
    return (solve(s)['thorax1']@np.r_[SHOULDER[0]*0,SHOULDER[1:],1])[:3]
SHOULDER=np.array([0.,150.,215.])
def carried(c,t0,t1,end,X=0.,dip=0.,out=.3,lean=0.):
    """The forelegs keep holding the breast while the rump goes up or down: the trunk turns about his shoulders."""
    a=breast(rest_on_floor(c.start)); b=breast(rest_on_floor(end))+[0,X,0]
    def fn(t,s):
        k=float(1-ease((t-t1)/out))
        if t<=1e-6 or k<=0: return
        e=float(ease((t-t0)/(t1-t0))); want=a+(b-a)*e+[0,lean*np.sin(np.pi*e),-dip*np.sin(np.pi*e)]; s['pel'][1:3]+=k*(want-breast(s))[1:3]
    return c.wave(fn)



# ---- B: lie, loaf, side, curl ----
def flick(t0,ear='ear_l',a=22):
    """One quick ear flick."""
    def fn(t,s): u=(t-t0)/.32; s[ear][1]+=a*np.sin(np.pi*u)**2*(1 if u<.5 else .8) if 0<u<1 else 0
    return fn
def blink(t0,d=1.6,depth=1.):
    """A slow blink: down, held, and up more slowly."""
    def fn(t,s): s['lid'][:]=np.maximum(s['lid'],depth*float(ease((t-t0)/(.32*d))*ease((t0+d-t)/(.45*d))))
    return fn


def lower(c,t0=0.,k=1.):
    """From standing: he looks at the spot, the hind paws come in, the shoulders go down between the elbows, the rump follows and lets itself drop the last bit. The tail lands after it, and one forepaw is put right."""
    q=lambda t:t0+max(t*k,.0001); E=LIE; h=lambda p,l:[*E[p][:4],l,0,0]
    c.go(q(0),q(.26),head=[-15,14,-4]); c.key(q(.80),head=[-12,-3,2]); c.key(q(1.42),head=[-8,-6,1]); c.go(q(1.52),q(2.12),head=E['head']); c.go(q(.10),q(.72),neck=[*(E['neck'][:1]-9),4,0]); c.key(q(1.45),neck=E['neck']-[4,0,0]); c.key(q(2.0),neck=E['neck'])
    c.go(q(.16),q(.62),pel=[2,-146,252,-2,0,1.5],back=[-5,0,0],chest=[-5,3,0]); c.key(q(1.12),pel=[-3,-140,200,3,0,-2.],back=[-15,0,0],chest=E['chest']); c.key(q(1.46),pel=E['pel'],back=E['back'])
    c.go(q(.86),q(1.46),ground=E['ground']); c.go(q(.45),q(1.4),hl_j=E['hl_j'],hr_j=E['hr_j']); c.go(q(.3),q(.75),fl_j=[-9,0,0],fr_j=[-9,0,0]); c.key(q(1.45),fl_j=E['fl_j'],fr_j=E['fr_j'])
    c.go(q(.40),q(1.05),tail=[20,-48,40,-30,48,8]); c.key(q(1.50),tail=E['tail']+[0,0,0,0,-10,16]); c.key(q(1.80),tail=E['tail'])
    c.step('hl',q(.06),q(.32),h('hl',48),18); c.step('hr',q(.35),q(.60),h('hr',42),16); c.step('fr',q(.62),q(.86),h('fr',52),18); c.step('fl',q(.84),q(1.08),h('fl',42)+np.array([5,-9,0,3,0,0,0]),14)
    for p,a,b in (('hl',.84,1.44),('hr',.90,1.52),('fr',.98,1.50)): c.settle(p,q(a),q(b),E[p][4])
    c.settle('fl',q(1.12),q(1.56),E['fl'][4]); c.step('fl',q(1.84),q(2.06),E['fl'],6,8)
    thud(c,q(1.54),27.,3.,fall=.12,up=.42,belly=11.); return q(2.12)
def nestle(c,t,a=8.,r=2.6,P=.62):
    """Two small rocks of the hips as he finds the soft spot, the second one less."""
    def fn(x,s): u=(x-t)/P; w=(1. if u<1 else .45)*n_(TAU*u) if 0<u<2 else 0; s['pel'][0]+=a*w; s['pel'][5]+=r*w; s['chest'][2]-=.6*r*w; s['neck'][1]-=.5*r*w
    return c.wave(fn)
def rise(c,t0,k=1.):
    """From lying: he looks where he will go, the breast comes up, he waits a moment on his forelegs, then the rump goes up quickly with the tail over it, and the back lets go last."""
    q=lambda t:t0+t*k; S=STAND
    c.go(q(0),q(.30),head=[-7,11,-2]); c.key(q(.95),head=[-3,8,1]); c.key(q(1.9),head=S['head']); c.go(q(.05),q(.5),ground=[0,0,0,0])
    c.go(q(.05),q(.56),pel=[0,-130,126,33,0,1.5]); c.key(q(.80),pel=[2,-131,136,34,0,2.2]); c.key(q(1.24),pel=[0,-139,232,9,0,-2.]); c.key(q(1.62),pel=S['pel']+[0,0,5,0,0,.6]); c.key(q(1.95),pel=S['pel'])
    c.go(q(.1),q(.8),back=[-20,3,0]); c.key(q(1.25),back=[-15,-2,0]); c.key(q(1.85),back=S['back']); c.go(q(.12),q(1.25),neck=S['neck'],chest=S['chest']); c.go(q(.2),q(1.5),hl_j=[0,0,0],hr_j=[0,0,0],fl_j=[0,0,0],fr_j=[0,0,0])
    c.go(q(.72),q(1.18),tail=S['tail']+[26,8,20,-14,16,-20]); c.key(q(1.75),tail=S['tail']+[-3,-3,-4,4,-6,8]); c.key(q(2.2),tail=S['tail'])



def sg(p): return 1 if p[1]=='l' else -1
def wrist_of(p,v,w=None):
    """Where the wrist is for a paw target, or the paw target that puts the wrist at w."""
    F,T=pose.paw_frame(p,v); J=REST[PAWS[p]]; d=T@(J[-1]-J[-2])+F@(J[-2]-J[-3])
    return v[:3]-d if w is None else np.r_[w+d,v[3:]]
def folding(c,p,t0,t1,to,back=False):
    """Between an open foreleg and the folded one. The toes curl under first, the hand turns over them close to
    the floor, and the wrist drifts in and back; the elbow has no reason to leave the ribs."""
    a,b=np.array(c.now[p],float),np.array(to,float); A,B=(b,a) if back else (a,b); wa,wb=wrist_of(p,A),wrist_of(p,B); ks=[]; n=14
    for i in range(1,n):
        x=i/n; x=1-x if back else x; h,q,g=ease(np.clip((x-.12)/.70,0,1)),ease(np.clip((x-.04)/.52,0,1)),ease(np.clip((x-.22)/.78,0,1))
        v=A+(B-A)*g; v[4]=A[4]+(B[4]-A[4])*h; v[5]=0; v[6]=A[6]+(B[6]-A[6])*q; w=wa+(wb-wa)*g; e=wrist_of(p,v,w); F,T=pose.paw_frame(p,v); J=REST[PAWS[p]]; ball=(e[:3]-T@(J[-1]-J[-2]))[2]
        low=min(e[2]-(7+4*h),ball-(9+5*h)); up=pose.soft_up(-low,2.)*min(1,6*x*(1-x)); ks.append((t0+(t1-t0)*i/n,e+[0,0,up,0,0,0,0]))
    c.path(p,t0,*ks,(t1,b))
def tuck(c,p,t0,t1):
    d=t1-t0; folding(c,p,t0,t1,LOAF[p]); c.go(t0+.25*d,t1,**{p+'_j':LOAF[p+'_j']})
def untuck(c,p,t0,t1,to,j):
    d=t1-t0; folding(c,p,t0,t1,to,True); c.go(max(t0-.3,.02),t0+.45*d,**{p+'_j':j})
def shuffle(c,t0,t1,to):
    """The hind paws are drawn a little further under the haunches, or let out again."""
    for i,p in enumerate(('hr','hl')): a=t0+(t1-t0)*.4*i; c.path(p,a,((a+(t1-t0)*.3),(c.now[p]+to[p])/2+[0,0,5,0,0,0,0]),(a+(t1-t0)*.6,to[p])); c.go(a,a+(t1-t0)*.6,**{p+'_j':to[p+'_j']})
def sink(c,t0,t1,to): c.go(t0,t1,**{k:to[k] for k in ('ground','pel','back','chest','neck','spread','soft','tail')})

def up_paws(c,t0,k,fore=True):
    q=lambda t:t0+t*k; S=STAND
    c.step('fl',q(.34),q(.68),[34,204,5,0,68,0,0],20); c.step('fr',q(.62),q(.92),[-32,178,5,0,76,0,0],20)
    c.step('hl',q(.86),q(1.18),S['hl'],18); c.step('hr',q(1.16),q(1.48),S['hr'],18); c.step('fl',q(1.42),q(1.66),S['fl'],10); c.step('fr',q(1.6),q(1.84),S['fr'],10)


LIFTED=dict(spread=[.2,.15],soft=[0,0,0,0,4,2])      # a breast that is off the floor is not squashed
UP_=[1,1,7,20]      # chest just off the floor, so that a paw can turn over under it
def loafing(c,t):
    """Lying to loaf: he looks down, eases his chest up, folds one paw and then the other, and lets himself down on them. The tail end and the chin come to rest after that."""
    c.go(t,t+.6,head=[-16,8,0]); c.go(t+.05,t+.5,ground=UP_); tuck(c,'fr',t+.25,t+1.25); tuck(c,'fl',t+1.05,t+2.1); shuffle(c,t+1.3,t+2.3,LOAF); sink(c,t+1.8,t+2.55,LOAF); c.key(t+2.75,tail=LOAF['tail']+[0,3,0,5,-3,9]); c.key(t+3.05,tail=LOAF['tail']); thud(c,t+2.62,15.,0.,fall=.12,up=.5,belly=9.); c.go(t+2.35,t+3.25,head=LOAF['head']); return c.hold(t+3.4)
@clip
def loaf_down(): c=Clip('loaf_down',STAND,'loaf'); c.make_room=False; return loafing(c,lower(c,0,1.1)-.1)
@clip
def loaf_tuck(): c=Clip('loaf_tuck',LIE,'loaf'); c.make_room=False; return loafing(c,.1)

def loaf_rise(c,T0):
    """The breast lifts, the paws come out one after the other, then he stands."""
    both=c.start['fl'][4]>90; c.go(T0,T0+.6,ground=[1,1,4,19],**LIFTED); both and c.go(T0,T0+.35,fl=[None,None,23,None,None,None,None]); untuck(c,'fr',T0+.3,T0+1.25,LIE['fr'],LIE['fr_j'])
    if both: untuck(c,'fl',T0+.95,T0+1.9,LIE['fl'],LIE['fl_j'])
    else: c.path('fl',T0+.65,(T0+.9,(c.now['fl']+LIE['fl'])/2+[0,0,6,0,0,0,0]),(T0+1.15,LIE['fl'])); c.go(T0+.65,T0+1.15,fl_j=LIE['fl_j'])
    t=T0+(1.9 if both else 1.45); a=t-.75; c.go(a,t,**{k:LIE[k] for k in ('pel','back','chest','neck','spread','soft','tail')}); shuffle(c,a-.2,t+.1,LIE); up_paws(c,t,1.15); rise(c,t,1.15); return c.hold(t+2.5)
@clip
def loaf_up(): c=Clip('loaf_up',LOAF,'stand'); c.make_room=False; c.go(.05,.6,head=[8,0,0]); return loaf_rise(c,.45)


@clip
def loaf_paw_out():
    c=Clip('loaf_paw_out',LOAF,'loaf_paw'); c.make_room=False; c.go(.1,.6,head=[-14,10,0]); c.go(.1,1.1,ground=[1,1,-2,16],**LIFTED); folding(c,'fl',.4,1.6,LOAF_PAW['fl'],True); c.go(.1,.9,fl_j=LOAF_PAW['fl_j'])
    c.go(1.25,2.15,**{k:LOAF_PAW[k] for k in ('ground','spread','soft')}); c.go(1.5,2.3,head=LOAF_PAW['head']); return c.hold(2.4)
@clip
def loaf_paw_in():
    c=Clip('loaf_paw_in',LOAF_PAW,'loaf'); c.make_room=False; c.go(.1,.8,head=[-14,10,0]); c.go(.25,1.1,ground=[1,1,-2,16],**LIFTED); folding(c,'fl',.8,2.0,LOAF['fl']); c.go(1.5,2.3,fl_j=LOAF['fl_j'])
    c.go(1.3,2.3,**{k:LOAF[k] for k in ('ground','spread','soft')}); c.go(1.6,2.5,head=LOAF['head']); return c.hold(2.6)

@clip
def loaf_paw_up(): c=Clip('loaf_paw_up',LOAF_PAW,'stand'); c.make_room=False; c.go(.05,.6,head=[8,0,0]); return loaf_rise(c,.45)


ORDER={'on':('fl','fr','hl','hr'),'off':('hr','hl','fr','fl')}; SWING=[(1.,.55,1.1),(.5,.3,.85),(-.3,.4),(-.3,.4)]
REACH=np.array([14,46.,-46,0,18,0,-24])      # the forepaws swing clear of the chest on the way
def R(p): return REACH*[1 if p=='fl' else -1,1,1,1,1,1,1]
def onto(c,state,t0,t1,order=None,swing=0):
    order=order or ORDER['on']
    """The body goes over; paws let go of the floor one after another and fall into the state's frame."""
    c.bind(**{p+'_b':state[p+'_b']+(R(p)*SWING[swing][0] if p[0]=='f' else 0) for p in PAWS}); d=(t1-t0)
    for p in ('fl','fr'): c.go(t0+d*SWING[swing][1],t0+d*SWING[swing][2],**{p+'_b':state[p+'_b']})
    for i,p in enumerate(order): a=t0+d*.16*i; c.go(a,a+d*.5,**{p+'_w':[1,0]}); c.go(a,a+d*.5,**{p+'_j':state[p+'_j']})
def off(c,state,t0,t1,order=None,swing=2):
    order=order or ORDER['off']
    c.bind(**{p:state[p] for p in PAWS}); d=t1-t0
    for p in ('fl','fr'): c.go(max(t0+SWING[swing][0],.02),t0+d*SWING[swing][1],**{p+'_b':c.start[p+'_b']+R(p)*(1 if swing==2 else .5)})
    for i,p in enumerate(order): a=t0+d*.13*i; c.go(a,a+d*.55,**{p+'_w':[0,0]}); c.go(a,a+d*.55,**{p+'_j':state[p+'_j']})
TRUNK=('pel','back','chest','neck','tail','ground')


# ---- export ----
def write(c):
    used=[n for n in EXTRA if abs(c.A[:,NAMES.index(n)]-c.A[:,NAMES.index('head')]).max()>1e-6]; use=rig.NAMES+used; A=c.A[:,[NAMES.index(n) for n in use],:3].astype('f').copy(); A[...,3]*=.1
    with open(OUT/(c.name+'.bin'),'wb') as f: f.write(struct.pack('<iiff',len(use),len(A),c.stride*.1,len(c.T)/c.fps if c.kind=='loop' else c.T[-1])); [f.write(n.encode().ljust(24,b'\0')) for n in use]; A.tofile(f)
    d=dict(name=c.name,kind=c.kind); d['from']=c.frm or next((k for k,v in POSTURES.items() if v is not None and all(np.allclose(v[q],c.start[q]) for q in v)),'stand'); d['to']=c.to; d['seconds']=round(len(c.T)/c.fps if c.kind=='loop' else float(c.T[-1]),4); d['stride']=round(c.stride*.1,3)
    if abs(c.R).max()>0 or c.S[0]['pel'].size==0: d['root']=[[round(x*.1,3),round(f*.1,3),round(z*.1,3),round(y,2)] for x,f,y,z in c.R]
    d['planted']=c.planted
    if c.kind=='loop': d['exits']=c.exits or [0.]
    if c.events: d['events']=[[round(t/d['seconds'],4),n] for t,n in c.events]
    if c.tags: d['tags']=c.tags
    if hasattr(c,'toy'): import toy; toy.write_toy(c,OUT)       # where his toy is, frame by frame
    d.update(c.more); return d
POSTURES=ALL_POSES
def _one(n):
    c=ALL[n](); d=write(c.bake()); r=c.room and {p:tuple(round(x) for x in v) for p,v in c.room.items()}
    if r: print('room',n,r,flush=True)
    return d
def run_all(fn,names):
    from multiprocessing import get_context
    with get_context('fork').Pool(8) as pool: return pool.map(fn,names,chunksize=1)
def main():
    want=[a for a in sys.argv[1:] if a in ALL] or list(ALL); D=run_all(_one,want); f=OUT/'clips.json'; old={d['name']:d for d in json.loads(f.read_text())} if f.exists() else {}; old.update({d['name']:d for d in D}); L=[old[n] for n in ALL if n in old]
    f.write_text('[\n'+',\n'.join(json.dumps(d,separators=(',',':')) for d in L)+'\n]\n'); print(len(D),'clips written,',len(L),'listed;',round(sum((OUT/(n+'.bin')).stat().st_size for n in want)/1e6,1),'MB')


if __name__=='__main__': import clips; clips.main()
else: import play,care,leap,mood,wash,groom,rest,toy,post        # add his other movements to ALL
