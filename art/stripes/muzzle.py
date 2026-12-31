"""Local depth compression in millimetres. Keep the eye plane fixed."""
import numpy as np


def depth(d):
    t=np.clip((d-46.5)/17.5,0,1)
    return d-4.05*t*t*(3-2*t)


def fit(points):
    """Carry the nose, pads, cleft and their hairs together below the sockets."""
    x,y,d=np.moveaxis(points,-1,0)
    # The two eye-registered views need ~2 mm more height below the eyes.
    # Leave the orbital rims, back of the skull and chest attachment fixed.
    def ramp(t):
        t=np.clip(t,0,1)
        return t*t*(3-2*t)
    drop=2.08*ramp((-y-8)/11)*ramp((y+73)/27)*ramp((d-17)/24)*ramp((48-abs(x))/24)
    return np.stack((x,y-drop,depth(d)),axis=-1)
