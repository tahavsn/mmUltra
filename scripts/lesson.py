"""Render independently timed language editions of an illustrated lesson."""
import argparse
from lesson_config import add_mode
import json
from pathlib import Path
import subprocess
import tempfile
from PIL import Image
from lesson_voice import DEFAULT,LANG
from lesson_timeline import OUT,FPS,timeline,write_audio,subtitles
from lesson_art import draw


def render(path,lang,preview,mode=None):
    cfg,scenes,track=timeline(path,lang,mode)
    name=cfg['output']
    OUT.mkdir(exist_ok=True,parents=True)
    if preview:
        sheet=Image.new('RGB',(960,426*((len(scenes)+3)//4)))
        for i,s in enumerate(scenes):
            f=round(.25*s['start']+.75*s['end'])
            sheet.paste(draw(cfg,scenes,i,f,lang).resize((240,426)),(240*(i%4),426*(i//4)))
        sheet.save(OUT/(name+'.jpg'),quality=94)
        return
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        wav=Path(tmp)/'narration.wav'
        dest=Path(tmp)/'video.mp4'
        write_audio(wav,scenes,track)
        cmd=['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920',
             '-r',str(FPS),'-i','pipe:0','-i',wav,'-c:v','libx264','-preset','veryfast','-crf','16',
             '-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',dest]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for i,s in enumerate(scenes):
                for f in range(s['start'],s['end']):
                    proc.stdin.write(draw(cfg,scenes,i,f,lang).tobytes())
        if proc.returncode:
            raise RuntimeError('Encoding failed')
        dest.replace(OUT/(name+'.mp4'))
    (OUT/(name+'.json')).write_text(json.dumps(scenes,ensure_ascii=False,indent=2))
    (OUT/(name+'.srt')).write_text(subtitles(scenes))
    print(name,scenes[-1]['end'],'frames',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('config',nargs='?',type=Path,default=DEFAULT)
    parser.add_argument('--lang',choices=list(LANG),nargs='+',default=['en','de'])
    parser.add_argument('--preview',action='store_true')
    add_mode(parser)
    args=parser.parse_args()
    for lang in args.lang:
        render(args.config,lang,args.preview,args.mode)
