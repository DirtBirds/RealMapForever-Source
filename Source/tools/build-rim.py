"""Original bronze rim clasp. The two grips are 28 design units apart.
Run with no arguments to regenerate the addon texture, or --check to verify it.
"""
from pathlib import Path
import argparse
import io

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[1] / "RealMapForever/Media/rim-clasp.tga"
S = 12
N = S * 64


def polygon(points, soften=0):
    mask = Image.new("L", (N, N))
    xy = [(round((x + 32) * S), round((y + 32) * S)) for x, y in points]
    ImageDraw.Draw(mask).polygon(xy, fill=255)
    if soften:
        mask = mask.filter(ImageFilter.GaussianBlur(S * soften))
    return mask


def render():
    y, x = (np.indices((N, N)) + .5) / S - 32
    result = Image.new("RGBA", (N, N))

    def metal(shape, color, bevel, depth=1):
        height = np.asarray(shape.filter(ImageFilter.GaussianBlur(S * bevel)), dtype=float) / 255
        dy, dx = np.gradient(height)
        light = depth * (dy + .45 * dx) * S * bevel
        # Warm reflected light along the rolled edges and subtle tool marks.
        light += .045 * np.cos(y * .65) + .023 * np.sin(x * 1.4 + y * .4)
        light += .02 * np.cos(y * 12 + np.sin(.7 * x))
        rgb = np.array(color) + light[:, :, None] * [160, 137, 95]
        face = Image.fromarray(np.clip(rgb, 0, 255).astype("uint8"))
        face.putalpha(shape)
        result.alpha_composite(face)

    def band(inset):
        side = [(0, -4.4), (5, -4.4), (9, -8), (18, -8), (22, -4.8), (25, -4.8), (28, 0)]
        top = [(-x, y) for x, y in reversed(side[1:])] + side
        outline = top + [(x, -y) for x, y in reversed(top[1:-1])]
        return polygon([(x * (1 - inset / 28), y * (1 - inset / 8)) for x, y in outline], .16)

    shadow = band(-.7).filter(ImageFilter.GaussianBlur(S * .7))
    result.paste((20, 9, 3, 190), (0, 0, N, N), shadow)
    metal(band(0), (56, 30, 12), .45)
    metal(band(.8), (158, 106, 57), .83, 1.45)
    metal(band(2.1), (62, 34, 15), .52, -1)
    metal(band(2.9), (69, 40, 22), .6, .68)

    def diamond(cx, w, h):
        return polygon([(cx-w, 0), (cx, -h), (cx+w, 0), (cx, h)], .12)

    for center in [-24, 0, 24]:
        metal(diamond(center, 2.6, 3.4), (42, 20, 8), .45, -.6)
        metal(diamond(center, 1.65, 2.35), (180, 126, 68), .65, 1.4)

    # A double-ended arrow runs across the rim. The grip runs along it.
    arrow = [(-14, -5.8), (-10, -1.75), (-12.8, -1.75), (-12.8, 1.75),
             (-10, 1.75), (-14, 5.8), (-18, 1.75), (-15.2, 1.75),
             (-15.2, -1.75), (-18, -1.75)]
    marks = [polygon(arrow, .1)]
    for v in [-2, 2]:
        marks.append(polygon([(8, v), (9.2, v-1), (18.8, v-1),
                              (20, v), (18.8, v+1), (9.2, v+1)], .1))
    for mark in marks:
        metal(mark.filter(ImageFilter.MaxFilter(19)), (37, 18, 5), .44, -.7)
        metal(mark, (224, 177, 98), .45, 1.25)

    out = io.BytesIO()
    result.resize((256, 256), Image.Resampling.LANCZOS).save(out, "TGA")
    return out.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if parser.parse_args().check:
        if OUT.read_bytes() != render():
            raise SystemExit("Rim clasp differs from its geometric source")
    else:
        OUT.write_bytes(render())
