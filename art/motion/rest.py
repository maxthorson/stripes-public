"""Coming to rest and being at rest: sit, lie, tip over, and what a cat does while he does nothing.

The head goes first, the weight is let go at the end, the soft parts and the tail arrive last (real cats, frame by frame).
Idle loops are mostly stillness and breath (docs/mannerisms.md): one or two looks, his weight going over, the tail lying still and then slapping
a few times. Ears, blinks, small glances and tail-tip flicks are left to the game (Twitches.h), which deals them at uneven times: in a loop
they would come back every quarter of a minute like a clock.
"""
from groom import *
def idle(name,P,to,T,**k): c=Clip(name,P,to,'loop',fps=k.pop('fps',30),tags=['idle'],**k); c.exits=[0.]; return c
def shift(c,t,by,P,back=(0,0,0),d=.7):
    """His weight goes over to other legs."""
    c.go(t,t+d,pel=P['pel']+by,back=P['back']+back)
def curl(t0,h=1.,up=.7,stay=.35,down=.9):
    """The last hand's breadth of the tail curls up and a little to the side, hangs there and uncurls: nothing else moves for it."""
    def fn(t,s): a=h*float(ease((t-t0)/up)*(1-ease((t-t0-up-stay)/down))); b=h*float(ease((t-t0-.12)/up)*(1-ease((t-t0-.12-up-stay)/down))); s['tail'][3]+=9*a; s['tail'][4]+=14*b; s['tail'][5]+=46*b
    return fn
def lazy(c,t,to,d=1.):
    """A bored look: half way in .6 s, there after a second, even at both ends."""
    a=c.now['head']; c.go(t,t+1.05*d,head=changed({'v':a},v=to)['v']); return t+1.05*d
def sweep(c,t,to,d=1.5,tip=.4):
    """One sweep of a hanging tail, the end arriving after the root; there it stays, hooked."""
    a=c.now['tail'].copy(); b=np.array(to,float); c.hold(t,'tail')
    for x,y in ((.35,.25),(.7,.72),(1.,1.)): c.key(t+d*x,tail=np.r_[a[:2]+(b[:2]-a[:2])*min(1,y*1.15),a[2:4]+(b[2:4]-a[2:4])*y,a[4:]+(b[4:]-a[4:])*y**1.8])
    return c.hold(t+d,'tail')
def beside(v,**k): return changed({'v':v},v=[k.get(x) for x in ('x','f','z','yaw','lift','roll','toe')])['v']
def folded_under(c,P):
    """In a loaf the folded forelegs belong to the breast: they go where it goes, and it never levers itself up on them."""
    return c.bind(**{k:v for p in ('fl','fr') if P[p][4]>90 for k,v in ((p+'_b',carried_by(P,p)),(p+'_w',[1,0]))})
def quick_lick(c,t,A,bone,seed,n=3,back=None):
    """Something itches: he looks up, the mouth is on it at once, two or three fast licks, and it is over."""
    P=c.start; K=('head','neck','chest','back'); c.go(t,t+.34,head=A['head']); c.go(t+.02,t+.38,neck=A['neck']); c.go(t+.03,t+.44,chest=A['chest'],back=A['back']); L=Licks(seed,t+.42,[n],every=.21,vary=.1).mark(c); e=L.end
    nuzzle(c,A,bone,L,lambda x:window(x,t+.18,e+.14,.2),18.,4.,rock=.8,drift=3.); c.go(e+.02,e+.42,head=P['head'] if back is None else back); c.go(e+.03,e+.5,neck=P['neck']); c.go(e+.05,e+.62,**{k:P[k] for k in ('chest','back')})
    c.wave(lambda x,s:s['lid'].__iadd__(.55*window(x,t+.25,e+.1,.12))); return e+.62


