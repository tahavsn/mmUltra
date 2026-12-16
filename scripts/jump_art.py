"""Two reference frames of one idealized jump. Distances are in metres."""
import math
from functools import lru_cache
from PIL import Image,ImageDraw
from lesson_art import label,captions,ease,disc
from lesson_timeline import FPS,choice_frames

V=100/3.6
AIR=.6
G=9.81
BRAKE=1.5
INK='#0c2032'
YELLOW='#ffcf42'
WHITE='#fff9e6'
MINT='#5af0c1'
RED='#ff6849'
BLUE='#277fac'
SKIN='#bf673e'
LIGHT='#f09b62'


def motion(u,braking=False):
    t=min(1,max(0,u))*AIR
    x=t*V
    mark=x-(BRAKE*t*t/2 if braking else 0)
    return x,mark,G*t*(AIR-t)/2


def character(d,x,y,k,u,t):
    # Pose relative to the midpoint between the soles. Articulated knees and elbows.
    air=math.sin(math.pi*max(0,min(1,u)))
    bend=max(0,1-abs(u+.12)/.12,1-abs(u-1.10)/.10)
    sway=1.6*math.sin(3*t)
    def pt(a,b):
        return round(x+k*a),round(y+k*b)
    def poly(points,c):
        d.polygon([pt(*z) for z in points],c)
    def circle(a,b,r,c):
        d.ellipse(disc(*pt(a,b),r*k),c)
    def seg(a,b,w,c):
        d.line([pt(*a),pt(*b)],c,max(1,round(w*k)))
        for v in (a,b):
            circle(*v,w/2,c)
    hip=(-22*bend,-204+48*bend)
    for side in [1,-1]:
        pants='#14243c' if side==1 else '#23395a'
        foot=(side*(36+14*air)-10*air,-15+side*2)
        q=(hip[0]+side*13,hip[1])
        mid=((q[0]+foot[0])/2+10+48*bend+13*air,(q[1]+foot[1])/2)
        seg(q,mid,50,pants)
        seg(mid,foot,41,pants)
        if side==-1:
            seg((mid[0]-15,mid[1]),(foot[0]-13,-35),4,'#567592')
        a,b=foot
        poly([(a-24,-29),(a+11,-29),(a+24,-18),(a+46,-13),(a+48,0),(a-26,0)],'#fff3d3')
        seg((a-24,-3),(a+45,-3),6,'#16233a')
        seg((a+2,-17),(a+14,-11),6,RED)
    h=hip[1]
    dx=17*bend+sway
    def arm(side):
        shoulder=(dx+side*29,h-129)
        theta=side*(.21+1.68*air)-.76*bend
        elbow=(shoulder[0]+math.sin(theta)*76,shoulder[1]+math.cos(theta)*76)
        wrist=(elbow[0]+math.sin(theta+.63*(1-air)+side*.38*air)*67,elbow[1]+math.cos(theta+.63*(1-air)+side*.38*air)*67)
        c='#d97016' if side>0 else '#ffba22'
        seg(elbow,wrist,33,c)
        seg(shoulder,elbow,46,c)
        circle(wrist[0]+6,wrist[1]+4,16,LIGHT)
        seg((wrist[0]-3,wrist[1]-3),wrist,33,'#f68a16')
    arm(1)
    seg((dx,h-115),(hip[0],h-48),97,'#df7614')
    poly([(dx-54,h-130),(dx+49,h-132),(hip[0]+61,h+4),(hip[0]-59,h+4)],YELLOW)
    poly([(hip[0]-31,h-11),(hip[0]-15,h-56),(hip[0]+37,h-56),(hip[0]+52,h-11)],'#ffb421')
    seg((hip[0]+37,h-56),(hip[0]+52,h-17),4,'#e79419')
    seg((hip[0]-50,h+3),(hip[0]+54,h+3),15,'#ed9318')
    seg((dx-48,h-124),(dx-69,h-99),49,'#ec8417')
    # Hood, hair silhouette and face in three-quarter view.
    ax,ay=dx+5,h-205
    seg((ax,ay+26),(ax,ay+64),49,SKIN)
    circle(ax-6,ay-10,63,'#132137')
    circle(ax+10,ay,54,LIGHT)
    poly([(ax-23,ay+15),(ax+60,ay+9),(ax+49,ay+47),(ax+19,ay+55),(ax-19,ay+45)],LIGHT)
    circle(ax+60,ay+10,8,LIGHT)
    circle(ax-41,ay+10,15,LIGHT)
    circle(ax-41,ay+10,7,SKIN)
    for a,b,r in [(-40,-26,29),(-53,-52,24),(-22,-67,27),(10,-63,31),(42,-60,25),(64,-66,15)]:
        circle(ax+a,ay+b,r,'#132137')
    seg((ax-42,ay-63),(ax-16,ay-78),6,'#3b5166')
    seg((ax+21,ay-22),(ax+41,ay-25-6*air),6,INK)
    if t%2.9>.12:
        circle(ax+35,ay-4,9,WHITE)
        circle(ax+38,ay-4,6,INK)
    else:
        seg((ax+26,ay-5),(ax+41,ay-5),4,INK)
    seg((ax+31,ay+27),(ax+47,ay+24),4,'#802d21')
    seg((dx-47,h-147),(dx+38,h-147),30,'#ffb617')
    seg((dx+23,h-133),(dx+28,h-95),4,WHITE)
    arm(-1)


