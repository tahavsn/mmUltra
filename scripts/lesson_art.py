"""Station illustrations and reusable animated explanation layouts."""
import bisect
import math
import random
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
from lesson_timeline import FPS,groups

INK='#101831'
NIGHT='#090f23'
GOLD='#ffcb59'
CREAM='#fff8e4'
ICE='#88dcff'
CORAL='#ff7158'
W=1080
H=1920


@lru_cache(None)
def font(size,bold=True):
    names=['/System/Library/Fonts/Supplemental/Arial Bold.ttf','DejaVuSans-Bold.ttf']
    if not bold:
        names=['/System/Library/Fonts/Supplemental/Georgia Italic.ttf','DejaVuSerif-Italic.ttf']+names
    for name in names:
        try:
            return ImageFont.truetype(name,size)
        except OSError:
            pass
    raise OSError('Install DejaVu Sans Bold')


def label(d,x,y,s,size,col=CREAM,limit=935,bold=True):
    face=font(size,bold)
    if face.getlength(s)>limit:
        face=font(max(1,int(size*limit/face.getlength(s))),bold)
    d.text((x,y),s,font=face,fill=col,anchor='mm')


def ease(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)


def disc(x,y,r):
    return x-r,y-r,x+r,y+r


@lru_cache(None)
def backdrop():
    im=Image.new('RGB',(W,H),NIGHT)
    d=ImageDraw.Draw(im)
    keys=[(160,(9,15,35)),(585,(26,49,100)),(910,(117,91,158)),(1085,(252,156,111)),(1380,(9,15,35))]
    for (a,c),(b,h) in zip(keys,keys[1:]):
        for y in range(a,b):
            d.line((0,y,W,y),tuple(round(i+(j-i)*(y-a)/(b-a)) for i,j in zip(c,h)))
    rng=random.Random(920)
    for _ in range(330):
        x,y=rng.randrange(W),rng.randrange(265,955)
        d.ellipse(disc(x,y,rng.choice([1,1,1,2])),rng.choice(['#758aba','#344977','#a4accf']))
    d.ellipse(disc(941,420,59),CREAM)
    d.ellipse(disc(920,400,55),'#142447')
    for layer,col in enumerate(['#414574','#272f59','#111d3a']):
        x=-20
        while x<W:
            w=rng.randint(53,114)
            y=rng.randint(811+layer*72,1025+layer*63)
            d.rectangle((x,y,x+w,1250),col)
            if rng.random()<.3:
                d.line((x+w/2,y,x+w/2,y-64),col,6)
                d.ellipse(disc(x+w/2,y-64,4),CORAL)
            for a in range(x+10,x+w-9,19):
                for b in range(y+16,1180,29):
                    if rng.random()<.46:
                        d.rectangle((a,b,a+7,b+13),rng.choice(['#fccc89','#8596c2','#f9995f']))
            x+=w+4
    for y in (1198,1247):
        d.rectangle((0,y,W,y+9),'#8094ac')
    d.rectangle((0,1260,W,1365),'#202d4d')
    for x in range(0,W,62):
        d.rectangle((x,1265,x+50,1278),GOLD)
    for y in range(1280,1390):
        c=tuple(round(a+(b-a)*(y-1280)/110) for a,b in zip((32,45,77),(9,15,35)))
        d.line((0,y,W,y),c)
    return im


def train(d,x,door):
    y=934
    for n in range(4):
        a=x-795*n
        for p in (112,640):
            d.ellipse(disc(a+p,y+228,41),'#080e20')
            d.ellipse(disc(a+p,y+228,17),'#4a6083')
        d.rounded_rectangle((a,y,a+777,y+239),37,CREAM)
        d.rounded_rectangle((a+5,y+29,a+772,y+143),18,'#20416c')
        for p in [20,134,504,618]:
            d.rounded_rectangle((a+p,y+43,a+p+99,y+126),9,'#ffce87')
            d.polygon([(a+p+3,y+48),(a+p+39,y+48),(a+p+92,y+121),(a+p+65,y+121)],'#ffe1a3')
        d.rectangle((a,y+177,a+776,y+207),CORAL)
        d.rectangle((a+273,y+23,a+485,y+231),'#192640')
        for j in [0,1]:
            left=a+275+j*104+(2*j-1)*door*88
            d.rounded_rectangle((left,y+26,left+101,y+231),7,'#8db6cd')
            d.rounded_rectangle((left+12,y+43,left+89,y+132),7,'#355579')
            d.rectangle((left,y+177,left+101,y+207),CORAL)
        if n==0:
            d.ellipse(disc(a+748,y+165,14),GOLD)


