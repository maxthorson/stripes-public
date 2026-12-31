"""Stripes' skeleton. Millimetres: x to his left, f forward, z up; the floor is z=0.

Long bones use adult cat means: humerus 100.6, radius 97.4, femur 108.1,
tibia 113.8 (Poradowski 2024, 37 cats); wrist to knuckle 35 and ankle to
knuckle 72 (Klishko 2014), scaled by 1.06 to his height and then shortened,
7% in the forelegs and 5% in the hind legs: he stands on straighter, stubbier
legs than the mean cat (IMG_4299, IMG_4348), and long bones made elbows stick out.
 Trunk depth, back line and belly height
follow his own side view in IMG_4299 near 9.75 s, measured by side.py.
"""
import numpy as np
HUMERUS,RADIUS,HAND,FINGER=98.,98.,38.,24.
FEMUR,TIBIA,FOOT,TOE=107.,114.,76.,27.
SCAPULA=88.
HIP=np.array([40.,-124.,268.])           # x,f,z
BLADE=np.array([25.,108.,306.])          # upper edge of the shoulder blade
SPINE=np.array([(0,-160,280),(0,-108,298),(0,-52,304),(0,2,300),(0,56,293),(0,108,288),(0,146,293),(0,176,303),(0,202,314)],float)
SPINE_NAMES=['pelvis','lumbar1','lumbar2','thorax1','thorax2','withers','neck1','neck2']
HEAD=np.array([0.,244.,330.])            # origin of the measured head in form.py
TAIL_LENGTH=31.5; TAIL_BONES=9


def ik(a,c,l1,l2,bend):
    """Middle joint in the f,z plane. bend=+1 puts it forward of the line."""
    v=c-a; r=np.linalg.norm(v); q=np.clip(r,abs(l1-l2)+1,(l1+l2)*.9985); k=(l1*l1-l2*l2+q*q)/(2*q)
    h=np.sqrt(max(l1*l1-k*k,0)); u=v/r; n=np.array([-u[1],u[0]])
    if n[0]*bend<0: n=-n
    return a+u*k+n*h,r/(l1+l2)


def included(a,b,c):
    u,v=a-b,c-b; return np.degrees(np.arccos(np.clip(u@v/np.linalg.norm(u)/np.linalg.norm(v),-1,1)))
