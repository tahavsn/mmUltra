"""Orthographic slicing scene. Units are design pixels in a 720 x 1280 frame."""
import argparse
from functools import lru_cache
import array
import json
import math
import random
import subprocess
import tempfile
import time
import wave
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

from storage import ROOT, LOCAL
OUT = LOCAL/'renders'
FPS, RATE = 60, 48000
S = 1.5
SIZE = (1080,1920)
SIDE, HEIGHT = 552, 68
TILT, YAW = .825, .115
C, D, V = math.cos(YAW), math.sin(YAW), math.sqrt(1-TILT*TILT)


def project(x,y,z):
    return (S*(360+C*x-D*y), S*(680+TILT*(D*x+C*y)-V*z))


def plane(im,z):
    """Inverse camera mapping from screen to the horizontal surface."""
    w,h = im.size
    k = (680-V*z)/TILT
    return im.transform(SIZE,Image.Transform.AFFINE,
        (C/S,D/(TILT*S),w/2-360*C-k*D,-D/S,C/(TILT*S),h/2+360*D-k*C),
        Image.Resampling.BICUBIC)


def wood():
    rng = random.Random(44)
    board = Image.new('RGBA',(1360,820),'#ebb679')
    d = ImageDraw.Draw(board,'RGBA')
    for y in range(820):
        b = rng.gauss(0,4)+5*math.sin(y*.052)+3*math.sin(y*.22)
        d.line((0,y,1360,y),tuple(int(v+b) for v in (228,176,113)))
    grain = Image.new('RGBA',board.size)
    g = ImageDraw.Draw(grain)
    for _ in range(4900):
        x,y = rng.randrange(-600,1360),rng.randrange(820)
        n = rng.randint(2,38)
        g.line([(x+i*16,y+2*math.sin(i*.25+y/28)) for i in range(n)],
               rng.choice([(113,54,10,26),(255,253,202,48),(94,43,14,18)]))
    board.alpha_composite(grain)
    # Alternating strips of maple with irregular growth rings.
    for top in range(0,820,103):
        strip = Image.new("RGBA",(1360,103),(0,0,0,0))
        g = ImageDraw.Draw(strip)
        g.rectangle((0,0,1359,102),rng.choice([(128,52,9,24),(255,235,174,42),(99,32,8,17)]))
        origin = rng.randrange(200,1200)
        for k in range(-10,110,2):
            pts = []
            for x in range(0,1361,8):
                bend = math.exp(-((x-origin)/144)**2)
                pts.append((x,k+math.sin(x/135+top)*5+bend*13*math.cos(k/32)))
            g.line(pts,(104,50,12,rng.randint(9,41)))
        g.line((0,0,1360,0),(95,46,16,65))
        board.alpha_composite(strip,(0,top))
    for inset,color,width in [(4,'#ffd596',5),(26,'#ffdb98',7),(24,'#ae6f3a',6),(23,'#925832',2)]:
        d.rounded_rectangle((inset,inset,1359-inset,819-inset),62,outline=color,width=width)
    im = Image.new('RGB',SIZE)
    bg = ImageDraw.Draw(im)
    for y in range(SIZE[1]):
        t = 1-abs(y/SIZE[1]-.5)*2
        bg.line((0,y,SIZE[0],y),(int(16+42*t),int(18+29*t),int(24+15*t)))
    for i in range(10000):
        x,y = rng.randrange(SIZE[0]),rng.randrange(SIZE[1])
        bg.point((x,y),(58,48,41))
    bg.polygon([project(x,410,z) for x,z in [(-680,0),(680,0),(680,-46),(-680,-46)]],'#844921')
    for z in range(-46,0):
        hue = 1+z*.009+rng.uniform(-.06,.06)
        bg.line([project(x,410,z) for x in (-680,680)],tint((163,91,46),hue),3)
    layer = plane(board,0)
    im.paste(layer,mask=layer.getchannel('A'))
    for shift,blur,opacity in [(24,20,115),(6,6,168)]:
        shadow = Image.new('L',SIZE)
        ImageDraw.Draw(shadow).polygon([project(x+shift,y+shift,0) for x,y in
            [(-276,-276),(276,-276),(276,276),(-276,276)]],opacity)
        im.paste('#3b1a10',(0,0,*SIZE),shadow.filter(ImageFilter.GaussianBlur(blur)))
    return illuminate(im)