@lru_cache(None)
def sky():
    im=Image.new('RGB',(1080,1920),INK)
    d=ImageDraw.Draw(im)
    for y in range(310,1340):
        u=(y-310)/1030
        d.line((0,y,1080,y),tuple(round(a+(b-a)*u) for a,b in zip((86,181,228),(255,241,191))))
    d.ellipse(disc(848,574,104),'#fff2bd')
    return im


def scenery(im,distance):
    d=ImageDraw.Draw(im)
    for layer,(top,col,step) in enumerate([(822,'#75a8be',6),(950,'#487e92',17),(1108,'#255660',38)]):
        shift=distance*step
        coords=[]
        for x in range(-40,1140,10):
            z=x+shift
            coords.append((x,top+73*math.sin(z/215+layer)+39*math.sin(z/87)))
        d.polygon(coords+[(1140,1340),(-40,1340)],col)
    for i in range(-1,12):
        x=i*122-(distance*58)%122
        y=1050+50*math.sin((i+math.floor(distance*58/122))*12)
        d.rectangle((x-6,y,x+6,1330),'#184452')
        for s in range(3):
            b=y-168+s*66
            d.polygon([(x,b),(x-34-s*14,b+117),(x+34+s*14,b+117)],'#216366')
    d.rectangle((0,1177,1080,1339),'#194055')


def interior(im,u,t,brake,travel,trail=True):
    scenery(im,travel)
    d=ImageDraw.Draw(im)
    for x in [50,1030]:
        d.line((x,349,x,1200),'#153248',58)
        d.line((x-9,349,x-9,1200),'#dae3d8',7)
    d.rectangle((0,334,1080,418),'#c4ddd9')
    d.rectangle((0,369,1080,390),'#3b6470')
    for x in (167,918):
        d.line((x,390,x,492),'#183345',14)
        d.line([(x,477),(x-45,540),(x+45,540),(x,477)],'#e7652e',13,joint='curve')
    d.rectangle((0,1120,1080,1255),'#d0e0d9')
    d.rectangle((0,1120,1080,1138),'#254662')
    d.rectangle((0,1256,1080,1374),'#537588')
    for i in range(-6,7):
        d.line((540+i*138,1256,540+i*187,1374),'#35596c',3)
    for x in (-97,934):
        d.rounded_rectangle((x,918,x+234,1227),46,'#143955')
        d.rounded_rectangle((x+15,933,x+219,1160),32,'#267ea0')
        d.rounded_rectangle((x-19,1155,x+253,1214),28,'#35a5ba')
        d.rectangle((x+35,1227,x+169,1256),'#244758')
    ball,mark,h=motion(u,brake)
    scale=355
    x=540+(ball-mark)*scale
    base=1276
    d.ellipse((x-99,base-10,x+99,base+26),'#304b60')
    d.polygon([(453,1248),(608,1248),(621,1314),(435,1314)],'#162940')
    d.line((464,1310,603,1257),YELLOW,15)
    d.line((462,1257,606,1310),YELLOW,15)
    if trail:
        for i in range(1,round(max(0,min(u,1))*21)):
            a,b,z=motion(i/21,brake)
            d.ellipse(disc(541+(a-b)*scale,base-z*scale,6),WHITE)
    character(d,x,base-h*scale,1.19,u,t)


