"""Draw the woodland and ocean episodes from original shapes."""
import math
import random
from pathlib import Path
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / 'puzzles'
INK = '#231931'
CREAM = '#fff3ce'


def sky(top, bottom):
    im = Image.new('RGB', (1200, 1200))
    draw = ImageDraw.Draw(im)
    for y in range(1200):
        draw.line((0, y, 1200, y), tuple(round(a+(b-a)*y/1199) for a,b in zip(top,bottom)))
    return im, draw


def eye(d,x,y):
    d.ellipse((x-55,y-72,x+55,y+72),INK)
    d.ellipse((x-30,y-51,x+8,y-13),'white')
    d.ellipse((x+10,y+20,x+29,y+39),'#9484ae')


def fox():
    im,d = sky((25,108,102),(169,219,127))
    d.ellipse((799,63,1111,375),'#ffdf84')
    for x,y in [(60,310),(1100,355),(166,572),(1019,680),(10,780)]:
        for i in range(4):
            w = 115+34*i
            d.polygon([(x,y+115*i),(x-w,y+260+115*i),(x+w,y+260+115*i)],'#277367')
    d.ellipse((-540,920,1730,1400),'#184f50')
    d.ellipse((209,992,994,1141),'#123b40')
    red,orange = '#c23d20','#ff7126'
    # Curled tail with a cream tip.
    d.ellipse((636,611,1111,1081),red)
    d.ellipse((695,657,1105,1021),orange)
    d.polygon([(850,726),(895,577),(1069,511),(1110,808),(1040,773),
               (1028,838),(943,756),(920,815)],CREAM)
    d.rounded_rectangle((267,560,879,1078),242,red)
    d.ellipse((365,660,770,1064),CREAM)
    for x in [393,739]:
        d.rounded_rectangle((x-83,922,x+83,1090),68,INK)
    for sign in [-1,1]:
        def patch(points,color):
            d.polygon([(565+sign*x,y) for x,y in points],color)
        patch([(108,310),(397,81),(429,522)],INK)
        patch([(112,346),(371,182),(419,528)],orange)
        patch([(210,370),(353,241),(370,440)],'#6a2931')
    d.ellipse((164,244,966,838),orange)
    for sign in [-1,1]:
        patch([(10,618),(248,398),(452,616),(393,627),(456,692),
               (315,738),(251,783),(0,875),(0,625)],orange)
        patch([(0,704),(166,566),(434,635),(377,653),(435,687),
               (320,736),(262,784),(0,877),(-4,705)],CREAM)
        eye(d,565+sign*175,559)
        x = 565+sign*275
        d.ellipse((x-46,650,x+46,688),'#ff9478')
    d.ellipse((478,656,653,815),CREAM)
    d.arc((498,703,565,777),0,160,INK,9)
    d.arc((565,703,632,777),20,180,INK,9)
    d.rounded_rectangle((493,654,637,731),39,INK)
    d.ellipse((515,667,552,683),'#79607b')
    im.save(OUT/'fox.png')


def octopus():
    im,d = sky((16,56,124),(23,207,197))
    rng = random.Random(39)
    for _ in range(36):
        x,y,r = rng.randrange(1200),rng.randrange(1000),rng.randrange(8,41)
        d.ellipse((x-r,y-r,x+r,y+r),outline='#69e5e3',width=4)
        d.ellipse((x-r//2,y-r//2,x,y),'#cefafa')
    d.ellipse((-425,1012,1750,1390),'#faCE88')
    d.ellipse((185,1008,1020,1124),'#d29060')
    for x in [36,1110]:
        for dx in [-52,23,71]:
            pts = [(x+dx+28*math.sin(i/9+dx),1092-i*5) for i in range(45)]
            d.line(pts,'#10867d',34)
    # Four pairs of curling arms. Overlap the roots under the mantle.
    pink,dark = '#fc639b','#af3579'
    for k in range(4):
        for side in (-1,1):
            points=[]
            for j in range(101):
                t = j/100
                x = 600+side*((215-k*52)+(304-k*72)*t)
                y = 602+k*30+math.sin(t*math.pi*.84)*(183+66*k)-96*t
                points.append((x,y))
            for color,dy in [(dark,34),(pink,0)]:
                for j,(x,y) in enumerate(points):
                    r = 96-.55*j
                    d.ellipse((x-r,y+dy-r,x+r,y+dy+r),color)
            for x,y in points[60:100:18]:
                d.ellipse((x-17,y+40,x+17,y+74),'#ffd7bc')
    d.ellipse((206,112,994,852),dark)
    d.ellipse((206,98,994,810),pink)
    d.arc((275,168,786,663),204,270,'#ffb8bf',44)
    for x,y,r in [(794,265,50),(859,352,29),(726,323,25)]:
        d.ellipse((x-r,y-r,x+r,y+r),'#dd417f')
    for x in (428,772):
        eye(d,x,508)
        d.ellipse((x-71,602,x+71,660),'#ec3476')
    d.chord((517,518,683,696),0,180,INK)
    d.chord((552,608,648,679),0,180,'#ff9288')
    im.save(OUT/'octopus.png')


if __name__ == '__main__':
    fox()
    octopus()
