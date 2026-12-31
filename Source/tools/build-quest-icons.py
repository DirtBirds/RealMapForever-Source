"""Original fallback for the native quest-progress button; native atlases preferred."""
from pathlib import Path
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parents[1]
im=Image.new('RGBA',(256,256));d=ImageDraw.Draw(im)
d.ellipse((12,12,244,244),fill='#322009',outline='#bd9b39',width=12)
d.ellipse((25,25,231,231),outline='#684613',width=4)
for x in (74,128,182):d.ellipse((x-16,112,x+16,144),fill='#ffdc49',outline='#654000',width=3)
im.resize((64,64),Image.Resampling.LANCZOS).save(root/'RealMapForever/Media/quest-progress.tga')
print('Built original quest-progress fallback icon.')
