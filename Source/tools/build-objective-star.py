"""Build the gold four-point sparkle used on unfinished world objectives."""
from pathlib import Path
import math
import struct

size = 32
pixels = bytearray()
for y in range(size):
    for x in range(size):
        dx = abs((x + 0.5 - size / 2) / (size / 2))
        dy = abs((y + 0.5 - size / 2) / (size / 2))
        core = math.exp(-16 * (dx * dx + dy * dy))
        rays = max(0, 1 - max(dx, dy)) ** 1.4 * math.exp(-18 * min(dx, dy))
        alpha = min(1, core * .8 + rays)
        pixels.extend((round(85 + 160 * core), round(177 + 78 * core), 255, round(alpha * 255)))
header = struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, size, size, 32, 8)
path = Path(__file__).resolve().parents[1] / "RealMapForever/Media/objective-star.tga"
path.write_bytes(header + pixels)