# ---- standing ----
def tail_sway(T,a=1.,q=0.): return lambda t,s:s['tail'].__iadd__(a*np.array([0,0,6*(n_(TAU*2*t/T+q)-n_(q)),0,13*(n_(TAU*2*t/T-.9+q)-n_(-.9+q))+5*n_(TAU*5*t/T),5*n_(TAU*3*t/T)]))
@clip
def stand_idle():
    """He stands about: one look, long nothing; the tail sweeps over once and stays there; his weight goes to the left and the free hind foot takes a small step. Later both go back."""
    T=20.6; c=idle('stand_idle',STAND,'stand',T); h=STAND['head']; R=STAND['hr']; W=STAND['tail']
    glance(c,1.3,[2,-34,3]); lazy(c,4.7,[-4,-9,0]); shift(c,6.2,[10,3,-5,0,0,3.2],STAND,[0,4,-2],.62); c.step('hr',6.78,7.12,beside(R,x=-29,f=R[1]+27,yaw=-5),13,12); shift(c,7.3,[3,7,-4,0,0,.6],STAND,[0,1,0],1.1)
    sweep(c,8.4,W+[3,14,2,18,-6,30]); glance(c,12.3,[7,21,-2],1.1); sweep(c,14.2,W,1.8); shift(c,15.1,[12,1,-5,-.6,0,3.4],STAND,[0,4,-2],.75); c.step('hr',15.78,16.14,R,12,14); lazy(c,16.3,h,1.25); shift(c,16.4,[0]*6,STAND,d=1.4); c.hold(T)
    alive(c,1,.32); return follow(c,.2).wave(breathe(9/T,1.3)).wave(curl(10.9,.5,.4,.15,.6))
ITCH=changed(STAND,head=[-72,101,-84],neck=[53,-26,27],chest=[14,31,21],back=[0,-19,3])
@clip
def stand_idle2():
    T=11.2; c=idle('stand_idle2',STAND,'stand',T); glance(c,.9,[8,-22,2]); shift(c,1.7,[12,2,-4,0,0,3.],STAND,[0,3,-1]); glance(c,2.9,[14,16,3]); c.hold(3.8,'chest','back'); c.go(3.2,3.85,back=STAND['back'])
    e=quick_lick(c,3.9,ITCH,'thorax2',5,3,[10,-6,4]); glance(c,e+1.1,[-8,-28,-2],1.2); c.go(9.,10.4,head=STAND['head']); shift(c,9.3,[0]*6,STAND,d=1.2); c.hold(T)
    alive(c,2,1.,('chest','neck')); return follow(c,.12).wave(breathe(5/T)).wave(tail_sway(T,.9,1.))


# ---- sitting ----
X_=34.
def lighter(c,t0,t1,up,over=.12):
    """His rump settles `up` mm less for a moment, so that the round thigh does not press through the hind paw under it."""
    return c.wave(lambda t,s:s['ground'].__iadd__(np.array([0,0,up*window(t,t0,t1,over),0])))
@clip
def sit_down():
    """He looks where he will sit; the hind paws walk in, the rump goes down behind shoulders that stay up and drops the last bit; tail and forepaws follow."""
    X=-X_; T=2.75; c=Clip('sit_down',STAND,'sit'); E=changed(SIT,pel=rest_on_floor(SIT)['pel']); at=lambda p,**k:changed({'v':SIT[p]+[0,X,0,0,0,0,0]},v=[k.get(x) for x in ('x','f','z','yaw','lift','roll','toe')])['v']
    c.go(.0001,.36,head=[-13,15,-3]); c.key(1.05,head=[-7,7,-1]); c.key(1.75,head=[-1,-3,1]); c.key(2.65,head=SIT['head'])
    c.step('hl',.14,.50,at('hl',x=46,f=-28,yaw=8,lift=62,z=5),20); c.step('hr',.46,.90,at('hr',x=-54,f=-2,yaw=-12,lift=60,z=5),20); c.step('hl',.96,1.30,at('hl',x=62,lift=46,z=5),14); c.step('hr',1.28,1.56,at('hr',lift=26,z=7),9)
    P=E['pel']; c.go(.25,.8,pel=[-5,None,None,6,0,2.5]); c.key(1.3,pel=[5,None,None,26,0,-2.5]); c.key(1.95,pel=[*(P+[0,X,0,0,0,0])])
    c.go(.3,1.1,back=[-9,0,0]); c.key(1.95,back=SIT['back']); c.go(1.4,1.95,ground=SIT['ground']); c.go(.7,2.1,chest=SIT['chest'],neck=SIT['neck'])
    c.go(.5,1.3,tail=[8,-22,12,-30,16,-4]); c.go(1.42,2.0,tail=SIT['tail']+[0,3,0,8,-6,14]); c.key(2.2,tail=SIT['tail']); trail(c,.10,.22); c.go(.7,1.9,hl_j=SIT['hl_j'],hr_j=SIT['hr_j'],fl_j=SIT['fl_j'],fr_j=SIT['fr_j'])
    c.path('hl',1.36,(2.02,at('hl'))); c.path('hr',1.57,(1.85,at('hr')))
    c.step('fr',1.67,1.98,at('fr'),12); c.step('fl',2.32,2.62,at('fl'),11); carried(c,.2,1.9,SIT,X,lean=38.); c.root(.3,0,0); c.root(2.2,0,X); thud(c,1.86,15.,0.,up=.45); lighter(c,1.65,2.2,2.); return c.hold(T)
