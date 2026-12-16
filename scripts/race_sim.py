"""Neuroevolution for an arcade time trial. No prescribed steering or finishers."""
import argparse
import json
import math
import random
from pathlib import Path

from storage import ROOT, LOCAL
OUT = LOCAL/'renders'
DEFAULT = ROOT / 'racing/alpine.json'
HIDDEN = 6
GENES = HIDDEN*6+1
STEP = 15
LIMIT = 540


class Road:
    def __init__(self,cfg):
        self.x = cfg['course']
        self.step = cfg['spacing']
        self.length = self.step*(len(self.x)-1)
        self.width = cfg['width']
        self.center = [self.interpolate(i) for i in range(self.length+1)]
        self.limit = [(self.width/2-9)*math.hypot(1,(self.at(i+3)-self.at(i-3))/6)
                      for i in range(self.length+1)]

    def interpolate(self,y):
        i = min(len(self.x)-2, y//self.step)
        t = y/self.step-i
        a,b,c,d = self.x[max(i-1,0)],self.x[i],self.x[i+1],self.x[min(i+2,len(self.x)-1)]
        return b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*(b-c)+d-a)))

    def at(self,y):
        return self.center[max(0,min(self.length,round(y)))]


def drive(road,weights,offset,record=False):
    x,y,a = road.at(0)+offset,0.,0.
    path = []
    error = 0.
    for step in range(LIMIT):
        if record:
            path.append((round(x,2),round(y,2),round(a,4)))
        i = min(road.length,round(y))
        if abs(x-road.center[i])>road.limit[i]:
            break
        if y>=road.length:
            return 2*road.length-step-error*2,True,path
        # The controller sees lateral displacement at three depths and its heading.
        near = (road.center[i]-x)/100
        mid = (road.center[min(road.length,i+74)]-x)/135
        far = (road.center[min(road.length,i+126)]-x)/210
        output = weights[-1]
        for j in range(0,HIDDEN*5,5):
            h = math.tanh(weights[j]*near+weights[j+1]*mid+weights[j+2]*far+
                          weights[j+3]*a+weights[j+4])
            output += weights[HIDDEN*5+j//5]*h
        a = min(1.31,max(-1.31,a+.099*math.tanh(output)))
        x += STEP*math.sin(a)
        y += STEP*math.cos(a)
        error += abs(near)
    return min(y,road.length)-error*.01,False,path


def train(cfg):
    road = Road(cfg)
    rng = random.Random(cfg['seed'])
    n,elite = cfg['population'],cfg['elite']
    if not 1<=elite<n or not 1<=cfg['generations'] or road.width<120:
        raise ValueError('Check population, number of elites, generations and road width')
    weights = [[rng.gauss(0,.19) for _ in range(GENES)] for _ in range(n)]
    history = []
    for gen in range(1,cfg['generations']+1):
        offsets = [rng.uniform(-48,48) for _ in range(n)]
        scores = [drive(road,w,s) for w,s in zip(weights,offsets)]
        order = sorted(range(n),key=lambda i:scores[i][0],reverse=True)
        passed = sum(ok for _,ok,_ in scores)
        best = min(1,scores[order[0]][0]/road.length)
        print(gen,passed,round(best,3),flush=True)
        history.append(dict(generation=gen,finished=passed,weights=weights,offsets=offsets))
        parents = [weights[i] for i in order[:elite]]
        scale = cfg['mutation']*(1-.96*(gen-1)/cfg['generations'])
        weights = parents + [[v+rng.gauss(0,scale) for v in rng.choice(parents)]
                             for _ in range(n-elite)]
    return history


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('config',nargs='?',type=Path,default=DEFAULT)
    path = parser.parse_args().config
    cfg = json.loads(path.read_text())
    OUT.mkdir(exist_ok=True,parents=True)
    history = train(cfg)
    (OUT/f'race-{path.stem}.json').write_text(json.dumps(dict(config=cfg,history=history)))
