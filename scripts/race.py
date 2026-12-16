"""Render selected time trials directly from the saved populations."""
import argparse
import json
import math
import subprocess
import tempfile
import time
from pathlib import Path
from PIL import Image, ImageDraw
from race_sim import DEFAULT, ROOT, OUT, Road, drive
from race_art import landscape, sprite, text, INK, YELLOW, MINT, CREAM, RED, PADDING

FPS = 60
TEST = ROOT/'racing/test-course.json'


def load(config):
    cfg = json.loads(config.read_text())
    run = json.loads((OUT/f'race-{config.stem}.json').read_text())
    if any(run['config'].get(k)!=v for k,v in cfg.items() if k!='episodes'):
        raise ValueError('Run race_sim.py again after changing training settings')
    if not cfg['episodes'] or not all(1<=n<=cfg['generations'] for n in cfg['episodes']):
        raise ValueError('Invalid generation selection')
    return cfg,run['history']


def replay(road,gen,test=False):
    cars=[]
    for i,(w,offset) in enumerate(zip(gen['weights'],gen['offsets'],strict=True)):
        _,passed,path=drive(road,w,offset,True)
        # Separate launch times for visibility. Each trial is independent.
        delay=(i*37)%57
        cars.append((delay,passed,path))
    count=sum(ok for _,ok,_ in cars)
    if not test and count!=gen['finished']:
        raise ValueError('Saved result does not match replay')
    steps=max(delay+len(p) for delay,_,p in cars)
    return cars,count,steps


def trials(cfg,history):
    for number in cfg['episodes']:
        yield Road(cfg),history[number-1],False
    yield Road(json.loads(TEST.read_text())),history[-1],True


def frame(scene,road,cars,step,gen,test,opening,summary,elite):
    moving,stopped=[],[]
    finished=dead=0
    best=0
    for i,(delay,passed,path) in enumerate(cars):
        age=step-delay
        if age<0:
            continue
        x,y,a=path[min(age,len(path)-1)]
        best=max(best,y)
        if age<len(path)-1:
            moving.append((y,x,a))
        elif passed:
            finished+=1
        else:
            dead+=1
            stopped.append((y,x,a,age-len(path)+1))
    camera=min(road.length-185,max(400,best-65))
    start=round(road.length+PADDING-camera-1110)
    im=scene.crop((0,start,1080,start+1920))
    d=ImageDraw.Draw(im,'RGBA')
    def sy(y):
        return round(road.length+PADDING-start-y)
    for y,x,a,dt in stopped:
        t=sy(y)
        if t<340 or t>1610:
            continue
        d.ellipse((x-8,t-8,x+8,t+8),(43,38,43,110))
        if dt<13:
            for j in range(5):
                u=x+math.cos(j*2.4+x)*(dt+1)*3
                v=t+math.sin(j*2.4+x)*(dt+1)*3
                d.ellipse((u-5,v-5,u+5,v+5),(255,169,38,255-18*dt))
    moving.sort()
    for i,(y,x,a) in enumerate(moving):
        t=sy(y)
        if not 310<t<1660:
            continue
        leader=i==len(moving)-1
        if leader:
            d.ellipse((x-29,t-29,x+29,t+29),(255,217,27,64),outline=YELLOW,width=3)
        car=sprite(round(math.degrees(a)/3)*3,leader)
        im.paste(car,(round(x)-24,t-24),car)
    # Broadcast overlay.
    d.rectangle((0,0,1080,330),INK)
    d.rectangle((0,330,1080,339),YELLOW)
    for x in range(0,1080,48):
        for j in (0,1):
            t=x+j*24
            d.rectangle((t,20+j*24,t+23,43+j*24),'#273641')
    heading = ('CAN AI LEARN TO DRIVE?' if opening else
               'NEW TRACK  /  SAME AI' if test else f'GENERATION  {gen:02d}')
    text(d,540,152,heading,109,CREAM,True,960)
    subtitle = (f'GEN {gen:02d}   /   NO RETRAINING' if test else
                f'GEN {gen:02d}   /   {len(cars)} RANDOM NETWORKS' if gen==1 else
                f'{elite} BEST FROM GEN {gen-1:02d}  +  {len(cars)-elite} MUTATED COPIES')
    text(d,540,266,subtitle,39,YELLOW,False,965)
    d.rectangle((0,1556,1080,1920),INK)
    d.rectangle((0,1556,1080,1570),'#41515a')
    d.rectangle((0,1556,min(1080,round(best/road.length*1080)),1570),YELLOW)
    for x,title,value,col in [(195,'ON TRACK',len(moving),CREAM),(540,'OUT',dead,'#ff7461'),
                              (885,'FINISHED',finished,MINT)]:
        text(d,x,1636,title,36,col,False)
        text(d,x,1720,str(value),99,col)
        pending=len(cars)-len(moving)-finished-dead
    note=f'{pending} WAITING TO START' if pending else f'{len(cars)} AI CARS    /    SOLO TIME TRIALS'
    text(d,540,1846,note,33,'#b3c2c8',False)
    if summary:
        d.rounded_rectangle((101,678,979,1002),39,INK,outline=YELLOW,width=6)
        text(d,540,751,'NEW TRACK RESULT' if test else f'GEN {gen:02d} RESULT',45,YELLOW,False)
        text(d,540,882,f'{finished} / {len(cars)} FINISHED',103,MINT if finished else CREAM,True,802)
    return im


