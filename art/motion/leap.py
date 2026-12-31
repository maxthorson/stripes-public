"""Climbing up, stepping down and jumping.

Flight is ballistic at 9.81 m/s2. A cat leaves the ground about 150 ms after the bottom of its crouch
(Zajac 1981, J Exp Biol 91:73) and lands forepaws first, elbows folding to take the load (PeerJ 8007).
States are in the world of his start, so the trunk's keys include the ground he covers.
"""
from care import *
G_=9810.
SHOULDER=np.array([27.,128.,262.]); HIP_=np.array([40.,-124.,268.])


def smooth(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def balance(M):
    """Where his weight is."""
    from touch import MASS,MID_
    return sum(m*(M[b][:3,:3]@MID_[b]+M[b][:3,3]) for b,m in MASS.items())
def hermite(t,t0,p0,v0,t1,p1,v1):
    h=t1-t0; u=(t-t0)/h; return p0*(1+2*u)*(1-u)**2+v0*h*u*(1-u)**2+p1*u*u*(3-2*u)+v1*h*u*u*(u-1)
class Leap(Clip):
    """A clip whose trunk is carried by its weight: the push throws his centre of mass, gravity has it in the air,
    and the legs catch it like springs. The keys give only the attitude of each part.

    fly: t0 the push begins, t1 the last toe leaves, t2 the forepaws take load, p (f,z) of his weight at t1, v its speed there (mm/s),
         to (t,f,z) where the legs then bring it, soft (Hz f,z), damp (f,z), t3,t4 between which the keys take over again
    air: per paw [liftoff, landing, (t, offset x f z yaw lift roll toe) ...]; the offset is from the shoulder or hip, so a paw in the air belongs to the body
    """
    fly=None; tuck=True
    def __init__(c,*a,**k): super().__init__(*a,**k); c.air=[]
    def free(c,paw,t0,t1,to,*ks): a=c.now[paw].copy(); c.path(paw,t0,(t1,to)); c.air.append((paw,t0,t1,a,c.now[paw].copy(),ks)); return c
    def carry(c,S):
        F=c.fly; T=c.T; path=np.full((len(T),2),np.nan); w=np.zeros(len(T)); at=lambda s:balance(solve(s))[1:]
        k=int(np.searchsorted(T,F['t0'])); a=at(S[k]); va=(at(S[k])-at(S[k-1]))*c.fps; p,v=[np.array(F[x],float) for x in ('p','v')]; tk=np.array(F['to'],float); to=lambda t:np.array([np.interp(t,tk[:,0],tk[:,j]) for j in (1,2)]); w_=2*np.pi*np.array(F['soft']); z_=np.array(F['damp']); q=None
        for i,t in enumerate(T):
            if t<F['t0']: continue
            if t<=F['t1']: path[i]=hermite(t,T[k],a,va,F['t1'],p,v)
            elif t<=F['t2']: x=t-F['t1']; path[i]=p+v*x-[0,G_*x*x/2]
            else:
                if q is None: x=F['t2']-F['t1']; q=p+v*x-[0,G_*x*x/2]; u=v-[0,G_*x]; tt=F['t2']
                while tt<t-1e-9: h=min(5e-4,t-tt); u=u+h*(w_**2*(to(tt)-q)-2*z_*w_*u); q=q+h*u; tt+=h
                path[i]=q
            w[i]=1-ease((t-F['t3'])/(F['t4']-F['t3']))
        return path,w
    def states(c):
        S=super().states()
        if c.fly: path,w=c.carry(S)
        for _ in range(4):
            if c.fly:
                for s,q,x in zip(S,path,w):
                    if x>0: d=q-balance(solve(s))[1:]; s['pel'][1:3]+=d*x
            c.swing(S)
        return S
    def swing(c,S):
        T=c.T
        for paw,t0,t1,a,b,ks in c.air:
            i=np.nonzero((T>=t0-1e-9)&(T<=t1+1e-9))[0]; i=np.r_[max(i[0]-1,0),i,min(i[-1]+1,len(T)-1)]; host,h=('pelvis',HIP_) if paw[0]=='h' else ('withers',SHOULDER); sg=1 if paw[1]=='l' else -1; h=h*[sg,1,1]
            J=np.array([(solve(S[j])[host]@np.r_[h,1])[:3] for j in i]); J=PchipInterpolator(T[i],J); g=lambda t,v:np.r_[v[:3]-J(t),v[3:]]
            K=[(t0,g(t0,a))]+[(t,np.array([sg*v[0]-J(t)[0],*v[1:3],sg*v[3],v[4],sg*v[5],v[6]],float)) for t,v in ks]+[(t1,g(t1,b))]; P=PchipInterpolator([x[0] for x in K],[x[1] for x in K]); e=1e-3
            va=(J(t0+e)-J(t0)+P(t0+e)[:3]-P(t0)[:3])/e; vb=(J(t1)-J(t1-e)+P(t1)[:3]-P(t1-e)[:3])/e; tau=.018      # it leaves the floor and meets it at rest
            for j in i[1:-1]:
                x=T[j]-t0; y=t1-T[j]; v=P(T[j]); q=J(T[j]); q=q-va*tau*(1-np.exp(-x/tau))*(1-smooth(x/.09))+vb*tau*(1-np.exp(-y/tau))*(1-smooth(y/.07)); S[j][paw]=np.r_[v[:3]+q,v[3:]]


def spot(p,X,rise): v=STAND[p].copy(); v[1]+=X; v[2]+=rise; return v


@clip
def climb_up():
    """Too lazy to jump: he looks, walks his hind feet in, rears and puts one forepaw up after the other, leans on them and hops the rest."""
    E,H,X=390,280,550; L=H+5; c=Leap('climb_up',STAND,'stand',fps=60,tags=['climb'],blur=.03).cross(E,H); c.loose=.7; c.tuck=False
    c.step('hl',.26,.50,[26,30,5,3,64],22); c.step('hr',.50,.74,[-28,60,5,-3,66],22); c.step('hl',.80,1.0,[28,76,5,3,66],20)
    for t,v in ((.12,[0,-156,284,0,0,0]),(.42,[3,-134,272,3,0,2]),(.66,[-3,-104,252,12,0,-2]),(.86,[0,-66,240,30,0,0]),(1.06,[2,-24,250,47,0,2]),(1.24,[-3,16,252,50,0,-2]),(1.46,[2,32,247,50,0,2]),(1.57,[0,46,249,49,0,0]),(1.65,[0,72,262,46,0,-1]),(1.73,[0,118,302,42,0,-2]),(1.81,[0,172,378,33,0,-3]),(1.92,[0,258,486,15,0,0]),(2.04,[0,330,540,-1,0,3]),(2.18,[3,362,528,-5,0,3]),(2.42,[0,X-168,H+276,-1,0,-1]),(2.75,STAND['pel']+[0,X,H,0,0,0])): c.key(t,pel=v)
    for t,b,ch in ((.2,0,0),(.6,-10,0),(.84,-2,8),(1.04,4,8),(1.28,-4,2),(1.5,-16,-2),(1.62,-12,0),(1.76,2,2),(1.9,-6,-2),(2.04,-22,-6),(2.16,-26,-6),(2.4,-12,-3),(2.75,0,0)): c.key(t,back=[b,0,0],chest=[ch,0,0])
    for t,n,h in ((.02,-3,3),(.30,10,20),(.62,8,22),(.86,8,28),(1.06,-2,14),(1.24,-16,-10),(1.48,-8,2),(1.62,4,14),(1.78,-4,6),(1.94,-10,-8),(2.12,-18,-14),(2.36,-6,2),(2.75,-3,3)): c.key(t,neck=[n,0,0],head=[h,0,0])
    for t,q in ((.1,[4,-20,8,-60,10,-6]),(.7,[8,-40,16,-66,22,0]),(1.2,[2,-48,4,-60,10,-10]),(1.55,[-4,-40,-8,-62,-10,-20]),(1.78,[0,-14,0,-46,-6,-40]),(2.0,[4,22,8,4,8,-20]),(2.25,[8,22,16,8,24,20]),(2.6,[4,-14,8,-40,10,10]),(3.0,STAND['tail'])): c.key(t,tail=q)
    c.free('fr',.70,1.25,[-27,E+80,L,0,70,0,0],(.88,[36,84,-184,0,116,0,36]),(1.03,[25,128,-126,0,112,0,34]),(1.14,[24,150,-106,0,92,0,18]))
    c.free('fl',.75,1.42,[28,E+112,L,0,70,0,0],(.95,[37,88,-184,0,116,0,36]),(1.22,[25,142,-126,0,112,0,34]),(1.31,[24,160,-134,0,94,0,18]))
    c.settle('hl',1.52,1.67,106); c.settle('hr',1.51,1.655,106); c.event(1.70,'launch'); c.event(2.02,'land')
    c.free('hr',1.65,2.0,[-40,X-130,L,-3,64,0,0],(1.75,[36,-70,-222,0,118,0,26]),(1.86,[40,4,-180,0,106,0,24]),(1.94,[38,40,-180,0,88,0,14]))
    c.free('hl',1.665,2.05,[31,X-94,L,3,64,0,0],(1.77,[36,-66,-222,0,118,0,26]),(1.89,[40,8,-180,0,106,0,24]),(1.98,[38,46,-180,0,88,0,14]))
    c.step('fr',2.14,2.34,[-29,X+80,L,0,82],11,24); c.step('fl',2.36,2.58,spot('fl',X,H),13,26); c.step('hr',2.38,2.6,spot('hr',X,H),14); c.step('fr',2.52,2.72,spot('fr',X,H),18); c.step('hl',2.64,2.84,spot('hl',X,H),12)
    for t,j in ((1.68,0),(1.84,-10),(2.0,-8),(2.17,-18),(2.36,0)): c.key(t,fr_j=[j,0,0])
    c.hold(3.0)
    for t,f,z in ((.4,20,0),(1.0,110,0),(1.55,190,0),(1.72,250,30),(2.02,440,240),(2.3,500,H),(2.75,X,H)): c.root(t,0,f,0,z)
    return c


@clip
def step_down():
    """Front first: he looks over, brings his hind feet up, feels down the face with one forepaw, tips onto it, and the hind end hops down behind."""
    E,H,X=190,-280,675; L=H+5; c=Leap('step_down',STAND,'stand',fps=60,tags=['climb'],blur=.03).cross(E,H); c.loose=.7; c.tuck=False      # his forearm passes the corner of the ledge here
    c.step('hl',.24,.48,[28,64,5,3,64],20); c.step('hr',.48,.74,[-29,82,5,-3,64],20)
    for t,v in ((.12,[0,-156,284,0,0,0]),(.50,[-3,-112,266,-5,0,-2]),(.76,[3,-62,250,-11,0,2]),(.98,[2,-14,256,-18,0,3]),(1.16,[0,58,264,-32,0,0]),(1.36,[-2,140,262,-49,0,-3]),(1.54,[0,186,256,-52,0,0]),(1.70,[2,232,214,-46,0,2]),(1.86,[0,300,112,-26,0,2]),(2.0,[0,352,14,-9,0,0]),(2.12,[-2,378,-34,-3,0,-2]),(2.4,[-2,424,-14,-2,0,-2]),(2.8,[2,X-180,H+282,-1,0,1]),(3.15,STAND['pel']+[0,X,H,0,0,0])): c.key(t,pel=v)
    for t,b,ch in ((.2,0,0),(.7,-10,-2),(1.0,-8,0),(1.2,0,3),(1.4,4,2),(1.58,-4,-3),(1.8,-14,-4),(2.0,-22,-6),(2.14,-24,-6),(2.45,-10,-2),(3.0,0,0)): c.key(t,back=[b,0,0],chest=[ch,0,0])
    for t,n,h in ((.02,-3,3),(.34,-14,-28),(.80,-12,-36),(1.1,2,-34),(1.36,16,-20),(1.56,12,-10),(1.8,2,-10),(2.1,-10,-6),(2.5,-6,2),(3.05,-3,3)): c.key(t,neck=[n,0,0],head=[h,0,0])
    for t,q in ((.1,[4,-20,8,-60,10,-6]),(.9,[6,0,10,-14,14,8]),(1.36,[4,34,2,44,-4,30]),(1.8,[-2,44,-10,58,-22,44]),(2.15,[-4,40,-14,58,-20,50]),(2.55,[8,26,22,36,40,38]),(2.95,[14,-6,40,-24,66,-4]),(3.4,STAND['tail'])): c.key(t,tail=q)
    c.free('fr',.78,1.36,[-24,340,L,0,76,0,0],(.92,[34,102,-122,0,106,0,28]),(1.08,[30,112,-160,0,102,0,24]),(1.24,[25,86,-206,0,94,0,12]))
    c.free('fl',.91,1.54,[24,386,L,0,76,0,0],(1.07,[37,104,-136,0,106,0,28]),(1.26,[28,92,-164,0,104,0,26]),(1.42,[25,106,-196,0,92,0,12])); c.event(1.36,'touch')
    c.settle('hl',1.40,1.69,104); c.settle('hr',1.44,1.74,108)
    c.free('hl',1.69,2.07,[35,430,L,3,64,0,0],(1.78,[42,-94,-130,0,112,0,30]),(1.88,[44,-52,-180,0,108,0,26]),(1.99,[40,12,-214,0,86,0,12]))
    c.free('hr',1.75,2.13,[-33,404,L,-3,64,0,0],(1.83,[43,-92,-128,0,112,0,30]),(1.93,[47,-50,-188,0,108,0,26]),(2.05,[40,10,-214,0,86,0,12])); c.event(2.10,'land')
    c.step('fr',1.66,1.92,[-25,520,L,0,82],24); c.step('fl',1.85,2.13,[25,640,L,0,82],20,34); c.step('fr',2.28,2.58,spot('fr',X,H),22); c.step('hl',2.44,2.72,spot('hl',X,H),20); c.step('fl',2.66,2.94,spot('fl',X,H),20); c.step('hr',2.78,3.06,spot('hr',X,H),20)
    for t,j in ((2.58,0),(2.74,-10),(2.92,0)): c.key(t,fl_j=[j,0,0])
    c.hold(3.4)
    for t,f,z in ((.4,34,0),(.9,120,-4),(1.36,300,-60),(1.7,390,-120),(2.1,530,-270),(2.5,590,H),(3.1,X,H)): c.root(t,0,f,0,z)
    return c


@clip
def jump_up():
    """He looks at the top, steps his hind feet under him and sinks; the head goes first, then the chest, then the hips, and the
    hind legs throw him. One forepaw lands after the other, elbows and back give, the hind feet follow and he walks it off."""
    E,H,X=390,280,540; L=H+5; c=Leap('jump_up',STAND,'stand',fps=60,tags=['jump','up'],blur=.02).cross(E,H); c.loose=0.66
    c.step('fr',.10,.27,[-31,146,5,0,84],12,24); c.step('hl',.22,.38,[27,42,5,3,62],20); c.step('hr',.32,.47,[-27,30,5,-3,64],20)
    # trunk: attitude only from .68 on, his weight does the rest
    c.key(.12,pel=[0,-156,284,0,0,0]); c.key(.44,pel=[2,-126,254,4,1,2]); c.key(.53,pel=[6,-114,234,7,3,3]); c.key(.61,pel=[1,-105,218,11,0,0]); c.key(.68,pel=[-5,-98,207,14,-3,-3])      # he never stops in the crouch: the rump shifts over and still sinks as the head comes up
    c.key(.76,pel=[0,None,None,17,0,0]); c.key(.83,pel=[0,None,None,34,1.5,-2]); c.key(.89,pel=[0,None,None,45,3,-4]); c.key(.97,pel=[0,None,None,43,3,-3]); c.key(1.05,pel=[0,None,None,25.5,0,0]); c.key(1.13,pel=[0,None,None,8.5,0,3]); c.key(1.20,pel=[2,None,None,1.5,-2,5]); c.key(1.32,pel=[7,X-170,H+260,3,-3.5,3.5]); c.key(1.56,pel=[3,X-162,H+276,3,0,-3]); c.key(1.74,pel=[-2,X-159,H+283,4,0,2]); c.key(1.96,pel=STAND['pel']+[0,X,H,0,0,0])
    for t,b,ch in ((.20,0,0),(.46,-16,-4),(.66,-26,-8),(.74,-20,4),(.80,-5,12),(.89,11,9),(.97,6,4),(1.05,-6,-1),(1.13,-15,-4),(1.20,-26,-6),(1.29,-30,-7),(1.40,-22,-4),(1.56,-8,1),(1.68,3,2),(1.84,0,0)): c.key(t,back=[b,0,0],chest=[ch,0,0])
    for t,n,h in ((.02,-3,3),(.24,10,20),(.42,3,15),(.53,-8,7),(.60,-13,9),(.68,-9,19),(.77,10,30),(.84,14,36),(.92,2,24),(1.0,-7,2),(1.1,-4,-12),(1.21,-9,-18),(1.33,-5,-10),(1.5,0,6),(1.66,-4.5,4.5),(1.85,-3,3)): c.key(t,neck=[n,0,0],head=[h,0,0])
    for t,q in ((.1,[4,-20,8,-60,10,-6]),(.55,[8,-48,16,-70,24,-14]),(.72,[7,-44,14,-64,22,-14]),(.82,[5,-28,10,-54,18,-20]),(.93,[3,-14,6,-48,12,-34]),(1.08,[0,14,0,-30,0,-44]),(1.22,[-6,38,-6,14,-4,-34]),(1.37,[-8,20,-16,40,-14,8]),(1.53,[-2,-6,-14,20,-34,40]),(1.72,[6,-22,8,-20,-10,26]),(1.96,[8,-26,16,-54,30,-12]),(2.3,STAND['tail'])): c.key(t,tail=q)
    for t,j in ((.62,0),(.75,-20),(.86,0),(1.02,0),(1.10,-12),(1.24,0)): c.key(t,fr_j=[j,0,0])
    c.fly=dict(t0=.68,t1=.89,t2=1.10,p=(174,343),v=(1080,1700),to=((1.1,X-60,H+208),(1.35,X-50,H+217),(1.62,X+5,H+256),(1.8,X+14,H+260)),soft=(1.25,1.725),damp=(0.825,0.53),t3=1.5,t4=2.0); c.event(.89,'launch'); c.event(1.08,'land')
    # x f z yaw lift roll toe, from the shoulder or hip
    c.free('fr',.745,1.06,[-24,E+96,L,0,74,0,0],(.80,[33,50,-198,0,112,0,30]),(.86,[24,92,-160,0,122,0,40]),(.93,[22,126,-128,0,120,0,34]),(1.0,[27,162,-154,0,94,0,14]))
    c.free('fl',.76,1.12,[23,E+126,L,0,74,0,0],(.835,[38,66,-200,0,112,0,34]),(.91,[28,98,-166,0,122,0,42]),(.98,[23,128,-126,0,120,0,34]),(1.06,[23,150,-168,0,94,0,14]))
    c.settle('hl',.74,.885,108); c.settle('hr',.75,.875,106)
    c.free('hl',.89,1.25,[26,X-92,L,0,66,0,0],(.95,[36,-84,-228,0,120,0,26]),(1.04,[40,-14,-186,0,108,0,22]),(1.15,[37,44,-186,0,90,0,16]))
    c.free('hr',.88,1.165,[-27,X-112,L,0,66,0,0],(.94,[36,-90,-224,0,120,0,26]),(1.02,[40,-18,-184,0,108,0,22]),(1.10,[36,42,-180,0,90,0,16]))
    c.step('fr',1.24,1.39,[-27,X+66,L,0,82],9,24); c.step('fl',1.37,1.55,spot('fl',X,H),18); c.step('fr',1.55,1.73,spot('fr',X,H),18); c.step('hr',1.67,1.87,spot('hr',X,H),14); c.step('hl',1.86,2.04,spot('hl',X,H),12)
    for t,j in ((.64,0),(.78,-16),(.88,-14),(.97,0)): c.key(t,fl_j=[j,0,0])
    c.hold(2.3)
    for t,f,z in ((.3,4,0),(.68,58,0),(.89,170,40),(1.1,390,250),(1.3,470,H),(1.7,X,H)): c.root(t,0,f,0,z)
    return c
@clip
def jump_down():
    """He looks over, gathers his hind feet, lets the front sink over the edge and springs outward. The forefeet land one after the
    other, elbows and shoulders give, the back folds, the hind feet swing in behind them and he walks out of it."""
    E,H,X=190,-280,675; L=H+5; c=Leap('jump_down',STAND,'stand',fps=60,tags=['jump','down'],blur=.02).cross(E,H); c.loose=0.66
    c.step('hr',.16,.34,[-29,0,5,-3,64],20); c.step('hl',.30,.48,[29,-14,5,3,64],20); c.step('fl',.42,.56,[25,166,5,0,84],10,24)
    c.key(.14,pel=[0,-156,284,0,0,0]); c.key(.40,pel=[3,-122,262,-4,0,2]); c.key(.58,pel=[-3,-98,240,-5,0,-2]); c.key(.70,pel=[0,-86,242,-9,0,0])
    for t,pt in ((.80,-18),(.90,-24),(1.02,-32),(1.12,-34),(1.22,-18),(1.32,0)): c.key(t,pel=[0,None,None,pt,0,0])
    c.key(1.42,pel=[3,None,None,11,-2,3]); c.key(1.54,pel=[2,X-166,H+264,6,0,1]); c.key(1.66,pel=[-2,X-162,H+278,4,0,-3]); c.key(1.82,pel=[1,X-159,H+283,4,0,2]); c.key(2.04,pel=STAND['pel']+[0,X,H,0,0,0])
    for t,b,ch in ((.18,0,0),(.52,-12,-2),(.70,-15,-2),(.82,-6,2),(.92,10,6),(1.02,8,4),(1.12,-2,0),(1.21,-16,-5),(1.31,-32,-7),(1.41,-27,-5),(1.56,-12,0),(1.72,3,2),(1.95,0,0)): c.key(t,back=[b,0,0],chest=[ch,0,0])
    for t,n,h in ((.02,-3,3),(.26,-14,-26),(.52,-14,-34),(.70,0,-28),(.86,10,-26),(1.02,10,-29),(1.12,13,-18),(1.24,4,-18),(1.36,-3,-15),(1.6,-5,1),(1.95,-3,3)): c.key(t,neck=[n,0,0],head=[h,0,0])
    for t,q in ((.1,[4,-20,8,-60,10,-6]),(.6,[8,-30,16,-52,24,0]),(.86,[6,4,12,-30,18,-30]),(1.04,[2,40,4,14,8,-16]),(1.18,[-4,54,-4,34,0,-14]),(1.34,[-6,34,-14,58,-12,22]),(1.52,[-2,6,-14,40,-34,58]),(1.74,[8,2,10,14,-16,56]),(1.98,[14,-18,34,-14,30,30]),(2.26,[10,-24,28,-56,50,-8]),(2.7,STAND['tail'])): c.key(t,tail=q)
    c.fly=dict(t0=.68,t1=.90,t2=1.11,p=(184,226),v=(1050,250),to=((1.1,X-90,H+218),(1.35,X-58,H+227),(1.65,X,H+246),(1.85,X+14,H+260)),soft=(.95,2.1),damp=(0.925,0.54),t3=1.5,t4=2.06); c.event(.90,'launch'); c.event(1.10,'land')
    c.free('fr',.70,1.105,[-24,X-100,L,0,72,0,0],(.80,[33,94,-122,0,106,0,30]),(.88,[26,129,-131,0,110,0,27]),(.99,[25,135,-199,0,91,0,9]))
    c.free('fl',.745,1.135,[24,X-66,L,0,72,0,0],(.835,[30,96,-120,0,106,0,30]),(.93,[26,138,-134,0,110,0,27]),(1.05,[25,148,-203,0,91,0,9]))
    c.settle('hl',.76,.895,106); c.settle('hr',.75,.885,106)
    c.free('hl',.90,1.35,[33,X-130,L,3,64,0,0],(.97,[36,-115,-201,0,122,0,30]),(1.08,[40,-52,-178,0,108,0,22]),(1.22,[48,-4,-236,0,86,0,14]))
    c.free('hr',.89,1.26,[-34,X-154,L,-3,64,0,0],(.96,[36,-119,-199,0,122,0,30]),(1.06,[40,-54,-176,0,108,0,22]),(1.16,[42,10,-214,0,88,0,14]))
    c.step('fr',1.32,1.48,[-26,X+60,L,0,82],12,26); c.step('fl',1.45,1.63,spot('fl',X,H),18); c.step('hr',1.60,1.78,spot('hr',X,H),16); c.step('fr',1.70,1.88,spot('fr',X,H),18); c.step('hl',1.82,2.0,spot('hl',X,H),16)
    for t,j in ((0.66,0),(0.77,-32),(.9,0),(1.16,0),(1.28,-14),(1.38,-8),(1.46,-14),(1.62,0)): c.key(t,fl_j=[j,0,0])
    for t,j in ((0.6,0),(0.735,-30),(0.87,0),(1.12,0),(1.26,-14),(1.42,0)): c.key(t,fr_j=[j,0,0])
    for t,j in ((1.16,0),(1.28,12),(1.42,0)): c.key(t,hl_j=[j,0,0])
    c.hold(2.3)
    for t,f,z in ((.3,8,0),(.70,74,0),(.90,190,-20),(1.15,455,-230),(1.35,585,H),(1.8,X,H)): c.root(t,0,f,0,z)
    return c
@clip
def jump():
    """The same spring on level floor: a gather, a low stretched arc, forefeet one after the other, hind feet under him."""
    X=520; L=5; c=Leap('jump',STAND,'stand',fps=60,tags=['jump','level'],blur=.02); c.loose=0.66
    c.step('hl',.06,.22,[28,-4,5,3,62],18); c.step('hr',.16,.32,[-28,-18,5,-3,64],18)
    c.key(.08,pel=[0,-156,284,0,0,0]); c.key(.30,pel=[2,-134,252,4,0,2]); c.key(.44,pel=[-3,-124,220,5,0,-2]); c.key(.51,pel=[0,-124,213,6,0,0])
    for t,pt,r in ((.60,9,0),(.68,20,-2),(.75,22,-3),(.85,11,-1),(.94,-3,2),(1.02,-3,4),(1.12,2.5,3)): c.key(t,pel=[0,None,None,pt,0,r])
    c.key(1.30,pel=[4,X-165,266,2,-2,1]); c.key(1.46,pel=[-2,X-162,277,4,0,-3]); c.key(1.60,pel=[1,X-159,283,4,0,2]); c.key(1.82,pel=STAND['pel']+[0,X,0,0,0,0])
    for t,b,ch in ((.1,0,0),(.32,-14,-4),(.50,-24,-7),(.60,-14,6),(.70,10,10),(.78,12,6),(.88,5,2),(.96,-8,-2),(1.04,-24,-6),(1.13,-31,-7),(1.24,-22,-4),(1.4,-6,1),(1.52,3,2),(1.7,0,0)): c.key(t,back=[b,0,0],chest=[ch,0,0])
    for t,n,h in ((.02,-3,3),(.16,4,8),(.46,-10,2),(.56,2,12),(.68,6,12),(.80,-2,-2),(.94,-1,-8),(1.08,-4,-12),(1.24,-3,-6),(1.4,-1,6),(1.65,-3,3)): c.key(t,neck=[n,0,0],head=[h,0,0])
    for t,q in ((.08,[4,-20,8,-60,10,-6]),(.46,[7,-44,14,-66,22,-10]),(.62,[5,-30,10,-54,16,-20]),(.76,[2,-4,4,-30,8,-30]),(.92,[-2,26,-2,-8,-4,-34]),(1.05,[-6,36,-8,20,-6,-26]),(1.19,[-6,14,-14,38,-16,10]),(1.34,[0,-10,-10,14,-30,38]),(1.52,[6,-22,8,-22,-6,24]),(1.72,[6,-24,14,-50,24,-8]),(1.95,STAND['tail'])): c.key(t,tail=q)
    c.fly=dict(t0=.50,t1=.715,t2=.94,p=(112,268),v=(1300,900),to=((.9,X-40,250),(1.15,X-26,249),(1.42,X+8,257),(1.6,X+14,260)),soft=(1.05,1.9),damp=(0.925,0.54),t3=1.3,t4=1.84); c.event(.715,'launch'); c.event(.92,'land')
    c.free('fr',.565,.91,[-24,X+34,L,0,72,0,0],(.63,[32,54,-186,0,110,0,30]),(.71,[27,110,-150,0,118,0,36]),(.83,[25,156,-178,0,96,0,14]))
    c.free('fl',.585,.96,[24,X+72,L,0,72,0,0],(.655,[38,76,-192,0,106,0,28]),(.75,[27,118,-142,0,118,0,36]),(.88,[25,164,-176,0,96,0,14]))
    c.settle('hl',.57,.71,106); c.settle('hr',.58,.70,106)
    c.free('hl',.715,1.13,[31,X-108,L,3,64,0,0],(.78,[36,-119,-201,0,123,0,30]),(.88,[41,-42,-184,0,108,0,22]),(1.03,[42,18,-195,0,88,0,14]))
    c.free('hr',.705,1.055,[-33,X-132,L,-3,64,0,0],(.77,[36,-123,-199,0,123,0,30]),(.86,[41,-46,-182,0,108,0,22]),(.97,[42,14,-194,0,88,0,14]))
    c.step('fr',1.16,1.33,[-27,X+96,L,0,82],10,24); c.step('fl',1.30,1.48,spot('fl',X,0),16); c.step('hr',1.42,1.60,spot('hr',X,0),14); c.step('fr',1.52,1.70,spot('fr',X,0),16); c.step('hl',1.62,1.80,spot('hl',X,0),14)
    for t,j in ((0.93,0),(1.03,-24),(1.2,0)): c.key(t,fl_j=[j,0,0])
    for t,j in ((0.93,0),(1.03,-14),(1.2,0)): c.key(t,fr_j=[j,0,0])
    c.hold(1.95)
    for t,f in ((.2,4),(.5,34),(.715,140),(.94,X-150),(1.15,X-60),(1.6,X)): c.root(t,0,f)
    return c
