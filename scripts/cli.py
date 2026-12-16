"""Terminal interface for the local mmUltra renderers."""
import argparse
import base64
import io
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import threading
import uuid
from pathlib import Path

import engine
from storage import ROOT, LOCAL

VERSION = os.environ.get('MMULTRA_VERSION', 'development')
TITLES = {
    'slice': 'Penguin Reveal', 'octopus': 'Octopus Reveal', 'arena': 'Wild League',
    'train': 'The Train Jump', 'race': 'AI Racing', 'orbit': 'Musical Orbits',
}
FIELDS = {
    'question': ('Prompt after “Can you”', str), 'answer': ('Answer', str),
    'hold': ('Reveal seconds (0.5–5)', float), 'seed': ('Simulation seed (0–9999)', int),
    'lives': ('Starting lives (1–5)', int), 'speed': ('Speed (180–700)', int),
    'mode': ('Lesson format', str), 'pace': ('Narration speed % (85–115)', int),
    'rounds': ('Training rounds to show (2–6)', int),
    'tick_frames': ('Frames per tick (8–30)', int), 'color': ('Inner ring hex color', str),
}
PROFILES = LOCAL/'profiles'
ACTIVE = LOCAL/'active-profile.json'
TTY = sys.stdin.isatty() and sys.stdout.isatty()
STYLE = TTY and 'NO_COLOR' not in os.environ and os.getenv('TERM') != 'dumb'


def accent(text):
    return f'\033[1;38;5;121m{text}\033[0m' if STYLE else text


def choose(title, items):
    print('\n'+accent(title))
    for i, label in enumerate(items, 1):
        print(f'  {i}  {label}')
    while True:
        reply = input('  › ').strip().lower()
        if reply in ('q','quit','exit'):
            raise EOFError
        if reply.isdecimal() and 1 <= int(reply) <= len(items):
            return int(reply)-1
        print('  Choose a number or q to exit.')


def ask(label, default, cast=str):
    reply = input(f'  {label} [{default}] › ').strip()
    return cast(reply) if reply else default


def active():
    return engine.read(ACTIVE)['name'] if ACTIVE.exists() else 'mine'


def profile_path(name):
    if not re.fullmatch('[a-zA-Z0-9][a-zA-Z0-9_-]{0,39}',name):
        raise ValueError('Use a profile name with 1–40 letters, numbers, underscores or hyphens.')
    return PROFILES/(name+'.json')


def settings(name, new=False):
    path = profile_path(name)
    if path.exists():
        return engine.validate_profile(engine.read(path))
    if name!='mine' and not new:
        raise ValueError(f'No profile named {name}. Create one with profile --name {name} --edit.')
    return engine.read(ROOT/'profiles/example.json')


def profiles():
    return sorted({'mine'} | {p.stem for p in PROFILES.glob('*.json')})


def configure(args):
    if args.list:
        for name in profiles():
            print((' * ' if name==active() else '   ')+name)
        return
    name = args.name or active()
    changes = {k:getattr(args,k) for k in ('handle','accent','seconds','cta_en','cta_de')
               if getattr(args,k) is not None}
    p = settings(name, args.edit or bool(changes))
    for key,value in changes.items():
        if key.startswith('cta_'):
            p['cta'][key[-2:]]=value
        else:
            p[key]=value
    if args.edit:
        p['handle']=ask('Handle (use - to clear)',p['handle'])
        if p['handle']=='-':
            p['handle']=''
        p['cta']['en']=ask('English CTA',p['cta']['en'])
        p['cta']['de']=ask('German CTA',p['cta']['de'])
        p['accent']=ask('Accent hex color',p['accent'])
        p['seconds']=ask('Closing card seconds (1–6)',p['seconds'],float)
    if changes or args.edit:
        p=engine.validate_profile(p)
        engine.write(profile_path(name),p)
    if args.use:
        engine.write(ACTIVE,{'name':name})
    print(accent(name)+('  ·  active' if name==active() else ''))
    print(f"  {p['handle'] or 'No handle'}  ·  {p['accent']}  ·  {p['seconds']}s")
    print(f"  EN  {p['cta']['en']}\n  DE  {p['cta']['de']}")


