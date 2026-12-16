"""Generate a motor bed from active counts and cues from actual trial events."""
from array import array
import math
import random
import wave

RATE=48000


def soundtrack(path,timeline,fps):
    rng=random.Random(314)
    per=RATE//fps
    pcm=array('h')
    for trial in timeline:
        ticks=trial['ticks']
        samples=array('f',[0])*(trial['frames']*per)
        def note(frame,hz,vol,length,slide=0,noise=0):
            start=frame*per
            for i in range(min(round(length*RATE),len(samples)-start)):
                t=i/RATE
                env=min(t*240,1)*math.exp(-5*t/length)
                v=math.sin(math.tau*t*(hz+.5*t*slide))
                if noise:
                    v+=noise*rng.uniform(-1,1)
                samples[start+i]+=vol*env*v
        n=len(trial['endings'])
        starts=[0]*trial['steps']
        losses=starts.copy()
        goal=starts.copy()
        for i,(step,ok) in enumerate(trial['endings']):
            starts[i*37%57]+=1
            (goal if ok else losses)[step]+=1
        phase=0
        amp=0
        active=0
        for step in range(trial['steps']):
            active+=starts[step]-losses[step]-goal[step]
            mix=(active/n)**.36
            level=(.075+.115*mix) if active else 0
            freq=72+46*mix+12*math.sin(step/17)+17*min(1,step/60)
            for i in range(step*ticks*per,(step+1)*ticks*per):
                phase+=math.tau*freq/RATE
                amp+=(level-amp)*.0015
                samples[i]+=amp*(math.sin(phase)+.42*math.sin(2.013*phase)+
                                 .23*math.sin(3.92*phase)+.19*rng.uniform(-1,1))
            if losses[step]:
                note(step*ticks,235,.065*min(3,losses[step]**.5),.09,-1350,1.4)
            if goal[step] and step%4==0:
                note(step*ticks,880,.067,.12)
        note(0,660,.19,.26,410)
        result=trial['steps']*ticks
        chord=(523,659,784,1047) if trial['finished'] else (294,220)
        for j,hz in enumerate(chord):
            note(result+j*6,hz,.29,.8 if trial['test'] else .45)
        if trial['test'] and trial['finished']:
            for hz in (262,392,523,659):
                note(result+33,hz,.16,1.55)
        pcm.extend(round(30000*math.tanh(s*1.35)) for s in samples)
    with wave.open(str(path),'wb') as out:
        out.setparams((1,2,RATE,0,'NONE','NONE'))
        out.writeframes(pcm.tobytes())
