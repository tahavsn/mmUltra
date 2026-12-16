"""Resolve a lesson edition identically for speech, alignment, rendering and QA."""
import json


def add_mode(parser):
    parser.add_argument('--mode',choices=('quiz','explainer'),help='Defaults to the mode declared by the lesson')


def edition(path,lang,mode=None):
    data=json.loads(path.read_text())
    base=data.get('mode')
    mode=mode or base
    cfg=data[lang]
    if mode!=base:
        variant=cfg.get('variants',{}).get(mode)
        if variant is None:
            raise ValueError(f'{path.name} has no {mode} edition for {lang}')
        cfg.update(variant)
    cfg['mode']=mode
    suffix=f'-{mode}' if mode!=base else ''
    cfg['output']=f'{path.stem}{suffix}-{lang}'
    if mode=='explainer':
        for kind,title,line in cfg['scenes']:
            if kind=='jump_pick' or '?' in title+line:
                raise ValueError(f'Unexpected question in {lang} explainer scene {kind}')
    return cfg
