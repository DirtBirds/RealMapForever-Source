"""RealMap Forever's original guard pennant. The pixel rows and RGBA
palette are the editable drawing from the 27 December 2026 guard update.
GPL-3.0-or-later. See RealMapForever/LICENSE.txt in the source package.
"""
import struct
# Original 16-pixel pennant. True-color TGA with straight alpha, bottom-up rows.
pixels=[
'..kkk...........',
'..kgk...kkkkk...',
'..kwkkkkggrrkk..',
'..kbkrroorrdrkk.',
'..kgkorrreddrgk.',
'..kgkgreeeddrgk.',
'..kgkgrredddbgk.',
'..kbkdrrddbbbgk.',
'..kgkdddbbkkggk.',
'..kgkbbkkk..kkk.',
'..kbkkk.........',
'..kgk...........',
'..kgk...........',
'..kbk...........',
'..kkk...........',
'................']
colors={'.':'00000000','k':'170d08ff','g':'f9bb39ff','w':'fff1a5ff','b':'864410ff','o':'ff7131ff','r':'ed2915ff','e':'c30d0eff','d':'87070bff'}
def pixel(symbol):
 red,green,blue,alpha=bytes.fromhex(colors[symbol]);return bytes((blue,green,red,alpha))
assert all(len(line)==16 for line in pixels)
raw=struct.pack('<BBBHHBHHHHBB',0,0,2,0,0,0,0,0,16,16,32,8)+b''.join(pixel(x) for line in reversed(pixels) for x in line)
assert len(raw)==1042
if __name__ == '__main__':
    from pathlib import Path
    directory = Path(__file__).resolve().parents[1] / 'RealMapForever/Media'
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / 'guard-flag.tga').open('xb') as f:
        f.write(raw)
