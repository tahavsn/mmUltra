"""Original winter illustration for the slicing puzzle."""
import random
from pathlib import Path
from PIL import Image, ImageDraw

im = Image.new("RGB",(1200,1200))
d = ImageDraw.Draw(im)
rng = random.Random(12)
for y in range(1200):
    t = y/1200
    d.line((0,y,1200,y),tuple(round(a+t*(b-a)) for a,b in zip((22,144,177),(201,244,227))))
for i in range(130):
    x,y,r = rng.randrange(1200),rng.randrange(1050),rng.randrange(3,14)
    d.ellipse((x-r,y-r,x+r,y+r),'#d0f8f6')
d.ellipse((-600,902,1700,1700),'#ecfffd')
d.ellipse((150,1000,1060,1120),'#a2d4e5')
navy = '#112139'
for x in [423,777]:
    d.ellipse((x-136,922,x+136,1086),'#ed7924')
    d.ellipse((x-123,924,x+121,1063),'#ffb02d')
for flip in [False,True]:
    pts = [(347,521),(214,575),(140,664),(77,806),(77,857),(102,874),(186,842),(365,708)]
    d.polygon([(1200-x if flip else x,y) for x,y in pts],navy)
d.rounded_rectangle((241,206,959,1039),318,navy)
d.ellipse((309,447,891,1029),'#cee7ea')
d.ellipse((319,460,865,991),'#fff9e9')
d.ellipse((215,105,985,811),navy)
for x in [474,726]:
    d.ellipse((x-184,270,x+184,708),'#fff9e9')
    d.ellipse((x-74,392,x+44,523),navy)
    d.ellipse((x-44,410,x-4,452),'white')
    d.ellipse((x+1,466,x+19,484),'#a4d5e0')
for x in [370,830]:
    d.ellipse((x-50,531,x+51,583),'#ff9991')
d.polygon([(509,555),(600,512),(691,555),(600,637)],'#f07718')
d.polygon([(509,555),(600,506),(691,555),(600,579)],'#ffbf32')
d.rounded_rectangle((703,701,838,975),43,'#c92635')
for y in [803,870,937]:
    d.rectangle((703,y,838,y+23),'#ffc04a')
for x in range(712,837,26):
    d.rounded_rectangle((x,956,x+13,993),5,'#bf1d39')
d.rounded_rectangle((249,658,951,782),62,'#ce233e')
d.rounded_rectangle((251,653,949,756),51,'#ff4539')
for x in [339,496,653,810]:
    d.polygon([(x,653),(x+50,653),(x+24,756),(x-26,756)],'#ffcb54')
im.save(Path(__file__).resolve().parents[1]/'puzzles/penguin.png')
