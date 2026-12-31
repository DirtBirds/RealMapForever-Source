"""Analytic UI masks/rim, original assets; no screenshot or game access."""
from pathlib import Path
import math
from PIL import Image
root=Path(__file__).resolve().parents[1]/'RealMapForever'/'Media'
size=256
for stage in range(17):
    im=Image.new('RGBA',(size,size))
    pixels=[]
    for y in range(size):
        for x in range(size):
            d=math.hypot((x+.5-size/2)/(size/2),(y+.5-size/2)/(size/2))
            inner=max(0,min(1,(.995-d)/.035))
            alpha=inner+(1-inner)*stage/16
            pixels.append((255,255,255,round(alpha*255)))
    im.putdata(pixels);im.save(root/f'circle-mask-{stage}.tga')
im=Image.new('RGBA',(size,size));pixels=[]
for y in range(size):
    for x in range(size):
        d=math.hypot((x+.5-size/2)/(size/2),(y+.5-size/2)/(size/2))
        light=math.exp(-((d-.965)/.006)**2)*.55+math.exp(-((d-.965)/.027)**2)*.16
        pixels.append((211,171,93,round(min(1,light)*255)))
im.putdata(pixels);im.save(root/'circle-rim.tga')
print('Built 17 feathered circle masks and a subtle gold rim.')
