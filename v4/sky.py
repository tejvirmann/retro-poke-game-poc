"""Pink sunset backdrop: gradient sky, stars, striped sun, far islands, cloud sea, birds."""
import math
import random
import numpy as np
import pyxel
from engine import *

SUN_AZ, SUN_EL = 0.35, 0.10


def _az_x(cam, az):
    d = (az - cam.yaw + math.pi) % (2 * math.pi) - math.pi
    if abs(d) > 1.3:
        return None
    return W / 2 + FOCAL * math.tan(d)


def _el_y(cam, el):
    return H / 2 - FOCAL * math.tan(el + cam.pitch)


class Sky:
    def __init__(self):
        rng = random.Random(11)
        self.stars = [(rng.uniform(0, 6.283), rng.uniform(0.25, 0.9), rng.random()) for _ in range(70)]
        # cloud sea: puffs on a plane far below
        self.puffs = []
        for _ in range(140):
            x, z = rng.uniform(-170, 170), rng.uniform(-120, 230)
            self.puffs.append((x, rng.uniform(-24, -16), z, rng.uniform(5, 13), rng.random()))
        # distant floating islands
        self.far = []
        for i in range(9):
            az = 0.0 + i * 0.7 + rng.uniform(-0.2, 0.2)
            self.far.append((az, rng.uniform(0.02, 0.26), rng.uniform(5, 13), rng.random()))
        self.birds = [(rng.uniform(0, 6.283), rng.uniform(0.12, 0.4), rng.uniform(0.01, 0.025)) for _ in range(7)]

    def grad_color(self, f):
        return SKY_GRAD[min(len(SKY_GRAD) - 1, max(0, int(f * len(SKY_GRAD))))]

    def draw(self, cam, t):
        hy = cam.horizon_y()
        hyi = int(max(0, min(H, hy)))
        # --- sky gradient with dithered blends
        pyxel.cls(S0)
        nb = len(SKY_GRAD)
        top = min(0, hy - 0)
        span = max(1.0, hy + 8)
        for i in range(nb):
            y0 = i * span / nb
            y1 = (i + 1) * span / nb
            pyxel.rect(0, y0, W, y1 - y0 + 1, SKY_GRAD[i])
            if i + 1 < nb:
                pyxel.dither(0.5)
                pyxel.rect(0, y1 - 2 * K, W, 4 * K, SKY_GRAD[i + 1])
                pyxel.dither(1.0)
        # --- stars
        for az, el, ph in self.stars:
            x = _az_x(cam, az)
            if x is None:
                continue
            y = _el_y(cam, el)
            if 0 <= y < hy * 0.55:
                if (t // 8 + int(ph * 9)) % 7:
                    pyxel.pset(x, y, WHITE)
                else:
                    pyxel.pset(x, y, SUN0)
        # --- sun glow + sun
        sx = _az_x(cam, SUN_AZ)
        if sx is not None:
            sy = _el_y(cam, SUN_EL)
            for r, c, a in ((46 * K, S5, 0.25), (36 * K, S6, 0.35), (28 * K, SUN2, 0.5)):
                pyxel.dither(a)
                pyxel.circ(sx, sy, r, c)
            pyxel.dither(1.0)
            R = int(20 * K)
            for dy in range(-R, R + 1):
                w = math.sqrt(R * R - dy * dy)
                f = (dy + R) / (2 * R)
                u = dy / K
                if u > 2 and f > 0.5:
                    # horizontal slits get thicker toward the bottom (retro sun)
                    if (u - 2) % (3 + int((1 - f) * 4)) < 2:
                        continue
                c = SUN0 if f < 0.3 else SUN1 if f < 0.55 else SUN2 if f < 0.8 else SUN3
                if sy + dy < hy + 1:
                    pyxel.line(sx - w, sy + dy, sx + w, sy + dy, c)
        # --- clouds in the sky: flat streaks lit from below by the sun
        for i, (az, el, ln, ph) in enumerate(self.far):
            x = _az_x(cam, az)
            if x is None:
                continue
            y = _el_y(cam, el + 0.35 * ph)
            if y > hy - 2:
                continue
            w = ln * 6 * K
            pyxel.elli(x - w, y, w * 2, 3 * K, CL_M)
            pyxel.elli(x - w * 0.8, y + K, w * 1.6, 2 * K, CL_L)
        # --- mountains / far islands silhouette on the horizon
        for layer, (col, amp, off) in enumerate(((M_FAR, 9 * K, 0.0), (M_NEAR, 6 * K, 2.0))):
            for x in range(0, W, 2):
                a = cam.yaw + math.atan((x - W / 2) / FOCAL)
                h = amp * (0.5 + 0.5 * math.sin(a * 3.1 + off) * math.sin(a * 1.7 + off * 2) + 0.25 * math.sin(a * 9 + off))
                pyxel.rect(x, hy - h - 1 + layer * 2 * K, 2, h + 3 + 2 * K, col)
        # --- floating far islands (above horizon)
        for az, el, size, ph in self.far:
            x = _az_x(cam, az + 0.15)
            if x is None:
                continue
            y = _el_y(cam, el + 0.18)
            if y > hy - 6:
                continue
            w = size * K
            bob = math.sin(t * 0.02 + ph * 6) * 1.2
            y += bob
            pyxel.elli(x - w, y - 2 * K, w * 2, 4 * K, M_FAR)
            pyxel.tri(x - w + 1, y + 0.5, x + w - 1, y + 0.5, x, y + w * 0.9, M_NEAR)
            pyxel.rect(x - w * 0.6, y - 2 * K, w * 0.9, K, GRASS_D)
        # --- birds
        for az, el, spd in self.birds:
            a = az + t * spd * 0.1
            x = _az_x(cam, a)
            if x is None:
                continue
            y = _el_y(cam, el) + math.sin(t * 0.1 + az) * 2
            flap = 1 if (t // 4 + int(az * 5)) % 2 else -1
            pyxel.line(x - 3 * K, y - flap * K, x, y, S0)
            pyxel.line(x, y, x + 3 * K, y - flap * K, S0)
        # --- cloud sea below the horizon
        if hy < H:
            y0 = max(0, hy)
            nb = 6
            for i in range(nb):
                a = y0 + (H - y0) * i / nb
                b = y0 + (H - y0) * (i + 1) / nb
                c = (S8, S7, S6, S5, S4, S3)[i]
                pyxel.rect(0, a, W, b - a + 1, c)
                if i + 1 < nb:
                    pyxel.dither(0.5)
                    pyxel.rect(0, b - 2 * K, W, 4 * K, (S8, S7, S6, S5, S4, S3)[i + 1])
                    pyxel.dither(1.0)
            # sun path on the clouds
            if sx is not None:
                for i in range(int(H - y0)):
                    yy = y0 + i
                    w = 3 * K + i * 0.25
                    if (int(i / K) + t // 3) % 5 < 2:
                        pyxel.dither(0.5)
                        pyxel.line(sx - w, yy, sx + w, yy, SUN1)
                        pyxel.dither(1.0)
            puffs = []
            for (x, y, z, r, ph) in self.puffs:
                p = cam.project((x + math.sin(t * 0.004 + ph * 6) * 3, y, z))
                if p and -40 < p[0] < W + 40 and p[1] < H + 30:
                    puffs.append((p[2], p[0], p[1], r * FOCAL / p[2], ph))
            puffs.sort(reverse=True)
            for z, px, py, s, ph in puffs:
                w = s * (1.0 + ph * 0.5)
                h = w * 0.28
                pyxel.elli(px - w, py - h * 0.2, w * 2, h * 1.6, CL_D)
                pyxel.elli(px - w * 0.95, py - h * 0.5, w * 1.9, h * 1.4, CL_M)
                pyxel.elli(px - w * 0.7, py - h * 0.8, w * 1.4, h * 1.1, CL_L)
