"""Shared template jobs. No server, terminal or optional ML imports at startup."""
import base64
import io
import json
import re
import shutil
import subprocess
import sys
import time
import uuid
from storage import ROOT, LOCAL

RENDERS = LOCAL/'renders'
WORK = LOCAL/'studio'
PROFILE = LOCAL/'profiles/mine.json'
VOICE = LOCAL/'voice/bin/python'
SOURCES = {'slice':'slice-hd', 'octopus':'slice-hd-octopus', 'arena':'arena-animals',
           'orbit':'orbit-orbits','race':'race-alpine','train':'train-jump-en'}
DEFAULTS = {
    'slice': {'question':'GUESS THE ANIMAL','answer':'PENGUIN!','hold':2.2},
    'octopus': {'question':'GUESS THE ANIMAL','answer':'OCTOPUS!','hold':2.2},
    'arena': {'seed':31,'lives':3,'speed':310},
    'race': {'rounds':6},
    'orbit': {'tick_frames':12,'color':'#45f5ff'},
    'train': {'mode':'quiz','lang':'en','pace':100}
}


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def write(path, data):
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp = path.with_suffix('.'+uuid.uuid4().hex+'.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    tmp.replace(path)


def profile():
    return read(PROFILE if PROFILE.exists() else ROOT/'profiles/example.json')


def clean(value, size):
    if not isinstance(value,str) or not value.strip() or not value.isprintable() or len(value)>size:
        raise ValueError(f'Enter 1–{size} printable characters.')
    return value.strip()


def number(value, low, high, integer=False):
    if type(value) not in ((int,) if integer else (int,float)) or not low<=value<=high:
        raise ValueError(f'Expected a number from {low} to {high}.')
    return value


def color(value):
    if not re.fullmatch('#[0-9a-fA-F]{6}',value):
        raise ValueError('Choose a valid color.')
    return value


def validate_profile(data):
    return dict(handle=clean(data['handle'],30) if data['handle'] else '',
                seconds=number(data['seconds'],1,6),accent=color(data['accent']),
                cta={lang:clean(data['cta'][lang],32) for lang in ('en','de')})


def source(key, opts):
    if key=='train':
        if opts['mode'] not in ('quiz','explainer') or opts['lang'] not in ('en','de'):
            raise ValueError('Unknown lesson edition.')
        return 'train-jump'+('-explainer' if opts['mode']=='explainer' else '')+'-'+opts['lang']
    return SOURCES[key]


def run(script, *args, voice=False):
    result = subprocess.run([VOICE if voice else sys.executable, '-B', '-E', '-s', ROOT/'scripts'/(script+'.py'),*args],
                            cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    if result.returncode:
        raise ValueError(result.stdout.strip().splitlines()[-1][:240] if result.stdout.strip() else 'Render failed.')


def build(key, opts, folder, preview, upload, progress):
    from PIL import Image, ImageOps
    path = folder/(folder.name+'.json')
    name = source(key,opts)
    cached = RENDERS/(name+'.mp4')
    if not preview and not upload and cached.exists() and (opts==DEFAULTS[key] or
            (key=='train' and opts['pace']==100)):
        return cached
    flag = ['--preview'] if preview else []
    if key in ('slice','octopus'):
        cfg = read(ROOT/'puzzles/slice.json')
        if key=='octopus':
            cfg.update(read(ROOT/'puzzles/octopus.json'))
        img = ROOT/'puzzles'/cfg['image']
        if upload:
            img = folder/'subject.jpg'
            with Image.open(io.BytesIO(base64.b64decode(upload,validate=True)),formats=['JPEG']) as im:
                if max(im.size)>1400:
                    raise ValueError('Image too large.')
                ImageOps.fit(im.convert('RGB'),(1024,1024)).save(img,quality=95)
            cfg['credit']='Creator upload'
        cfg.update(image=str(img),question=clean(opts['question'],24),answer=clean(opts['answer'],18),
                   hold=number(opts['hold'],.5,5))
        write(path,cfg)
        progress('Rendering puzzle')
        run('slice',path,*(['--stills'] if preview else []))
        stem = 'slice-hd-'+path.stem
        if preview:
            images = sorted(RENDERS.glob(stem+'-*.png'),key=lambda f:int(f.stem.split('-')[-1]))
            sheet = Image.new('RGB',(1350,480))
            for i,f in enumerate(images):
                with Image.open(f) as im:
                    sheet.paste(im.resize((270,480)),(270*i,0))
            sheet.save(folder/'preview.jpg',quality=92)
            return folder/'preview.jpg'
    elif key=='train':
        lang = opts['lang']
        cfg = read(ROOT/'lessons/train-jump.json')
        cfg[lang]['tempo'] *= number(opts['pace'],85,115,True)/100
        write(path,cfg)
        args = [path,'--mode',opts['mode'],'--lang',lang]
        from lesson_timeline import timeline
        try:
            timeline(path,lang,opts['mode'])
        except FileNotFoundError:
            if not VOICE.exists():
                raise ValueError('Run npx mmultra setup --voice on Apple Silicon before rendering lessons.')
            progress('Preparing narration')
            for script in ('lesson_voice','lesson_align'):
                run(script,*args,voice=True)
        progress('Rendering lesson')
        run('lesson',*args,*flag)
        stem = path.stem+name[len('train-jump'):]
    else:
        cfg = read(ROOT/({'arena':'arena/animals.json','race':'racing/alpine.json','orbit':'music/orbits.json'}[key]))
        stem = key+'-'+path.stem
        if key=='arena':
            cfg.update(seed=number(opts['seed'],0,9999,True),lives=number(opts['lives'],1,5,True),
                       speed=number(opts['speed'],180,700,True))
        elif key=='orbit':
            cfg['tick_frames']=number(opts['tick_frames'],8,30,True)
            cfg['rings'][0]['color']=color(opts['color'])
        else:
            rounds=number(opts['rounds'],2,6,True)
            cfg['episodes']=cfg['episodes'][:rounds-1]+[cfg['episodes'][-1]]
        write(path,cfg)
        if key=='race':
            saved=RENDERS/'race-alpine.json'
            if saved.exists():
                shutil.copyfile(saved,RENDERS/(stem+'.json'))
            else:
                progress('Training drivers')
                run('race_sim',path)
        progress('Rendering frames')
        run(key,path,*flag)
    return RENDERS/(stem+('.jpg' if preview else '.mp4'))


def render(data, folder, progress, settings=None):
    from personalize import personalize, probe
    try:
        key,opts = data['key'],data['options']
        preview = data['preview']
        lang = opts.get('lang',data['lang'])
        card = data['card']
        settings = profile() if settings is None else settings
        path = build(key,opts,folder,preview,data.get('image'),progress)
        if preview:
            if path.parent!=folder:
                shutil.copyfile(path,folder/'preview.jpg')
        else:
            name = key+'-'+lang+'.mp4'
            if card:
                progress('Adding closing card')
                personalize(path,settings,folder,lang,False,quiet=True)
                created=next(folder.glob('*.mp4'))
                created.rename(folder/name)
            else:
                shutil.copyfile(path,folder/name)
            if path.with_suffix('.srt').exists():
                shutil.copyfile(path.with_suffix('.srt'),folder/(key+'-'+lang+'.srt'))
            v,_=probe(folder/name)
            write(folder/'export.json',dict(id=folder.name,key=key,lang=lang,card=card,
                  seconds=float(v['duration']),created=time.time(),options=opts,file=name))
        return folder/('preview.jpg' if preview else name)
    finally:
        for f in RENDERS.glob('*'+folder.name+'*'):
            if f.is_file():
                f.unlink()


def exports():
    return sorted([read(p) for p in WORK.glob('*/export.json')],key=lambda x:-x['created'])
