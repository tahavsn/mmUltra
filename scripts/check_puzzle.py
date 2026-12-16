"""Integration check for both full-size pilot exports."""
import array
import json
import subprocess
from render import ROOT, OUT, RATE, schedule

cfg = json.loads((ROOT/'puzzles/balloon.json').read_text())
for variant in cfg['timing']:
    path = OUT/f'balloon-{variant}.mp4'
    frames = schedule(cfg,variant)
    info = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams',
                                               '-of','json',path]))
    video, audio = info['streams']
    assert (video['width'],video['height']) == (cfg['width'],cfg['height'])
    assert video['avg_frame_rate'] == f"{cfg['fps']}/1"
    assert int(video['nb_frames']) == frames[-1]
    assert audio['codec_name'] == 'aac'
    cmd = ['ffmpeg','-v','error','-xerror','-i',path]
    samples = array.array('h',subprocess.check_output(cmd+['-ar',str(RATE),'-f','s16le','-']))
    assert max(map(abs,samples)) < 32767
    errors = []
    for frame in frames[:-1]:
        t = round(frame*RATE/cfg['fps'])
        onset = next(i for i in range(max(0,t-1600),t+1600) if abs(samples[i])>1400)
        errors.append(abs(onset-t)/RATE)
    assert max(errors) < 1/cfg['fps']
    # Sample the counter region, which only changes on the scheduled frames.
    buf = subprocess.check_output(cmd+['-vf','crop=480:64:120:980,scale=120:16',
                                       '-pix_fmt','gray','-f','rawvideo','-'])
    stride = 120*16
    assert len(buf) == stride*frames[-1]
    changes = [0]
    for i in range(1,frames[-1]):
        p = i*stride
        if sum(abs(a-b)>40 for a,b in zip(buf[p-stride:p],buf[p:p+stride]))>10:
            changes.append(i)
    assert changes == frames[:-1], changes
    print(variant,len(changes),'visual events, max audio offset',round(1000*max(errors),2),'ms')