def platform(im,u,t):
    scenery(im,0)
    d=ImageDraw.Draw(im)
    a,b,h=motion(u)
    unit=49
    x=126+b*unit
    y=1048
    for n in (-1,0,1):
        left=x-493+n*996
        d.rounded_rectangle((left,825,left+989,1125),41,'#193247')
        d.rounded_rectangle((left+4,829,left+985,1087),37,'#e8f4eb')
        d.rounded_rectangle((left+18,850,left+971,1048),19,'#29546c')
        for j in range(8):
            w=left+35+j*119
            d.rounded_rectangle((w,872,w+89,961),13,'#70b5d1')
        d.rectangle((left+5,1050,left+983,1073),RED)
        for q in [133,201,791,859]:
            d.ellipse(disc(left+q,1115,32),INK)
            d.ellipse(disc(left+q,1115,12),'#7a8fa0')
    d.rectangle((0,1144,1080,1374),'#576d80')
    d.rectangle((0,1172,1080,1186),YELLOW)
    for j in range(9):
        d.rectangle((27+j*134,1199,110+j*134,1223),WHITE)
    d.line((x-21,1045,x+21,1045),YELLOW,8)
    character(d,126+a*unit,y-h*unit,.17,u,t)
    # Magnified diagram above the true-scale train for legibility.
    d.rounded_rectangle((62,407,1018,772),34,INK)
    d.line((126,686,943,686),'#598298',4)
    for j in range(41):
        q=j/40
        xx,_,hh=motion(q)
        d.ellipse(disc(126+unit*xx,686-340*hh,5),YELLOW if q<=u else '#587786')
    d.ellipse(disc(x,686-340*h,16),MINT)
    d.line((x,719,x,798),WHITE,3)


def arrow(d,x,y,w,c):
    d.line((x,y,x+w-15,y),c,11)
    d.polygon([(x+w-34,y-23),(x+w,y),(x+w-34,y+23)],c)


