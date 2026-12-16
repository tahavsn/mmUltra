"""Replay the simulation and inspect the delivered file at every scoring event."""
import argparse
import array
import json
import math
import subprocess
from pathlib import Path
from PIL import Image, ImageChops, ImageStat
from arena import TAIL, render_frame
from arena_sim import DEFAULT, OUT, settings, simulate, FPS, boundary
from arena_sound import RATE

parser = argparse.ArgumentParser()
parser.add_argument('config',nargs='?',type=Path,default=DEFAULT)
path = parser.parse_args().config
config = settings(path)
states,events = simulate(config)
base = OUT/('arena-'+path.stem)
source = base.with_suffix('.mp4')
assert json.loads(base.with_suffix('.json').read_text()) == {
    'settings':config,'fps':FPS,'events':list(map(list,events))}
remaining = [config['lives']]*8
points = []
for f,kind,i,value,x,y in events:
    if kind=='bump':
        continue
    r,angle = boundary(f/FPS)
    assert abs(math.hypot(x,y)-r)<.001
    inside = abs(math.remainder(math.atan2(y,x)-angle,math.tau))<=math.radians(config['zone_degrees'])/2
    assert inside == (kind in ('hit','out'))
    if inside:
        remaining[i] -= 1
        points.append(f)
        assert (kind=='out')==(remaining[i]==0)
    assert remaining[i]==value==states[f][i][2]
assert sum(h>0 for h in remaining)==1
video,audio = json.loads(subprocess.check_output([
    'ffprobe','-v','error','-show_streams','-of','json',source]))['streams']
end = len(states)+TAIL
assert (video['width'],video['height'],video['avg_frame_rate'],int(video['nb_frames'])) == (
    1080,1920,f'{FPS}/1',end)
for stream in (video,audio):
    assert float(stream['start_time'])==0 and abs(float(stream['duration'])-end/FPS)<.017
cmd = ['ffmpeg','-v','error','-xerror','-i',source]
pcm = array.array('h',subprocess.check_output(cmd+['-f','s16le','-']))
assert max(map(abs,pcm))<32767
for f in points:
    p = f*RATE//FPS
    assert max(map(abs,pcm[p:p+RATE//FPS]))>5000
samples = sorted(set([0,end-1,len(states)+12,len(states)+32]+points))
select = '+'.join(f'eq(n,{f})' for f in samples)
raw = subprocess.check_output(cmd+['-vf',f"select='{select}',scale=216:384",'-fps_mode','passthrough',
                                  '-pix_fmt','rgb24','-f','rawvideo','-'])
stride = 216*384*3
assert len(raw)==stride*len(samples)
for j,f in enumerate(samples):
    actual = Image.frombytes('RGB',(216,384),raw[stride*j:stride*(j+1)])
    expected = render_frame(config,states,events,f).resize(actual.size)
    diff = ImageChops.difference(actual,expected)
    for box in [(0,0,216,80),(0,80,216,284),(0,284,216,360)]:
        assert max(ImageStat.Stat(diff.crop(box)).mean)<7,(f,box)
print(end,'frames,',len(points),'life changes,',len(samples),'sampled frames verified')
