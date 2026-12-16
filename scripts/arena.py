"""Render a reproducible eight-team elimination short."""
import argparse
import json
import math
import random
import subprocess
import tempfile
import time
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from arena_sim import DEFAULT, OUT, FPS, BALL, settings, simulate, boundary
from arena_art import COLORS, badge
from arena_sound import soundtrack

SIZE = (1080,1920)
CX,CY = 540,895
ICE,PINK,GOLD,WHITE = '#59e9ff','#ff3775','#ffda4a','#f7faff'
TAIL = 192


@lru_cache(None)
def font(size,bold):
    for path in (['/System/Library/Fonts/Supplemental/Impact.ttf','DejaVuSans-Bold.ttf'] if bold
                 else ['/System/Library/Fonts/Supplemental/Arial Bold.ttf','DejaVuSans-Bold.ttf']):
        try:
            return ImageFont.truetype(path,size)
        except OSError:
            continue
    raise OSError('Install DejaVu Sans Bold')


def label(d,xy,string,size,color=WHITE,bold=False,width=1000):
    face = font(size,bold)
    if face.getlength(string)>width:
        face = font(int(size*width/face.getlength(string)),bold)
    d.text(xy,string,font=face,anchor='mm',fill=color)


def circle(x,y,r):
    return x-r,y-r,x+r,y+r


def point(im,name,x,y,size):
    sprite = badge(name,size)
    im.paste(sprite,(round(x-size/2),round(y-size/2)),sprite)


@lru_cache(None)
def floor():
    bg = Image.new('RGB',(135,240))
    for x in range(135):
        for y in range(240):
            g = math.exp(-((x-68)/62)**2-((y-112)/83)**2)
            bg.putpixel((x,y),(int(8+23*g),int(9+35*g),int(27+73*g)))
    bg = bg.resize(SIZE)
    d = ImageDraw.Draw(bg,'RGBA')
    for x in range(-1000,2200,78):
        for a in [-1,1]:
            d.line((x,0,x+960*a,1920),(115,171,255,13),2)
    for r in range(100,501,100):
        d.ellipse(circle(CX,CY,r),outline=(125,174,255,22),width=2)
    rng = random.Random(72)
    for _ in range(350):
        x,y = rng.randrange(1080),rng.randrange(1920)
        d.ellipse(circle(x,y,rng.choice([1,1,2])),(184,205,255,rng.randrange(35,128)))
    return bg


def color(code,a):
    return tuple(bytes.fromhex(code[1:]))+(round(a),)


def lives(d,x,y,hp,max_hp,w):
    for j in range(max_hp):
        left = x+(j-max_hp/2)*w
        d.rounded_rectangle((left+1,y,left+w-2,y+11),5,
                            (PINK if hp==1 else '#7ffac7') if j<hp else '#454565')