def setup(voice=False):
    if voice and (sys.platform!='darwin' or platform.machine()!='arm64'):
        raise ValueError('Local MLX speech currently requires Apple Silicon.')
    python = 'python3.12' if voice else sys.executable
    dest = LOCAL/('voice' if voice else 'venv')
    req = ROOT/('requirements-voice.txt' if voice else 'requirements.txt')
    if not (dest/'bin/python').exists():
        subprocess.run([python,'-m','venv',dest],check=True)
    subprocess.run([dest/'bin/python','-m','pip','install','-r',req],check=True)
    print(f'Environment ready in {dest}')


def diagnostics(verbose=True):
    missing=[]
    def report(name, ok, info):
        if not ok:
            missing.append(name)
        if verbose:
            print(f"  {'✓' if ok else '!'}  {name:<12} {info}")
    if verbose:
        print(f'mmUltra {VERSION}  ·  Python {platform.python_version()}\n  Data  {LOCAL}')
    try:
        from PIL import __version__
        report('Pillow',True,__version__)
        from lesson_art import font
        font(24)
        report('Font',True,'Bold captions ready')
    except ImportError:
        report('Pillow',False,'Run npx mmultra setup')
    except OSError:
        report('Font',False,'Install DejaVu Sans Bold')
    for exe in ['ffmpeg','ffprobe']:
        path=shutil.which(exe)
        report(exe,bool(path),path or 'Install FFmpeg including ffprobe')
    if shutil.which('ffmpeg'):
        encoders=subprocess.run(['ffmpeg','-hide_banner','-encoders'],capture_output=True,text=True)
        report('libx264','libx264 ' in encoders.stdout,'H.264 video encoder')
    if verbose:
        print('  Optional voice  '+('environment found' if engine.VOICE.is_file() else 'run setup --voice on Apple Silicon'))
    return missing


def ensure_runtime():
    missing=diagnostics(False)
    if 'Pillow' in missing and TTY and choose('Install Pillow in a private environment?', ['Install and restart','Cancel'])==0:
        setup()
        os.execv(str(LOCAL/'venv/bin/python'),['python','-B','-E','-s',*sys.argv])
    if missing:
        raise ValueError('Missing '+', '.join(missing)+'. Run npx mmultra doctor for setup instructions.')


def image_data(path):
    from PIL import Image,ImageOps
    out=io.BytesIO()
    with Image.open(Path(path).expanduser()) as img:
        ImageOps.fit(ImageOps.exif_transpose(img).convert('RGB'),(1024,1024)).save(out,'JPEG',quality=94)
    return base64.b64encode(out.getvalue()).decode('ascii')


def template_key(key):
    return 'slice' if key=='slicing' else key


def copy_output(src, requested):
    dest=Path(requested).expanduser()
    if dest.is_dir():
        dest=dest/src.name
    if dest.suffix.lower()!=src.suffix:
        raise ValueError(f'Choose a {src.suffix} file or an existing directory.')
    files=[(src,dest)]
    if src.suffix=='.mp4' and src.with_suffix('.srt').is_file():
        files.append((src.with_suffix('.srt'),dest.with_suffix('.srt')))
    dest.parent.mkdir(parents=True,exist_ok=True)
    for _,target in files:
        if target.exists():
            raise ValueError(f'File already exists: {target}')
    for source,target in files:
        with source.open('rb') as inp,target.open('xb') as out:
            shutil.copyfileobj(inp,out)
    return dest.resolve()


