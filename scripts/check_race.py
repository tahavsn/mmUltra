"""Recompute every finish count and compare the encoded replay and score cards."""
import argparse
import array
import csv
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageChops, ImageStat
from race_sim import DEFAULT, Road, OUT, drive
from race import FPS,load,trials,replay,landscape,frame
from race_sound import RATE

parser=argparse.ArgumentParser()
parser.add_argument('config',nargs='?',type=Path,default=DEFAULT)
config=parser.parse_args().config
cfg,history=load(config)
prefix='race-'+config.stem
road=Road(cfg)
assert len(history)==cfg['generations']
rows=[]
for i,gen in enumerate(history,1):
    assert i==gen['generation'] and len(gen['weights'])==cfg['population']
    results=[drive(road,w,s) for w,s in zip(gen['weights'],gen['offsets'],strict=True)]
    assert sum(ok for _,ok,_ in results)==gen['finished']
    if i<len(history):
        order=sorted(range(len(results)),key=lambda j:results[j][0],reverse=True)
        assert [gen['weights'][j] for j in order[:cfg['elite']]]==history[i]['weights'][:cfg['elite']]
    rows.append(('training',i,gen['finished'],len(results)))
timeline=json.loads((OUT/(prefix+'-timeline.json')).read_text())
source=OUT/(prefix+'.mp4')
video,audio=json.loads(subprocess.check_output([
    'ffprobe','-v','error','-show_streams','-of','json',source]))['streams']
end=sum(t['frames'] for t in timeline)
assert (video['width'],video['height'],video['avg_frame_rate'],int(video['nb_frames']))==(
    1080,1920,f'{FPS}/1',end)
for stream in (video,audio):
    assert float(stream['start_time'])==0 and abs(float(stream['duration'])-end/FPS)<.017
cmd=['ffmpeg','-v','error','-xerror','-i',source]
pcm=array.array('h',subprocess.check_output(cmd+['-f','s16le','-']))
assert max(map(abs,pcm))<32767
scenes={}
samples={}
offset=0
for k,((road,gen,test),t) in enumerate(zip(trials(cfg,history),timeline,strict=True)):
    cars,passed,steps=replay(road,gen,test)
    assert (test,gen['generation'],passed,steps)==(t['test'],t['generation'],t['finished'],t['steps'])
    assert [[delay+len(p)-1,ok] for delay,ok,p in cars]==t['endings']
    if test:
        rows.append(('unseen',gen['generation'],passed,len(cars)))
    if test not in scenes:
        scenes[test]=landscape(road,test)
    result=steps*t['ticks']
    cue=(offset+result)*RATE//FPS
    assert max(map(abs,pcm[cue:cue+RATE//FPS]))>4000
    for f in (0,result//2,result,t['frames']-1):
        im=frame(scenes[test],road,cars,min(steps,f//t['ticks']),gen['generation'],test,
                 k==0 and gen['generation']==1,f>=result,cfg['elite'])
        samples[offset+f]=im.resize((270,480))
    offset+=t['frames']
select='+'.join(f'eq(n,{f})' for f in samples)
raw=subprocess.check_output(cmd+['-vf',f"select='{select}',scale=270:480",'-fps_mode','passthrough',
                                 '-pix_fmt','rgb24','-f','rawvideo','-'])
stride=270*480*3
assert len(raw)==stride*len(samples)
for j,(f,expected) in enumerate(samples.items()):
    actual=Image.frombytes('RGB',(270,480),raw[stride*j:stride*(j+1)])
    diff=ImageChops.difference(actual,expected)
    for box in [(0,0,270,85),(0,85,270,390),(0,390,270,480)]:
        assert max(ImageStat.Stat(diff.crop(box)).mean)<7,(f,box)
with (OUT/(prefix+'-scores.csv')).open('w',newline='') as out:
    writer=csv.writer(out,lineterminator='\n')
    writer.writerow(['course','generation','finished','total'])
    writer.writerows(rows)
print(len(history),'generations verified,',end,'frames,',len(samples),'video samples,',rows[-1])