@lru_cache(40)
def roster(names,health,maximum,runner_up=None):
    im = Image.new('RGB',(1080,352),'#0c1026')
    d = ImageDraw.Draw(im)
    alive = sum(bool(h) for h in health)
    if alive == 2 or runner_up is not None:
        label(d,(540,144),'VS',70,WHITE,True)
        for x,i in zip((251,829),[i for i,h in enumerate(health) if h or i==runner_up]):
            name = names[i]
            d.rounded_rectangle((x-210,40,x+210,236),38,'#1b2342',outline=COLORS[name],width=4)
            point(im,name,x-114,138,150)
            label(d,(x+76,115),name,66,COLORS[name],True,207)
            if health[i]:
                lives(d,x+76,169,health[i],maximum,182/maximum)
            else:
                label(d,(x+76,175),'OUT',35,PINK)
        return im
    for i,(name,hp) in enumerate(zip(names,health)):
        x,y = 154+i%4*257,78+157*(i//4)
        d.rounded_rectangle((x-117,y-66,x+117,y+66),25,
                            '#1b2342' if hp else '#12172f',outline='#344261' if hp else '#232a42',width=2)
        if hp:
            point(im,name,x-66,y,80)
            label(d,(x+39,y-15),name,35,COLORS[name],True,119)
            lives(d,x+39,y+19,hp,maximum,106/maximum)
        else:
            label(d,(x,y-11),name,34,'#707a9b',True)
            label(d,(x,y+26),'OUT',22,'#697391')
    return im


def render_frame(cfg,states,events,f):
    names = tuple(cfg['teams'])
    maximum = cfg['lives']
    last = len(states)-1
    fin = f-last
    state = states[min(f,last)]
    health = tuple(b[2] for b in state)
    alive = sum(bool(h) for h in health)
    radius,zone = boundary(min(f,last)/FPS)
    arc = cfg['zone_degrees']/2
    im = floor().copy()
    d = ImageDraw.Draw(im,'RGBA')
    recent = [e for e in events if 0<=f-e[0]<52]
    outs = [e for e in recent if e[1]=='out']
    if fin<26:
        if alive==1:
            heading = 'ONE SURVIVOR'
        elif f<205:
            heading = 'PICK YOUR TEAM'
        elif alive==2:
            heading = 'FINAL TWO'
        else:
            heading = f'{alive} TEAMS LEFT'
        label(d,(CX,138),'W I L D   /   L E A G U E',36,ICE)
        label(d,(CX,237),heading,123,GOLD if alive<=2 else WHITE,True,925)
        d.rounded_rectangle((278,322,802,388),33,'#471635',outline=PINK,width=2)
        label(d,(CX,353),'PINK ARC  =  −1 LIFE',35,'#ffd7e6')
        runner_up = events[-1][2] if fin>=0 else None
        im.paste(roster(names,health,maximum,runner_up),(0,1420))
    else:
        label(d,(CX,165),'W I L D   /   L E A G U E',38,ICE)
        label(d,(CX,294),'CHAMPION',141,GOLD,True)
    # The hot arc advances in the same angular coordinate system as the simulation.
    for width,alpha in [(66,12),(42,23),(24,38),(11,200),(4,255)]:
        d.ellipse(circle(CX,CY,radius+width/2),outline=color(ICE,alpha),width=width)
        if fin<26:
            d.arc(circle(CX,CY,radius+width/2),math.degrees(zone)-arc,math.degrees(zone)+arc,
                  color(PINK,min(255,alpha*2)),width)
    if fin<26:
        for a in (-arc,arc):
            rad = zone+math.radians(a)
            x,y = CX+math.cos(rad)*radius,CY+math.sin(rad)*radius
            d.ellipse(circle(x,y,13),PINK,outline=WHITE,width=4)
        for i,(x,y,hp) in enumerate(state):
            if hp:
                for age in (16,12,8,4):
                    u,v,_ = states[max(0,min(f,last)-age)][i]
                    d.ellipse(circle(CX+u,CY+v,54-age*1.7),color(COLORS[names[i]],68-age*3))
    for i,(x,y,hp) in enumerate(state):
        if not hp:
            continue
        x,y = CX+x,CY+y
        size = 2*BALL
        if fin>=0:
            t = min(1,max(0,(fin-12)/42))
            t = t*t*(3-2*t)
            x,y = x+(CX-x)*t,y+(CY-y)*t
            size += round(370*t)
        hit = min([f-e[0] for e in recent if e[1]=='hit' and e[2]==i] or [99])
        if hit<13:
            d.ellipse(circle(x,y,62+hit*2),outline=color(PINK,255-18*hit),width=8)
        point(im,names[i],x,y,size)
        if fin<0:
            lives(d,x,y-70,hp,maximum,84/maximum)
    for frame,kind,i,value,x,y in recent:
        t = f-frame
        span = {'out':38,'hit':25,'bounce':11,'bump':9}[kind]
        if t>=span:
            continue
        c = GOLD if kind=='out' else PINK if kind=='hit' else ICE
        count = 22 if kind=='out' else 12 if kind=='hit' else 5
        for n in range(count):
            angle = n*2.4+frame
            r = (t+1)*(2+n%6)
            a,b = CX+x+r*math.cos(angle),CY+y+r*math.sin(angle)
            d.ellipse(circle(a,b,3+n%5),color(c,255*(1-t/span)))
    if outs and fin<22:
        _,_,i,_,x,y = outs[-1]
        d.rounded_rectangle((CX-163,CY-43,CX+163,CY+43),25,(9,10,32,220),outline=PINK,width=3)
        label(d,(CX,CY),names[i]+' OUT',51,WHITE,True)
    if fin>=26:
        name = names[next(i for i,h in enumerate(health) if h)]
        label(d,(CX,1430),name,161,COLORS[name],True)
        label(d,(CX,1575),'LAST TEAM STANDING',43)
        for n in range(96):
            x = (n*173+42*math.sin(n+f/20))%1080
            y = (n*391+(fin-26)*(4+n%6))%1930
            if (x-CX)**2+(y-CY)**2>295**2 and (400<y<1300 or x<125 or x>955):
                d.line((x,y,x+10*math.sin(n+f/9),y+17),[ICE,PINK,GOLD,WHITE][n%4],7)
    return im


def render(path,preview):
    cfg = settings(path)
    if set(cfg['teams'])!=set(COLORS):
        raise ValueError('Use the eight illustrated team names')
    states,events = simulate(cfg)
    total = len(states)+TAIL
    prefix = 'arena-'+path.stem
    OUT.mkdir(exist_ok=True,parents=True)
    if preview:
        sheet = Image.new('RGB',(1350,960))
        for i,t in enumerate([0,.045,.15,.25,.35,.50,.66,.80,.88,.98]):
            im = render_frame(cfg,states,events,int(total*t))
            sheet.paste(im.resize((270,480)),(270*(i%5),480*(i//5)))
        sheet.save(OUT/(prefix+'.jpg'),quality=94)
        return
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        wav = Path(tmp)/'sound.wav'
        dest = Path(tmp)/'arena.mp4'
        soundtrack(wav,events,total)
        cmd = ['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1080x1920',
               '-r',str(FPS),'-i','pipe:0','-i',str(wav),'-c:v','libx264','-preset','veryfast',
               '-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',str(dest)]
        start = time.perf_counter()
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for f in range(total):
                proc.stdin.write(render_frame(cfg,states,events,f).tobytes())
                if f%420==0:
                    print(f,total,round(time.perf_counter()-start,1),flush=True)
        if proc.returncode:
            raise RuntimeError('Encoding failed')
        dest.replace(OUT/(prefix+'.mp4'))
        (OUT/(prefix+'.json')).write_text(json.dumps({'settings':cfg,'fps':FPS,'events':events}))
        print('Render seconds',round(time.perf_counter()-start,1))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('config',nargs='?',type=Path,default=DEFAULT)
    parser.add_argument('--preview',action='store_true')
    args = parser.parse_args()
    render(args.config,args.preview)