@clip
def sit_idle():
    """Seated and still. One look; his seat eases over and a forepaw is put right after it; three taps of the tail end, and nothing again."""
    T=19.4; c=idle('sit_idle',SIT,'sit',T); glance(c,1.1,[4,38,-4]); shift(c,4.6,[7,0,0,0,0,2.6],SIT,[-3,3,-1],.6); c.step('fr',5.35,5.65,beside(SIT['fr'],x=-35,f=SIT['fr'][1]+9),9,10); lazy(c,6.3,[-9,-8,2]); glance(c,12.9,[10,-27,4]); shift(c,15.2,[0]*6,SIT,d=.8); c.step('fr',16.05,16.37,SIT['fr'],8,10); lazy(c,16.0,SIT['head'],1.3); c.hold(T)
    alive(c,3,.35); lighter(c,15.2,16.4,1.5); return follow(c).wave(breathe(8/T,1.4)).wave(slap(8.3,.8)).wave(slap(9.25,.45)).wave(slap(11.1,.65))
ITCH_SIT=changed(SIT,back=[-36,-9,15],chest=[-2,42,-18],neck=[47,7,17],head=[-67,99,-67])
@clip
def sit_idle2():
    T=12.; c=idle('sit_idle2',SIT,'sit',T); c.go(.8,2.,head=[-10,-16,3]); glance(c,3.2,[14,18,3]); e=quick_lick(c,4.,ITCH_SIT,'thorax2',8,3,[12,-8,4]); glance(c,e+1.,[2,30,-3],1.2); shift(c,e+1.4,[-6,0,0,0,0,-2.2],SIT,[-1,-3,1],.8); c.go(9.6,10.9,head=SIT['head']); shift(c,9.9,[0]*6,SIT,d=1.1); c.hold(T)
    alive(c,4,1.,('chest','neck')); return follow(c,.12).wave(breathe(5/T)).wave(slap(2.2,.9)).wave(blink(8.3,2.2))
@clip
def sit_up():
    """The head goes forward, he leans onto his forelegs, the rump rises behind the shoulders, each hind paw steps back under him; he sways once."""
    X=X_; T=2.6; c=Clip('sit_up',SIT,'stand'); c.make_room=False; S=STAND; at=lambda p,**k:changed({'v':S[p]+[0,X,0,0,0,0,0]},v=[k.get(x) for x in ('x','f','z','yaw','lift','roll','toe')])['v']
    c.go(.02,.30,head=[-8,-20,3]); c.key(1.1,head=[-5,-5,0]); c.key(2.3,head=S['head']); c.go(.35,.9,ground=[0,0,8,0]); c.key(1.,ground=[0,0,0,0])
    c.go(.34,.80,pel=[4,None,None,44,0,1]); c.key(1.32,pel=[-5,None,None,19,0,-2.]); c.key(1.95,pel=S['pel']+[0,X,0,0,0,0]); c.go(.28,.85,back=[-15,4,0]); c.key(1.85,back=S['back']); c.go(.25,1.6,chest=S['chest'],neck=S['neck'])
    c.go(.62,1.10,tail=[38,-60,50,-46,60,-34]); c.key(1.72,tail=S['tail']+[4,-4,4,6,-8,12]); c.key(2.35,tail=S['tail']); c.go(.15,.7,hl_j=[8,0,0],hr_j=[9,0,0]); c.key(1.7,hl_j=[0,0,0],hr_j=[0,0,0]); c.go(.4,1.6,fl_j=[0,0,0],fr_j=[0,0,0])
    for p in ('hl','hr'): v=c.now[p]; c.path(p,.5 if p=='hr' else .4,(.96 if p=='hr' else 1.15,[v[0]*.8,v[1],5,v[3]*.6,66 if p=='hr' else 48,0,0]))
    c.step('hr',.98,1.48,at('hr'),17); c.step('hl',1.46,1.88,at('hl'),20); trail(c); c.step('fr',.72,1.06,at('fr'),14); c.step('fl',1.90,2.20,at('fl'),12)
    carried(c,.3,1.9,S,X,out=.2,lean=26.); c.root(.4,0,0); c.root(2.1,0,X); lighter(c,0.,.32,3.); return c.hold(T)


