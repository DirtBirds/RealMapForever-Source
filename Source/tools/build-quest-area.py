"""Original procedural blue area gradients and antialiased destination ring."""
from pathlib import Path
from PIL import Image
import math,struct
root=Path(__file__).resolve().parents[1]/'RealMapForever/Media'
def blp2(image):
    """Native BLP2/DXT3 with explicit alpha and a complete small mip chain."""
    levels=[];level=image
    while True:
        data=bytearray()
        for by in range(0,level.height,4):
            for bx in range(0,level.width,4):
                alpha=0
                for y in range(4):
                    for x in range(4):
                        a=level.getpixel((min(bx+x,level.width-1),min(by+y,level.height-1)))[3]
                        alpha|=round(a/17)<<(4*(y*4+x))
                # One blue color per block; indices select endpoint zero.
                r,g,b,_=level.getpixel((bx,by))
                color=(round(r*31/255)<<11)|(round(g*63/255)<<5)|round(b*31/255)
                data.extend(struct.pack('<QHHI',alpha,color,0,0))
        levels.append(bytes(data))
        if level.size==(1,1):break
        size=(max(1,level.width//2),max(1,level.height//2))
        level=Image.merge('RGBA',tuple(channel.resize(size,Image.Resampling.BOX) for channel in level.split()))
    offsets=[];at=1172
    for data in levels:offsets.append(at);at+=len(data)
    header=struct.pack('<4sIBBBBII',b'BLP2',1,2,8,1,1,*image.size)
    header+=struct.pack('<16I',*(offsets+[0]*(16-len(offsets))))
    header+=struct.pack('<16I',*([len(data) for data in levels]+[0]*(16-len(levels))))
    return header+bytes(1024)+b''.join(levels)
# Blob borders use texture-pixel width, unlike ordinary scaled map textures.
# Keep the native small footprint; do not upscale this gradient to 64/256px.
for name,edge in [('quest-blue-fill.tga',False),('quest-blue-edge.tga',True)]:
    area=Image.new('RGBA',(16,16))
    for y in range(16):
        for x in range(16):
            t=(y+.5)/16
            fade=(1-t)**2*(3-2*(1-t)) if edge else 1
            area.putpixel((x,y),(65,135,255,round(255*fade)))
    (root/name.replace('.tga','.blp')).write_bytes(blp2(area))
im=Image.new('RGBA',(256,256))
for y in range(256):
    for x in range(256):
        radius=math.hypot((x+.5-128)/128,(y+.5-128)/128)
        bright=math.exp(-((radius-.72)/.035)**2)
        glow=math.exp(-((radius-.72)/.12)**2)*.46
        alpha=min(1,bright+glow)*max(0,min(1,(1-radius)/.06))
        im.putpixel((x,y),(round(90+150*bright),round(160+90*bright),255,round(alpha*255)))
im.save(root/'destination-blue-ring.tga')
print('Generated native BLP2/DXT3 quest textures, source TGAs outside the runtime addon, and destination ring.')