def draw_jump(cfg,scenes,index,f,lang):
    s=scenes[index]
    local=f-s['start']
    p=local/(s['end']-s['start'])
    t=local/FPS
    name=s['kind'][5:]
    direct=cfg.get('mode')=='explainer'
    de=lang=='de'
    im=sky().copy()
    d=ImageDraw.Draw(im)
    split=.5
    if name=='pair':
        cue=s['words'].index('Von' if de else 'From')
        split=s['starts'][cue]/(s['end']-s['start'])
    exterior=name=='track' or (name=='pair' and p>=split)
    brake=name in ['brake','end']
    if name=='hook':
        u=-.24+.74*p if direct else min(.5,-.24+.83*p)
    elif name=='pick':
        u=.5
    elif name=='land':
        u=min(1.25,.5+2.6*p)
    elif name=='speed':
        u=min(1.25,(p-.36)*2.1)
    elif name=='pair':
        phase=(p-split)/(1-split) if exterior else p/split
        u=min(1.24,(phase-.13)*1.6)
    elif name=='brake':
        u=min(.81,(p-.13)*1.55)
    elif name=='end':
        u=min(1.25,.81+1.43*p)
    else:
        u=min(1.24,(p-.12)*1.42)
    if exterior:
        platform(im,u,t)
        if name=='track':
            distance=motion(u)[0]
            m=f'{distance:.1f}'.replace('.',',' if de else '.')
            label(d,540,470,m+' m',66,YELLOW)
        label(d,540,1304,'Höhe überzeichnet' if de else 'Height exaggerated',37,WHITE)
        if name=='pair':
            label(d,540,463,'Bahnsteig' if de else 'Platform',60,YELLOW)
    else:
        travel=motion(u,brake)[1]
        if u<0:
            travel=u*V*AIR
        if name=='land':
            travel+=max(0,2.6*p-.5)*V*AIR
        if name=='end':
            travel+=max(0,1.43*p-.19)*(V-BRAKE*AIR)*AIR
        interior(im,u,1 if name in ('hook','pick') and u==.5 else t,brake,travel)
        if name in ('hook','pick','land'):
            d.rounded_rectangle((267,398,813,502),52,INK)
            if name=='land':
                prefix='' if direct else 'B  ·  '
                label(d,540,448,prefix+('Auf dem X' if de else 'On the X'),56,MINT)
            elif name=='pick':
                label(d,540,448,'A, B oder C?' if de else 'A, B or C?',56,YELLOW)
            else:
                label(d,475,448,'100 km/h',59,YELLOW)
                arrow(d,645,450,114,YELLOW)
        elif name=='speed':
            for j,(word,col) in enumerate([('Leo',YELLOW),('Zug' if de else 'Train',MINT)]):
                y=442+j*100
                d.rounded_rectangle((688,y-58,1038,y+30),15,INK)
                label(d,860,y-27,word+'   100 km/h',33,col,316)
                arrow(d,716,y+7,round(288*ease(.17+p*3)),col)
        elif brake:
            d.rounded_rectangle((265,398,815,502),24,INK)
            label(d,540,448,'Der Zug bremst' if de else 'Train braking',52,RED)
        elif name=='pair':
            d.rounded_rectangle((290,398,790,502),24,INK)
            label(d,540,448,'Im Zug' if de else 'On board',52,WHITE)
        if name=='end' and u>=1:
            arrow(d,540,1327,round(BRAKE*AIR**2/2*355),YELLOW)
            label(d,759,1324,'+27 cm',45,WHITE)
    d.rectangle((0,0,1080,330),INK)
    d.rectangle((0,1374,1080,1920),INK)
    label(d,540,121,('PHYSIK' if de else 'PHYSICS')+'    /    '+f'{index+1:02d}',39,MINT)
    label(d,540,234,s['label'],91,WHITE,950)
    captions(d,s,local)
    small=('Bremsverzögerung 1,5 m/s²' if de else 'Braking at 1.5 m/s²') if brake else (
        ('Sprungdauer 0,6 s' if de else 'Time in air  0.6 s') if name in ('pair','track') else
        ('Fahrtrichtung  →' if de else 'Direction of travel  →'))
    if name=='pick':
        choice=sum(local>=frame for frame in choice_frames(s))-1
        for j,(en,ger) in enumerate([('Behind','Dahinter'),('On it','Darauf'),('Ahead','Davor')]):
            x=222+j*318
            d.rounded_rectangle((x-138,1596,x+138,1723),23,'#285167' if choice==j else '#142e42')
            label(d,x,1632,'ABC'[j],47,YELLOW)
            label(d,x,1690,ger if de else en,37,WHITE)
    else:
        label(d,540,1647,small,39,MINT)
    d.rounded_rectangle((100,1745,980,1757),6,'#2e4654')
    d.rounded_rectangle((100,1745,100+880*(index+p)/len(scenes),1757),6,YELLOW)
    return im
