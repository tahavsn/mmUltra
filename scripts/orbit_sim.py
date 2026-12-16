"""Plan specular paths through rotating gaps, with travel times from the score."""
import math
import cmath
import random
import json
from pathlib import Path

from storage import ROOT, LOCAL
OUT = LOCAL/'renders'
DEFAULT = ROOT/'music/orbits.json'
FPS = 60
RADII = (215,303,391,479)
BALL = 22
RIM = 7
TAIL = 144


def read(path=DEFAULT):
    cfg = json.loads(path.read_text())
    if len(cfg['rings'])!=len(RADII) or not 8<=cfg['tick_frames']<=30:
        raise ValueError('Provide four rings and 8–30 frames per tick')
    if not 0<cfg['impact_parameter']<RADII[0]-BALL-RIM:
        raise ValueError('Starting offset must fit in the inner orbit')
    for ring in cfg['rings']:
        if len(ring['ticks'])!=len(ring['notes']) or not ring['ticks']:
            raise ValueError('Every note needs a travel time')
        if not all(isinstance(t,int) and t>0 for t in ring['ticks']):
            raise ValueError('Use positive integer tick counts')
        if not all(60<=note<=84 for note in ring['notes']):
            raise ValueError('Notes must fit the two-octave keyboard')
    return cfg


def plan(cfg):
    rng = random.Random(cfg['seed'])
    heading = cmath.rect(1,-.82)
    pos = -1j*heading*cfg['impact_parameter']
    events = []
    gates = []
    frame = 0
    half = math.radians(cfg['opening_degrees']/2)
    for i,(r,ring) in enumerate(zip(RADII,cfg['rings'])):
        contacts = []
        for j,(note,ticks) in enumerate(zip(ring['notes'],ring['ticks'])):
            escape = j==len(ring['notes'])-1
            target = r if escape else r-BALL-RIM
            # Forward intersection of the ray with the contact circle.
            dot = (pos*heading.conjugate()).real
            travel = math.sqrt(dot*dot+target**2-abs(pos)**2)-dot
            end = pos+travel*heading
            span = ticks*cfg['tick_frames']
            frame += span
            events.append(dict(frame=frame,span=span,ring=i,note=note,escape=escape,
                               start=(pos.real,pos.imag),end=(end.real,end.imag)))
            contacts.append((frame,cmath.phase(end)))
            pos = end
            if not escape:
                normal = end/target
                heading -= 2*(heading*normal.conjugate()).real*normal
                heading /= abs(heading)
        # Choreograph a constant spin per gate. Choose a close call before the exit.
        best = None
        for _ in range(18000):
            speed = rng.uniform(.38,1.67)*rng.choice([-1,1])/FPS
            phase = contacts[-1][1]-frame*speed+rng.uniform(-.07,.07)
            margin = min((abs(math.remainder(a-phase-f*speed,math.tau))-half
                          for f,a in contacts[:-1]),default=.5)
            if margin<.035:
                continue
            score = abs(margin-.095)+.1*abs(abs(speed)*FPS-1)
            if best is None or score<best[0]:
                best = score,phase,speed
        if not best:
            raise ValueError(f'No clear gate path for ring {i+1}. Adjust the opening or rhythm.')
        gates.append((best[1],best[2],frame))
    return events,gates,(heading.real,heading.imag)


def position(events,heading,f):
    for e in events:
        if e['frame']>=f:
            t=1-(e['frame']-f)/e['span']
            return tuple(a+(b-a)*t for a,b in zip(e['start'],e['end']))
    return tuple(x+v*22*(f-events[-1]['frame']) for x,v in zip(events[-1]['end'],heading))
