"""Fixed-step circular arena. Contacts drive all scoring and eliminations."""
import json
import math
import random
from pathlib import Path

from storage import ROOT, LOCAL
OUT = LOCAL/'renders'
FPS = 60
BALL = 57
DEFAULT = ROOT/'arena/animals.json'


def settings(path=DEFAULT):
    cfg = json.loads(path.read_text())
    if len(set(cfg['teams'])) != 8 or len(cfg['teams']) != 8:
        raise ValueError('Supply eight distinct team names')
    if not 1 <= cfg['lives'] <= 5 or not 180 <= cfg['speed'] <= 700 or not 20 <= cfg['zone_degrees'] <= 170:
        raise ValueError('Check lives, speed and zone size')
    return cfg


def boundary(t):
    return 474-135*min(1,t/33), t*1.03+.49*math.sin(1.33*t)-1.4


def simulate(cfg, record=True):
    rng = random.Random(cfg['seed'])
    arc = math.radians(cfg['zone_degrees'])/2
    balls = []
    for i in range(8):
        a = i*math.pi/4-math.pi*.625
        b = a+rng.uniform(-1.3,1.3)
        balls.append([318*math.cos(a),318*math.sin(a),math.cos(b),math.sin(b),cfg['lives']])
    states, events = [], []
    for frame in range(FPS*80):
        t = frame/FPS
        radius, zone = boundary(t)
        speed = cfg['speed']*min(1.12,.32+.43*t)
        for sub in range(2):
            for i,b in enumerate(balls):
                if not b[4]:
                    continue
                b[0] += b[2]*speed/(FPS*2)
                b[1] += b[3]*speed/(FPS*2)
                for j in range(i):
                    a = balls[j]
                    if not a[4]:
                        continue
                    x,y = b[0]-a[0], b[1]-a[1]
                    dist = math.hypot(x,y)
                    if dist>=2*BALL or not dist:
                        continue
                    x,y = x/dist,y/dist
                    v = x*(b[2]-a[2])+y*(b[3]-a[3])
                    for k,n in enumerate((x,y)):
                        a[k] -= n*(BALL-dist/2)
                        b[k] += n*(BALL-dist/2)
                        if v<0:
                            a[k+2] += n*v
                            b[k+2] -= n*v
                    if v<-.3:
                        events.append((frame,'bump',i,j,b[0]-x*BALL,b[1]-y*BALL))
            for i,b in enumerate(balls):
                if not b[4]:
                    continue
                x,y,vx,vy,hp = b
                dist = math.hypot(x,y)
                if dist>=radius-BALL:
                    nx,ny = x/dist,y/dist
                    b[0],b[1] = nx*(radius-BALL),ny*(radius-BALL)
                    dot = vx*nx+vy*ny
                    if dot>0:
                        b[2],b[3] = vx-2*dot*nx,vy-2*dot*ny
                        inside = abs(math.remainder(math.atan2(y,x)-zone,math.tau))<=arc
                        if inside:
                            b[4] -= 1
                        kind = ('hit' if b[4] else 'out') if inside else 'bounce'
                        events.append((frame,kind,i,b[4],nx*radius,ny*radius))
                        if not b[4] and sum(a[4]>0 for a in balls)==1:
                            if record:
                                states.append(tuple((a[0],a[1],a[4]) for a in balls))
                            return states,events
                length = math.hypot(b[2],b[3])
                if length:
                    scale = (1+.025*(1/length-1))
                    b[2] *= scale
                    b[3] *= scale
        if record:
            states.append(tuple((a[0],a[1],a[4]) for a in balls))
    raise RuntimeError('No winner within 80 seconds')
