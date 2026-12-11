"""Generate README assets: sprite sheets, banner, GIFs.  Usage: python tools/make_assets.py [sprites|banner|gifs|all]"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from _common import *  # noqa
import numpy as np
import engine
from engine import *
from characters import make_all
from sky import Sky

W0, H0 = 1280, 720
ASSETS = os.path.join(ROOT, "assets")
os.makedirs(os.path.join(ASSETS, "sprites"), exist_ok=True)
what = sys.argv[1] if len(sys.argv) > 1 else "all"

init(W0, H0)
chars = make_all()
cam = Camera()


def shot_char(ch, yaw, anim="idle", t=10, pitch=0.1, dist=4.6, air=0.0, size=None):
    """Render one pose onto the KEY colour and return it as RGBA (full frame, later cropped to a union bbox)."""
    pyxel.cls(KEY)
    cam.yaw, cam.pitch = yaw, pitch
    cam.look_at((0, 1.15 * ch.scale / 0.85 + 0.1, 0), dist)
    render(cam, ch.pose((0, 0, 0), 0.0, anim, t, air), None, None)
    return to_rgba(grab(W0, H0))


def crop_union(cells, pad=10):
    """Crop every cell to the union of their opaque bounding boxes so a character keeps its size across frames."""
    bbs = [c.getchannel("A").getbbox() for c in cells]
    x0 = min(b[0] for b in bbs) - pad; y0 = min(b[1] for b in bbs) - pad
    x1 = max(b[2] for b in bbs) + pad; y1 = max(b[3] for b in bbs) + pad
    return [c.crop((x0, y0, x1, y1)) for c in cells]


def sprites():
    # 1) per-character sheet: front, side, back, walk cycle x6, jump
    for ch in chars:
        cols = [("front", math.pi, "idle", 10), ("side", math.pi / 2 * 3, "idle", 10), ("back", 0.0, "idle", 10)]
        frames = [(f"walk{i}", math.pi * 1.25, "walk", int(i * (2 * math.pi / 0.3) / 6)) for i in range(6)]
        frames += [("jump", math.pi * 1.25, "jump", 5)]
        cells = crop_union([shot_char(ch, y, a, t, air=1.0) for (_, y, a, t) in cols + frames])
        cw, chh = cells[0].size
        sheet = Image.new("RGBA", (cw * 5, chh * 2), (0, 0, 0, 0))
        for i, c in enumerate(cells):
            sheet.alpha_composite(c, ((i % 5) * cw, (i // 5) * chh))
        sheet.save(os.path.join(ASSETS, "sprites", f"{ch.name.lower()}_sheet.png"))
        cells[0].save(os.path.join(ASSETS, "sprites", f"{ch.name.lower()}.png"))
    # 2) lineup (front view) of everyone
    cells = [shot_char(ch, math.pi * 1.1, "idle", 10) for ch in chars]
    bb = [c.getchannel("A").getbbox() for c in cells]
    top = min(b[1] for b in bb) - 10; bot = max(b[3] for b in bb) + 10
    cells = [c.crop((max(0, (b[0] + b[2]) // 2 - 170), top, (b[0] + b[2]) // 2 + 170, bot)) for c, b in zip(cells, bb)]
    cw, chh = cells[0].size
    line = Image.new("RGBA", (cw * len(cells), chh), (0, 0, 0, 0))
    for i, c in enumerate(cells):
        line.alpha_composite(c, (i * cw, 0))
    line.save(os.path.join(ASSETS, "sprites", "lineup.png"))


sky = Sky()


def banner():
    cam2 = Camera()
    cam2.pitch, cam2.yaw = 0.2, 0.35
    sky.draw(cam2, 40)
    # platform strip
    fs = box((0, -0.6, 0), (14.0, 1.2, 4.0), (GRASS_L, GRASS_M, GRASS_D), 0.6, (GRASS_M, GRASS_D, GRASS_D), 0.2, 1)
    under = box((0, -2.4, 0), (11.0, 2.4, 3.2), (DIRT_L, DIRT_M, DIRT_D), 0.6, (DIRT_M, DIRT_D, DIRT_X), 0.2, 2)
    parts = [fs, under]
    xs = np.linspace(-3.9, 3.9, len(chars))
    for x, ch in zip(xs, chars):
        parts.append(ch.pose((x, 0.0, 0.2), math.pi * 1.0 + 0.1 * math.sin(x), "idle", 12 + int(x * 7)))
    cam2.look_at((0, 1.3, 0), 9.2)
    render(cam2, FaceSet.concat(parts), None, None)
    from game import ctext
    ctext(36, "PINK SUNSET ISLES", BLOS_W, 12, ACCENT)
    ctext(150, "five voxel heroes - a tiny 3D engine in pure Pyxel", CREAM, 4, BLACK)
    grab(W0, H0).convert("RGB").save(os.path.join(ASSETS, "banner.png"))


if what in ("sprites", "all"):
    sprites()
if what in ("banner", "all"):
    banner()
pyxel.quit() if False else None
