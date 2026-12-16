"""Generate cached speech segments locally with a multilingual preset voice."""
import argparse
from lesson_config import add_mode,edition
import hashlib
import json
from pathlib import Path
import wave

from storage import ROOT, LOCAL
DEFAULT=ROOT/'lessons/last-train.json'
MODEL='mlx-community/Qwen3-TTS-12Hz-0.6B-CustomVoice-4bit'
LARGE=MODEL.replace("0.6B","1.7B")
LANG={'de':'german','en':'english'}


def narration(lang,voice,line,seed,delivery=None):
    inputs=[LARGE,lang,voice,line,seed,delivery] if delivery else [MODEL,lang,voice,line,seed]
    key=hashlib.sha256(json.dumps(inputs).encode()).hexdigest()[:20]
    return LOCAL/'narration'/f'{lang}-{key}.wav'


def synthesize(config,langs,mode=None):
    import mlx.core as mx
    import numpy as np
    from mlx_audio.tts.utils import load_model
    model=loaded=None
    for lang in langs:
        lesson=edition(config,lang,mode)
        delivery=lesson.get("delivery")
        model_id=LARGE if delivery else MODEL
        for i,(kind,_,line) in enumerate(lesson['scenes']):
            seed=lesson.get('seeds',{}).get(kind,110+i)
            path=narration(lang,lesson['voice'],line,seed,delivery)
            if path.exists():
                continue
            path.parent.mkdir(parents=True,exist_ok=True)
            if loaded!=model_id:
                model=load_model(model_id)
                loaded=model_id
            mx.random.seed(seed)
            parts=list(model.generate(text=line,voice=lesson['voice'],lang_code=LANG[lang],
                                      instruct=delivery,temperature=.65 if delivery else .54,max_tokens=220))
            pcm=np.concatenate([np.array(part.audio).flatten() for part in parts])
            rate=parts[0].sample_rate
            pcm=pcm/max(.001,np.max(np.abs(pcm)))
            if np.max(np.abs(pcm))<.2 or len(pcm)<rate*.5:
                raise ValueError(f'Empty voice segment {kind}')
            temp=path.with_suffix('.tmp')
            with wave.open(str(temp),'wb') as out:
                out.setparams((1,2,rate,0,'NONE','NONE'))
                out.writeframes((pcm*26000).astype('<i2').tobytes())
            temp.replace(path)
            print(lang,kind,round(len(pcm)/rate,2),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('config',nargs='?',type=Path,default=DEFAULT)
    parser.add_argument('--lang',choices=list(LANG),nargs='+',default=['en','de'])
    add_mode(parser)
    args=parser.parse_args()
    synthesize(args.config,args.lang,args.mode)
