"""Draw the pilot illustration at double resolution."""
from math import sin, cos, pi
from pathlib import Path
from PIL import Image, ImageDraw

im = Image.new("RGB", (1200, 1200))
d = ImageDraw.Draw(im)
for y in range(1200):
    t = min(y / 960, 1)
    d.line((0, y, 1200, y), tuple(round(a + t*(b-a)) for a,b in
                                zip((61,81,205), (255,171,134))))
d.ellipse((775,570,1125,920), '#ffdf91')
for x,y,r in [(119,190,20),(238,350,10),(1050,210,25),(949,120,9),(130,695,12),
              (200,95,8),(1100,490,12),(860,598,9),(340,160,14)]:
    d.polygon([(x-r,y),(x-4,y-4),(x,y-r*1.6),(x+4,y-4),(x+r,y),
               (x+4,y+4),(x,y+r*1.6),(x-4,y+4)], '#fff7de')
for x,y,r in [(20,570,95),(1010,440,64),(860,830,47),(265,795,39)]:
    for dx,size in [(0,1),(1.2,.7),(2,.4),(-1,.55)]:
        a = x+dx*r
        b = size*r
        d.ellipse((a-b,y-2*b,a+b,y), '#ffe9d4')
    d.rectangle((x-1.6*r,y-.38*r,x+2.55*r,y), '#ffe9d4')
for level,color,phase in [(945,'#ad619d',0),(1010,'#71459a',1),(1100,'#412f79',2)]:
    points = [(x,level+68*sin(x/180+phase)+25*cos(x/96)) for x in range(0,1201,4)]
    d.polygon(points+[(1200,1200),(0,1200)],color)
for x in [600,560,640]:
    d.line((x,760,600+(x-600)*1.5,865),'#482440',9)
d.rounded_rectangle((535,850,665,945),24,'#602845')
d.rounded_rectangle((545,859,637,928),15,'#ed8037')
d.rounded_rectangle((521,837,679,871),13,'#ffb744')
# Curved gores follow the envelope profile, narrowing toward the basket.
def point(t, u):
    radius = 359*sin(t*pi)**.54*(1-.65*t**3)
    return (600+radius*u, 91+704*t+36*(1-u*u)*sin(t*pi))
def panel(a,b,start,end,color):
    ts = [start+(end-start)*i/240 for i in range(241)]
    d.polygon([point(t,a) for t in ts]+[point(t,b) for t in reversed(ts)],color)
for a,b,c in zip([-1,-.87,-.57,-.19,.24,.63,.90],[ -.87,-.57,-.19,.24,.63,.90,1],
                 ['#bf224b','#ff573f','#fff2c2','#ff4336','#ffdb84','#de2341','#9d2048']):
    panel(a,b,0,1,c)
d.rounded_rectangle((533,748,667,792),14,'#902448')
d.rounded_rectangle((533,748,667,762),7,'#ffb347')
im.save(Path(__file__).resolve().parents[1]/'puzzles/balloon.png')
