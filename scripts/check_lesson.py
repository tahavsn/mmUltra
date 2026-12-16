"""Check both language editions against the timed scenes and script."""
import argparse
from lesson_config import add_mode
import json
import subprocess
import re
from array import array
from difflib import SequenceMatcher
from pathlib import Path
from PIL import Image,ImageChops,ImageStat
from lesson_voice import DEFAULT,LANG
from lesson_art import draw
from lesson_timeline import OUT,FPS,STEP,timeline,groups,subtitles


def check(config,lang,mode=None):
    cfg,scenes,_=timeline(config,lang,mode)
    if any(s['kind']=='jump_track' for s in scenes):
        from jump_art import motion
        for i in range(61):
            u=i/60
            x,mark,h=motion(u)
            assert x==mark and abs(x-u*100/6)<1e-8
            assert abs(h-1.7658*u*(1-u))<1e-8
            passenger,braked,height=motion(u,True)
            assert passenger==x and height==h and abs(x-braked-.27*u*u)<1e-8
    prefix=OUT/cfg['output']
    path=prefix.with_suffix('.mp4')
    assert prefix.with_suffix('.srt').read_text()==subtitles(scenes)
    assert json.loads(prefix.with_suffix('.json').read_text())==scenes
    frames=scenes[-1]['end']
    video,audio=json.loads(subprocess.check_output([
        'ffprobe','-v','error','-show_streams','-of','json',path]))['streams']
    assert (video['width'],video['height'],video['avg_frame_rate'],int(video['nb_frames']))==(
        1080,1920,f'{FPS}/1',frames)
    for stream in (video,audio):
        assert abs(float(stream['duration'])-frames/FPS)<.035
    cmd=['ffmpeg','-v','error','-xerror','-i',path]
    pcm=array('h',subprocess.check_output(cmd+['-f','s16le','-']))
    samples={}
    for i,scene in enumerate(scenes):
        start,end=scene['start'],scene['end']
        assert max(map(abs,pcm[start*STEP:end*STEP]))>4000
        assert scene['starts']==sorted(set(scene['starts']))
        assert list(range(len(scene['words'])))==[j for a,b in groups(scene) for j in range(a,b)]
        def letters(s):
            if scene['kind']=='jump_track':
                s=re.sub(r'\b6\b','six' if lang=='en' else 'sechs',s)
                s=re.sub(r'\b17\b','seventeen' if lang=='en' else 'siebzehn',s)
            return ''.join(ch for ch in s.casefold() if ch.isalnum())
        similarity=SequenceMatcher(None,letters(scene['transcript']),letters(' '.join(scene['words']))).ratio()
        if similarity<.999:
            print(lang,scene['kind'],'review transcription:',scene['transcript'])
        assert similarity>.9
        for a,b in groups(scene):
            f=start+scene['starts'][a]
            samples[f]=draw(cfg,scenes,i,f,lang).resize((216,384))
    select='+'.join(f'eq(n,{f})' for f in samples)
    raw=subprocess.check_output(cmd+['-vf',f"select='{select}',scale=216:384",'-fps_mode','passthrough',
                                     '-pix_fmt','rgb24','-f','rawvideo','-'])
    stride=216*384*3
    assert len(raw)==stride*len(samples)
    for j,(f,expected) in enumerate(samples.items()):
        actual=Image.frombytes('RGB',(216,384),raw[stride*j:stride*(j+1)])
        diff=ImageChops.difference(actual,expected)
        for box in [(0,0,216,279),(0,279,216,325)]:
            assert max(ImageStat.Stat(diff.crop(box)).mean)<7,(f,box)
    print(lang,frames,'frames',len(samples),'caption groups',round(frames/FPS,2),'seconds')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('config',nargs='?',type=Path,default=DEFAULT)
    parser.add_argument('--lang',choices=list(LANG),nargs='+',default=['en','de'])
    add_mode(parser)
    args=parser.parse_args()
    for lang in args.lang:
        check(args.config,lang,args.mode)