# ---- lying ----
@clip
def lie_down(): c=Clip('lie_down',STAND,'lie'); c.make_room=False; t=lower(c); nestle(c,t+.16,4.,1.6); trail(c); return c.hold(t+1.4)
@clip
def lie_idle():
    """Lying and still. A lazy look round, his hips ease over, three slaps of the tail within four seconds and then nothing; near the end one quick look."""
    T=21.; c=idle('lie_idle',LIE,'lie',T,fps=24); lazy(c,1.6,[1,26,-3]); lazy(c,5.9,[-3,-6,1],1.2); shift(c,7.4,[-3,0,2.,0,0,-.6],LIE,[0,3,-1],.6); glance(c,13.6,[7,-25,3]); lazy(c,17.1,LIE['head'],1.4); shift(c,17.6,[0]*6,LIE,d=1.1); c.hold(T)
    c.aim=15.2; alive(c,5,.22); lighter(c,.02,20.95,3.,.5); return follow(c,.10,0.,0.).wave(breathe(9/T,1.7)).wave(slap(8.7,.8)).wave(slap(9.85,.45)).wave(slap(11.9,.95)).wave(lambda t,s:s['lid'].__iadd__(.15))
FORE=changed(LIE,head=[-55,34,13],neck=[-15,26,2],chest=[-2,12,-2],back=[-32,-4,-7])
@clip
def lie_idle2():
    """A few absent licks at the forearm, then he forgets about it."""
    T=13.; c=idle('lie_idle2',LIE,'lie',T,fps=24); K=('head','neck','chest','back'); glance(c,.9,[2,-18,2]); c.go(2.4,3.05,head=FORE['head']); c.go(2.45,3.1,neck=FORE['neck']); c.go(2.5,3.2,chest=FORE['chest'],back=FORE['back']); L=Licks(15,3.15,[4,2],[1.2],.56).mark(c); e=L.end
    nuzzle(c,FORE,None,L,lambda x:window(x,2.75,e+.25,.4),24.,12.,rock=.8); glance(c,e+.15,[8,-14,3]); c.go(e+.15,e+.6,neck=LIE['neck']); c.go(e+.2,e+.8,chest=LIE['chest'],back=LIE['back']); c.go(10.6,12.,head=LIE['head']); c.hold(T)
    c.aim=9.2; alive(c,6,.6,('neck',)); return follow(c,.10,.03).wave(breathe(5/T)).wave(slap(1.8,.8)).wave(slap(9.2,.9)).wave(lambda x,s:s['lid'].__iadd__(.5*window(x,2.9,e,.3))).wave(blink(10.,2.))
@clip
def lie_up(): c=Clip('lie_up',LIE,'stand'); c.make_room=False; c.go(.0001,.3,head=[4,-16,3]); up_paws(c,.4,1.15); rise(c,.4,1.15); return c.hold(2.95)


# ---- loaf: the pose his owner approved, so only small things ----
@clip
def loaf_idle():
    """Nearly nothing: breath and half-shut eyes; one lazy look; once his weight sinks over to one haunch; the tail end curls once."""
    T=22.; c=folded_under(idle('loaf_idle',LOAF,'loaf',T,fps=24),LOAF); lazy(c,3.1,[1,20,-3],1.2); lazy(c,7.4,[-7,-3,1],1.4); shift(c,11.7,[4,-2,0,0,0,1.8],LOAF,[0,2,-1],.8); lazy(c,16.4,LOAF['head'],1.6); shift(c,18.1,[0]*6,LOAF,d=1.4); c.hold(T)
    alive(c,7,.25); return follow(c,.12,.05).wave(breathe(9/T,1.7)).wave(curl(13.2,.5)).wave(slap(5.2,.45)).wave(lambda t,s:s['lid'].__iadd__(.35))