def render(config,preview):
    cfg,history=load(config)
    name='race-'+config.stem
    scenes={}
    timeline=[]
    stills=[]
    start=time.perf_counter()
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        visual=Path(tmp)/'video.mp4'
        if not preview:
            cmd=['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920',
                 '-r',str(FPS),'-i','pipe:0','-c:v','libx264','-preset','veryfast','-crf','17',
                 '-pix_fmt','yuv420p',str(visual)]
            proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        for k,(road,gen,test) in enumerate(trials(cfg,history)):
            if test not in scenes:
                scenes[test]=landscape(road,test)
            cars,passed,steps=replay(road,gen,test)
            ticks=(2 if k==0 else 1)
            hold=135 if test else 58
            length=steps*ticks+hold
            timeline.append(dict(generation=gen['generation'],test=test,finished=passed,
                                 frames=length,steps=steps,ticks=ticks,
                                 endings=[(delay+len(p)-1,ok) for delay,ok,p in cars]))
            print(gen['generation'],test,passed,length,round(time.perf_counter()-start,1),flush=True)
            selected=[steps*ticks//2,length-1] if preview else range(length)
            for f in selected:
                if f<=steps*ticks or preview:
                    im=frame(scenes[test],road,cars,min(steps,f//ticks),gen['generation'],test,
                             k==0 and gen['generation']==1,f>=steps*ticks,cfg['elite'])
                if preview:
                    stills.append(im.resize((216,384)))
                else:
                    proc.stdin.write(im.tobytes())
        if preview:
            sheet=Image.new('RGB',(216*len(timeline),768))
            for i,im in enumerate(stills):
                sheet.paste(im,(216*(i//2),384*(i%2)))
            sheet.save(OUT/(name+'.jpg'),quality=94)
            return
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('Video encoding failed')
        from race_sound import soundtrack
        wav=Path(tmp)/'audio.wav'
        soundtrack(wav,timeline,FPS)
        dest=Path(tmp)/'final.mp4'
        subprocess.run(['ffmpeg','-v','error','-i',visual,'-i',wav,'-c:v','copy',
                        '-c:a','aac','-b:a','160k','-movflags','+faststart',dest],check=True)
        dest.replace(OUT/(name+'.mp4'))
        (OUT/(name+'-timeline.json')).write_text(json.dumps(timeline))
        print('Render seconds',round(time.perf_counter()-start,1))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('config',nargs='?',type=Path,default=DEFAULT)
    parser.add_argument('--preview',action='store_true')
    args=parser.parse_args()
    render(args.config,args.preview)