def coffee(d,x,y,s,t):
    def pts(a):
        return [(x+u*s,y+v*s) for u,v in a]
    for k in (-1,0,1):
        smoke=[(x+s*(k*34+9*math.sin(j*.24+t*4+k)),y-s*(101+j*2.3)) for j in range(36)]
        d.line(smoke,'#ffe7c0',max(2,round(6*s)),joint='curve')
    d.polygon(pts([(-85,-62),(85,-62),(62,120),(-62,120)]),CREAM)
    d.polygon(pts([(-80,-29),(80,-29),(69,68),(-69,68)]),'#cf6341')
    d.ellipse(disc(x,y+17*s,32*s),GOLD)
    d.line(pts([(-9,33),(10,1)]),'#9d402e',round(6*s))
    d.rounded_rectangle((x-99*s,y-84*s,x+99*s,y-55*s),round(9*s),'#332640')
    d.rounded_rectangle((x-84*s,y-97*s,x+84*s,y-74*s),round(7*s),'#634156')


def clock(d,x,y,r,t):
    d.ellipse(disc(x,y+9,r+9),INK)
    d.ellipse(disc(x,y,r),CREAM,outline=GOLD,width=max(4,round(r*.06)))
    for i in range(60):
        a=math.tau*i/60
        def at(length):
            return x+length*r*math.sin(a),y-length*r*math.cos(a)
        d.line([at(.88),at(.73 if i%5==0 else .82)],INK,5 if i%5==0 else 2)
    for f,length,col,w in [(0.92,.52,INK,12),(.965+t/1800,.66,INK,9),(t/60,.78,CORAL,5)]:
        a=f*math.tau
        d.line((x,y,x+length*r*math.sin(a),y-length*r*math.cos(a)),col,w)
    d.ellipse(disc(x,y,10),CORAL)


def captions(d,scene,local):
    active=max(0,bisect.bisect_right(scene['starts'],local)-1)
    a,b=next((a,b) for a,b in groups(scene) if a<=active<b)
    words=scene['words'][a:b]
    size=76
    while font(size).getlength(' '.join(words))>936:
        size-=1
    face=font(size)
    x=(W-face.getlength(' '.join(words)))/2
    for i,w in enumerate(words,a):
        d.text((x,1510),w,font=face,anchor='lm',fill=GOLD if i==active else CREAM)
        x+=face.getlength(w+' ')


