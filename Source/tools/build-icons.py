"""Original small geometric map symbols, rendered to uncompressed 32-bit TGA.
Native WoW atlases are preferred at runtime. No third-party artwork is copied.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'RealMapForever/Media';OUT.mkdir(exist_ok=True)
S=4
def make(name):
    im=Image.new('RGBA',(64*S,64*S));d=ImageDraw.Draw(im)
    dark='#18232d';gold='#f7ca6c';blue='#74c8f1';white='#eee7cd';purple='#bd8cff'
    def polygon(points,fill,outline=dark,width=3):
        p=[(x*S,y*S)for x,y in points];d.polygon(p,fill=fill)
        if outline:d.line(p+[p[0]],fill=outline,width=width*S,joint='curve')
    def ellipse(box,fill,outline=dark,width=3):d.ellipse(tuple(int(x*S)for x in box),fill=fill,outline=outline,width=width*S)
    def rect(box,fill,outline=dark,width=3):d.rounded_rectangle(tuple(int(x*S)for x in box),radius=3*S,fill=fill,outline=outline,width=width*S)
    def line(points,fill,width=3):d.line([(x*S,y*S)for x,y in points],fill=fill,width=width*S,joint='curve')
    if name in ('zeppelin','airship'):
        polygon([(12,20),(3,12),(5,33),(14,31)],gold)
        ellipse((9,8,61,37),gold if name=='zeppelin' else blue)
        line([(19,29),(52,29)],'#ae7c33',2);line([(23,36),(27,46),(43,46),(47,36)],dark,3)
        polygon([(23,44),(49,44),(43,53),(28,53)],'#9b6037')
        if name=='airship':polygon([(36,12),(36,37),(22,37)],white)
    elif name=='boat':
        polygon([(5,39),(59,39),(48,54),(17,54)],gold)
        line([(31,8),(31,40)],dark,4)
        polygon([(28,12),(28,35),(9,35)],white);polygon([(35,15),(54,35),(35,35)],blue)
        line([(7,58),(17,55),(28,58),(39,55),(52,58)],blue,3)
    elif name=='tram':
        rect((12,8,52,49),gold);rect((18,14,46,31),blue,outline=dark,width=2)
        line([(32,15),(32,31)],dark,2);ellipse((17,36,25,44),white,width=1);ellipse((39,36,47,44),white,width=1)
        line([(19,49),(11,60)],white,4);line([(45,49),(53,60)],white,4);line([(17,55),(47,55)],dark,3)
    elif name=='portal':
        ellipse((9,4,55,60),purple);ellipse((17,12,47,52),'#283769',outline=gold,width=2)
        line([(35,18),(25,21),(22,33),(28,42),(38,39),(40,30),(33,26)],blue,3)
    elif name=='lift':
        rect((4,6,60,59),'#24343c',outline=gold,width=2)
        polygon([(11,27),(22,12),(33,27),(26,27),(26,43),(18,43),(18,27)],blue,outline=None)
        polygon([(33,37),(44,52),(55,37),(48,37),(48,21),(40,21),(40,37)],gold,outline=None)
        line([(10,53),(29,53)],white,3)
    elif name in ('dungeon','cave'):
        polygon([(5,55),(9,24),(24,8),(40,8),(56,24),(60,55)],'#aaa088' if name=='dungeon' else '#a47c53')
        polygon([(18,55),(19,29),(27,20),(37,20),(45,29),(46,55)],'#152027')
        if name=='dungeon':
            for x in (25,32,39):line([(x,27),(x,53)],gold,3)
        else:polygon([(18,51),(24,43),(29,51)],blue,outline=None)
    elif name=='pin':
        polygon([(18,30),(46,30),(32,60)],blue);ellipse((13,4,51,42),blue);ellipse((25,15,39,29),dark,outline=white,width=2)
    elif name=='stairs':
        polygon([(5,56),(5,44),(17,44),(17,32),(29,32),(29,20),(41,20),(41,8),(57,8),(57,56)],blue)
        line([(10,37),(33,11),(25,11),(33,11),(33,20)],gold,4)
    elif name=='flight':
        polygon([(31,29),(5,14),(7,31),(16,38),(4,35),(15,46),(29,44),(32,58),(36,44),(49,46),(60,35),(48,38),(57,31),(59,14),(34,29)],gold)
        ellipse((25,19,39,35),white,width=2)
    elif name=='rare':
        polygon([(32,4),(39,24),(60,32),(39,40),(32,60),(25,40),(4,32),(25,24)],purple)
        ellipse((25,25,39,39),gold,width=2)
    im=im.resize((64,64),Image.Resampling.LANCZOS);im.save(OUT/(name+'.tga'),compression=None)
    return im
names=('flight','boat','zeppelin','airship','tram','portal','lift','dungeon','cave','pin','stairs','rare')
for name in names:
    make(name)
# A north-facing player locator with a separate soft gold halo.
shape=[(32,7),(55,32),(41,32),(41,55),(23,55),(23,32),(9,32)]
mask=Image.new('L',(64*S,64*S));md=ImageDraw.Draw(mask)
md.polygon([(x*S,y*S)for x,y in shape],fill=255)
halo=mask.filter(ImageFilter.GaussianBlur(5*S))
glow=Image.new('RGBA',mask.size,(255,185,35,0));glow.putalpha(halo)
glow=glow.resize((64,64),Image.Resampling.LANCZOS);glow.save(OUT/'player-edge-glow.tga',compression=None)
arrow=Image.new('RGBA',mask.size);ad=ImageDraw.Draw(arrow)
points=[(x*S,y*S)for x,y in shape]
ad.polygon(points,fill='#ffdf78');ad.line(points+[points[0]],fill='#5e3908',width=2*S,joint='curve')
ad.line([(32*S,15*S),(32*S,48*S)],fill='#fff3bd',width=3*S)
arrow=arrow.resize((64,64),Image.Resampling.LANCZOS);arrow.save(OUT/'player-edge-arrow.tga',compression=None)
ring=Image.new('L',(64*S,64*S));rd=ImageDraw.Draw(ring)
rd.ellipse((12*S,12*S,52*S,52*S),outline=255,width=8*S)
ring=ring.filter(ImageFilter.GaussianBlur(4*S))
gold=Image.new('RGBA',ring.size,(255,190,35,0));gold.putalpha(ring)
gold.resize((64,64),Image.Resampling.LANCZOS).save(OUT/'player-glow.tga',compression=None)
print('Generated 12 original map symbols plus the player edge arrow and gold glow.')