def create(args):
    wizard=args.command=='create' and TTY and not args.template
    if wizard:
        ensure_runtime()
    if not args.template and not wizard:
        raise ValueError('Choose --template from '+', '.join(TITLES))
    key=template_key(args.template) if args.template else list(TITLES)[choose('Choose a template',list(TITLES.values()))]
    opts=engine.DEFAULTS[key].copy()
    lang=args.lang or 'en'
    name=args.profile or active()
    preview=args.command=='preview' or args.preview
    if args.image and key not in ('slice','octopus'):
        raise ValueError('Only the slicing puzzles accept --image.')
    for field in FIELDS:
        value=getattr(args,field)
        if value is not None:
            if field not in opts:
                raise ValueError(f'--{field.replace("_","-")} is not a setting for {key}.')
            opts[field]=value
    if wizard:
        if key in ('slice','octopus'):
            args.image=ask('Artwork path (blank for bundled image)',args.image or '')
        for field in opts:
            if field=='mode':
                opts[field]=['quiz','explainer'][choose('Lesson format',['Prediction quiz','Direct explainer'])]
            elif field!='lang':
                label,cast=FIELDS[field]
                opts[field]=ask(label,opts[field],cast)
        lang=['en','de'][choose('Language' if key=='train' else 'Closing card language',['English','Deutsch'])]
        preview=choose('Output',['Preview frames','Export MP4'])==0
        if not preview:
            cards=[active()]+[p for p in profiles() if p!=active()]
            index=choose('Closing card',cards+['No closing card'])
            args.no_card=index==len(cards)
            if not args.no_card:
                name=cards[index]
    if args.image and not wizard and args.answer is None:
        raise ValueError('Supply --answer with custom artwork.')
    if 'lang' in opts:
        opts['lang']=lang
    if 'question' in opts:
        opts['question']=opts['question'].rstrip('?')
    if args.output:
        dest=Path(args.output).expanduser()
        if not dest.is_dir() and (dest.exists() or dest.suffix.lower()!=('.jpg' if preview else '.mp4')):
            raise ValueError('Use a new '+('.jpg' if preview else '.mp4')+' filename or an existing directory.')
    if not wizard:
        ensure_runtime()
    card=not preview and not args.no_card
    profile=settings(name) if card else {}
    image=image_data(args.image) if args.image else None
    data=dict(key=key,options=opts,lang=lang,card=card,preview=preview,image=image)
    folder=engine.WORK/uuid.uuid4().hex
    folder.mkdir(parents=True)
    start=time.monotonic()
    done=threading.Event()
    stage=TITLES[key]+(' · preview' if preview else ' · export')
    def progress(text):
        nonlocal stage
        stage=text
        print(f'  {time.monotonic()-start:5.1f}s  {stage}',file=sys.stderr,flush=True)
    def heartbeat():
        while not done.wait(8):
            progress(stage)
    progress(stage)
    if TTY:
        threading.Thread(target=heartbeat,daemon=True).start()
    try:
        output=engine.render(data,folder,progress,profile)
    finally:
        done.set()
    if args.output:
        output=copy_output(output,args.output)
    progress('Ready')
    print(output,flush=True)
    if wizard and preview and choose('Keep these settings?', ['Export MP4','Back to menu'])==0:
        args.template=key
        args.lang=lang
        args.preview=False
        args.output=None
        for field,value in opts.items():
            setattr(args,field,value)
        args.no_card=choose('Closing card',[name,'No closing card'])==1
        create(args)