@lru_cache(None)
def lighting():
    # Compute light fields once in screen space, independent of subdivision.
    falloff = Image.new('L',(108,192))
    sheen = falloff.copy()
    for y in range(192):
        for x in range(108):
            r = ((x-39)/87)**2+((y-81)/107)**2
            falloff.putpixel((x,y),round(255*max(.48,1-.34*r)))
            band = math.exp(-((x+.48*y-60)/26)**2)
            sheen.putpixel((x,y),round(34*band*math.exp(-r)))
    return (falloff.resize(SIZE).convert('RGB'),sheen.resize(SIZE))


def illuminate(im):
    light,gloss = lighting()
    lit = ImageChops.multiply(im,light)
    lit.paste('#fff3cd',(0,0,*SIZE),gloss)
    return lit


def events(cfg):
    """Bisect one existing strip on each downstroke."""
    start = 1
    cuts = []
    last = 1
    for level,seconds in zip(cfg['levels'],cfg['seconds_per_pass'],strict=True):
        if level != last*2:
            raise ValueError('Each level must double the previous grid size')
        for axis in (0,1):
            for j in range(1,level,2):
                duration = max(4,round(seconds*FPS))
                contact = start+round(.31*duration)
                cuts.append((contact,axis,j*SIDE/level-SIDE/2,duration))
                start += duration
            start += 10
        last = level
    return cuts


def tint(rgb,factor,add=0):
    return tuple(min(255,int(c*factor+add)) for c in rgb)


def slab(base,art,axes):
    im = base.copy()
    d = ImageDraw.Draw(im)
    xs,ys = axes
    gap = min(4.0,49/max(len(xs),len(ys)))
    d.polygon([project(x,y,HEIGHT) for x,y in
               [(-276,-276),(276,-276),(276,276),(-276,276)]],'#342331')
    silhouette = Image.new('L',SIZE)
    outline = [(-276,-276,HEIGHT),(276,-276,HEIGHT),(276,-276,0),
               (276,276,0),(-276,276,0),(-276,276,HEIGHT)]
    ImageDraw.Draw(silhouette).polygon([project(*p) for p in outline],255)
    for j in reversed(range(len(ys)-1)):
        for i in range(len(xs)-1):
            x,u = xs[i:i+2]
            y,v = ys[j:j+2]
            rgb = art.crop((x+276,y+276,u+276,v+276)).resize((1,1),Image.Resampling.BOX).getpixel((0,0))
            x,y,u,v = x+gap/2,y+gap/2,u-gap/2,v-gap/2
            def face(coords,color):
                d.polygon([project(*p) for p in coords],color)
            # Camera sees the near and right faces of each extruded piece.
            if i==len(xs)-2:
                face([(u,y,0),(u,v,0),(u,v,HEIGHT),(u,y,HEIGHT)],tint(rgb,.48))
            if j==len(ys)-2:
                face([(x,v,0),(u,v,0),(u,v,HEIGHT),(x,v,HEIGHT)],tint(rgb,.62))
            if j==len(ys)-2 or i==len(xs)-2:
                for z in range(0,HEIGHT,2):
                    # Ground contact darkens the lower edge. A thin rim catches the light.
                    gain = .46+.26*(z/HEIGHT)**.55
                    if j==len(ys)-2:
                        d.line([project(a,v,z) for a in (x,u)],tint(rgb,gain,3),3)
                    if i==len(xs)-2:
                        d.line([project(u,b,z) for b in (y,v)],tint(rgb,gain*.73,2),3)
            face([(x,y,HEIGHT),(u,y,HEIGHT),(u,v,HEIGHT),(x,v,HEIGHT)],rgb)
            if gap >= 2.4:
                d.line([project(x,v,HEIGHT),project(x,y,HEIGHT),project(u,y,HEIGHT)],
                       tint(rgb,1.05,15),max(1,round(gap*.85)))
                d.line([project(x,v,HEIGHT),project(u,v,HEIGHT),project(u,y,HEIGHT)],
                       tint(rgb,.90),1)
            if gap >= 2.4:
                w = min(5, (u-x)/10, (v-y)/10)
                face([(x,y,HEIGHT),(u,y,HEIGHT),(u-w,y+w,HEIGHT),(x+w,y+w,HEIGHT)],tint(rgb,1.04,38))
                face([(x,y,HEIGHT),(x+w,y+w,HEIGHT),(x+w,v-w,HEIGHT),(x,v,HEIGHT)],tint(rgb,1.06,22))
                face([(x,v,HEIGHT),(x+w,v-w,HEIGHT),(u-w,v-w,HEIGHT),(u,v,HEIGHT)],tint(rgb,.83))
                face([(u,y,HEIGHT),(u,v,HEIGHT),(u-w,v-w,HEIGHT),(u-w,y+w,HEIGHT)],tint(rgb,.74))
    return Image.composite(illuminate(im),base,silhouette)


