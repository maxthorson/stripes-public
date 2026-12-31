"""The shared resting poses. Every clip that starts or ends in one uses it exactly.

Shapes follow his own photos (loaf with one paw out 18-19, 33-34, 59-60; side rest
32, 39, 51-52; curl 35; feeding crouch 37) and the seated start of IMG_4304.
"""
from timeline import *; from pose import matrices as pose_matrices
Z=zero()
STAND=changed(Z,pel=[0,-158,284,0,0,0],head=[3,0,0],neck=[-3,0,0],tail=[4,-20,8,-60,10,-6],
  hl=[23,-84,5,0,69,0,0],hr=[-23,-108,5,0,74,0,0],fl=[27,150,5,0,84,0,0],fr=[-27,138,5,0,86,0,0])
SIT=changed(Z,pel=[0,-104,96,58,0,0],back=[-10,0,0],chest=[-11,0,0],neck=[-14,0,0],head=[0,0,0],tail=[45,-50,95,-30,140,-30],ground=[1,0,10.005,0],
  hl=[68,66,9,18,8,0,0],hr=[-68,62,9,-18,8,0,0],hl_j=[30,0,0],hr_j=[30,0,0],fl=[30,162,5,3,84,0,0],fr=[-31,154,5,-3,86,0,0],fl_j=[-6,0,0],fr_j=[-6,0,0])
LIE=changed(Z,pel=[0,-126,128,24,0,0],back=[-30,0,0],chest=[-2,0,0],neck=[34,0,0],head=[2,0,0],tail=[50,-68,108,-30,162,-30],ground=[1,1,8,9],
  hl=[104,-20,8,18,8,0,0],hr=[-104,-19,8,-18,8,0,0],hl_j=[24,0,0],hr_j=[24.1,0,0],fl=[45,272,7,-6,14,0,0],fr=[-47,258,7,6,14,0,0],fl_j=[8,0,4],fr_j=[8,0,4])
# Both forelegs are folded away inside the soft breast, which settles on the floor over them and spreads.
LOAF=changed(LIE,pel=[0,-112,128,40],back=[-46,0,0],neck=[92,0,0],head=[-4,0,0],chest=[-2,0,0],tail=[84,-63,151,-33,224,-28],ground=[1,1,-4.8,-6.8],spread=[.2,.9],soft=[0,0,0,0,28,4],
  hl=[63,15,12,-11,8,0,0],hr=[-55,12,20,11,8,0,0],hl_j=[-13,0,0],hr_j=[-5,0,0],fl=[18,110,21,-6,165,0,172],fr=[-18,105,21,6,165,0,172],fl_j=[-6,0,-28],fr_j=[-6,0,-28])
LOAF_PAW=changed(LOAF,fl=[40,250,8,-4,14,0,0],fl_j=[-14,0,6])
CROUCH=changed(Z,pel=[0,-150,176,-5,0,0],chest=[4,0,0],neck=[-14,0,0],head=[-8,0,0],tail=[20,-85,60,-70,110,-30],
  hl=[54,-26,5,12,27,0,0],hr=[-54,-34,5,-12,27,0,0],fl=[44,168,5,6,57,0,0],fr=[-45,158,5,-6,57,0,0],fl_j=[-40,0,6],fr_j=[-40,0,6])
W1={k+'_w':[1,0] for k in PAWS}
SIDE=changed(Z,pel=[-0.7,-119.8,89.8,-0.1,0.5,-85.2],back=[-15.8,-0.3,5.7],chest=[-7.9,-2.3,3.4],neck=[-3.4,-20.5,0.5],head=[-1.3,-18.1,-3.5],headw=[0.],tail=[20,-88,60,-75,100,-30],ground=[1,1,8,8],
  **W1,hl_b=[-72,16,55,27,42,33,-17],hr_b=[-81,-68,62,2,41,-6,12],fl_b=[-40,158,54,8,65,-20,35],fr_b=[-35,229,63,7,55,-1,27],fl_j=[-70.5,-2.6,0.8],fr_j=[-8.8,0.9,3.0],hl_j=[22.7,-1.4,-0.7],hr_j=[-5.1,0.1,0.5])      # all four legs rest on the floor
BACK=changed(Z,pel=[0,-120,90,0,0,-172],back=[-12,0,0],chest=[-10,0,0],neck=[-26,16,0],head=[-18,24,20],headw=[0.],tail=[-8,-80,-30,-70,-50,-30],ground=[1,1,4,4],ear_l=[-20,0,20],ear_r=[-20,0,20],
  **W1,hl_b=[62,-96,84,14,52,0,16],hr_b=[-60,-84,90,-14,52,0,16],fl_b=[36,176,96,0,140,0,50],fr_b=[-40,170,102,0,136,0,50],hl_j=[20,0,0],hr_j=[20,0,0])
