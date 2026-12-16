"""Frame-aligned glass keys, soft bass and stereo repeats. No external samples."""
import math
import wave
from array import array
from orbit_sim import FPS

RATE=48000


def hz(note):
    return 440*2**((note-69)/12)


def soundtrack(path,cfg,events,total):
    step=RATE//FPS
    left=array('f',[0])*(step*total)
    right=array('f',[0])*(step*total)

    def pluck(frame,note,pan,level,duration,bass=False):
        start=frame*step
        freq=hz(note)*math.tau/RATE
        attack=.021 if bass else .003
        l,r=math.sqrt(.5-.24*pan),math.sqrt(.5+.24*pan)
        for j in range(min(round(duration*RATE),len(left)-start)):
            t=j/RATE
            phase=freq*j
            env=min(1,t/attack)*math.exp(-5*t/duration)
            tone=math.sin(phase)+.23*math.sin(2*phase)
            if not bass:
                tone+=math.exp(-13*t)*(.32*math.sin(phase*3.01)+.18*math.sin(phase*4.06))
            v=level*env*tone
            left[start+j]+=v*l
            right[start+j]+=v*r

    for e in events:
        frame=e['frame']
        pan=e['end'][0]/500
        pluck(frame,e['note'],pan,.69,1.8 if e['escape'] else .95)
        if e['escape']:
            pluck(frame,e['note']-12,0,.32,1.75)
    for i,ring in enumerate(cfg['rings']):
        notes=[e for e in events if e['ring']==i]
        for j,f in enumerate(range(notes[0]['frame'],notes[-1]['frame'],cfg['tick_frames']*4)):
            pluck(f,ring['bass']+[0,7,12,7][j%4],0,.25,1.1,True)
    last=events[-1]['frame']
    for n in (38,50,57,65):
        pluck(last,n,0,.19,2.25,True)
    delay=round(cfg['tick_frames']*step*1.5)
    pcm=array('h')
    for j in range(len(left)):
        if j>=delay:
            left[j]+=.16*right[j-delay]
            right[j]+=.16*left[j-delay]
        fade=min(1,(len(left)-j)/12000)
        pcm.append(round(30500*math.tanh(left[j]*1.35)*fade))
        pcm.append(round(30500*math.tanh(right[j]*1.35)*fade))
    with wave.open(str(path),'wb') as out:
        out.setparams((2,2,RATE,0,'NONE','NONE'))
        out.writeframes(pcm.tobytes())