@lru_cache(None)
def receiver():
    mask = Image.new("L",SIZE)
    ImageDraw.Draw(mask).polygon([project(x,y,HEIGHT) for x,y in
                                 [(-276,-276),(276,-276),(276,276),(-276,276)]],255)
    return mask


def knife(im,angle,pos,lift,travel=0):
    c,s = math.cos(angle),math.sin(angle)
    before = im.copy() if lift < 0 else None
    # The upper spine leans away, keeping the polished face visible overhead.
    def xyz(a,h,b=0):
        off = pos+b-.41*(h+min(0,lift))
        return ((a+travel)*c-off*s,(a+travel)*s+off*c,HEIGHT+lift+h)
    def pt(a,h,b=0):
        return project(*xyz(a,h,b))
    def shade(a,h,ground=HEIGHT):
        x,y,z = xyz(a,h)
        return project(x+.49*(z-ground), y+.34*(z-ground),ground)
    profile = [(-302,0),(117,0),(197,4),(248,12),(292,25),(330,43),(358,65),
               (374,83),(-302,83)]
    # Project onto both receiving planes so the shadow steps down at the edge.
    for ground in (0,HEIGHT):
        mask = Image.new('L',SIZE)
        m = ImageDraw.Draw(mask)
        m.polygon([shade(*p,ground) for p in profile],105)
        m.polygon([shade(a,h,ground) for a,h in [(-476,34),(-290,34),(-290,85),(-476,85)]],125)
        box = mask.getbbox()
        if box:
            x,y,u,v = box
            box = max(x-45,0),max(y-45,0),min(u+45,SIZE[0]),min(v+45,SIZE[1])
            soft = mask.crop(box).filter(ImageFilter.GaussianBlur(2+.066*max(lift+HEIGHT-ground,0)))
            area = receiver().crop(box)
            if not ground:
                area = ImageChops.invert(area)
            im.paste('#241328',box,ImageChops.multiply(soft,area))
    d = ImageDraw.Draw(im)
    def poly(coords,color):
        d.polygon([pt(*p) for p in coords],color)
    poly(profile,'#b3c2d2')
    poly([(-302,0),(117,0),(197,4),(248,12),(292,25),(330,43),(358,65),
          (374,83),(324,53),(232,26),(106,14),(-302,14)],'#eef8ff')
    # Moving reflections and a continuous bevel along the curved edge.
    for a in range(-302,372,2):
        f = (a+lift*1.6+pos*.46+angle*107)
        light = 144+44*math.sin(f*.014)+26*math.cos(f*.033)+16*math.cos(f*.006)
        light += 82*math.exp(-((f-75)/23)**2)+63*math.exp(-((f+218)/47)**2)
        low = 10+73*max(0,(a-90)/284)**3.4
        poly([(a,low),(a+2,low),(a+2,83),(a,83)],
             tuple(int(min(255,light+v)) for v in (0,10,19)))
    poly([(-302,83),(374,83),(368,83,-6),(-302,83,-6)],'#ffffff')
    for h in range(18,82,3):
        length = 90+284*((h-10)/73)**(1/3.4)
        ImageDraw.Draw(im,'RGBA').line([pt(-302,h),pt(length,h)],(255,255,255,15),1)
    d.line([pt(*p) for p in profile[:8]],'#fdffff',3)
    poly([(-478,31),(-456,34),(-384,43),(-341,35),(-303,35),(-300,83),
          (-451,89),(-476,83)],'#241b1e')
    poly([(-476,83),(-451,89),(-300,83),(-300,83,-21),(-451,89,-21),
          (-476,83,-21)],'#58403a')
    poly([(-355,34),(-303,34),(-302,83),(-355,83)],'#94a3af')
    poly([(-355,83),(-302,83),(-302,83,-21),(-355,83,-21)],'#fff9e3')
    for h in range(45,82,3):
        d.line([pt(-473,h),pt(-356,h+2)],(59+int(9*math.sin(h)),36,31),2)
    d.line([pt(-475,83),pt(-356,83)],'#a86b40',3)
    for a in (-379,-417,-455):
        x,y = pt(a,62)
        d.ellipse((x-8,y-8,x+8,y+8),'#ecc27c',outline='#fff5bf',width=2)


    if before is not None:
        # The foreground half of the block occludes the portion below its surface.
        cover = Image.new("L",SIZE)
        corners = [(a,b) for a,b in [(-276,0),(276,0),(276,276-pos),(-276,276-pos)]]
        ImageDraw.Draw(cover).polygon([project(a*c-(pos+b)*s,a*s+(pos+b)*c,HEIGHT)
                                        for a,b in corners],255)
        im.paste(before,mask=cover)


