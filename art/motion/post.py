"""Sharpening his claws on the scratching post.

He stands before it, walks his hind feet in, rears, shuffles closer on his hind legs, hooks both forepaws in the sisal above his head
and rakes them down in turn, leaning his weight back into every pull with his spine stretched. Then he lets go, shuffles back and drops
to all fours. The near face of the pole is FACE mm ahead of where he stood: his nose is 40 mm short of it. Its foot plate is 24 mm high
and begins 165 mm before the pole. Game.cpp (Meet) uses the same distance.
"""
from leap import *
FACE=432.; IN=90.


@clip
def sharpen():
    c=Leap('sharpen',STAND,'stand',fps=60,tags=['post'],blur=.03); c.loose=.7; c.tuck=False
    paw=lambda s,z,out=0.: [s*17.,FACE-9-out,z,0,-62,0,0]
    c.step('hl',.26,.52,[27,20,5,4,66],22); c.step('hr',.52,.78,[-29,30,5,-4,66],22); c.step('hl',.84,1.02,[30,60,5,5,66],16)
    c.step('hr',1.12,1.32,[-31,44+IN,5,-5,66],16); c.step('hl',1.34,1.54,[30,44+IN,5,5,66],16)
    for t,v in ((.12,[0,-156,284,0,0,0]),(.44,[3,-140,274,2,0,2]),(.70,[-3,-112,256,10,0,-2]),(.92,[0,-80,240,28,0,0]),(1.14,[3,-34,230,46,0,2]),(1.36,[-3,2,222,50,0,-2]),(1.60,[0,IN-56,206,51,0,0])): c.key(t,pel=v)
    for t,b,ch in ((.2,0,0),(.62,-10,0),(.88,-2,6),(1.1,4,8),(1.6,2,4)): c.key(t,back=[b,0,0],chest=[ch,0,0])
    for t,n,h in ((.02,-3,3),(.32,4,12),(.62,-6,-8),(.9,-6,-14),(1.14,-20,-20),(1.42,-20,-16),(1.72,-8,-6)): c.key(t,neck=[n,0,0],head=[h,0,0])
    c.free('fr',.78,1.56,paw(-1,520),(.96,[36,84,-180,0,116,0,36]),(1.18,[34,130,-110,0,60,0,30]),(1.40,[30,150,10,0,-30,0,24]))
    c.free('fl',.86,1.72,paw(1,548),(1.04,[37,88,-180,0,116,0,36]),(1.28,[34,130,-120,0,60,0,30]),(1.52,[30,150,20,0,-30,0,24]))
    # One long pull after another. The paw that has come down lets go, and reaches up again while the other pulls.
    t=1.78; g=np.random.default_rng(5); at=dict(fl=548.,fr=520.); n=9; beat=.36
    for i in range(n):
        p,s=('fl',1) if i%2==0 else ('fr',-1); d=beat*g.uniform(.9,1.12); low=at[p]-g.uniform(88,112); up=g.uniform(528,556)
        c.path(p,t,(t+.05,paw(s,at[p]-4,-3)),(t+d*.55,paw(s,(at[p]+low)/2,-3)),(t+d,paw(s,low,-2))); c.event(t+.03,'rake')
        c.key(t+d*.6,pel=[3*s,IN-74,188,47,0,3*s],back=[9,0,2*s],chest=[2,0,3*s],neck=[-6,5*s,0],head=[-4,0,3*s])
        c.key(t+d,pel=[1*s,IN-60,202,51,0,1*s],back=[3,0,0],chest=[4,0,0])
        at[p]=low; t+=d
        if i<n-1:
            a,b,q=t,t+beat*.92,p; c.path(q,a,(a+.07,paw(s,low-6,16)),(a+(b-a)*.6,paw(s,(low+up)/2+18,30)),(b,paw(s,up))); at[q]=up
    for a,j in ((.9,0),(1.5,-12),(t,-12),(t+.9,0)): c.key(a,fl_j=[j,0,0],fr_j=[j,0,0])
    for q,a in zip(range(12),np.linspace(.4,t+1.1,12)): c.key(a,tail=STAND['tail']+[6*np.sin(q*1.7),14+6*np.sin(q*2.3),0,18,12*np.sin(q*1.1),10])
    # Down: he lets go, shuffles back, the hind legs fold, and the forepaws catch him one after the other.
    e=t+.06; c.step('hl',e+.04,e+.22,[30,70,5,5,66],14); c.step('hr',e+.22,e+.40,[-29,34,5,-4,66],14)
    for a,v in ((.12,[-2,IN-72,212,51,0,-2]),(.34,[3,-40,226,47,0,2]),(.52,[0,-74,228,35,0,0]),(.68,[0,-90,242,17,0,0]),(.82,[0,-98,256,3,0,0]),(1.06,[-2,-124,274,-2,0,-1]),(1.5,STAND['pel'])): c.key(e+a,pel=v)
    for a,b,ch in ((.14,4,4),(.36,2,6),(.56,-6,2),(.80,-16,-4),(1.15,-5,-1),(1.55,0,0)): c.key(e+a,back=[b,0,0],chest=[ch,0,0])
    for a,n_,h in ((.12,-20,-14),(.36,-22,-18),(.58,-16,-8),(.82,-12,0),(1.15,-6,0),(1.55,-3,3)): c.key(e+a,neck=[n_,0,0],head=[h,0,0])
    c.free('fr',e+.02,e+.76,STAND['fr'],(e+.16,[34,150,20,0,-20,0,24]),(e+.36,[36,140,-90,0,50,0,28]),(e+.60,[30,84,-170,0,90,0,16]))
    c.free('fl',e+.10,e+.84,STAND['fl'],(e+.24,[34,150,10,0,-20,0,24]),(e+.44,[36,140,-90,0,50,0,28]),(e+.68,[30,84,-170,0,90,0,16]))
    c.step('hr',e+.94,e+1.16,STAND['hr'],16); c.step('hl',e+1.18,e+1.4,STAND['hl'],16); c.key(e+1.65,tail=STAND['tail']); c.hold(e+1.7)
    return c
