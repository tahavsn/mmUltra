"""One independently timed narration, caption and animation timeline per locale."""
from array import array
import json
import math
import subprocess
import wave
from lesson_config import edition
from lesson_voice import narration
from storage import LOCAL

FPS=30
RATE=24000
STEP=RATE//FPS
OUT=LOCAL/'renders'


def timeline(path,lang,mode=None):
    cfg=edition(path,lang,mode)
    speed=cfg.get('tempo',1.11)
    track=array('h')
    scenes=[]
    for i,(kind,label,line) in enumerate(cfg['scenes']):
        seed=cfg.get('seeds',{}).get(kind,110+i)
        wav=narration(lang,cfg['voice'],line,seed,cfg.get("delivery"))
        timing=json.loads(wav.with_suffix('.json').read_text())
        raw=subprocess.check_output(['ffmpeg','-v','error','-i',wav,'-ac','1','-ar',str(RATE),
                                     '-af',f'atempo={speed}','-f','s16le','-'])
        pcm=array('h',raw)
        # Keep a small margin around speech. All scene boundaries land on video frames.
        onset=next(j for j,v in enumerate(pcm) if abs(v)>800)
        offset=len(pcm)-next(j for j,v in enumerate(reversed(pcm)) if abs(v)>800)
        trim=max(0,onset-2400,round(timing["starts"][0]*RATE/speed)-3600)
        pcm=pcm[trim:offset+3200]
        words=line.split()
        starts=[]
        for t in timing['starts']:
            prev=starts[-1]+1 if starts else 0
            starts.append(max(prev,round((t/speed-trim/RATE)*FPS)))
        if len(words)!=len(starts) or starts[-1]>=math.ceil(len(pcm)/STEP):
            raise ValueError(f'Check word timing for {kind}')
        begin=len(track)//STEP
        track.extend(pcm)
        track.extend([0]*((-len(track))%STEP+STEP*(21 if i==len(cfg['scenes'])-1 else 5)))
        scenes.append(dict(start=begin,end=len(track)//STEP,kind=kind,label=label,
                           words=words,starts=starts,transcript=timing['transcript']))
    return cfg,scenes,track


def choice_frames(scene):
    words=scene['words']
    cues=('hinter','genau','weiter') if 'hinter' in words else ('behind','right','in')
    return [scene['starts'][words.index(word)] for word in cues]


def write_audio(path,scenes,track):
    # A quiet clock pulse and a two-tone station chime under the narration.
    def tone(at,hz,duration,gain):
        start=round(at*RATE)
        for j in range(min(len(track)-start,round(duration*RATE))):
            t=j/RATE
            env=min(1,t/.01)*math.exp(-5*t/duration)
            v=track[start+j]+round(gain*env*math.sin(math.tau*hz*t))
            track[start+j]=min(32500,max(-32500,v))
    for scene in scenes:
        start=scene['start']/FPS
        kind=scene['kind']
        duration=(scene['end']-scene['start'])/FPS
        if kind in ('jump_land','jump_end'):
            at=start+duration*(.5/2.6 if kind=='jump_land' else .19/1.43)
            tone(at,103,.29,4300)
            tone(at+.04,156,.21,2400)
            if any(s['kind']=='jump_pick' for s in scenes):
                tone(at+.14,740,.54,1450)
                tone(at+.26,988,.68,1250)
        if kind=='jump_pick':
            for j,frame in enumerate(choice_frames(scene)):
                at=start+frame/FPS
                tone(at,440*2**(j/4),.26,1450)
        if kind in ('station','depart'):
            tone(start,659,.83,2400)
            tone(start+.24,493,.95,2200)
        if scene['kind'] in ('clock','race'):
            for t in range(int((scene['end']-scene['start'])/FPS)):
                tone(start+t,1040 if t%2 else 820,.09,2650)
    with wave.open(str(path),'wb') as out:
        out.setparams((1,2,RATE,0,'NONE','NONE'))
        out.writeframes(track.tobytes())


def stamp(f):
    m,ms=divmod(round(f*1000/FPS),60000)
    return f'{m//60:02}:{m%60:02}:{ms//1000:02},{ms%1000:03}'


def groups(scene):
    words=scene['words']
    # Balance each spoken clause across lines so a final word rarely stands alone.
    start=0
    for end,w in enumerate(words,1):
        if not w.endswith(('.',',','?','!')) and end!=len(words):
            continue
        while start<end:
            stop=start+1
            while stop<end and stop-start<5 and len(' '.join(words[start:stop+1]))<=26:
                stop+=1
            if end-stop==1 and stop-start>=3:
                stop-=1
            yield start,stop
            start=stop


def subtitles(scenes):
    lines=[]
    for scene in scenes:
        times=[scene['start']+t for t in scene['starts']]+[scene['end']]
        for a,b in groups(scene):
            lines.append(f'{len(lines)+1}\n{stamp(times[a])} --> {stamp(times[b])}\n'+
                         ' '.join(scene['words'][a:b])+'\n')
    return '\n'.join(lines)
