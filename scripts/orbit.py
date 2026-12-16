"""Generate the escape-circle music short from one editable score."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import time
from PIL import Image
from orbit_sim import DEFAULT,OUT,FPS,TAIL,read,plan
from orbit_art import render


def export(path,preview):
    cfg=read(path)
    events,gates,heading=plan(cfg)
    OUT.mkdir(exist_ok=True,parents=True)
    name='orbit-'+path.stem
    total=events[-1]['frame']+TAIL
    if preview:
        sheet=Image.new('RGB',(1350,960))
        picks=[0]
        for j in range(len(gates)):
            ids=[n for n,e in enumerate(events) if e['ring']==j]
            picks.extend([ids[len(ids)//2],ids[-1]])
        for i,e in enumerate(picks+[-1]):
            f=events[e]['frame']+(72 if e<0 else 4)
            im=render(cfg,events,gates,heading,f)
            sheet.paste(im.resize((270,480)),(270*(i%5),480*(i//5)))
        sheet.save(OUT/(name+'.jpg'),quality=94)
        return
    from orbit_sound import soundtrack
    start=time.perf_counter()
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        wav=Path(tmp)/'score.wav'
        video=Path(tmp)/'movie.mp4'
        soundtrack(wav,cfg,events,total)
        cmd=['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920',
             '-r',str(FPS),'-i','pipe:0','-i',str(wav),'-c:v','libx264','-preset','veryfast',
             '-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',str(video)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for f in range(total):
                proc.stdin.write(render(cfg,events,gates,heading,f).tobytes())
        if proc.returncode:
            raise RuntimeError('Encoding failed')
        video.replace(OUT/(name+'.mp4'))
        (OUT/(name+'.json')).write_text(json.dumps(dict(config=cfg,events=events,gates=gates,heading=heading)))
    print(total,'frames rendered in',round(time.perf_counter()-start,1),'seconds')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('config',type=Path,nargs='?',default=DEFAULT)
    parser.add_argument('--preview',action='store_true')
    args=parser.parse_args()
    export(args.config,args.preview)