@clip
def loaf_idle2():
    """He nods off: the head sinks in small steps, comes up with a start, and he looks round as if nothing had happened."""
    T=17.; c=idle('loaf_idle2',LOAF,'loaf',T,fps=24); h=LOAF['head']
    for t,d,y in ((1.4,-5,2),(3.3,-9,3),(5.3,-14,5),(7.2,-21,6)): c.go(t,t+1.5,head=h+[d,y,y*.6])
    glance(c,9.5,h+[7,-3,0],.9); glance(c,11.2,h+[3,-22,3],1.2); c.go(14.2,15.8,head=h); c.hold(T); alive(c,8,.55,('chest','back'))
    c.wave(lambda t,s:s['lid'].__setitem__(slice(None),np.maximum(s['lid'],float(.35*ease((t-1.)/2.)+.65*ease((t-4.)/3.))*(1-float(ease((t-9.5)/.16)))))); return c.wave(breathe(6/T,1.1)).wave(blink(12.6,2.))
@clip
def loaf_paw_idle():
    T=14.; c=idle('loaf_paw_idle',LOAF_PAW,'loaf_paw',T,fps=24); glance(c,1.6,[-5,-22,3],1.3); c.go(5.4,7.,head=[4,12,-2]); c.go(10.4,12.,head=LOAF_PAW['head']); c.hold(T); alive(c,9,.6,('chest','back'))
    c.wave(lambda t,s:s['fl'].__setitem__(6,s['fl'][6]+9*window(t,3.2,4.6,.4))); return c.wave(breathe(6/T)).wave(slap(8.,.5)).wave(blink(4.,3.)).wave(blink(12.,1.8))


# ---- over onto his side ----
LIMP={'f':np.array([26,0,6,0,6,0,24.]),'h':np.array([14,-6,6,0,4,0,14.])}      # a leg nobody is holding: drawn up to the trunk, its paw hanging
@clip
def side_down():
    """The tail tip flicks, he leans (head, then neck, then shoulder), and then all of him falls at once from the front backwards, hips last. The free legs hang, swing past and come back; the tail lands after everything."""
    c=Clip('side_down',LIE,'side'); c.make_room=False; c.bind(**{p+'_b':carried_by(LIE,p,SIDE[p+'_b']) for p in PAWS}); w=.62
    c.go(.0001,.16,tail=LIE['tail']+[0,0,0,6,6,26]); c.key(.40,tail=LIE['tail'])
    c.go(.06,.50,head=[-8,-14,-16]); c.key(w+.14,head=[-8,-6,-10],headw=[.3]); c.key(w+.36,head=[2,-6,6]); c.key(w+.75,head=[2,-10,-1],headw=[0.]); c.key(w+1.5,head=SIDE['head'])
    c.go(.10,w-.02,neck=[20,-8,-12]); c.key(w+.16,neck=[4,0,-4]); c.key(w+.40,neck=[2,-10,4]); c.key(w+.80,neck=[-2,-16,0]); c.key(w+1.5,neck=SIDE['neck'])
    c.go(.18,w-.02,chest=[-8,2,-18]); c.key(w+.14,chest=[-12,2,-38]); c.key(w+.24,chest=[-12,2,-34]); c.key(w+.46,chest=[-10,0,4]); c.key(w+1.1,chest=SIDE['chest'])
    c.go(.30,w+.02,back=[-26,0,-8]); c.key(w+.22,back=[-22,2,-36]); c.key(w+.30,back=[-22,2,-30]); c.key(w+.52,back=[-20,2,8]); c.key(w+1.2,back=SIDE['back'])
    c.go(.22,w+.06,pel=[4,-125,None,None,0,-4]); c.key(w+.24,pel=[3,-124,None,18,0,-16]); c.key(w+.46,pel=[0,-121,None,-1,0,-86]); c.key(w+1.1,pel=SIDE['pel']); c.go(w,w+.42,ground=SIDE['ground'])
    for p,a in (('fr',-.10),('fl',-.16),('hr',-.18),('hl',.22)):
        up=p[1]=='l'; a+=w; b=SIDE[p+'_b']; c.go(a,a+.24,**{p+'_w':[1,0]}); c.go(a+.04,a+.46,**{p+'_b':b+LIMP[p[0]]*(1 if up else .3)}); c.key(a+.80,**{p+'_b':b+([4,0,0,0,0,0,0] if up else 0)}); c.key(a+1.1,**{p+'_b':b}); c.go(a,a+.46,**{p+'_j':SIDE[p+'_j']})
    c.go(w-.2,w+.4,tail=SIDE['tail']+[4,14,6,22,8,30]); c.key(w+1.3,tail=SIDE['tail']); trail(c); thud(c,w+.50,5.,up=.2,belly=13.,breast=5.); return c.hold(w+1.65)
