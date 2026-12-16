"""Estimate word starts from the actual voice and preserve the written script."""
import argparse
from lesson_config import add_mode,edition
from difflib import SequenceMatcher
import json
from pathlib import Path
import re
import subprocess
import numpy as np
import wave
from faster_whisper import WhisperModel
from lesson_voice import narration,DEFAULT,LANG


def align(words,heard,duration):
    def norm(w):
        return re.sub(r'[^\w]','',w.casefold())
    blocks=SequenceMatcher(None,[norm(w) for w in words],[norm(w.word) for w in heard],autojunk=False)
    times={0:0.,len(words):duration}
    for a,b,n in blocks.get_matching_blocks():
        for j in range(n):
            times[a+j]=heard[b+j].start
    keys=sorted(times)
    for a,b in zip(keys,keys[1:]):
        for j in range(a+1,b):
            times[j]=times[a]+(times[b]-times[a])*(j-a)/(b-a)
    return [round(times[i],3) for i in range(len(words))]


def process(path,langs,mode=None):
    model=WhisperModel('small',device='cpu',compute_type='int8',cpu_threads=5)
    for lang in langs:
        lesson=edition(path,lang,mode)
        for i,(kind,_,line) in enumerate(lesson['scenes']):
            seed=lesson.get('seeds',{}).get(kind,110+i)
            wav=narration(lang,lesson['voice'],line,seed,lesson.get("delivery"))
            dest=wav.with_suffix('.json')
            if dest.exists():
                continue
            with wave.open(str(wav)) as src:
                duration=src.getnframes()/src.getframerate()
            raw=subprocess.check_output(["ffmpeg","-v","error","-i",wav,"-ar","16000","-ac","1","-f","f32le","-"])
            segments,_=model.transcribe(np.frombuffer(raw,dtype=np.float32).copy(),language=lang,word_timestamps=True,beam_size=3)
            heard=[w for segment in segments for w in segment.words]
            transcript=''.join(w.word for w in heard).strip()
            print(lang,kind,transcript,flush=True)
            if not heard:
                raise ValueError(f'No speech recognized for {kind}')
            times=align(line.split(),heard,duration)
            dest.write_text(json.dumps(dict(transcript=transcript,starts=times),ensure_ascii=False))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('config',nargs='?',type=Path,default=DEFAULT)
    parser.add_argument('--lang',choices=list(LANG),nargs='+',default=['en','de'])
    add_mode(parser)
    args=parser.parse_args()
    process(args.config,args.lang,args.mode)