def pose(frame,prev,nxt):
    f,axis,p,duration = nxt
    a = (axis-1)*math.pi/2
    if prev is None:
        return a,p,138*(1-frame/f)**.76-38
    old,b,q,_ = prev
    t = (frame-old)/(f-old)
    k = max(0,min(1,(t-.15)/.70))
    k = k*k*(3-2*k)
    lift = (160 if b!=axis else min(115,40+duration*3))*math.sin(math.pi*t)**.72
    lift -= 38*max(0,1-min(t,1-t)*6)
    # A shallow arc between passes, with a vertical entry and withdrawal.
    arc = math.sin(math.pi*k)
    return (b-1)*math.pi/2*(1-k)+a*k+.052*arc,q*(1-k)+p*k,lift


def overlay(cfg,count,pieces,answer):
    layer = Image.new('RGBA',SIZE)
    d = ImageDraw.Draw(layer)
    def label(y,text,size,color):
        for name in ['/System/Library/Fonts/Supplemental/Impact.ttf','DejaVuSans-Bold.ttf']:
            try:
                font = ImageFont.truetype(name,round(size*S))
                break
            except OSError:
                continue
        else:
            raise OSError('Install DejaVu Sans Bold')
        if font.getlength(text)>945:
            font = font.font_variant(size=int(font.size*945/font.getlength(text)))
        d.text((540,y*S+6),text,font=font,anchor='mm',fill='#19140f',stroke_width=5)
        d.text((540,y*S),text,font=font,anchor='mm',fill=color,stroke_width=3,stroke_fill='#21180f')
    gold = '#ffda58'
    if answer:
        label(193,cfg['answer'],102,gold)
    else:
        label(148,'CAN YOU',52,gold)
        label(221,cfg['question']+'?',83,'white')
    label(1034,f'{count} CUT'+('S' if count!=1 else ''),42,gold)
    label(1110,f'{pieces:,} PIECE'+('S' if pieces!=1 else ''),82,'white')
    box = layer.getbbox()
    return layer,box


def frames(cfg,art,cuts,end,selected=None):
    board = wood()
    axes = [[-276,276],[-276,276]]
    contacts = {cut[0]:cut for cut in cuts}
    i = 0
    reveal = cuts[-1][0]+24
    for f in range(end):
        if f in contacts:
            _,axis,p,_ = contacts[f]
            axes[axis].append(p)
            axes[axis].sort()
            i += 1
        if selected is not None and f not in selected:
            continue
        if f==0 or f in contacts or f==reveal or selected is not None:
            base = slab(board,art,axes)
            labels,box = overlay(cfg,i,(len(axes[0])-1)*(len(axes[1])-1),f>=reveal)
        im = base.copy()
        if i<len(cuts):
            prev = cuts[i-1] if i else None
            nxt = cuts[i]
            knife(im,*pose(f,prev,nxt))
            # Sample part of the shutter interval on fast transfers only.
            if prev and f > prev[0] and (prev[1]!=nxt[1] or nxt[3]<=10):
                for offset,weight in [(-.19,.25),(.19,.20)]:
                    exposure = base.copy()
                    knife(exposure,*pose(f+offset,prev,nxt))
                    im = Image.blend(im,exposure,weight)
        elif f<reveal:
            t = (f-cuts[-1][0])/24
            # Withdraw along the long axis and leave the count unobstructed.
            knife(im,0,cuts[-1][2],120*t-38*max(0,1-7*t),-1000*t*t)
        im = im.filter(ImageFilter.GaussianBlur(.46))
        for area in [(0,0,1080,445),(0,1480,1080,1770)]:
            part = labels.crop(area)
            im.paste(part,area,part)
        yield f,im


