"""Neon orbit stage, collision particles and note-accurate keyboard."""
from functools import lru_cache
import math
import random
from PIL import Image, ImageDraw, ImageFont
from orbit_sim import RADII, BALL, RIM, position

CX,CY = 540,873
SIZE=(1080,1920)
WHITE='#f6fbff'
BLACK='#060920'


def rgb(h,a):
    return tuple(bytes.fromhex(h[1:]))+(round(a),)


def circle(x,y,r):
    return (x-r,y-r,x+r,y+r)


@lru_cache(None)
def face(size,display):
    for name in (['/System/Library/Fonts/Supplemental/Impact.ttf','DejaVuSans-Bold.ttf']
                 if display else ['/System/Library/Fonts/Supplemental/Arial Bold.ttf','DejaVuSans-Bold.ttf']):
        try:
            return ImageFont.truetype(name,size)
        except OSError:
            pass
    raise OSError('Install DejaVu Sans Bold')


def label(d,y,s,size,col=WHITE,display=True):
    font=face(size,display)
    if font.getlength(s)>970:
        font=face(int(970*size/font.getlength(s)),display)
    d.text((CX,y),s,font=font,anchor='mm',fill=col)


@lru_cache(None)
def stage():
    sky=Image.new('RGB',(135,240))
    for y in range(240):
        for x in range(135):
            r=math.hypot(x-68,y-109)
            a=math.exp(-(r/64)**2)
            b=math.exp(-((x-25)/49)**2-((y-88)/89)**2)
            sky.putpixel((x,y),(int(5+17*a+9*b),int(7+7*a+4*b),int(23+34*a+31*b)))
    sky=sky.resize(SIZE)
    d=ImageDraw.Draw(sky,'RGBA')
    rng=random.Random(73)
    for _ in range(1350):
        x,y=rng.randrange(1080),rng.randrange(1920)
        r=rng.choices([.6,1,1.5,2.4],[8,5,2,1])[0]
        d.ellipse(circle(x,y,r),(200,221,255,rng.randrange(25,145)))
    for i in range(120):
        a=i*math.tau/120
        d.line([(CX+r*math.cos(a),CY+r*math.sin(a)) for r in (507,523 if i%5==0 else 513)],
               (170,197,255,90 if i%5==0 else 48),3)
    return sky


def key_layout():
    keys={}
    x=90
    for note in range(60,85):
        black=note%12 in (1,3,6,8,10)
        if black:
            keys[note]=(x-18,1505,x+18,1627,True)
        else:
            keys[note]=(x+2,1505,x+58,1703,False)
            x+=60
    return keys


KEYS=key_layout()


def keyboard(d,recent,colors):
    d.rounded_rectangle((76,1491,1004,1717),28,'#151834',outline='#393e66',width=3)
    for dark in (False,True):
        for note,(x,y,u,v,black) in KEYS.items():
            if dark!=black:
                continue
            active=next(((t,colors[e['ring']]) for t,e in reversed(recent)
                         if e['note']==note and t<21),None)
            base='#101229' if dark else '#d9e3fe'
            d.rounded_rectangle((x,y,u,v),9,'#060819' if dark else '#7885b7')
            if active:
                t,col=active
                d.rounded_rectangle((x,y+5,u,v-3),8,col)
                d.ellipse(circle((x+u)/2,v-22,6),WHITE)
                d.line(((x+u)/2,y-14,(x+u)/2,y-45+t),rgb(col,225-10*t),6)
            else:
                d.rounded_rectangle((x,y,u,v-9),8,base)
                if dark:
                    d.line((x+6,y+6,x+6,v-22),'#424568',3)


def render(cfg,events,gates,heading,f):
    im=stage().copy()
    d=ImageDraw.Draw(im,'RGBA')
    colors=[r['color'] for r in cfg['rings']]
    cleared=sum(f>=end for _,_,end in gates)
    remaining=len(colors)-cleared
    current=colors[min(cleared,3)]
    elapsed=f-events[-1]['frame']
    recent=[(f-e['frame'],e) for e in events if 0<=f-e['frame']<64]
    label(d,140,'O R B I T    /    0 1',36,current,False)
    label(d,242,'CAN IT ESCAPE?' if remaining else 'IT ESCAPED!',132,WHITE if remaining else current)
    for i,col in enumerate(colors):
        x=310+i*122
        d.rounded_rectangle((x,342,x+94,359),9,col if i>=cleared else '#353453')
    for i,(phase,speed,end) in enumerate(gates):
        r=RADII[i]
        col=colors[i]
        a=math.degrees(phase+speed*f)
        half=cfg['opening_degrees']/2
        if f>=end:
            age=f-end
            if age<59:
                # The broken rim disperses, leaving an unobstructed path.
                for j in range(154):
                    theta=math.radians(a+half+j*(360-2*half)/154)
                    rad=r+age*(1.9+math.sin(j*12.3)*2.6)
                    x=CX+rad*math.cos(theta)
                    y=CY+rad*math.sin(theta)+age*age*.045
                    if 376<y<1460:
                        d.ellipse(circle(x,y,1+(j%6)*(1-age/59)),rgb(col,232*(1-age/59)))
            continue
        for width,opacity in [(54,8),(36,14),(24,30),(16,70),(11,245),(3,230)]:
            d.arc(circle(CX,CY,r+width/2),a+half,a+360-half,
                  rgb(WHITE if width==3 else col,opacity),width)
        for side in (-1,1):
            t=math.radians(a+side*half)
            x,y=CX+r*math.cos(t),CY+r*math.sin(t)
            d.ellipse(circle(x,y,12),col)
            d.ellipse(circle(x,y,6),WHITE)
    for age,e in recent:
        col=colors[e['ring']]
        x,y=e['end']
        x+=CX
        y+=CY
        if age<22:
            d.ellipse(circle(x,y,age*3+12),outline=rgb(col,205-9*age),width=4)
            for k in range(10):
                a=k*2.4+e['note']
                r=age*(3+k%6)
                d.ellipse(circle(x+r*math.cos(a),y+r*math.sin(a),4),rgb(col,240-11*age))
    if elapsed<32:
        prev=None
        for i in range(42,0,-1):
            t=f-i*.48
            if t<0:
                continue
            x,y=position(events,heading,t)
            radius=1+(42-i)*.44
            ink=rgb(current,round(155*(1-i/43)))
            if prev:
                d.line((prev,(CX+x,CY+y)),ink,round(radius*2))
            d.ellipse(circle(CX+x,CY+y,radius),ink)
            prev=(CX+x,CY+y)
        x,y=position(events,heading,f)
        for radius,alpha in [(63,11),(49,20),(37,58),(28,120),(BALL,255)]:
            d.ellipse(circle(CX+x,CY+y,radius),rgb(current,alpha))
        d.ellipse(circle(CX+x,CY+y,15),WHITE)
    if elapsed>=12:
        for j in range(80):
            theta=j*math.tau/80
            radius=228+18*math.sin(j*.55+f*.08)
            d.line([(CX+r*math.cos(theta),CY+r*math.sin(theta)) for r in (187,radius)],colors[j//20],8)
        label(d,820,str(len(events)),145)
        label(d,957,'NOTES',47,current,False)
    keyboard(d,recent,colors)
    label(d,1786,(f'{remaining} RING'+('S' if remaining!=1 else '')+' LEFT') if remaining
          else 'ALL RINGS CLEARED',42,current,False)
    return im
