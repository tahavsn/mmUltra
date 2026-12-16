"""Original animal medallions drawn at 4x resolution."""
from functools import lru_cache
from PIL import Image, ImageDraw

COLORS = {'FOX':'#ff8433','PANDA':'#f1f3ff','FROG':'#84ed45','OWL':'#ffcc39',
          'TIGER':'#ff5257','BUNNY':'#ff92d2','BAT':'#ac84ff','SHARK':'#49dfff'}
INK, WHITE = '#10142e', '#fffbed'


@lru_cache(None)
def artwork(name):
    im = Image.new('RGBA',(480,480))
    d = ImageDraw.Draw(im)
    c = COLORS[name]
    def oval(x,y,w,h,color):
        d.ellipse((4*(x-w),4*(y-h),4*(x+w),4*(y+h)),color)
    def poly(points,color):
        d.polygon([(x*4,y*4) for x,y in points],color)
    oval(60,60,59,59,INK)
    oval(60,60,56,56,c)
    oval(60,60,51,51,INK)
    oval(60,60,48,48,'#23294a')
    for s in [-1,1]:
        def side(points,color):
            poly([(60+s*x,y) for x,y in points],color)
        x = 60+19*s
        if name in ('FOX','BAT','OWL'):
            side([(6,42),(36,20),(35,65)],c)
            side([(16,45),(32,30),(30,51)],INK)
        if name in ('PANDA','TIGER'):
            oval(60+27*s,39,16,16,c)
            oval(60+27*s,39,10,10,INK)
        if name=='BUNNY':
            oval(x,39,12,25,c)
            oval(x,37,6,16,'#ffe9eb')
    if name=='SHARK':
        poly([(45,41),(46,16),(70,33),(92,50),(77,62)],c)
        poly([(16,78),(60,44),(104,78)],c)
    oval(60,65,37,32,c)
    if name=='FOX':
        poly([(17,63),(60,76),(103,63),(60,99)],WHITE)
    if name=='TIGER':
        for s in [-1,1]:
            for y in (61,72):
                side([(36,y-4),(22,y+3),(36,y+6)],INK)
        poly([(52,33),(68,33),(60,53)],INK)
    if name=='FROG':
        oval(60,76,37,19,'#d5ff78')
        d.arc((160,208,320,332),12,168,INK,12)
    if name=='SHARK':
        oval(60,79,31,16,WHITE)
        poly([(34,74),(86,74),(72,89),(48,89)],INK)
        for x in range(44,81,10):
            poly([(x-5,73),(x+5,73),(x,80)],WHITE)
    for s in [-1,1]:
        x = 60+17*s
        y = 60
        if name=='PANDA':
            oval(x,y,13,16,INK)
        if name=='FROG':
            y=46
            oval(x,y,18,18,c)
        if name in ('OWL','FROG'):
            oval(x,y,15,16,WHITE)
        oval(x,y,8,10,INK)
        oval(x-2,y-4,2.8,3,WHITE)
        if name in ('BUNNY','BAT'):
            oval(x+7*s,73,6,3,'#ff4979')
    if name=='OWL':
        poly([(52,73),(68,73),(60,87)],'#ef5717')
    elif name=='BAT':
        oval(60,79,13,9,INK)
        for x in (53,67):
            poly([(x-3,74),(x+3,74),(x,83)],WHITE)
    elif name not in ('SHARK','FROG'):
        if name!='FOX':
            oval(60,80,17,12,WHITE)
        poly([(51,73),(69,73),(60,82)],INK)
        d.arc((216,296,264,344),0,180,INK,8)
    return im


@lru_cache(128)
def badge(name,size):
    return artwork(name).resize((size,size),Image.Resampling.LANCZOS)