@clip
def side_idle():
    """Flat out. He lifts his head at something and lets it drop again; long nothing; a paw stretches and goes limp; the tail slaps the floor three times."""
    T=21.; c=idle('side_idle',SIDE,'side',T,fps=24); N,H=SIDE['neck'],SIDE['head']; c.go(2.3,2.62,neck=[-8,-2,0],head=[6,4,-8]); c.go(4.0,4.34,neck=N-[3,0,0],head=H-[5,0,0]); c.key(4.75,neck=N,head=H); c.hold(T); alive(c,10,.2)
    def legs(t,s): a=window(t,14.1,16.0,.55); b=window(t,14.45,16.35,.6); s['fl_b'][:]+=np.array([0,9,0,0,-9,0,-24])*a; s['hl_b'][:]+=np.array([9,-3,5,0,-3,0,-13])*b; s['back'][0]+=5*a; s['chest'][0]+=4*a
    return c.wave(legs).wave(breathe(9/T)).wave(slap(7.6,.7)).wave(slap(8.7,1.)).wave(slap(10.6,.55))
@clip
def side_idle2():
    """Almost asleep: one eye, a long breath, the tail end."""
    T=15.; c=idle('side_idle2',SIDE,'side',T,fps=24); c.go(4.,5.4,neck=SIDE['neck']+[3,4,0],head=SIDE['head']+[-6,5,2]); c.go(10.,11.8,neck=SIDE['neck'],head=SIDE['head']); c.hold(T); alive(c,11,.4)
    c.wave(lambda t,s:s['lid'].__setitem__(slice(None),.9*window(t,2.,12.4,1.4))); return c.wave(breathe(5/T,1.2)).wave(slap(7.4,.7))
class Joined(Clip):
    """One movement running on into the next: the second begins while the first is still settling."""
    def __init__(c,name,a,b,over=.2):
        c.a,c.b=ALL[a](),ALL[b](); super().__init__(name,c.a.start,c.b.to); c.over_=over; c.hold(c.a.length+c.b.length-over); c.make_room=False; c.aim=8.5
    def postures(c):
        c.a.fps=c.b.fps=c.fps; A,B=c.a.states(),c.b.states(); m=int(round(c.over_*c.fps)); S=A[:len(A)-m]
        for k in range(m): w=float(ease((k+1)/(m+1))); S.append({q:A[len(A)-m+k][q]*(1-w)+B[k][q]*w for q in B[k]})
        S+=B[m:]; c.length=(len(S)-1)/c.fps; c.T=np.arange(len(S))/c.fps; return S
@clip
def side_up():
    """Up off his side onto the hip, a look about, and only then the rump rolls in over both hind feet."""
    return Joined('side_up','side_prop','prop_up_l')


# ---- asleep in a crescent ----
# How the forepaws find their way under him and when the breast follows: found by search (art/motion/way.py), so that no leg passes through him on the way.
LATER=[38.,44.]      # when he lets go of the ring again, and the clip's end
TUNE=dict(sleep_down=[-2.84, -0.82, -4.62, -1.6, 1.96, 0.29, 12.44, 0.15, 1.53, 3.28, -9.61, 2.62, -2.05, -1.35, -2.03, 0.19, -0.51, -2.67, 0.03, 4.15, -4.99, 4.02, 2.28, 0.6],sleep_wake=[-1.74, -1.11, 5.14, -3.67, -1.64, -1.15, 6.29, -1.2, -4.22, 0.54, 0.22, -2.61, 2.18, 2.3, -0.54, 0.84, 2.23, -4.18, -2.17, 2.53, 0.34, -1.48, 1.38, 0.48],sleep_idle2=[1.45, 0.34, 1.69, -2.01, -3.15, -2.32, -1.09, 2.91, -1.58, -0.41, 1.14, -4.92, -0.2, 2.46, 1.2, 1.44, 0.28, -1.16, 1.07, -1.96, 0.52, 1.38, -1.65, -1.7])
def tuned(n):
    """Offsets: 4 times of the trunk, then for each forepaw 2 times, a point on the way (x, f, z, yaw, lift, roll) and a swivel there."""
    v=np.array(TUNE[n],float); return v[:4]*.1,(v[4:6]*.1,np.r_[v[6:9]*10,v[9:12]*8,0],v[12]*8),(v[13:15]*.1,np.r_[v[15:18]*10,v[18:21]*8,0],v[21]*8),v[22:24]*.1
