"""Evaluation fixtures only. Hidden weights, labels and poses never enter the controller."""
from dataclasses import replace
from four.scenes import CASES as ORIGINAL, Case
from moving import environment as base
from cafe import Score,HEIGHT
import os

BOTTLE=Case('B3','bottle','Cobalt',-31,-182,31,178,17,50,150,(.14,.33,.62))
CASES=ORIGINAL+tuple(replace(BOTTLE,id=f'B{i+3}',grams=g) for i,g in enumerate([350,150,550]))+(
 Case('C3','coffee','Ocean',-48,-212,34,96,0,0,116,(.13,.50,.67)),
 Case('C4','coffee','Cherry',47,-164,36,92,0,0,127,(.72,.17,.28)),
 Case('C5','coffee','Honey',-101,-198,35,91,0,0,120,(.97,.6,.12)))
def spawn(i,render=True):
    # Isolate changes to fixture construction. B3...B5 share initial pose and drive.
    if i<6:return base.spawn(i,render)
    old=base.CASES
    try:
        base.CASES=CASES
        env=base.spawn(i,render)
        if i in (6,7,8):env.index=6
        return env
    finally:base.CASES=old
