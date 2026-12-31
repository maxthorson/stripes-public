"""Washing while he sits: paw and face, flank, breast."""
from wash import *; from play import left_right
# ---- paw and face ----
SEAT=dict(pel=[-5,-114,None,57,-3,-1],hl_j=[30,0,0],hr_j=[34,0,0])
LICK_S=dict(back=[-14,2,2],chest=[-14,-3,1],neck=[-28,2,0],head=[-32,12,-2],mouth=[3,341,293,-54,-20,-4,-2.],j=[-1,-16,11])
_E=dict(back=[-19,-1,4],chest=[-24,-7,3],neck=[-46,-3,1],head=[-56,16,27])
FACE_S={'ear':(A_(64,260,401,11,-65,-38,-57),_E,[11,-16,21]),'behind':(A_(67,233,403,23,-94,-36,-75),_E,[17,-26,19]),'brow':(A_(54,285,369,-14,-47,-28,-38),dict(back=[-18,0,3],chest=[-22,-5,2],neck=[-42,0,0],head=[-50,18,20]),[23,-17,12]),'cheek':(A_(47,310,334,-27,-46,2,-31),dict(back=[-16,1,2],chest=[-18,-4,2],neck=[-36,0,0],head=[-44,18,8]),[16,-5,-2])}
for _n,_a in (('wash_paw',(17,[(4,['brow','ear'],0),(2,['behind'],.6),(3,['behind','ear'],0)])),('wash_paw2',(29,[(7,[],.5),(2,['cheek','brow','ear','behind'],0),(1,['behind'],0),(3,[],0)]))): left_right(_n,face_wash(*_a,start=SIT,to='sit',lick=LICK_S,face=FACE_S,seat=SEAT))


# ---- flank ----
RIB=changed(SIT,pel=[12,-105,None,51,0,11],back=[-24,-3,-3],chest=[-23,48,3],neck=[3,58,1],head=[-54,172,-28],fl=[32,187],fl_j=[11,0,0],fr_j=[-13,0,0],hl_j=[41,0,0],hr_j=[36,0,0])
LOW_RIB=changed(RIB,pel=[13,-118,None,56,0,3],back=[-35,12,0],chest=[-28,31,-8],neck=[-39,62,-3],head=[-33,170,-32],fl_j=[0,0,0],fr_j=[-6,0,0],hl_j=[28,0,0],hr_j=[32,0,0])
BODY_=('pel','back','chest','fl_j','fr_j','hl_j','hr_j')
def _wash_flank():
    """The turn starts at the head and runs down the back until his mouth is in the coat: behind the shoulder, a look up, then lower on the ribs."""
    c=Clip('wash_flank',SIT,'sit',tags=['wash','sit'],needs='mouth'); g=np.random.default_rng(6)
    c.go(.0001,.5,head=[-4,62,-4]); c.key(1.0,head=[-34,126,-16]); c.key(1.45,head=RIB['head']); c.go(.08,1.4,neck=RIB['neck']); c.go(.2,1.5,**{k:RIB[k] for k in BODY_}); c.step('fl',.75,1.1,[32,187],12,30)
    L=Licks(6,1.6,[4,7],[1.0],.60).mark(c); a=L.end; back=dict(head=[2,96,-8],neck=RIB['neck']*[.4,.7,1])
    c.go(a+.03,a+.36,**back); h0=a+.36; glance(c,h0+.35,[6,70,-4],.8); b=h0+1.15; c.go(b,b+.55,head=LOW_RIB['head']); c.go(b+.03,b+.6,neck=LOW_RIB['neck']); c.go(a+.5,b+.6,**{k:LOW_RIB[k] for k in BODY_})
    N=Licks(7,b+.62,[6,2,8],[.8,1.5],.56).mark(c); t=N.end
    nuzzle(c,RIB,'thorax1',L,lambda x:window(x,1.15,a+.2,.26),42.,16.,rock=1.4); nuzzle(c,LOW_RIB,'lumbar2',N,lambda x:window(x,b+.3,t+.22,.26),36.,15.,rock=1.4)
    c.go(t+.04,t+.55,head=[-20,118,-14]); c.key(t+1.0,head=[2,40,-3]); c.key(t+1.75,head=SIT['head']); c.go(t+.1,t+1.45,neck=SIT['neck']); c.go(t+.15,t+1.6,**{k:SIT[k] for k in BODY_}); c.step('fl',t+.9,t+1.28,SIT['fl'],14,40)
    def tail(x,s): w=window(x,.4,t+1.,.9); s['tail'][0]+=8*w; s['tail'][2]+=12*window(x,.7,t+1.2,.9); s['tail'][4]+=18*window(x,1.,t+1.4,.9)
    c.wave(tail).wave(slap(a+.4,.9)); drifting(c,61,lambda x:window(x,.3,t+1.2,.6),.8); c.wave(lambda x,s:(s['lid'].__iadd__(.45*window(x,1.1,a,.3)+.45*window(x,b+.4,t,.3)),s['ear_l'].__iadd__(np.array([-10,16,0])*window(x,1.,a+.1)))); return c.hold(t+1.9)
left_right('wash_flank',_wash_flank)


# ---- breast ----
_J=dict(fl_j=[-6,0,0],fr_j=[-8,0,0],hl_j=[33,0,0],hr_j=[33,0,0])
RUFF_L=changed(SIT,pel=[6,-124,None,59,0,0],back=[-12,2,0],chest=[-10,-6,0],neck=[19,-6,0],head=[-62,13,5],**_J); RUFF_R=changed(SIT,pel=[-6,-124,None,59,0,0],back=[-12,-2,0],chest=[-10,6,0],neck=[19,6,0],head=[-62,-13,-5],**_J)
@clip
def wash_chest():
    """Chin tucked, long licks up the ruff that throw the head up and out, first on one side and then the other."""
    c=Clip('wash_chest',SIT,'sit',tags=['wash','sit'],needs='mouth'); g=np.random.default_rng(12); K=('pel','back','chest','fl_j','fr_j','hl_j','hr_j'); A,B=RUFF_L,RUFF_R
    c.go(.02,.65,head=A['head']); c.go(.06,.75,neck=A['neck']); c.go(.12,.9,**{k:A[k] for k in K}); L=Licks(12,.95,[4],every=.80).mark(c); a=L.end; e=lookup(c,a+.08,g,A,.5,(34,16)); c.go(a+.3,e+.4,**{k:B[k] for k in K}); c.go(e+.02,e+.4,head=B['head'],neck=B['neck'])
    N=Licks(13,e+.42,[1,6],[.7],.78).mark(c); t=N.end; o=dict(long=32.,off=17.,rock=1.4,toss=22.,give=NECKY)
    nuzzle(c,A,'withers',L,lambda x:window(x,.6,a+.18,.22),**o); nuzzle(c,B,'withers',N,lambda x:window(x,e+.2,t+.2,.22),**o)
    c.go(t+.1,t+.75,head=SIT['head']+[6,-4,2]); c.key(t+1.5,head=SIT['head']); c.go(t+.12,t+1.,neck=SIT['neck']); c.go(t+.16,t+1.25,**{k:SIT[k] for k in K}); drifting(c,62,lambda x:window(x,.3,t+1.,.6),.8); c.wave(slap(a+.5,.8)).wave(lambda x,s:s['lid'].__iadd__(.4*window(x,.7,a,.3)+.4*window(x,e+.3,t,.3))); return c.hold(t+1.6)
