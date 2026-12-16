"""Paint a top-down miniature circuit and overhead race cars."""
import math
import random
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

INK, CREAM, YELLOW = '#101d26','#fffbea','#ffdd32'
MINT, RED = '#46f3bf','#f54337'
PADDING = 1500


@lru_cache(None)
def font(size,display):
    for name in (['/System/Library/Fonts/Supplemental/Impact.ttf','DejaVuSans-Bold.ttf']
                 if display else ['/System/Library/Fonts/Supplemental/Arial Bold.ttf','DejaVuSans-Bold.ttf']):
        try:
            return ImageFont.truetype(name,size)
        except OSError:
            pass
    raise OSError('Install DejaVu Sans Bold')


def text(d,x,y,s,size,col=CREAM,display=True,limit=990):
    face=font(size,display)
    if face.getlength(s)>limit:
        face=font(round(size*limit/face.getlength(s)),display)
    d.text((x,y),s,font=face,fill=col,anchor='mm')


def landscape(road,test):
    base = road.length+PADDING
    h = base+PADDING
    rng = random.Random(101+test)
    im = Image.new('RGB',(1080,h),'#469663')
    d = ImageDraw.Draw(im)
    grass = ('#458e58','#4a985d') if not test else ('#31897b','#348f80')
    for y in range(0,h,92):
        d.rectangle((0,y,1080,y+92),grass[(y//92)%2])
    for _ in range(48000):
        x,y = rng.randrange(1080),rng.randrange(h)
        d.line((x,y,x+2,y-2),rng.choice(['#66a571','#43845e','#699f61']),2)
    # Parallel offset curves use the same local slope as the simulated lane bounds.
    def edge(y,offset):
        i = max(0,min(road.length,y))
        return round(road.at(y)+offset*road.limit[i]/(road.width/2-9)),base-y
    ys = range(-PADDING,road.length+PADDING+1,3)
    def strip(width,paint):
        left = [edge(y,-width) for y in ys]
        right = [edge(y,width) for y in reversed(ys)]
        d.polygon(left+right,paint)
    half = road.width/2
    for extra,paint in [(64,'#397052'),(59,'#80ae68'),(42,'#d7c79d'),(23,'#9b926f'),
                        (20,CREAM),(2,'#303a43'),(-4,'#586069'),(-7,'#48505b')]:
        strip(half+extra,paint)
    for side in (-1,1):
        for y in range(-PADDING,road.length+PADDING,60):
            d.polygon([edge(t,(half+w)*side) for t,w in
                       [(y,2),(y,20),(y+30,20),(y+30,2)]],RED)
        d.line([edge(y,side*(half-7)) for y in ys],CREAM,3)
        for y in range(-500,road.length+500,290):
            x,t = edge(y,(half+49)*side)
            d.ellipse((x-9,t-7,x+9,t+11),'#25333b')
            d.ellipse((x-7,t-9,x+7,t+4),YELLOW)
    for _ in range(14500):
        y = rng.randrange(-600,road.length+700)
        x,t = edge(y,rng.uniform(-half+13,half-13))
        d.point((x,t),'#61676e')
    for y in range(100,road.length,124):
        d.line([edge(y+i,0) for i in range(0,39,3)],'#69727b',4)
    for i in range(2):
        for j in range(12):
            x=road.at(road.length)-half+j*road.width/12
            y=PADDING+i*15
            d.rectangle((x,y,x+road.width/12,y+15),INK if (i+j)%2 else CREAM)
    for y,word in [(0,'START'),(road.length,'FINISH')]:
        x,t=edge(y,0)
        d.rounded_rectangle((x-108,t-90,x+108,t-10),9,INK)
        text(d,x,t-52,word,54,YELLOW)
    # Track furniture stays outside the curbs, even where the course bends.
    def clear(x,y,w,h):
        return all(abs(x-road.at(t))>w+road.limit[min(road.length,max(0,t))]*1.87
                   for t in range(y-h,y+h+1,12))
    for _ in range(790):
        x,y = rng.randrange(1080),rng.randrange(-900,road.length+1100)
        r = rng.randrange(18,59)
        if not clear(x,y,r,r):
            continue
        t=base-y
        for off,scale,col in [(16,1,'#30694f'),(0,1,'#1c5745'),(-6,.86,'#23734e'),
                              (-10,.67,'#369555'),(-16,.42,'#64ae59')]:
            a,b=x+off*.65,t+off
            d.ellipse((a-r*scale,b-r*scale,a+r*scale,b+r*scale),col)
    for y in range(-260,road.length+450,620):
        x=147 if road.at(y)>540 else 933
        if not clear(x,y,125,165):
            continue
        t=base-y
        d.rounded_rectangle((x-117,t-143,x+132,t+162),16,'#2d6553')
        d.rounded_rectangle((x-124,t-156,x+124,t+156),12,'#bac9c6')
        for row in range(11):
            a=t-130+25*row
            d.rectangle((x-106,a-8,x+106,a+8),INK)
            for col in range(13):
                b=x-96+col*16
                d.ellipse((b-6,a-8,b+6,a+5),rng.choice([CREAM,YELLOW,RED,'#54caff']))
        d.rectangle((x-124,t-25,x+124,t+25),INK)
        text(d,x,t,'mmUltra',34,CREAM,False)
    return im


@lru_cache(1024)
def sprite(degrees,leader):
    im=Image.new('RGBA',(48,48))
    d=ImageDraw.Draw(im)
    c=YELLOW if leader else '#36ddff'
    for x in (13,30):
        for y in (12,29):
            d.rounded_rectangle((x,y,x+5,y+9),2,'#08101c')
    d.rounded_rectangle((13,6,35,10),2,INK)
    d.polygon([(21,7),(27,7),(32,34),(16,34)],INK)
    d.polygon([(22,7),(26,7),(29,27),(31,33),(17,33),(19,27)],c)
    d.rounded_rectangle((20,16,28,26),3,INK)
    d.ellipse((21,18,26,23),CREAM)
    d.rectangle((13,34,35,40),INK)
    d.rectangle((14,35,34,38),c)
    d.rectangle((23,38,25,40),RED)
    return im.rotate(-degrees,resample=Image.Resampling.BICUBIC)
