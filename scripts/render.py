"""Render a timed mosaic puzzle locally using Pillow and FFmpeg."""
import argparse
import array
import json
import math
import random
import subprocess
import tempfile
import time
import wave
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'local/renders'
RATE = 48000
INK, WHITE, LIME, LILAC = '#191432', '#fff9ed', '#dcff60', '#b69bff'


def schedule(cfg, variant):
    fps = cfg['fps']
    times = cfg['timing'][variant] + [cfg['reveal'], cfg['duration']]
    frames = [round(t*fps) for t in times]
    grids = cfg['grids']
    if (len(times) != len(grids)+2 or len(grids) != len(cfg['midi_notes'])
            or frames[0] != 0 or frames != sorted(set(frames))
            or grids != sorted(set(grids)) or not all(0 < n <= 600 for n in grids)
            or cfg['width']*16 != cfg['height']*9 or cfg['width'] % 2 or cfg['height'] % 2):
        raise ValueError('Check timing, notes, increasing grid sizes and even 9:16 dimensions')
    return frames


def soundtrack(path, cfg, frames):
    sample = lambda f: round(f*RATE/cfg['fps'])
    data = array.array('h', [0])*sample(frames[-1])
    def ping(start, note, length, volume):
        phase = math.tau*440*2**((note-69)/12)/RATE
        for i in range(min(round(length*RATE), len(data)-start)):
            t = i/RATE
            env = min(t/.004, 1)*math.exp(-6*t/length)
            value = math.sin(phase*i)+.18*math.sin(2*phase*i)
            data[start+i] += round(volume*env*value)
    for i,note in enumerate(cfg['midi_notes']):
        ping(sample(frames[i]),note,.32,8500)
    for i,note in enumerate(cfg['chord']):
        ping(sample(frames[-2])+i*3840,note,1.35,5500)
    with wave.open(str(path),'wb') as wav:
        wav.setparams((1,2,RATE,0,'NONE','NONE'))
        wav.writeframes(data.tobytes())


@lru_cache(None)
def font(size):
    for name in ['/System/Library/Fonts/Supplemental/Arial Black.ttf',
                 'DejaVuSans-Bold.ttf','arialbd.ttf']:
        try:
            return ImageFont.truetype(name,size)
        except OSError:
            continue
    raise OSError('Install DejaVu Sans Bold or Arial Bold')


def label(draw, pos, text, size, color, limit=610):
    while font(size).getlength(text)>limit and size>18:
        size -= 1
    if font(size).getlength(text)>limit:
        raise ValueError('Shorten puzzle text')
    draw.text(pos,text,font=font(size),anchor='mm',fill=color)


def star(draw,x,y,r,color):
    draw.polygon([(x-r,y),(x-r*.24,y-r*.24),(x,y-r),(x+r*.24,y-r*.24),
                  (x+r,y),(x+r*.24,y+r*.24),(x,y+r),(x-r*.24,y+r*.24)],color)


def scene(cfg, art, grid):
    im = Image.new('RGB',(720,1280),INK)
    d = ImageDraw.Draw(im)
    for y in range(0,1280,32):
        for x in range(8,720,32):
            d.ellipse((x,y,x+2,y+2),'#382f58')
    for x,y,r in [(102,143,20),(619,128,13),(65,1097,14),(633,1127,21)]:
        star(d,x,y,r,LILAC if grid else LIME)
    d.rounded_rectangle((215,103,505,163),30,LILAC if grid else LIME)
    label(d,(360,131),'P I X E L   P O P' if grid else 'R E V E A L',24,INK)
    label(d,(360,232),cfg['question'] if grid else cfg['answer'],74,WHITE if grid else LIME)
    d.rounded_rectangle((50,322,678,950),42,'#07061a')
    d.rounded_rectangle((46,310,674,938),42,WHITE if grid else LIME)
    mask = Image.new('L',(600,600))
    ImageDraw.Draw(mask).rounded_rectangle((0,0,599,599),29,255)
    if grid:
        tile = art.resize((grid,grid),Image.Resampling.BOX).resize((600,600),Image.Resampling.NEAREST)
        if grid <= 30:
            lines = ImageDraw.Draw(tile,'RGBA')
            for k in range(1,grid):
                p = round(600*k/grid)
                lines.line((0,p,600,p),(24,15,54,45),2)
                lines.line((p,0,p,600),(24,15,54,45),2)
    else:
        tile = art.resize((600,600),Image.Resampling.LANCZOS)
    im.paste(tile,(60,324),mask)
    label(d,(360,1011),f'{grid**2:,} tiles' if grid else 'Did you get it?',48,WHITE)
    label(d,(360,1156),'mmUltra',27,LILAC)
    return im


def render(config, variant, preview):
    start = time.perf_counter()
    cfg = json.loads(config.read_text())
    frames = schedule(cfg,variant)
    art = ImageOps.fit(Image.open(config.parent/cfg['image']).convert('RGB'),(1200,1200))
    size = (360,640) if preview else (cfg['width'],cfg['height'])
    OUT.mkdir(parents=True,exist_ok=True)
    target = OUT / (config.stem+'-'+variant+('-preview' if preview else '')+'.mp4')
    rng = random.Random(17)
    sparks = [(rng.randrange(720),rng.randrange(1150),rng.randrange(4,15),
               rng.choice([LIME,LILAC,'#ff8366'])) for _ in range(55)]
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        wav = Path(tmp)/'pings.wav'
        soundtrack(wav,cfg,frames)
        dest = Path(tmp)/'video.mp4'
        cmd = ['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24',
               '-s',f'{size[0]}x{size[1]}','-r',str(cfg['fps']),'-i','pipe:0','-i',str(wav),
               '-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p',
               '-c:a','aac','-b:a','128k','-movflags','+faststart',str(dest)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for i,grid in enumerate(cfg['grids']+[None]):
                base = scene(cfg,art,grid)
                for frame in range(frames[i],frames[i+1]):
                    im = base.copy()
                    d = ImageDraw.Draw(im)
                    age = (frame-frames[i])/cfg['fps']
                    fraction = min(1,frame/frames[-2])
                    d.rounded_rectangle((115,1080,605,1096),8,'#453965')
                    x = 115+round(490*fraction)
                    d.rounded_rectangle((115,1080,x+1,1096),8,LIME)
                    d.ellipse((x-12,1076,x+12,1100),WHITE)
                    if grid:
                        r = 9+round(14*max(0,1-age/.23))
                        star(d,660,321,r,LIME)
                        star(d,59,924,r,LIME)
                    else:
                        for sx,sy,r,color in sparks:
                            y = (sy+age*(120+9*r))%1280
                            if 275<y<307 or 946<y<969 or sx<39 or sx>680 or y<85 or y>1190:
                                star(d,sx,y,r,color)
                    if im.size != size:
                        im = im.resize(size,Image.Resampling.BILINEAR)
                    proc.stdin.write(im.tobytes())
        if proc.returncode:
            raise RuntimeError('Encoding failed')
        dest.replace(target)
    print(target,round(time.perf_counter()-start,2),'seconds')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--config',type=Path,default=ROOT/'puzzles/balloon.json')
    parser.add_argument('--variant',choices=['early','late'],default='early')
    parser.add_argument('--preview',action='store_true')
    args = parser.parse_args()
    render(args.config,args.variant,args.preview)