def carry(c,p,t0,t1,to,j,by,swing):
    """A forepaw is taken from where it is to a new place by way of a point in the air. Half asleep, he never hurries it."""
    if t1-t0<.56: t0,t1=(t0+t1)/2-.28,(t0+t1)/2+.28
    c.wave(lambda t,s:(s['chest'].__iadd__(np.array([15.,0,0])*window(t,t0-.30,t1+.30,.42)),s['back'].__iadd__(np.array([5.,0,0])*window(t,t0-.30,t1+.30,.42))))      # the breast comes up a little to let it through
    a,b=c.now[p].copy(),np.array(to,float); m=(a+b)/2+np.array([0,0,34,0,34,0,0])+by; k=(t0+t1)/2
    c.path(p,t0,(k,m),(t1,b)); c.go(t0,k,**{p+'_j':(c.last_[p+'_j']+np.array(j,float))/2+np.array([swing,0,0])}); c.key(t1,**{p+'_j':j}); c.last_[p+'_j']=np.array(j,float)
@clip
def sleep_down():
    """From his hip he looks round at his flank and follows his own nose: the forepaws are drawn in under him one after the other while the breast is still up, then the breast goes down and round over them and the tail is laid round the front. Then the chin sinks, for a long time, and the eyes close in steps."""
    c=Clip('sleep_down',PROP,'sleep'); c.make_room=False; S=SLEEP; b,R,L,H=tuned('sleep_down'); c.last_={k:PROP[k].copy() for k in ('fl_j','fr_j')}
    c.go(.02,.85,head=[-12,50,2]); c.key(2.0,head=[-14,94,-2]); c.key(3.0,head=S['head']+[7,-6,0]); c.key(3.9,head=S['head']+[7,-6,0]); c.key(5.4,head=S['head'])
    c.go(.15,1.3,neck=[20,-4,2]); c.key(2.8,neck=S['neck']+[12,0,0]); c.key(3.8,neck=S['neck']+[12,0,0]); c.key(5.4,neck=S['neck'])
    c.go(.5+b[0],2.0+b[0],chest=PROP['chest']*.55+S['chest']*.45); c.key(3.1+b[1],chest=S['chest']); c.go(.5+b[2],2.0+b[2],back=PROP['back']*.5+S['back']*.5); c.key(3.2+b[3],back=S['back'])
    c.go(.5,3.0,pel=S['pel']); c.go(.7,2.8,ground=S['ground']); c.go(3.0,4.9,melt=S['melt']); c.go(.6,2.8,soft=S['soft'],spread=S['spread'])
    carry(c,'fr',.55+R[0][0],1.20+R[0][1],S['fr'],S['fr_j'],R[1],R[2]); carry(c,'fl',1.55+L[0][0],2.15+L[0][1],S['fl'],S['fl_j'],L[1],L[2])
    c.step('hl',.90+H[0],1.40+H[0],S['hl'],16); c.step('hr',1.50+H[1],2.05+H[1],S['hr'],24)
    for p,a in (('hl',.8+H[0]),('hr',1.4+H[1])): c.go(a,a+1.2,**{p+'_j':S[p+'_j']})
    c.go(1.1,2.3,tail=S['tail']+[0,0,-14,0,-30,8]); c.key(3.3,tail=S['tail']); trail(c)
    c.go(2.2,3.0,lid=[.5,.5]); c.go(3.7,4.4,lid=[.82,.82]); c.go(4.9,5.5,lid=[1,1]); return c.hold(5.7)
@clip
def sleep_idle():
    """Nothing but about 19 breaths a minute, one of them deeper. Ears and dreaming paws are the game's."""
    T=18.9; c=Clip('sleep_idle',SLEEP,'sleep','loop',fps=20,tags=['idle']); c.exits=[0.]; c.hold(T)
    return c.wave(breathe(6/T,1.35)).wave(lambda t,s:s['soft'].__iadd__(np.array([0,0,-2.2,0,0,-1.1])*window(t,9.6,12.3,1.2)))
