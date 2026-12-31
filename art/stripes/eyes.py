"""Shared geometry for the skull, lid margins, groom and blink in mm."""
import numpy as np

CENTER = 21.8
HALF_WIDTH = 10.95


def baseline(u):
    # A lower inner canthus and a lifted outer corner.
    return 3.28*u - .36 - 1.12*np.exp(-((u+1)/.28)**2)


def coordinates(x,y):
    u = (np.abs(x)-CENTER)/HALF_WIDTH
    return u,y-baseline(u)


def upper(u):
    return 7.02*(1-.13*u+.29*u*u)


def lower(u):
    return -7.18*(1+.14*u+.33*u*u)