def draw(cfg,scenes,index,f,lang):
    s=scenes[index]
    if s['kind'].startswith('jump_'):
        from jump_art import draw_jump
        return draw_jump(cfg,scenes,index,f,lang)
    local=f-s['start']
    t=local/FPS
    p=local/(s['end']-s['start'])
    kind=s['kind']
    de=lang=='de'
    im=backdrop().copy()
    d=ImageDraw.Draw(im)
    # Chapter markers stay in the same position in both languages.
    label(d,540,145,cfg['tag']+'    /    '+str(index+1).zfill(2),36,ICE)
    label(d,540,277,s['label'],111,CREAM,925,False)
    def cue(en,german,fallback):
        token=german if de else en
        for word,start in zip(s['words'],s['starts']):
            if word.strip(',.!?').lower()==token:
                return ease((local-start+4)/13)
        return ease((p-fallback)*7)
    if kind=='station':
        label(d,540,674,cfg['title'],112,GOLD)
        train(d,145-530*(1-ease(p)),1)
    elif kind=='order':
        train(d,154+3400*cue('last','verpasste',.65),1-ease(p*3))
        entries=['Kaffee','Bahnsteig','Zu spät'] if de else ['Coffee','Platform','Too late']
        progress=[1,cue('got','ging',.32),cue('last','verpasste',.65)]
        d.line((215,644,865,644),'#647dae',7)
        for j,(word,v) in enumerate(zip(entries,progress)):
            x=215+j*325
            if j:
                d.line((x-325,644,x-325+325*v,644),GOLD,8)
            d.ellipse(disc(x,644,59),INK,outline=GOLD if v else '#647dae',width=6)
            label(d,x,644,str(j+1),52,GOLD if v else '#8999be')
            if v:
                label(d,x,769+round((1-v)*25),word,51,CREAM,295)
    elif kind=='closing':
        v=cue('order','reihenfolge',.76)
        train(d,160+3400*(1-ease((p-.38)*2)),ease((p-.66)*4))
        for j in range(2):
            x=590-j*142-round(35*math.sin(t*5))
            d.polygon([(x+115,548),(x-22,655),(x+115,762)],GOLD if v<1 else ICE)
    elif kind in ('clock','race'):
        seconds=(120 if kind=='clock' else 120-int((scenes[index-1]['end']-scenes[index-1]['start'])/FPS))-int(t)
        if kind=='clock':
            clock(d,296,684,175,t)
            label(d,722,650,f'{seconds//60:02}:{seconds%60:02}',127,GOLD,450)
            label(d,722,755,'bis zur Abfahrt' if de else 'to departure',43,CREAM,420)
            train(d,154,1)
            if cue('mia','mia',.56):
                coffee(d,847,1140,1.26*cue('mia','mia',.56),t)
        else:
            label(d,540,558,'Schafft sie es?' if de else 'Will she make it?',86,GOLD)
            train(d,154,1)
            coffee(d,540,957,1.9,t)
            d.rounded_rectangle((346,1222,734,1338),25,INK,outline=GOLD,width=4)
            label(d,540,1275,f'{seconds//60:02}:{seconds%60:02}',78,GOLD)
    elif kind=='split':
        train(d,154,1)
        for j,(a,b) in enumerate([('Einsatz','Letzter Zug'),('Zeitlimit','2 Minuten')] if de else
                                  [('Stakes','Last train'),('Deadline','2 minutes')]):
            v=1 if not j else cue('two','zwei',.52)
            if v:
                x=299+482*j
                y=668+round(90*(1-v))
                d.rounded_rectangle((x-216,y-134,x+216,y+134),34,INK,outline=ICE if not j else GOLD,width=4)
                label(d,x,y-50,a.upper(),38,ICE if not j else GOLD)
                label(d,x,y+34,b,62,CREAM,388)
    elif kind=='depart':
        v=cue('close','schließen',.5)
        train(d,154+round(3400*ease((p-.6)/.4)),1-v)
        coffee(d,325,1160,1.5,t)
        if v:
            label(d,540,665,'Zu spät.' if de else 'Too late.',123,GOLD)
    elif kind=='formula':
        rows=(['Was steht auf dem Spiel?','Wie viel Zeit bleibt?','Wie geht es aus?'] if de else
              ['What’s at stake?','How long is left?','How does it end?'])
        for j,(msg,v) in enumerate(zip(rows,[1,cue('tell','zeig',.34),cue('then','dann',.67)])):
            if v:
                y=573+225*j+round(40*(1-v))
                d.rounded_rectangle((105,y-89,975,y+89),34,INK,outline=ICE,width=3)
                label(d,206,y,str(j+1),74,GOLD)
                label(d,600,y,msg,56,CREAM,675)
    elif kind in ('compare','steps'):
        items=cfg['layouts'][str(index+1)]
        if kind=='compare':
            if len(items)!=2:
                raise ValueError('Compare uses two pairs of headings and values')
            for j,(title,value) in enumerate(items):
                v=ease((p-.37*j)*6)
                if v:
                    x=299+482*j
                    y=760+round(120*(1-v))
                    d.rounded_rectangle((x-217,y-179,x+217,y+179),36,INK,outline=ICE if j==0 else GOLD,width=4)
                    label(d,x,y-70,title,48,ICE if j==0 else GOLD,390)
                    label(d,x,y+39,value,86,CREAM,390)
        else:
            if not 1<=len(items)<=4:
                raise ValueError('Steps uses one to four rows')
            for j,msg in enumerate(items):
                v=ease((p-.8*j/len(items))*7)
                if v:
                    y=546+200*j+round(55*(1-v))
                    d.rounded_rectangle((82,y-85,998,y+85),32,INK,outline=ICE,width=3)
                    label(d,178,y,str(j+1),67,GOLD)
                    label(d,600,y,msg,53,CREAM,715)
    else:
        raise ValueError(f'Unknown layout {kind}')
    captions(d,s,local)
    for j in range(len(scenes)):
        dx=888/len(scenes)
        x=96+j*dx
        d.rounded_rectangle((x,1665,x+dx-10,1675),5,'#344368')
        if j<=index:
            d.rounded_rectangle((x,1665,x+(dx-10)*(1 if j<index else p),1675),5,GOLD)
    return im
