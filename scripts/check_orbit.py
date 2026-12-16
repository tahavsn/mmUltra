"""Check the score geometry and decode every impact from the exported short."""
import argparse
import cmath
import json
import math
import subprocess
from array import array
from pathlib import Path
from PIL import Image, ImageChops, ImageStat
from orbit_sim import DEFAULT,OUT,FPS,TAIL,RADII,RIM,BALL,read,plan,position
from orbit_sound import RATE,hz
from orbit_art import KEYS,render

parser=argparse.ArgumentParser()
parser.add_argument('config',nargs='?',type=Path,default=DEFAULT)
path=parser.parse_args().config
cfg=read(path)
events,gates,heading=plan(cfg)
name='orbit-'+path.stem
movie=OUT/(name+'.mp4')
log=json.loads((OUT/(name+'.json')).read_text())
assert log==json.loads(json.dumps(dict(config=cfg,events=events,gates=gates,heading=heading)))
end=events[-1]['frame']+TAIL
half=math.radians(cfg['opening_degrees']/2)
for i,e in enumerate(events):
    j=e['ring']
    contact=complex(*e['end'])
    phase,speed,_=gates[j]
    diff=abs(math.remainder(cmath.phase(contact)-phase-speed*e['frame'],math.tau))
    if e['escape']:
        assert diff<half and abs(abs(contact)-RADII[j])<.01
        continue
    assert diff>half and abs(abs(contact)+BALL+RIM-RADII[j])<.01
    incoming=contact-complex(*e['start'])
    outgoing=complex(*events[i+1]['end'])-contact
    normal=contact/abs(contact)
    expected=incoming-2*(incoming*normal.conjugate()).real*normal
    assert abs(expected/abs(expected)-outgoing/abs(outgoing))<1e-6
# Check both circular end caps between frames, including near misses.
for tick in range(events[-1]['frame']*4):
    f=tick/4
    z=complex(*position(events,heading,f))
    for r,(phase,speed,last) in zip(RADII,gates):
        if f<=last and abs(z)>r-35:
            for a in (-half,half):
                assert abs(z-cmath.rect(r,phase+speed*f+a))>=BALL+12,(r,f)
video,audio=json.loads(subprocess.check_output([
    'ffprobe','-v','error','-show_streams','-of','json',movie]))['streams']
assert (video['width'],video['height'],video['avg_frame_rate'],int(video['nb_frames']))==(
    1080,1920,f'{FPS}/1',end)
assert audio['channels']==2 and int(audio['sample_rate'])==RATE
for stream in (video,audio):
    assert float(stream['start_time'])==0 and abs(float(stream['duration'])-end/FPS)<.017
cmd=['ffmpeg','-v','error','-xerror','-i',movie]
pcm=array('h',subprocess.check_output(cmd+['-ac','1','-f','s16le','-']))
assert max(map(abs,pcm))<32767
# Compare energy at each fundamental immediately before and after the event.
def amplitude(note,start,length):
    delta=cmath.rect(1,math.tau*hz(note)/RATE)
    acc=0j
    for v in pcm[start:start+length]:
        acc=acc*delta+v
    return abs(acc)/length
for e in events:
    t=e['frame']*RATE//FPS
    after=amplitude(e['note'],t,RATE//FPS)
    before=amplitude(e['note'],t-RATE//FPS,RATE//FPS)
    assert after>2000 and after>before*1.6,(e['frame'],before,after)
samples=[e['frame'] for e in events]+[end-1]
select='+'.join(f'eq(n,{f})' for f in samples)
raw=subprocess.check_output(cmd+['-vf',f"select='{select}',scale=270:480",'-fps_mode','passthrough',
                                 '-pix_fmt','rgb24','-f','rawvideo','-'])
stride=270*480*3
assert len(raw)==stride*len(samples)
for j,f in enumerate(samples):
    actual=Image.frombytes('RGB',(270,480),raw[stride*j:stride*(j+1)])
    expected=render(cfg,events,gates,heading,f).resize(actual.size)
    diff=ImageChops.difference(actual,expected)
    assert max(ImageStat.Stat(diff).mean)<6
    if j<len(events):
        x,y,u,v,_=KEYS[events[j]['note']]
        k=(x+u)//8
        assert max(ImageStat.Stat(diff.crop((k-3,v//4-10,k+3,v//4-3))).mean)<28,f
print(end,'frames,',len(events),'key and pitch checks,',len(gates),'clear gates')