DEFAULT = ROOT/'puzzles/slice.json'


def target(path):
    if path.resolve() == DEFAULT:
        return OUT/'slice-hd.mp4'
    return OUT/f'slice-hd-{path.stem}.mp4'


def inputs(path=DEFAULT):
    cfg = json.loads(DEFAULT.read_text())
    if path.resolve() != DEFAULT:
        episode = json.loads(path.read_text())
        for key in ('image', 'credit', 'answer'):
            if not isinstance(episode.get(key), str) or not episode[key].strip():
                raise ValueError(f'{path}: missing {key}')
        cfg.update(episode)
    if not cfg['levels'] or cfg['hold'] < .5 or min(cfg['seconds_per_pass']) <= 0:
        raise ValueError('Provide levels, positive pass durations and at least 0.5 s of hold')
    art = ImageOps.fit(Image.open(path.parent/cfg['image']).convert('RGB'),(552,552))
    cuts = events(cfg)
    return cfg,art,cuts,cuts[-1][0]+24+round(FPS*cfg['hold'])


def audio(path,cuts,end):
    rng = random.Random(773)
    step = RATE//FPS
    samples = array.array('f',[0])*(step*end)
    for frame,axis,p,duration in cuts:
        # A short filtered brush into contact, then a pitched wooden knock.
        n = min(3600,int(.40*duration*step))
        prev = 0
        pitch = rng.uniform(204,244)+axis*24
        for i in range(-n,6200):
            t = i/RATE
            noise = rng.uniform(-1,1)
            if i<0:
                value = .16*(noise-prev)*(1+i/n)**1.7
            else:
                value = (.41*math.sin(math.tau*pitch*t)*math.exp(-57*t)
                         +.18*math.sin(math.tau*pitch*3.13*t)*math.exp(-94*t)
                         +.39*noise*math.exp(-145*t)
                         +.06*math.sin(math.tau*2250*t)*math.exp(-38*t))
            prev = noise
            samples[frame*step+i] += value
    for j,hz in enumerate((523.25,659.26,784,1046.5)):
        start = (cuts[-1][0]+24+5*j)*step
        for i in range(min(RATE,len(samples)-start)):
            t = i/RATE
            samples[start+i] += .23*math.sin(math.tau*hz*t)*min(1,t*210)*math.exp(-5*t)
    pcm = array.array('h',(round(math.tanh(v)*29800) for v in samples))
    with wave.open(str(path),'wb') as out:
        out.setparams((1,2,RATE,0,'NONE','NONE'))
        out.writeframes(pcm.tobytes())


def render(path, stills=False):
    OUT.mkdir(exist_ok=True,parents=True)
    cfg,art,cuts,end = inputs(path)
    output = target(path)
    print(path, '->', output, flush=True)
    if stills:
        for f,im in frames(cfg,art,cuts,end,[0,cuts[0][0],cuts[1][0],cuts[min(15,len(cuts)-1)][0],end-1]):
            im.save(OUT/f'{output.stem}-{f}.png')
    else:
        start = time.perf_counter()
        with tempfile.TemporaryDirectory(dir=OUT) as tmp:
            wav = Path(tmp)/'slice.wav'
            dest = Path(tmp)/'slice.mp4'
            audio(wav,cuts,end)
            cmd = ['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24',
                   '-s','1080x1920','-r',str(FPS),'-i','pipe:0','-i',str(wav),
                   '-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',
                   '-c:a','aac','-b:a','160k','-movflags','+faststart',str(dest)]
            with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
                for f,im in frames(cfg,art,cuts,end):
                    proc.stdin.write(im.tobytes())
                    if f%240==0:
                        print(f,end,round(time.perf_counter()-start,1),flush=True)
            if proc.returncode:
                raise RuntimeError('Encoding failed')
            dest.replace(output)
            print('render seconds',round(time.perf_counter()-start,1))

def episodes(parser):
    parser.add_argument('configs', nargs='*', type=Path, default=[DEFAULT])
    args = parser.parse_args()
    outputs = [target(path) for path in args.configs]
    if len(set(outputs)) != len(outputs):
        parser.error('Episode configuration filenames must have distinct stems')
    for path in args.configs:
        inputs(path)
    return args


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--stills',action='store_true')
    args = episodes(parser)
    for path in args.configs:
        render(path,args.stills)
