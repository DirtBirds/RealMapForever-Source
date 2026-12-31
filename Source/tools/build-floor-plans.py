"""Render two original reference diagrams in the addon's 1002 by 668 chart space.

Coordinates on the cove plan are measured from the local room extents,
stops and path bends. Shore treatment and deck widths are illustrative.
The Lower Necropolis is a wing index, not navigable wing geometry.
No game image or external texture is read. Render on Windows with Pillow.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math, random, os
OUT=Path(__file__).resolve().parents[1]/"RealMapForever"/"Media"/"FloorPlans"
S=3
def pt(p):return tuple(round(v*S) for v in p)
def path(points,color,width):
    draw.line([pt(p) for p in points],color,round(width*S),joint="curve")
def poly(points,color,edge=None,width=1):
    draw.polygon([pt(p)for p in points],color)
    if edge:path(points+[points[0]],edge,width)
def circle(x,y,r,color,edge=None,width=1):
    draw.ellipse(pt((x-r,y-r,x+r,y+r)),color,edge,width=round(width*S))
def label(x,y,caption,size,color="#f8dda5",face="georgiab"):
    font=ImageFont.truetype(str(Path(os.environ['WINDIR'])/'Fonts'/(face+'.ttf')),size*S)
    draw.text(pt((x,y)),caption,font=font,anchor='mm',fill=color,stroke_width=round(1.9*S),stroke_fill='#142024')
def start(col):
    global img,draw
    img=Image.new('RGB',pt((1002,668)),col)
    draw=ImageDraw.Draw(img)
    for x in range(21,1002,48):path([(x,0),(x,668)],'#233439',.6)
    for y in range(22,668,48):path([(0,y),(1002,y)],'#233439',.6)
def compass():
    x,y=908,105
    circle(x,y,28,None,'#af925e')
    circle(x,y,32,None,'#806a45')
    for j in range(4):
        a=j*math.pi/2
        def p(u,v):return x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a)
        poly([p(0,0),p(-7,-7),p(0,-36)],'#a27a47')
        poly([p(0,0),p(7,-7),p(0,-36)],'#efd493')
    circle(x,y,4,'#17232a','#eace8d')
    label(x,49,'N',16)
def save(name):
    OUT.mkdir(parents=True,exist_ok=True)
    img.resize((1024,1024),Image.Resampling.LANCZOS).convert("RGBA").save(OUT/(name+'.tga'))
def board(points,w):
    for mul,c in [(1.24,'#152023'),(1.12,'#dbb67a'),(1,'#92653e')]:
        path(points,c,mul*w)
    for (a,b),(x,y) in zip(points,points[1:]):
        n=math.hypot(x-a,y-b)
        ox,oy=(y-b)/n*w*.47,(a-x)/n*w*.47
        for i in range(1,int(n/6)):
            cx=a+(x-a)*i*6/n;cy=b+(y-b)*i*6/n
            path([(cx-ox,cy-oy),(cx+ox,cy+oy)],'#553a2a',1.35)
def cove():
    start('#1a292e')
    rng=random.Random(292)
    # The broad chamber and the separate foundry approach share a chart.
    coast=[(254,246),(306,200),(356,163),(347,124),(410,81),(484,57),(598,71),(652,96),(745,102),(806,170),(862,248),(823,318),(837,358),(791,428),(695,482),(648,467),(562,504),(431,485),(371,402),(313,379),(265,351)]
    for scale,c in [(1.22,'#292f30'),(1.16,'#3c3931'),(1.09,'#564837'),(1,'#8d7049'),(.964,'#295057'),(.878,'#21444c'),(.78,'#1b3944')]:
        shape=[]
        for (x,y),(a,b)in zip(coast,coast[1:]+coast[:1]):
            for i in range(4):
                shape.append((551+scale*(x+(a-x)*i/4-551)+rng.uniform(-7,7),271+scale*(y+(b-y)*i/4-271)+rng.uniform(-7,7)))
        poly(shape,c,'#182a2e',1.4)
    for i in range(175):
        x=rng.uniform(346,790);y=rng.uniform(88,450)
        if ((x-553)/261)**2+((y-273)/175)**2<.87:
            path([(x-6,y+1),(x,y),(x+5,y+1)],'#31575a',.8)
    for x,y,r in [(326,286,17),(709,380,22),(673,156,18),(394,368,14),(460,407,24),(737,243,17),(380,232,12)]:
        for i in range(8):
            cx,cy=x+r*rng.uniform(-1,1),y+r*rng.uniform(-1,1)
            circle(cx,cy,r*rng.uniform(.2,.54),'#5b5140','#332f29',2)
    poly([(67,580),(61,489),(83,451),(149,448),(183,487),(177,573),(147,597),(86,592)],'#634933','#b39666',3)
    tunnel=[(118,492),(119,418),(138,396),(195,388),(249,369),(344,322),(394,318)]
    for w,c in [(53,'#24282a'),(44,'#a2875d'),(39,'#554537'),(27,'#846a48')]:
        path(tunnel,c,w)
    for i in range(6):path([(93,470+i*7),(144,470+i*7)],'#3e332a',3)
    board([(324,333),(410,315),(431,195),(451,156),(514,121),(546,141),(556,174)],21)
    board([(613,252),(678,267)],18)
    # Distinct deck edges, masts, landing and stern. No guidance arrows.
    hull=[(554,155),(581,185),(603,220),(633,285),(628,331),(593,367),(545,370),(512,304),(506,254),(519,202)]
    poly(hull,'#362821','#122026',10)
    poly(hull,'#84512f','#d0a268',3)
    deck=[(554,171),(588,220),(622,289),(613,328),(587,354),(552,357),(522,303),(517,253),(529,207)]
    poly(deck,'#ac7846','#462e20',4)
    for i in range(20):
        y=183+i*8
        hits=[x+(u-x)*(y-t)/(v-t)for (x,t),(u,v)in zip(deck,deck[1:]+deck[:1])if min(t,v)<=y<max(t,v)]
        if len(hits)==2:path([(min(hits)+2,y),(max(hits)-2,y)],'#735032',1)
    for x,y in [(550,206),(566,266),(581,319)]:
        circle(x,y,10,'#543526','#dbb171',2);circle(x,y,5,'#352a24')
    path([(535,324),(618,307)],'#e2b778',4)
    for x,y in [(425,265),(442,169),(511,123),(375,323),(679,267)]:circle(x,y,4,'#ffda7a','#463125')
    label(173,104,'IRONCLAD COVE',28)
    label(174,135,'Deadmines   /   Floor plan',17,'#d3c8ac','segoeuib')
    label(244,311,'Passage',18)
    label(410,116,'Docks',17)
    label(732,316,'Ship',20)
    label(121,538,'Foundry',18)
    label(588,436,'Ironclad Cove',20,'#99ccc6','georgiai')
    compass()
    save('IroncladCove')
def hub():
    start('#18272c')
    # Approximate quarter locations around the registered central chamber.
    for sx,sy,c,accent,text in [(-1,-1,'#294744','#80b69c','Construct'),(1,-1,'#38364f','#b4a1cc','Arachnid'),(-1,1,'#503834','#c99276','Military'),(1,1,'#35462e','#afc479','Plague')]:
        def transform(x,y):return (535+x*sx,332+y*sy)
        outline=[(15,81),(81,15),(182,15),(214,48),(214,129),(158,186),(55,186),(15,146)]
        for factor,color,stroke in [(1.07,'#132026','#3f504a'),(1,c,accent)]:
            poly([transform(x*factor,y*factor)for x,y in outline],color,stroke,2)
        for n in (29,119,171):path([transform(n,21),transform(n+8,29)],accent,1.3)
        x,y=transform(115,96)
        label(x,y-8,text,24)
        label(x,y+22,'QUARTER',14,accent,'segoeuib')
    label(501,70,'THE LOWER NECROPOLIS',30)
    label(501,105,'Naxxramas   /   Wing index',18,'#c9cab0','segoeuib')
    circle(535,332,48,'#192426','#947745',3)
    circle(535,332,43,None,'#ebcd89',1)
    label(535,585,'Central chamber and four quarters',20,'#ddd2af','georgiai')
    compass()
    save('LowerNecropolis')
if __name__=='__main__':
    cove()
    hub()