@clip
def sleep_idle2():
    """He half surfaces, tucks himself into a tight ring with his nose to his hips, sleeps like that for a good while, and lets go of it again."""
    c=Clip('sleep_idle2',SLEEP,'sleep','once',fps=20,tags=['idle']); c.make_room=False; A,B=SLEEP,RINGED; O,E=LATER; b,R,L,H=tuned('sleep_idle2'); c.last_={k:A[k].copy() for k in ('fl_j','fr_j')}
    def shift(t,F,G,w=1):
        c.go(t,t+.5,lid=[.86,.86]); c.go(t+.1,t+.9,head=(F['head']+G['head'])/2+[9,0,3],neck=(F['neck']+G['neck'])/2+[12,0,0]); c.key(t+2.3,head=G['head']+[4,0,0],neck=G['neck']+[5,0,0]); c.key(t+3.6,head=G['head'],neck=G['neck']); c.go(t+2.2,t+3.4,lid=[1,1])
        c.go(t+.3+b[0],t+2.4+b[1],chest=G['chest']); c.go(t+.3+b[2],t+2.4+b[3],back=G['back']); c.go(t+.3,t+2.4,pel=G['pel'],ground=G['ground'],soft=G['soft'],spread=G['spread'],melt=G['melt'])
        for p,d,l in (('hr',1.05+H[0],9),('hl',1.4+H[1],10)): c.step(p,t+d,t+d+.5,G[p],l); c.go(t+d,t+d+.8,**{p+'_j':G[p+'_j']})
        for p,d,(when,by,sw) in (('fr',.35,R),('fl',.95,L)): carry(c,p,t+d+when[0],t+d+.6+when[1],G[p],G[p+'_j'],by-np.array([0,0,18,0,20,0,0]),sw)
        c.go(t+1.2,t+2.9,tail=G['tail'])
    shift(1.,A,B); shift(O,B,A); trail(c); c.hold(E)
    return c.wave(breathe(round(E*14/44)/E,1.35))
@clip
def sleep_wake():
    """Eyes first, in two goes; the chin comes off his paws, he looks about, and the breast comes up and round after the head."""
    c=Clip('sleep_wake',SLEEP,'prop'); c.make_room=False; E,S=PROP,SLEEP
    c.go(.10,.55,lid=[.45,.45]); c.key(1.0,lid=[.6,.6]); c.key(1.5,lid=[.15,.15]); c.key(2.4,lid=[0,0])
    c.go(.55,1.15,head=S['head']+[8,-14,0],neck=S['neck']+[14,0,0]); c.key(1.75,head=[-2,62,0]); c.key(2.4,head=[4,-10,2]); c.key(3.4,head=E['head']); c.key(2.2,neck=[24,-6,2]); c.key(3.2,neck=E['neck'])
    b,R,L,H=tuned('sleep_wake'); c.last_={k:S[k].copy() for k in ('fl_j','fr_j')}
    c.go(.9+b[0],1.9+b[0],chest=E['chest']*.6+S['chest']*.4); c.key(3.0+b[1],chest=E['chest']); c.go(.9+b[2],1.9+b[2],back=E['back']*.5+S['back']*.5); c.key(3.0+b[3],back=E['back']); c.go(1.0,3.0,pel=E['pel']); c.go(.9,2.6,ground=E['ground'],soft=E['soft'],spread=E['spread']); c.go(.5,1.8,melt=E['melt'])
    carry(c,'fl',1.45+L[0][0],2.0+L[0][1],E['fl'],E['fl_j'],L[1],L[2]); carry(c,'fr',2.2+R[0][0],2.85+R[0][1],E['fr'],E['fr_j'],R[1],R[2]); c.step('hr',1.7+H[0],2.2+H[0],E['hr'],24); c.step('hl',2.25+H[1],2.7+H[1],E['hl'],16)
    for p,a in (('hl',2.0+H[1]),('hr',1.5+H[0])): c.go(a,a+1.1,**{p+'_j':E[p+'_j']})
    c.go(1.2,2.9,tail=E['tail']); trail(c); return c.hold(3.8)