def parser():
    cli=argparse.ArgumentParser(prog='mmultra',description='mmUltra · Make portrait videos locally.')
    cli.add_argument('--version',action='version',version=VERSION)
    sub=cli.add_subparsers(dest='command')
    for command in ('create','preview','export'):
        p=sub.add_parser(command,help={'create':'Start a guided video or render a template',
                                     'preview':'Render a JPEG contact sheet','export':'Render a portrait MP4'}[command])
        p.add_argument('-t','--template',choices=[*TITLES,'slicing'])
        p.add_argument('--lang',choices=['en','de'])
        p.add_argument('--profile')
        p.add_argument('--no-card',action='store_true',help='Omit the closing card')
        p.add_argument('--image',help='Path to your puzzle artwork')
        p.add_argument('-o','--output',help='Copy the result to a new file or an existing directory')
        if command=='create':
            p.add_argument('--preview',action='store_true')
        else:
            p.set_defaults(preview=command=='preview')
        for field,(title,cast) in FIELDS.items():
            p.add_argument('--'+field.replace('_','-'),type=cast,help=title.replace('%','%%'),
                           choices=['quiz','explainer'] if field=='mode' else None)
    p=sub.add_parser('profile',help='View, edit or select a creator profile')
    p.add_argument('--name')
    for key in ('use','list','edit'):
        p.add_argument('--'+key,action='store_true')
    for key in ('handle','cta-en','cta-de','accent','seconds'):
        p.add_argument('--'+key,type=float if key=='seconds' else str)
    p=sub.add_parser('setup',help='Install pinned Python packages in a private environment')
    p.add_argument('--voice',action='store_true',help='Install optional Apple Silicon speech tools')
    for cmd,label in [('templates','Browse video templates'),('exports','List local exports'),
                      ('doctor','Check dependencies'),('settings','Show paths and defaults'),
                      ('updates','Check published npm version')]:
        sub.add_parser(cmd,help=label)
    return cli


def execute(args):
    command=args.command
    if command in ('create','preview','export'):
        create(args)
    elif command=='profile':
        configure(args)
    elif command=='templates':
        for key,title in TITLES.items():
            print(f'  {key:<10} {title:<19} {", ".join(engine.DEFAULTS[key])}')
    elif command=='exports':
        items=engine.exports()
        if not items:
            print('No exports yet. Try npx mmultra create')
        for x in items:
            when=time.strftime('%Y-%m-%d %H:%M',time.localtime(x['created']))
            print(f"  {when}  {TITLES[x['key']]}  {x['lang'].upper()}  {x['seconds']:.1f}s")
            print('  ',engine.WORK/x['id']/x['file'])
    elif command=='doctor':
        return int(bool(diagnostics()))
    elif command=='settings':
        print(f'Data folder  {LOCAL}\nExports      {engine.WORK}\nProfile      {active()}')
        print('Set MMULTRA_HOME to change the data folder.')
    elif command=='setup':
        setup(args.voice)
    elif command=='updates':
        result=subprocess.run(['npm','view','mmultra','version','--registry=https://registry.npmjs.org',
                               '--fetch-retries=0','--fetch-timeout=8000'],capture_output=True,text=True)
        if result.returncode:
            if 'E404' in result.stderr:
                print('No public npm release found.')
            else:
                raise ValueError('Could not reach the npm registry.')
        else:
            print(f'Installed {VERSION} · Registry {result.stdout.strip()}')
    return 0


def main():
    cli=parser()
    args=cli.parse_args()
    if args.command:
        return execute(args)
    if not TTY:
        cli.print_help()
        return 0
    print('\n  '+accent('▶▶ mmUltra')+'   Money Maker Ultra  ·  '+VERSION)
    actions={'Create a video':'create','Browse templates':'templates','Creator profiles':'profile',
             'My exports':'exports','Settings':'settings','Check dependencies':'doctor',
             'Check for updates':'updates','Exit':'exit'}
    while True:
        command=list(actions.values())[choose('What would you like to do?',list(actions))]
        if command=='exit':
            return 0
        try:
            argv=[command]
            if command=='profile':
                index=choose('Select a profile',profiles()+['New profile'])
                name=profiles()[index] if index<len(profiles()) else input('  Profile name › ').strip()
                argv.extend(['--name',name,'--use'])
                if not profile_path(name).exists() or choose('Profile',['Use this profile','Edit and use'])==1:
                    argv.append('--edit')
            execute(cli.parse_args(argv))
        except (ValueError,OSError,subprocess.CalledProcessError) as error:
            print(f'  {error}',file=sys.stderr)


if __name__=='__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except EOFError:
        print()
    except (ValueError,OSError,subprocess.CalledProcessError) as exc:
        sys.exit(f'mmUltra: {exc}')