# Down on his right hip with the belly showing, leaning over on the right elbow. The lower hind leg lies back along the floor, the upper one is bent loosely in front of it. The left paw is free to wash with.
PROP=changed(LIE,pel=[-0.7,-125.3,131.63,-3.67,-4.6,-82.2],back=[-21.1,8.2,15.4],chest=[-11.1,7.9,16.4],neck=[19.8,15.1,9.6],head=[-4.4,12.3,2.7],tail=[30,-87,70,-50,110,-30],ground=[1.0,1.0,5.15,7.87],soft=[-9,0,-5,-5,0,-3],spread=[.15,.1],
  hl=[208.2,10.4,13.7,42.3,-0.4,-60.8,2.3],hr=[174.2,-138.1,13.4,101.8,26.9,-85.1,0.8],hl_j=[8.2,-0.1,2.1],hr_j=[-2.6,0.3,3.0],fl=[105.9,230.6,11.4,-23.4,-5.2,-14.7,16.6],fr=[12.2,245.1,8.4,-29.3,10.4,2.8,-7.7],fl_j=[-26.8,-0.2,-12.6],fr_j=[27.8,-14.3,13.5])
PROP_R=mirror(PROP)
# Asleep in a crescent (photos 35, 51, 52 and IMG_4306): hips tipped over, breast nearly flat on the floor, his back one wide arc, his chin on the forepaws, tail laid round the front. Searched from those photos with every overlap counted.
SLEEP=changed(PROP,lid=[1,1],pel=[1.1,-126.8,110.74,14.84,-35.1,-80.8],back=[-52.4,7.9,20.2],chest=[-38.4,-7.5,30.5],neck=[9.6,-6.4,-5.5],head=[-7.2,105.1,-4.3],tail=[57.5,-87,109.7,-34,123.3,-26],ground=[1.0,1.0,7.64,8.29],melt=[0.1,0],spread=[0.1,0.2],soft=[0,0,0,0,0,0],fl=[103.8,154.9,8.5,-17.9,13.8,2.5,-1.6],fr=[91.4,95.6,7.7,29.0,26.9,-38.0,1.2],hl=[99.0,33.9,9.6,-11.3,8.9,-41.2,-0.8],hr=[75.5,-9.1,8.8,2.9,13.9,-45.8,1.6],fl_j=[-21.1,0.5,0.1],fr_j=[-1.9,-1.4,-1.6],hl_j=[7.7,0.2,-0.7],hr_j=[-6.8,1.3,1.5])
RINGED=changed(SLEEP,pel=[4.3,-124.3,113.88,20.16,-26.4,-70.8],back=[-52.7,12.6,32.7],chest=[-35.0,6.8,32.6],neck=[16.0,-17.1,1.3],head=[-15.5,173.0,1.3],tail=[57.7,-87,116.7,-34,151.5,-26],ground=[1.0,1.0,5.47,15.46],melt=[0.1,0],spread=[0.1,0.2],soft=[0,0,0,0,0,0],fl=[110.8,132.2,8.4,3.8,26.0,3.2,-2.8],fr=[77.6,58.6,6.2,61.3,25.3,-12.3,-2.7],hl=[102.9,-27.3,10.0,10.5,5.6,-41.4,-1.8],hr=[67.7,-2.1,11.9,23.2,11.1,-50.0,-4.1],fl_j=[-22.5,2.3,2.6],fr_j=[-3.1,-2.5,1.4],hl_j=[7.1,-0.2,-0.4],hr_j=[-10.5,-0.5,-0.9])      # the tighter one, nose to his hips
ALL_POSES=ALL=dict(stand=STAND,sit=SIT,lie=LIE,loaf=LOAF,loaf_paw=LOAF_PAW,crouch=CROUCH,side=SIDE,back=BACK,sleep=SLEEP,prop=PROP,prop_r=PROP_R)
if __name__=='__main__':
    import sys; from look import stills; w=sys.argv[1:] or list(ALL); info={}
    stills({k:ALL[k] for k in w},ROOT/'build/motion/sheets/postures.jpg')
    for k in w: s=rest_on_floor(ALL[k]); solve(s,info); M=solve(s); from look import shape; q=shape(pose_matrices(M)); print({n:float(q[:len(LIGHT['part'])][LIGHT['part']==i][:,2].min().round()) for i,n in enumerate(('body','head','earl','earr'))}); print(k,'short by',{p:float(round(v,1)) for p,v in info['over'].items() if abs(v)>.1},'pelvis',s['pel'].round(1))
