"""Append a creator's localized closing card to finished mmUltra videos."""
import argparse
import io
import json
import math
import re
import shutil
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageOps, ImageStat
from lesson_art import font

ROOT = Path(__file__).resolve().parents[1]


def probe(path):
    data = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_streams', '-of', 'json', path]))
    video = next(s for s in data['streams'] if s['codec_type'] == 'video')
    audio = next(s for s in data['streams'] if s['codec_type'] == 'audio')
    return video, audio


def closing_card(source, profile, lang):
    accent = profile['accent']
    if not re.fullmatch(r'#[0-9a-fA-F]{6}', accent):
        raise ValueError('Use a six-digit hex accent color')
    cta = profile['cta'][lang].strip()
    handle = profile.get('handle', '').strip()
    if not cta or not (1 <= profile['seconds'] <= 6):
        raise ValueError('Provide a CTA and a duration between 1 and 6 seconds')
    raw = subprocess.check_output([
        'ffmpeg','-v','error','-sseof','-0.4','-i',source,'-frames:v','1',
        '-f','image2pipe','-c:v','png','-'])
    still = Image.open(io.BytesIO(raw)).convert('RGB')
    w, h = still.size
    if w*16 != h*9:
        raise ValueError('Expected a 9:16 mmUltra video')
    card = Image.new('RGB',(1080,1920))
    d = ImageDraw.Draw(card)
    for y in range(1920):
        v = math.exp(-((y-680)/580)**2)
        d.line((0,y,1080,y),(10+int(9*v),17+int(30*v),36+int(33*v)))
    for r in (403,470,537,604):
        d.ellipse((540-r,678-r,540+r,678+r),'#112338' if r==403 else None,'#234055',3)
    tile = ImageOps.fit(still,(596,596),centering=(.5,.35 if source.stem.startswith('train-jump-') else .5))
    mask = Image.new('L',tile.size)
    ImageDraw.Draw(mask).rounded_rectangle((0,0,595,595),74,255)
    d.rounded_rectangle((234,372,846,984),82,accent)
    card.paste(tile,(242,380),mask)
    d.ellipse((455,887,625,1057),accent,'#112338',10)
    for box in ((501,964,579,980),(532,933,548,1011)):
        d.rounded_rectangle(box,8,'#0B1830')

    def line(text,y,size,color):
        if not text.isprintable():
            raise ValueError('Use a single line of printable text')
        while size>40 and font(size).getlength(text)>898:
            size-=2
        if font(size).getlength(text)>898:
            raise ValueError('Shorten the CTA or handle to fit the closing card')
        d.text((540,y),text,font=font(size),anchor='mm',fill=color)
    line(cta,1190,110,'#FFF9EC')
    if handle:
        line(handle,1325,58,accent)
    else:
        d.rounded_rectangle((473,1307,607,1317),5,accent)
    return card.resize((w,h),Image.Resampling.LANCZOS)


def personalize(source, profile, out, lang, preview, *, quiet=False):
    if not lang:
        lang = 'de' if source.stem.endswith('-de') else 'en'
    if source.stem.endswith(('-en','-de')) and not source.stem.endswith('-'+lang):
        raise ValueError('Choose the source video in the requested language')
    target = out / (source.stem + ('' if source.stem.endswith('-'+lang) else '-'+lang))
    mp4 = Path(str(target)+'.mp4')
    if source.resolve()==mp4.resolve():
        raise ValueError('Choose a separate output directory')
    card = closing_card(source,profile,lang)
    out.mkdir(parents=True,exist_ok=True)
    still = Path(str(target)+'.png')
    card.save(still)
    if preview:
        print(still)
        return
    video,_ = probe(source)
    rate = Fraction(video['avg_frame_rate'])
    frames = round(profile['seconds']*rate)
    total = int(video['nb_frames'])+frames
    seconds = float(total/rate)
    # The card fades in only after the last source frame. Keep captions at their original times.
    graph = (f'[0:v]tpad=stop_mode=clone:stop={frames}[base];'
             f'[1:v]format=rgba,fade=t=in:s=0:n={round(.2*rate)}:alpha=1,'
             f'setpts=PTS+{video["nb_frames"]}[card];'
             '[base][card]overlay=eof_action=repeat:format=yuv420[v];'
             f'[0:a]apad,atrim=duration={seconds}[a]')
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        temp = Path(tmp)/'video.mp4'
        subprocess.run(['ffmpeg','-v','error','-i',source,'-loop','1','-t','0.5','-framerate',str(rate),
                        '-i',still,'-filter_complex',graph,'-map','[v]','-map','[a]',
                        '-c:v','libx264','-preset','veryfast','-crf','16',
                        '-c:a','aac','-b:a','192k','-movflags','+faststart',temp],check=True)
        v,a = probe(temp)
        if (int(v['nb_frames'])!=total or Fraction(v['avg_frame_rate'])!=rate or
                abs(float(a['duration'])-seconds)>.05):
            raise RuntimeError('Unexpected duration or frame rate')
        raw = subprocess.check_output([
            'ffmpeg','-v','error','-sseof','-0.5','-i',temp,'-frames:v','1',
            '-vf','scale=216:384','-f','image2pipe','-c:v','png','-'])
        actual = Image.open(io.BytesIO(raw)).convert('RGB')
        diff = ImageChops.difference(actual,card.resize(actual.size))
        if max(ImageStat.Stat(diff).mean)>6:
            raise RuntimeError('Encoded closing card differs from preview')
        temp.replace(mp4)
    srt = source.with_suffix('.srt')
    if srt.exists():
        shutil.copyfile(srt,mp4.with_suffix('.srt'))
    if not quiet:
        print(mp4,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('videos',nargs='+',type=Path)
    parser.add_argument('--profile',type=Path,required=True)
    parser.add_argument('--lang',choices=['en','de'])
    parser.add_argument('--preview',action='store_true')
    args=parser.parse_args()
    settings=json.loads(args.profile.read_text(encoding='utf-8'))
    for path in args.videos:
        personalize(path,settings,ROOT/'local'/'personalized'/args.profile.stem,args.lang,args.preview)
