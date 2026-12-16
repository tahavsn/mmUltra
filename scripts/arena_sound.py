"""Generate an original rhythmic bed and frame-aligned contact sounds."""
from array import array
from math import exp, sin, tau, tanh
import random
import wave
from arena_sim import FPS

RATE = 48000


def soundtrack(path,events,total):
    samples = array('f',[0])*(total*RATE//FPS)
    rng = random.Random(72)

    def note(at,hz,vol,duration,slide=0,noise=0,attack=.002):
        start = round(at*RATE)
        for i in range(min(round(duration*RATE),len(samples)-start)):
            t = i/RATE
            phase = tau*(hz*t+slide*t*t/2)
            env = min(t/attack,1)*exp(-5*t/duration)
            tone = sin(phase)+.17*sin(phase*2)
            if noise:
                tone += noise*rng.uniform(-1,1)
            samples[start+i] += vol*env*tone

    outs = [f for f,k,*_ in events if k=='out']
    finish = outs[-1]/FPS
    # 120 bpm, changing to a sparse pulse as the last two meet.
    for beat in range(int(finish*2)):
        t = beat*.5
        bass = [73.42,55,65.41,49][beat//4%4]
        note(t,110,.26,.23,-450)
        note(t,bass,.15,.46,attack=.012)
        if t < outs[-2]/FPS:
            note(t+.25,bass*2,.09,.19)
            note(t+.25,6500,.055,.087,noise=1.6)
            if beat%2:
                note(t,197,.105,.17,-260,1.3)
        else:
            note(t+.19,90,.16,.13,-225)
    for f,kind,i,value,_,_ in events:
        t = f/FPS
        pitch = [587,659,740,880,988,1175,1319,1480][i]
        if kind=='bounce':
            note(t,pitch,.15,.19,220)
            note(t+.10,pitch,.033,.24)
        elif kind=='bump':
            note(t,340,.12,.105,-800,.18)
        elif kind=='hit':
            note(t,495,.34,.245,-1710,.06)
            note(t+.072,294,.2,.16,-510)
        else:
            note(t,142,.51,.44,-245,.44)
            note(t,1050,.28,.19,-3850)
            note(t+.085,392,.2,.27,-800)
    for j,hz in enumerate((293.66,369.99,440,587.33,739.99,880,1174.66)):
        note(finish+.39+j*.115,hz,.28,1.32,attack=.008)
        note(finish+.51+j*.115,hz,.08,1.2)
    for hz in (146.83,220,293.66,369.99):
        note(finish+1.1,hz,.19,2,attack=.07)
    pcm = array('h',(round(30100*tanh(x*1.35)) for x in samples))
    with wave.open(str(path),'wb') as out:
        out.setparams((1,2,RATE,0,'NONE','NONE'))
        out.writeframes(pcm.tobytes())
