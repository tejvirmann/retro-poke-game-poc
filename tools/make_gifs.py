"""Record README GIFs: bot gameplay, character lineup turntable, per-character walk cycles.
Usage: python tools/make_gifs.py [gameplay|race|lineup|walks|all]"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from _common import *  # noqa
import numpy as np
import engine
from engine import *
from characters import make_all

W0, H0 = 1280, 720
GIFS = os.path.join(ROOT, "assets", "gifs")
os.makedirs(GIFS, exist_ok=True)
what = sys.argv[1] if len(sys.argv) > 1 else "all"
init(W0, H0)

_pal = Image.new("P", (1, 1))
_flat = []
for c in engine.PALETTE:
    _flat += [(c >> 16) & 255, (c >> 8) & 255, c & 255]
_pal.putpalette(_flat + [0] * (768 - len(_flat)))


def quant(rgb):
    return rgb.convert("RGB").quantize(palette=_pal, dither=Image.Dither.NONE)


def save_gif(frames, name, fps, last_hold=0):
    dur = int(1000 / fps)
    durs = [dur] * len(frames)
    if last_hold:
        durs[-1] = last_hold
    frames[0].save(os.path.join(GIFS, name), save_all=True, append_images=frames[1:], duration=durs, loop=0, optimize=True, disposal=1)
    print(name, len(frames), "frames", os.path.getsize(os.path.join(GIFS, name)) // 1024, "KB")


def down(img, w):
    h = int(img.height * w / img.width)
    return quant(img.convert("RGB").resize((w, h), Image.BOX))


def gameplay():
    from game import Game
    from bot import install
    g = Game()
    g.mode = "play"
    g.t = 400   # skip the "hint" overlay timer window a bit
    bot = install(g)
    frames, f = [], 0
    end = None
    while f < 900:
        bot.step()
        g.update()
        if f % 2 == 0:
            g.draw()
            frames.append(down(grab(W0, H0), 560))
        f += 1
        if g.mode == "win" and end is None:
            end = f + 70
        if end and f >= end:
            break
    save_gif(frames, "gameplay.gif", 15, last_hold=1500)


def race():
    """Bean Race: an autoplayed run (countdown, spinners, wobble tiles, bonk-bots)."""
    os.environ["AUTOPLAY"], os.environ["SEED"] = "1", "3"
    from game import Game
    g = Game()
    g.start_race()
    frames = []
    for f in range(60 + 4 * 170):
        g.update()
        if f >= 60 and f % 4 == 0:
            g.draw()
            frames.append(down(grab(W0, H0), 480))
    save_gif(frames, "race.gif", 8, last_hold=800)


def lineup():
    chars = make_all()
    from sky import Sky
    sky = Sky()
    cam = Camera()
    cam.pitch = 0.2
    plat = [box((0, -0.6, 0), (14.0, 1.2, 4.0), (GRASS_L, GRASS_M, GRASS_D), 0.6, (GRASS_M, GRASS_D, GRASS_D), 0.2, 1),
            box((0, -2.4, 0), (11.0, 2.4, 3.2), (DIRT_L, DIRT_M, DIRT_D), 0.6, (DIRT_M, DIRT_D, DIRT_X), 0.2, 2)]
    xs = np.linspace(-3.9, 3.9, len(chars))
    frames = []
    N = 72
    for k in range(N):
        a = k / N * 2 * math.pi
        cam.yaw = 0.35 + math.sin(a) * 0.55
        sky.draw(cam, 40 + k)
        parts = list(plat)
        for x, ch in zip(xs, chars):
            t = k * (2 * math.pi / 0.3) / 24 * 1.0
            parts.append(ch.pose((x, 0.0, 0.2), math.pi + 0.15 * math.sin(a), "walk", t))
        cam.look_at((0, 1.3, 0), 9.2)
        render(cam, FaceSet.concat(parts), None, None)
        frames.append(down(grab(W0, H0), 640))
    save_gif(frames, "lineup.gif", 24)


def walks():
    chars = make_all()
    cam = Camera()
    cam.pitch = 0.12
    bgc = engine.S1
    for ch in chars:
        cells = []
        for anim, n in (("walk", 12), ("run", 10)):
            period = 2 * math.pi / (0.3 if anim == "walk" else 0.62)
            for k in range(n):
                pyxel.cls(KEY)
                cam.yaw = math.pi * 1.2 + 0.25 * math.sin(k / n * 2 * math.pi)
                cam.look_at((0, 1.15 * ch.scale / 0.85 + 0.1, 0), 4.6)
                render(cam, ch.pose((0, 0, 0), 0.0, anim, k * period / n), None, None)
                cells.append(to_rgba(grab(W0, H0)))
        bbs = [c.getchannel("A").getbbox() for c in cells]
        x0 = min(b[0] for b in bbs) - 14; y0 = min(b[1] for b in bbs) - 14
        x1 = max(b[2] for b in bbs) + 14; y1 = max(b[3] for b in bbs) + 14
        bg = tuple(int(((engine.PALETTE[bgc] >> s) & 255)) for s in (16, 8, 0)) + (255,)
        out = []
        for c in cells:
            im = Image.new("RGBA", c.size, bg)
            im.alpha_composite(c)
            out.append(quant(im.crop((x0, y0, x1, y1)).resize(((x1 - x0) // 2, (y1 - y0) // 2), Image.BOX)))
        save_gif(out[:12] + out[12:] if False else out, f"{ch.name.lower()}_walk.gif", 14)


if what in ("gameplay", "all"):
    gameplay()
if what in ("race", "all"):
    race()
if what in ("lineup", "all"):
    lineup()
if what in ("walks", "all"):
    walks()
